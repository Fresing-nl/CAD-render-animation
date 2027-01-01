"""Water that moves round things (task 0862a; study 0796): the solver, NumPy only, no Blender. The hand-over note is
``tasks/0862/WATER-API.md``. It must look right – it is no calculation of forces, levels or scour.

A ``Patch`` is a window of square cells laid over the app's own water (``core/water.py``: a river, a pond, a lake).

1. THE FLOW: the shallow-water equations on a staggered grid (depth ``h`` in the cells, ``u`` / ``v`` on their edges),
   momentum-conserving advection (Stelling & Duinmeijer's form) with van Leer limited upwinding, wet and dry cells, Manning
   friction. Water only ever moves from cell to cell: none is made or lost.
2. A THING IN THE WATER (``core/moving_water_things.py``) takes up the exact share of every cell it covers. Where it stands
   from the bed to above the water it is a wall: the cell holds less water and its sides close as it fills up (``al``, the
   share it closes). Where water runs over or under it, it is a raised bed (``T``). A thing thinner than about two cells is
   neither: it drags the water along and makes rings.
3. THE APP'S WATER STAYS WHAT IT IS: the push that keeps it standing as the app draws it is worked out once and added at
   every step; a ring of cells at the border leads the patch back to it, and what is drawn lies exactly on it at the
   border. With nothing in it the patch is the app's water, to the bit, and costs nothing.
4. SMALL WAVES run on top with water's true speed for their length (one Fourier step per picture): rings, the V of a wake.
5. FOAM where water breaks, the drift of the surface's pattern and the CLOUD of stirred-up soil are carried by the flow;
   SPRAY is points that fly and fall back, their water taken from the cells and given back.
6. A ``Film`` plays it: the same places give the same water, bit for bit, also after a jump; what it keeps has a limit.

``blender/moving_water_gpu.py`` works out the same steps on a graphics card. Change one, change both.

Units: metres, seconds, kilograms; world axes, z up; arrays are (rows = y, columns = x).
"""

from __future__ import annotations

import hashlib
import math

import numpy as np

from . import moving_water_things as MT
from .moving_water_things import Thing, _box_most

G = 9.81
F = np.float32
EPS = F(1e-4)          # m: a thinner film does not flow
THIN = F(0.01)         # m: the least depth friction and advection count with
CFL = 0.55             # of a cell the fastest wave may cross in one step …
SPARE = 1.15           # … with this much to spare: it is judged at the start of a piece of time
PIECE = 1.0 / 20       # s: the longest piece of time one judgement holds
MOST_STEPS = 400       # in one piece; a wilder one runs slower than it should, it never blows up
RING = 8               # cells at the border that lead back to the app's water
PHASE = 0.4            # s: how long the surface's pattern is carried along before it starts afresh
DD = 0.45              # m/s: damps ripples of one cell, only where water is squeezed, never swirls
NU = 0.010             # the wake's own mixing (eddies smaller than a cell), x speed x depth
COMES_TO_REST = 25.0   # s: what a ship set going in a basin fades in this time (a flow of upright columns has no eddies that do it)
FULL = F(0.85)         # a cell closed all over still counts this much less water: it never becomes a hammer
CD = 1.2               # drag of a thin round thing across the flow
JA, JB, JC, JD, JE = 0.30, 0.7, 1.6, 0.45, 2.0     # foam: water running together, water running up a step, how fast
DIP_HULL = 0.4         # x a ship's draught: the hollow behind her is never deeper
WELL_HULL = 1.0        # x a ship's speed x her beam: the same behind her stern (m2/s)
DIP, WELL = 1.3, 0.8   # a hollow behind a part: v2 / 2g it may go down by itself; m2/s: how fast deeper ones fill from beside
FADE = 0.30            # share of the foam left after 1 s (after 2 s: 9 %)
FILLS = 1.0            # s: how long a hold takes to run full once its rim is under water
FALLS = 0.05           # share of the cloud that settles in 1 s
CALM_H, CALM_U, CALM_FOR = 0.0015, 0.02, 12        # m, m/s, pictures: then the water is the app's again
EMPTY, GONE = 4.0, 12.0  # s: with nothing in it any more, from here to here the last of the wake is led back
KEEP_MB = 400.0        # what a film may keep


def _vl(a, b):
    """van Leer's limited slope of two neighbouring differences (0 where they disagree)."""
    p = a * b
    s = a + b
    np.maximum(p, 0, out=p)                                  # (no np.where: four times as fast on ragged numbers)
    p += p
    s[s == 0] = 1
    p /= s
    return p


def _mix(w):
    """How far the four neighbours run faster than each one (a neighbour that stands still because it is dry or a wall
    does not count)."""
    out = np.zeros_like(w)
    on = w != 0
    d = (w[:, 1:] - w[:, :-1]) * (on[:, 1:] & on[:, :-1])
    out[:, :-1] += d
    out[:, 1:] -= d
    d = (w[1:] - w[:-1]) * (on[1:] & on[:-1])
    out[:-1] += d
    out[1:] -= d
    return out


def _blur(A, r):
    """The mean over 2 r + 1 cells along both axes, twice (0 outside); ``r`` need not be whole: it changes smoothly."""
    A = A.astype(np.float64)
    for _ in range(2):
        for ax in (0, 1):
            n = A.shape[ax]
            c = np.cumsum(np.concatenate([np.zeros_like(np.take(A, [0], ax)), A], ax), ax)
            k = np.arange(n, dtype=np.float64)

            def upto(p, c=c, ax=ax, n=n):
                p = np.clip(p, 0, n)
                i = np.minimum(p.astype(np.int64), n - 1)
                f = (p - i).reshape((-1, 1) if ax == 0 else (1, -1))
                return np.take(c, i, ax) * (1 - f) + np.take(c, i + 1, ax) * f

            A = (upto(k + r + 1) - upto(k - r)) / (2 * r + 1)
    return A


class Patch:
    """The water of one window. ``bed`` / ``surf`` (ny, nx): the ground and the app's own water surface at the cells'
    middles; its own flow as a stream function ``psi`` at the cells' corners (m3/s, ``psi_of``) or as speeds ``u0``
    (ny, nx + 1) / ``v0`` (ny + 1, nx) on the edges; ``edge`` (ny + 1, nx + 1) = the app's drawn surface at the corners.
    ``closed`` = a box with walls (tests). ``foam`` / ``spray`` = how much of each (1 = as it comes, 0 = none)."""

    CARD = False            # the twin on the graphics card says True
    pieces: tuple = ()      # where a fall draws the water (``leave``)
    cut = False             # does one of them lie in this window's water

    def __init__(self, x0, y0, dx, bed, surf, u0=None, v0=None, fps=24.0, manning=0.035, psi=None, vmax=4.0, edge=None,
                 waves=True, seed=1, closed=False, foam=1.0, spray=1.0, fades=None):
        self.x0, self.y0, self.dx, self.fps = float(x0), float(y0), float(dx), float(fps)
        if not (self.fps > 0 and self.dx > 0 and math.isfinite(self.fps + self.dx + self.x0 + self.y0)):
            raise ValueError("The water needs a place, a cell size above 0 and pictures per second above 0")
        self.b_ref = np.array(bed, F)                            # the ground the app's flow was made for
        self.b0 = self.b_ref.copy()                              # the ground now (a rut: ``ground``)
        ny, nx = self.b0.shape
        self.ny, self.nx = ny, nx
        self.app = np.array(surf, F)                             # the app's surface, also where it is under ground
        self.edge_app = None if edge is None else np.array(edge, F)
        self.n2 = F(G * manning ** 2)
        self.closed, self.seed = bool(closed), int(seed)
        self.foam_gain, self.spray_gain = float(foam), float(spray)
        self.fades = FADE if fades is None else float(fades)     # (a hull's foam lasts longer: task 0862e)
        self.s0 = np.maximum(self.app, self.b0)
        self.h0 = self.s0 - self.b0
        self.u0 = np.zeros((ny, nx + 1), F) if u0 is None else np.array(u0, F)
        self.v0 = np.zeros((ny + 1, nx), F) if v0 is None else np.array(v0, F)
        if psi is not None:
            self._flow_of(np.asarray(psi, np.float64), vmax)
        near = np.minimum(np.minimum(np.arange(nx), np.arange(nx)[::-1])[None, :],
                          np.minimum(np.arange(ny), np.arange(ny)[::-1])[:, None]).astype(F)
        self.near_edge = near
        r = np.clip(1 - near / F(RING), 0, 1) ** 2
        self.ring = np.zeros_like(r) if closed else r
        show = np.clip((near - 1) / F(RING * 1.5), 0, 1)
        self.show = show * show * (3 - 2 * show)                 # what is drawn: 0 at the border
        self.lead = self.ring                                    # how strongly each cell is led back to the app's water
        self.X, self.Y = (a.astype(F) for a in np.meshgrid(np.arange(nx), np.arange(ny)))     # cell numbers
        self.fh = np.zeros((ny, nx), F)
        self.fu, self.fv = np.zeros_like(self.u0), np.zeros_like(self.v0)
        self.u0c = F(.5) * (self.u0[:, 1:] + self.u0[:, :-1])
        self.v0c = F(.5) * (self.v0[1:] + self.v0[:-1])
        self._bounds()
        self.steps_done = 0                                      # counts every picture (a film sees who moved it)
        self._reset()
        if not closed:
            self._hold()
        self.waves = Waves(self) if waves else None
        self.drops = Drops(self)
        self._dips = {}

    def _bounds(self):
        self.most_water, self.least_bed = float(self.s0.max()) + 0.05, float(self.b0.min())

    def _reset(self):
        ny, nx = self.ny, self.nx
        zero = lambda: np.zeros((ny, nx), F)                     # noqa: E731
        self.h, self.u, self.v = self.h0.copy(), self.u0.copy(), self.v0.copy()
        self.T, self.Tw = zero(), zero()                         # what the flow feels / the things' true shape
        self.cover, self.al, self.pier = zero(), zero(), zero()  # (the last: where a thing stands out of the water)
        self.B = self.b0.copy()
        self.foam, self.cloud = zero(), zero()
        self.c = [np.zeros((ny, nx, 2), F) for _ in range(2)]    # how far the pattern has drifted, two phases
        self.uc, self.vc = self.u0c, self.v0c
        self.k = 0                                               # pictures since the start
        self.t = 0.0
        self.mix = 1.0
        self.border = 0.0                                        # m3 that came in (+) through the border ring
        self.cloud_out = 0.0                                     # kg that left through the border
        self.settled = np.zeros((ny, nx), F)                     # kg/m2 that settled in the last picture
        self.awake, self.calm, self.empty = False, 0, 0
        self.last = {}                                           # (thing, which one of it) -> its place at the last picture
        self.full = {}                                           # the same -> its holds and how full they are (``Dip.holds``)
        self.wins = {}                                           # the same -> the cells it stood in
        self.marks = []
        self.hulls = (False, ())
        self.nsub = 0

    # ------------------------------------------------------------------------------------------ the app's own water

    def _flow_of(self, psi, vmax):
        """The app's river as speeds on the edges from a stream function at the cells' corners (m3/s): what flows in
        flows out, cell by cell."""
        for _ in range(12):                                      # a river's bend is a corner in the app: rounded here
            p = np.pad(psi, 1, mode="edge")
            psi = 0.25 * (p[1:-1, :-2] + p[1:-1, 2:] + p[:-2, 1:-1] + p[2:, 1:-1])
        qx = ((psi[1:, :] - psi[:-1, :]) / self.dx).astype(F)
        qy = (-(psi[:, 1:] - psi[:, :-1]) / self.dx).astype(F)
        u, v = np.zeros_like(self.u0), np.zeros_like(self.v0)
        h = self.h0

        def speed(q, h):                                         # the thin film on a bank does not race
            m = np.minimum(np.sqrt(F(G) * np.maximum(h, 0)) * F(0.9), F(vmax))
            return np.where(h > THIN, np.clip(q / np.maximum(h, THIN), -m, m), 0)

        u[:, 1:-1], v[1:-1] = qx[:, 1:-1], qy[1:-1]
        for _ in range(3):
            _s, _bx, _by, hx, hy = self._faces(self.b_ref, h, u, v)
            u[:, 1:-1], v[1:-1] = speed(qx[:, 1:-1], hx), speed(qy[1:-1], hy)
        for a in (0, -1):
            u[:, a], v[a] = speed(qx[:, a], h[:, a]), speed(qy[a], h[a])
        self.u0, self.v0 = u, v

    def _hold(self):
        """What must be added so that the app's own water stands still (its step undone), once."""
        dt = 1e-3
        h, u, v = self._step(dt)
        self.fh = (self.h0 - h) / F(dt)
        self.fh[np.abs(self.fh) < 1e-6] = 0
        self.fu = np.clip((self.u0 - u) / F(dt), -30, 30)
        self.fv = np.clip((self.v0 - v) / F(dt), -30, 30)
        # Where the app's river is no calm run (a fall, the mouth of another river, a corner) shallow water would never
        # stay as it is drawn: there it is led back to the app's water all the time, as at the border.
        a = np.hypot(np.maximum(np.abs(self.fu[:, 1:]), np.abs(self.fu[:, :-1])),
                     np.maximum(np.abs(self.fv[1:]), np.abs(self.fv[:-1])))
        a = _blur(np.minimum(a / F(6) + np.abs(self.fh), 1) * (self.h0 > EPS), min(3, min(self.nx, self.ny) // 8))
        a = np.clip((a - F(0.2)) / F(0.3), 0, 1).astype(F)
        self.lead = np.maximum(self.ring, a * a * (3 - 2 * a))

    def leave(self, pieces) -> None:
        """``pieces`` (four corners each, world x, y, anticlockwise): there a waterfall, weir or rapid draws the water
        (task 0850a). At their border and inside this water is the app's own, as at the window's border: no step, no foam."""
        self.pieces = tuple(tuple((float(x), float(y)) for x, y in q) for q in pieces)
        if not self.pieces:
            return
        x, y = self.x0 + (self.X + F(.5)) * F(self.dx), self.y0 + (self.Y + F(.5)) * F(self.dx)
        near = np.full(x.shape, np.inf)
        for q in self.pieces:
            near = np.minimum(near, outside(q, x, y) / self.dx)
        self.cut = bool(((near <= 0) & (self.h0 > 0)).any())
        self.lead = np.maximum(self.lead, (np.clip(1 - near / RING, 0, 1) ** 2).astype(F))
        show = np.clip((near - 1) / (RING * 1.5), 0, 1).astype(F)
        self.show = self.show * (show * show * (3 - 2 * show))

    def key(self) -> str:
        """The water this patch lies in, as text: another one when the river, its bed or the window changed."""
        m = hashlib.sha1(repr((self.x0, self.y0, self.dx, self.fps, float(self.n2), self.closed, self.seed,
                               self.foam_gain, self.spray_gain, self.waves is not None, self.CARD,
                               *(() if self.fades == FADE else (self.fades,)))).encode())
        if self.pieces:
            m.update(repr(self.pieces).encode())
        for a in (self.b_ref, self.app, self.u0, self.v0, self.edge_app):
            if a is not None:
                m.update(str(a.shape).encode() + a.tobytes())
        return m.hexdigest()

    def ground(self, bed):
        """The ground changed (a rut, a trench: 0861). The water keeps its volume and runs into it by itself."""
        bed = np.asarray(bed, F)
        if bed.shape != self.b0.shape or not np.isfinite(bed).all():
            raise ValueError("The ground must be one height per cell of the water")
        if np.array_equal(bed, self.b0):
            return False
        self.b0 = bed.copy()
        self.s0 = np.maximum(self.app, self.b0)
        self.h0 = self.s0 - self.b0
        self._bounds()
        self._dips = {}
        self.awake, self.calm = True, 0
        return True

    def at(self, A, x, y):
        """A read between the cells' middles at x, y (metres from the patch's corner)."""
        fi = np.clip(x / self.dx - 0.5, 0, self.nx - 1)
        fj = np.clip(y / self.dx - 0.5, 0, self.ny - 1)
        i, j = np.minimum(fi.astype(np.int64), max(self.nx - 2, 0)), np.minimum(fj.astype(np.int64), max(self.ny - 2, 0))
        a, b = fi - i, fj - j
        k, dn, up = j * self.nx + i, min(self.nx - 1, 1), self.nx * min(self.ny - 1, 1)
        A = A.ravel()
        return (A[k] * (1 - a) + A[k + dn] * a) * (1 - b) + (A[k + up] * (1 - a) + A[k + up + dn] * a) * b

    # ------------------------------------------------------------------------------------------ things in the water

    def _crest(self):
        """How much higher than its own level the water stands beside the things, per cell (a wave comes: they are walls up to
        there), in steps of 2 cm; 0 = nowhere."""
        if not self.awake or not self.wins:
            return 0.0
        out = np.zeros((self.ny, self.nx), F)
        for w in {(w[0].start, w[0].stop, w[1].start, w[1].stop): w for w in self.wins.values()}.values():
            r = tuple(slice(max(a.start - 6, 0), a.stop + 6) for a in w)
            open_ = (self.T[r] < F(0.3) * self.h0[r]) & (self.al[r] < 0.3) & (self.h[r] > 0.02)
            d = np.where(open_, self.level()[r] if self.al[r].any() else self.h[r] + self.B[r], -9) - self.s0[r]
            if float(d.max(initial=0)) <= 0.1:
                continue
            for _ in range(3):                                   # (the wave stands beside it, not in it)
                q = np.pad(d, 1, constant_values=-9)
                d = np.maximum.reduce([q[1:-1, 1:-1], q[:-2, 1:-1], q[2:, 1:-1], q[1:-1, :-2], q[1:-1, 2:]])
            out[r] = np.maximum(out[r], np.clip(np.ceil((d - F(0.1)) * F(50)) / F(50), 0, 3))
        return out if out.any() else 0.0

    def _put_in(self, placed, before, dt):
        """The things as they stand (``placed``: [((thing, which one of it), place)]) -> per cell (thickness, raised
        bed, closed share, cover, drag, speed x, speed y), the fastest speed; each thing's own cells in ``marks``."""
        shape = (self.ny, self.nx)
        T, lift, block, cover, drag, ux, uy, pier = (np.zeros(shape) for _ in range(8))
        self.marks = []
        self.hulls = (False, ())
        waves = self._crest()
        fast = 0.0
        dips, wins, holds = {}, {}, {}
        for who, M in placed:
            thing, M0 = who[0], before.get(who)
            crest, full = waves, self.full.get(who, ())
            if np.ndim(waves):                                 # (only what stands at this thing)
                w = self.wins.get(who)
                r = tuple(slice(max(a.start - 3, 0), a.stop + 3) for a in w) if w is not None else (slice(0, 0),) * 2
                crest = waves if waves[r].any() else 0.0
            still = M0 is not None and np.array_equal(M, M0)
            key = (M.tobytes(), waves[r].tobytes() if np.ndim(crest) else 0.0, full) if still or M0 is None else None
            hit = self._dips.get(who)
            if key is not None and hit is not None and hit[0] == key:
                d = hit[1]
            else:
                d = thing.dip(self, M, M0, dt, crest, full)
            if key is not None:
                dips[who] = (key, d)
            if d is None:                                      # (out of the water it has run empty again)
                continue
            if d.holds:                                        # water runs in over a hold's rim: full in about a second
                holds[who] = tuple((*h[:4], min(h[4] + h[5] * dt / FILLS, 1.0), h[5]) for h in d.holds)
            fast = max(fast, d.speed)
            w = wins[who] = d.win
            c0, c1 = cover[w], d.cover
            both = np.minimum(c0 + c1, 1.0)
            for old, new in ((T, d.T), (lift, d.lift)):        # side by side they add up, one in the other does not
                deep = np.maximum(old[w] / np.maximum(c0, 1e-6), new / np.maximum(c1, 1e-6))
                old[w] = np.minimum(old[w] + new, deep * both)
            sum_ = drag[w] + d.drag
            for old, new in ((ux, d.vx), (uy, d.vy)):
                old[w] = np.where(sum_ > 0, (old[w] * drag[w] + new * d.drag) / np.maximum(sum_, 1e-12), 0)
            drag[w] = sum_
            cover[w] = both
            block[w] = np.minimum(block[w] + d.block, 1.0)
            pier[w] = np.minimum(pier[w] + d.pier, 1.0)
            self.marks.append((thing, d))
        self._dips, self.wins, self.full, self.pier = dips, wins, holds, pier.astype(F)
        # (task 0862e) nothing but hulls in the water?, and the cells they stand in: what is drawn depends on it, so it is kept
        ship = [getattr(t, "hull", False) for t, _d in self.marks]
        self.hulls = (bool(ship) and all(ship), tuple(d.win for (_t, d), h in zip(self.marks, ship) if h and d.T.any()))
        return tuple(a.astype(F) for a in (T, lift, block, cover, drag, ux, uy)), fast

    def _soften(self, T):
        """A thing with water under it pushes long waves only: its shape spread over about half the water left under it (a
        thing that stands on the bed stays as sharp as it is)."""
        if not T.any():
            return T
        if any(getattr(t, "hull", False) for t, _d in self.marks):               # a hull that comes cell by cell would drum
            from . import moving_water_hulls                                     # on the water (task 0862e)
            T = moving_water_hulls.eased(self, T)
        room = np.where(T > 0, np.maximum(self.h0 - T, 0), 0)
        r = min(0.5 * float((room * np.minimum(T / F(0.02), 1)).max()) / self.dx, min(self.nx, self.ny) / 8)
        if r < 0.05:
            return T
        share = np.clip(room / np.maximum(self.h0, F(0.05)) * F(2.5) - 1, 0, 1)     # 0 = blocks the water, 1 = floats over it
        out = T * (1 - share) + _blur(T * share, r).astype(F)
        return np.where(out > 1e-4, np.minimum(out, np.maximum(self.h0 * F(0.9), T)), F(0))

    # ------------------------------------------------------------------------------------------ the flow

    @staticmethod
    def _faces(B, h, u, v):
        """Depth on the edges (limited upwind of the surface, over the higher bed); ``h`` = the water's own depth."""
        s = h + B
        out = [s]
        bx, by = np.maximum(B[:, :-1], B[:, 1:]), np.maximum(B[:-1], B[1:])
        d = s[:, 1:] - s[:, :-1]
        g = F(0.5) * _vl(d[:, 1:], d[:, :-1])                    # half the slope in cells 1 .. nx-2
        sl, sr = s[:, :-1].copy(), s[:, 1:].copy()
        sl[:, 1:] += g
        sr[:, :-1] -= g
        on = u[:, 1:-1] > 0
        hx = np.maximum(np.where(on, sl, sr) - bx, 0)
        hx = np.minimum(hx, np.where(on, h[:, :-1], h[:, 1:]) * F(1.5))
        d = s[1:] - s[:-1]
        g = F(0.5) * _vl(d[1:], d[:-1])
        sl, sr = s[:-1].copy(), s[1:].copy()
        sl[1:] += g
        sr[:-1] -= g
        on = v[1:-1] > 0
        hy = np.maximum(np.where(on, sl, sr) - by, 0)
        hy = np.minimum(hy, np.where(on, h[:-1], h[1:]) * F(1.5))
        out += [bx, by, hx, hy]
        return out

    def _step(self, dt, drag=None, al=None):
        """One step: (h, u, v) after ``dt`` over the bed ``B``. ``al`` = the share of each cell a wall closes: ``h`` is the
        water per cell, in the part that is left it stands ``h / less`` deep; an edge closes as the cell beside it fills."""
        h, u, v, B, dx = self.h, self.u, self.v, self.B, F(self.dx)
        dt = F(dt)
        r = dt / dx
        less = None if al is None else 1 - FULL * al
        s, bx, by, hx, hy = self._faces(B, h if al is None else h / less, u, v)
        qx, qy = np.zeros_like(u), np.zeros_like(v)
        ui, vi = u[:, 1:-1], v[1:-1]
        if al is not None:
            shut = al * al
            shut = 1 - shut * shut
            gx, gy = np.minimum(shut[:, 1:], shut[:, :-1]), np.minimum(shut[1:], shut[:-1])
            hx, hy = hx * gx, hy * gy
        qx[:, 1:-1], qy[1:-1] = hx * ui, hy * vi
        if not self.closed:                                      # the border's edges carry the app's own flow
            qx[:, 0], qx[:, -1] = u[:, 0] * h[:, 0], u[:, -1] * h[:, -1]
            qy[0], qy[-1] = v[0] * h[0], v[-1] * h[-1]
            if al is not None:                                   # (nothing flows in where a thing stands)
                qx[:, 0], qx[:, -1] = qx[:, 0] * shut[:, 0], qx[:, -1] * shut[:, -1]
                qy[0], qy[-1] = qy[0] * shut[0], qy[-1] * shut[-1]
        # a cell never gives more than it has
        out = (np.maximum(qx[:, 1:], 0) - np.minimum(qx[:, :-1], 0) + np.maximum(qy[1:], 0) - np.minimum(qy[:-1], 0)) * r
        if (out > h).any():
            k = np.where(out > h, h / np.maximum(out, F(1e-12)), F(1))
            K = np.pad(k, 1, constant_values=F(1))
            qx *= np.where(qx > 0, K[1:-1, :-1], K[1:-1, 1:])
            qy *= np.where(qy > 0, K[:-1, 1:-1], K[1:, 1:-1])
        h = np.maximum(h + (qx[:, :-1] - qx[:, 1:] + qy[:-1] - qy[1:]) * r, 0)
        h = h + dt * self.fh * (h > EPS)
        s = (h if al is None else h / less) + B
        # speeds: the surface's slope, what the water carries along, friction
        sbx, sby = np.maximum(s[:, 1:], bx), np.maximum(s[1:], by)
        lbx, lby = np.maximum(s[:, :-1], bx), np.maximum(s[:-1], by)
        px, py = sbx - lbx, sby - lby
        hmx, hmy = F(0.5) * (h[:, :-1] + h[:, 1:]), F(0.5) * (h[:-1] + h[1:])
        # u carried along x: water through the cell's middle, u taken from the upwind edge (limited)
        qc = F(0.5) * (qx[:, :-1] + qx[:, 1:])
        dux = u[:, 1:] - u[:, :-1]
        lim = np.zeros_like(u)
        lim[:, 1:-1] = F(0.5) * _vl(dux[:, 1:], dux[:, :-1])
        uc = np.where(qc > 0, u[:, :-1] + lim[:, :-1], u[:, 1:] - lim[:, 1:])
        ax = qc[:, 1:] * (uc[:, 1:] - ui) - qc[:, :-1] * (uc[:, :-1] - ui)
        # u carried along y: at the corners
        qk = F(0.5) * (qy[1:-1, :-1] + qy[1:-1, 1:])
        duy = ui[1:] - ui[:-1]
        lim = np.zeros_like(ui)
        lim[1:-1] = F(0.5) * _vl(duy[1:], duy[:-1])
        uk = np.where(qk > 0, ui[:-1] + lim[:-1], ui[1:] - lim[1:])
        ax[:-1] += qk * (uk - ui[:-1])
        ax[1:] -= qk * (uk - ui[1:])
        # v the same way round
        qc = F(0.5) * (qy[:-1] + qy[1:])
        dvy = v[1:] - v[:-1]
        lim = np.zeros_like(v)
        lim[1:-1] = F(0.5) * _vl(dvy[1:], dvy[:-1])
        vc = np.where(qc > 0, v[:-1] + lim[:-1], v[1:] - lim[1:])
        ay = qc[1:] * (vc[1:] - vi) - qc[:-1] * (vc[:-1] - vi)
        qk = F(0.5) * (qx[:-1, 1:-1] + qx[1:, 1:-1])
        dvx = vi[:, 1:] - vi[:, :-1]
        lim = np.zeros_like(vi)
        lim[:, 1:-1] = F(0.5) * _vl(dvx[:, 1:], dvx[:, :-1])
        vk = np.where(qk > 0, vi[:, :-1] + lim[:, :-1], vi[:, 1:] - lim[:, 1:])
        ay[:, :-1] += qk * (vk - vi[:, :-1])
        ay[:, 1:] -= qk * (vk - vi[:, 1:])
        hsx, hsy = np.maximum(hmx, THIN), np.maximum(hmy, THIN)
        un = ui - r * (F(G) * px + ax / hsx)
        vn = vi - r * (F(G) * py + ay / hsy)
        vs, us = v[:-1] + v[1:], u[:, :-1] + u[:, 1:]
        va, ua = F(0.25) * (vs[:, :-1] + vs[:, 1:]), F(0.25) * (us[:-1] + us[1:])
        su, sv = np.sqrt(ui * ui + va * va), np.sqrt(vi * vi + ua * ua)
        un += np.minimum(F(NU) * r / dx * su * hmx, F(0.2)) * _mix(u)[:, 1:-1]
        vn += np.minimum(F(NU) * r / dx * sv * hmy, F(0.2)) * _mix(v)[1:-1]
        D = (dux + dvy) * (h > THIN)
        un += F(DD) * r * (D[:, 1:] - D[:, :-1])
        vn += F(DD) * r * (D[1:] - D[:-1])
        un += dt * self.fu[:, 1:-1]
        vn += dt * self.fv[1:-1]
        if drag is not None:                                     # a thin thing pulls the water along with it
            dgx, dgy, tx, ty = drag
            a, b = tx - ui, ty - vi
            a, b = dt * dgx * np.abs(a), dt * dgy * np.abs(b)
            un, vn = (un + a * tx) / (1 + a), (vn + b * ty) / (1 + b)
        # friction, taken in (never turns the flow round); |speed| from both parts
        un /= 1 + dt * self.n2 * su / (hsx * np.cbrt(hsx))
        vn /= 1 + dt * self.n2 * sv / (hsy * np.cbrt(hsy))
        m = F(0.45) * dx / dt
        un = np.minimum(np.maximum(un, -m), m) * ((np.maximum(sbx, lbx) - bx > EPS) & (hmx > F(0.5) * EPS))
        vn = np.minimum(np.maximum(vn, -m), m) * ((np.maximum(sby, lby) - by > EPS) & (hmy > F(0.5) * EPS))
        if al is not None:
            un, vn = un * (gx > F(0.02)), vn * (gy > F(0.02))
        u2, v2 = u.copy(), v.copy()
        u2[:, 1:-1], v2[1:-1] = un, vn
        return h, u2, v2

    def _dt(self):
        """The longest step the water allows now."""
        sp = np.maximum(np.abs(self.u[:, 1:]), np.abs(self.u[:, :-1])) + np.maximum(np.abs(self.v[1:]), np.abs(self.v[:-1]))
        g = self.h
        if self.al.any():                                        # (a cell half closed fills and empties faster)
            less = 1 - FULL * self.al
            g = self.h / (less * less) * (1 - self.al ** 4)
        return CFL * self.dx / max(float((sp + np.sqrt(F(G) * g) * F(1.2)).max()), 0.3)

    def _run(self, R0, R1, A0, A1, n, dt, drag):
        """``n`` steps of ``dt``; what stands on ``b_ref`` (things + the ground's change) goes from R0 to R1, the share the
        things close from A0 to A1."""
        moved = not np.array_equal(R0, R1)
        walls = bool(A0.any() or A1.any())
        al = A1 if walls else None
        shuts = walls and not np.array_equal(A0, A1)
        faces = None
        if drag is not None:
            g, tx, ty = drag
            faces = (F(.5) * (g[:, 1:] + g[:, :-1]), F(.5) * (g[1:] + g[:-1]),
                     F(.5) * (tx[:, 1:] + tx[:, :-1]), F(.5) * (ty[1:] + ty[:-1]))
        if not moved:
            self.B = self.b_ref + R1
        a = self.lead * F(min(dt * 12, 1))
        ax, ay = np.maximum(a[:, 1:], a[:, :-1]), np.maximum(a[1:], a[:-1])
        for i in range(n):
            if moved:
                self.B = self.b_ref + R0 + (R1 - R0) * F((i + 1) / n)
            if shuts:
                al = A0 + (A1 - A0) * F((i + 1) / n)
            self.h, self.u, self.v = self._step(dt, faces, al)
            if not self.closed:                                  # led back to the app's water in the ring
                want = np.maximum(self.s0 - self.B, 0)
                dh = np.maximum(a * ((want if al is None else want * (1 - FULL * al)) - self.h), -self.h)
                self.h += dh
                self.border += float(dh.sum(dtype=np.float64)) * self.dx ** 2
                self.u[:, 1:-1] += ax * (self.u0 - self.u)[:, 1:-1]
                self.v[1:-1] += ay * (self.v0 - self.v)[1:-1]

    def depth(self):
        """How deep the water stands per cell (beside a wall: in the part that is left)."""
        return self.h / (1 - FULL * self.al) if self.al.any() else self.h

    def level(self):
        """The water's surface per cell (m, world), as the flow has it."""
        return self.depth() + self.B

    # ------------------------------------------------------------------------------------------ one picture

    @staticmethod
    def _placed(things):
        """[((thing, which one of it), the place the water sees)] of those that are there: one mesh may stand in the water
        many times."""
        out, n = [], {}
        for t, m in things:
            n[t] = n.get(t, -1) + 1
            M = t.place(m)
            if M is not None:
                out.append(((t, n[t]), M))
        return out

    def start(self, things=()):
        """The first picture: the app's water, with the things already standing in it (no splash). ``things``: [(Thing,
        4 x 4 matrix)]."""
        self._reset()
        self.drops = Drops(self)
        if self.waves is not None:
            self.waves.still()
        placed = self._placed(things)
        self._dips = {}
        self._put_in(placed, {}, 1e6)                            # (a boat with its rim under water is full from the start)
        (T, lift, block, cover, _g, _x, _y), _f = self._put_in(placed, {}, 0.0)
        self.last = dict(placed)
        if T.any():
            self.awake = True
            self.Tw, self.cover, self.T, self.al = T, cover, self._soften(lift), block
            self.B = self.b0 + self.T
            self.h = np.maximum(self.s0 - self.B, 0) * (1 - FULL * self.al)
        return self

    def _pieces(self, placed):
        """The coming picture cut in pieces of time: [each thing's place at the end of a piece]; a fast thing is set down
        often enough to leave no gaps, a jump (far more than its own size) sweeps nothing."""
        n = max(int(math.ceil(1.0 / self.fps / PIECE - 1e-9)), 1)
        before = {}
        far = 0.0
        for who, M in placed:
            t, M0 = who[0], self.last.get(who)
            if M0 is None:
                continue
            way = float(np.linalg.norm(t.middle(M) - t.middle(M0)))
            size = 2 * t.reach * float(np.linalg.norm(M[:3, :3], 2))
            if way > max(6 * size, 60.0 / self.fps):             # set down somewhere else
                continue
            before[who] = M0
            far = max(far, way / max(0.35 * size, self.dx))
        n = max(n, min(int(math.ceil(far)), 12))
        if n == 1:
            return [(placed, before)]
        out, prev = [], before
        for i in range(1, n + 1):
            now = [(t, M if i == n or t not in before else _between(t[0], before[t], M, i / n)) for t, M in placed]
            out.append((now, prev))
            prev = {t: M for t, M in now if t in before or i > 0}
        return out

    def frame(self, things=(), bed=None, cloud=None, spray=True):
        """One picture further. ``things``: [(Thing, matrix)] at the END of the picture (None or not a number: not there);
        ``bed`` = the ground now, when it changed; ``cloud`` = soil stirred up since the last picture (kg/m2)."""
        dtf = 1.0 / self.fps
        self.steps_done += 1
        old_ground = self.b0
        if bed is not None:
            self.ground(bed)
        if cloud is not None:
            cloud = np.asarray(cloud, F)
            if cloud.shape != self.cloud.shape or not np.isfinite(cloud).all():
                raise ValueError("The cloud must be one amount of soil per cell of the water")
            self.cloud = np.maximum(self.cloud + cloud, 0)
        placed = self._placed(things)
        Tw0 = self.Tw
        parts = self._pieces(placed)
        dt = dtf / len(parts)
        self.nsub = 0
        for i, (now, before) in enumerate(parts):
            (Tw, lift, block, cover, drag, ux, uy), fast = self._put_in(now, before, dt)
            if not self.awake and not Tw.any():
                self.Tw, self.cover = Tw, cover
                continue
            self.awake = True
            goal = self._soften(lift)
            # something that is suddenly there (or gone) comes in over a few pictures: water is not hit by a hammer
            a = min((0.12 + 1.5 * fast * dtf / self.dx) * dt / dtf * len(parts), 1.0)
            d = goal - self.T
            T1 = goal if a >= 1 else np.where(np.abs(d) < F(2e-4), goal, self.T + F(a) * d)
            d = block - self.al
            A1 = block if a >= 1 else np.where(np.abs(d) < F(1e-3), block, self.al + F(a) * d)
            g0, g1 = i / len(parts), (i + 1) / len(parts)
            ground = self.b0 - self.b_ref
            if old_ground is not self.b0:
                was = old_ground - self.b_ref
                r0, r1 = was + (ground - was) * F(g0), was + (ground - was) * F(g1)
            else:
                r0 = r1 = ground
            step = min(self._dt(), CFL * self.dx / max(fast * 1.5, 0.3)) / SPARE
            n = int(min(max(math.ceil(dt / step), 1), MOST_STEPS))
            self._run(r0 + self.T, r1 + T1, self.al, A1, n, min(dt / n, step * SPARE),
                      (F(0.5 * CD) * drag, ux, uy) if drag.any() else None)
            self.nsub += n
            self.T, self.al, self.Tw, self.cover = T1, A1, Tw, cover
            self.B = self.b0 + T1 if i == len(parts) - 1 else self.b_ref + r1 + T1
        if self.awake and placed:
            self._well_up(dtf)
        self.last = dict(placed)
        self._middles()
        if self.waves is not None and self.awake:
            self.waves.frame(Tw0, self.Tw, dtf)
        self._surface(dtf)
        if any(getattr(t, "hull", False) for t, _d in self.marks):
            from . import moving_water_hulls
            self.foam = moving_water_hulls.white(self, dtf)
        if spray:
            self.drops.frame(dtf)
        self.k += 1
        self.t = self.k / self.fps
        self._rest()
        return self

    def _well_up(self, dt):
        """The hollow behind a part is never much deeper than the speed it meets the water with allows (``DIP``): water wells up
        into it from beside and below, which a flow of upright columns cannot do by itself. It is moved, never made."""
        if self.hulls[0]:                                        # (task 0862e) a harbour that swings to and fro comes to rest
            keep = F(math.exp(-dt / COMES_TO_REST))
            self.u, self.v = self.u0 + (self.u - self.u0) * keep, self.v0 + (self.v - self.v0) * keep
        if not (self.al.any() or self.pier.any()):
            return
        v2 = 0.0                                                 # (a part's mean speed: the top of a wheel runs twice as fast)
        parts = [(float(d.T.sum()), d) for _thing, d in self.marks]
        for much, d in parts:
            T, w = d.T, d.win                                    # (the nuts of a wheel go with the wheel)
            if much > 0 and not any(m > much and all(a.start <= b.start and b.stop <= a.stop for a, b in zip(e.win, w)) for m, e in parts):
                vx, vy = (float((a * T).sum()) / much for a in (d.vx, d.vy))
                v2 = max(v2, float((((self.u0c[w] - vx) ** 2 + (self.v0c[w] - vy) ** 2) * (T > 0)).max()))
        less = 1 - FULL * self.al
        deep = DIP * v2 / (2 * G)
        if self.hulls[0]:                                        # (task 0862e: no pit behind a stern, it went down to the bed)
            deep = min(v2 / (2 * G), DIP_HULL * max((float(d.T.max(initial=0)) for _t, d in self.marks), default=0.0))
        low = self.s0 - F(deep) - F(0.02)
        wide = max((min(t.length, t.beam) for t, _d in self.marks if getattr(t, "beam", 0)), default=0.0)
        well = max(WELL, WELL_HULL * math.sqrt(v2) * wide)       # (behind a ship it has further to go in the same time: task 0862e)
        self._even(dt, (self.h / less + self.B < low) & (self.h0 > 0.05) & (self.al < 0.5), low, less, 1, well)
        if any(getattr(t, "hull", False) for t, _d in self.marks):           # … and before a bow it is no higher than that speed
            high = self.s0 + F(v2 / (2 * G))                                  # lifts it (task 0862e): it runs off to the sides
            self._even(dt, (self.h / less + self.B > high) & (self.h0 > 0.05) & (self.al < 0.5), high, less, -1)

    def _even(self, dt, lack, low, less, sign, well=WELL):
        """Water runs into (``sign`` 1) the cells ``lack`` that lie under ``low``, or out of (-1) those that stand over it."""
        if not lack.any():
            return
        n = int(min(max(math.ceil(well * dt / (0.2 * self.dx ** 2)), 1), 24))
        share = F(min(well * dt / (n * self.dx ** 2), 0.2))
        j, i = np.nonzero(lack)
        q = (slice(max(j.min() - n, 0), j.max() + n + 1), slice(max(i.min() - n, 0), i.max() + n + 1))
        h, B, less, low = self.h[q].copy(), self.B[q], less[q], low[q]
        room = np.where(self.al[q] < 0.5, less, 0)
        rx, ry = np.minimum(room[:, 1:], room[:, :-1]) * share, np.minimum(room[1:], room[:-1]) * share
        for _ in range(n):
            s = h / less + B
            w = np.clip((low - s) * F(20 * sign), 0, 1)
            fx = rx * np.maximum(w[:, 1:], w[:, :-1]) * (s[:, :-1] - s[:, 1:])
            fy = ry * np.maximum(w[1:], w[:-1]) * (s[:-1] - s[1:])
            fx = np.clip(fx, -F(0.2) * h[:, 1:], F(0.2) * h[:, :-1])          # (a cell never gives more than it has)
            fy = np.clip(fy, -F(0.2) * h[1:], F(0.2) * h[:-1])
            h[:, 1:] += fx
            h[:, :-1] -= fx
            h[1:] += fy
            h[:-1] -= fy
        self.h = self.h.copy()
        self.h[q] = h

    def _middles(self):
        """The speeds in the cells' middles."""
        self.uc = F(0.5) * (self.u[:, 1:] + self.u[:, :-1])
        self.vc = F(0.5) * (self.v[1:] + self.v[:-1])

    def _rest(self):
        """Nothing in it and hardly anything moves any more: it is the app's water again."""
        if not self.awake or self.closed:
            return
        quiet = not self.Tw.any() and not self.T.any() and not self.al.any() and not len(self.drops.r)
        self.empty = self.empty + 1 if quiet else 0
        if quiet:                                                # (the thin water on a bank rocks for minutes)
            a = F(min(max((self.empty / self.fps - EMPTY) / (GONE - EMPTY), 0), 1) * min(3 / self.fps, 1))
            if a > 0:
                self.h, self.u, self.v = (w + a * (w0 - w) for w, w0 in
                                          ((self.h, self.h0), (self.u, self.u0), (self.v, self.v0)))
                self._middles()
            deep = self.h0 > 0.05
            quiet = float(np.abs(self.h - self.h0).max(initial=0, where=deep)) < CALM_H and \
                float(np.abs(self.uc - self.u0c).max(initial=0, where=deep)) < CALM_U and \
                float(np.abs(self.vc - self.v0c).max(initial=0, where=deep)) < CALM_U and \
                (self.waves is None or float(np.abs(self.waves.z).max()) < CALM_H)
        self.calm = self.calm + 1 if quiet else 0
        if self.calm >= CALM_FOR:
            self.h, self.u, self.v = self.h0.copy(), self.u0.copy(), self.v0.copy()
            self.uc, self.vc = self.u0c, self.v0c
            self.B = self.b0.copy()
            self.awake, self.calm = False, 0
            if self.waves is not None:
                self.waves.still()

    # ------------------------------------------------------------------------------------------ carried along

    def _back(self, dt):
        """Where each cell's surface water came from: whole cells + shares for a read between them."""
        fi = np.clip(self.X - self.uc * F(dt / self.dx), 0, max(self.nx - 1.001, 0))
        fj = np.clip(self.Y - self.vc * F(dt / self.dx), 0, max(self.ny - 1.001, 0))
        i, j = fi.astype(np.intp), fj.astype(np.intp)
        return j * self.nx + i, (fi - i).astype(F), (fj - j).astype(F)

    def _read(self, A, bk):
        k, a, b = bk
        right, up = min(self.nx - 1, 1), self.nx * min(self.ny - 1, 1)
        if A.ndim == 3:
            a, b, A = a[..., None], b[..., None], A.reshape(-1, A.shape[2])
        else:
            A = A.reshape(-1)
        at = lambda n: np.take(A, k + n, 0)                      # noqa: E731
        return (at(0) * (1 - a) + at(right) * a) * (1 - b) + (at(up) * (1 - a) + at(up + right) * a) * b

    def _new_phase(self, dt):
        """Which of the pattern's two phases starts afresh in this picture (it shows nothing just then)."""
        t = self.k / self.fps
        return [((t + dt) / PHASE + 0.5 * p) % 1.0 < (t / PHASE + 0.5 * p) % 1.0 for p in (0, 1)]

    def _mix_at(self, k):
        """The first phase's share after picture ``k``."""
        return float(1 - abs(2 * ((k / self.fps / PHASE) % 1.0) - 1))

    def _surface(self, dt):
        """Foam made where the water breaks (it runs together, or a step stands in it), carried along, fading; the
        pattern's drift; the cloud."""
        new = self._new_phase(dt)
        self._foam_drift(dt, new)
        self.mix = self._mix_at(self.k + 1)
        self.settled = np.zeros_like(self.cloud)
        if self.cloud.any():
            self._carry_cloud(dt)

    def _foam_drift(self, dt, new):
        bk = self._back(dt)
        uc, vc, h, dx = self.uc, self.vc, self.h, F(self.dx)
        if self.awake:
            s = self.level()
            sp = np.sqrt(uc * uc + vc * vc)
            div = (self.u[:, 1:] - self.u[:, :-1] + self.v[1:] - self.v[:-1]) / dx
            gx, gy = np.zeros_like(h), np.zeros_like(h)
            gx[:, 1:-1] = (s[:, 2:] - s[:, :-2]) / (2 * dx)
            gy[1:-1] = (s[2:] - s[:-2]) / (2 * dx)
            up = -(gx * uc + gy * vc)                            # > 0: the water runs up a step (a jump)
            jump = np.clip(np.maximum(-div, 0) * sp * F(JA) - F(JB), 0, 1) + np.clip(-up * F(JC) - F(JD), 0, 1)
            # only where the thing changed the water: the app's river by itself makes no foam
            du, dv = uc - self.u0c, vc - self.v0c
            stir = np.clip(np.sqrt(du * du + dv * dv) * F(2) - F(0.4), 0, 1)
            jump = np.where((h > THIN) & (self.pier <= 0.5), jump * stir, 0)
        else:
            jump = F(0)
        if self.awake or self.foam.any():
            f = self._read(self.foam, bk) * F(self.fades ** dt)
            self.foam = np.clip(f + jump * (1 - f) * F(dt * JE * self.foam_gain), 0, 1) * (1 - self.lead)
        for p in (0, 1):
            c = np.zeros_like(self.c[p]) if new[p] else self._read(self.c[p], bk)
            c[..., 0] += uc * F(dt)
            c[..., 1] += vc * F(dt)
            self.c[p] = c

    def _carry_cloud(self, dt):
        """The stirred-up soil: every cell's goes where its water goes, shared over the cells it lands on (none made or
        lost: ``cloud_out`` = what left through the border), and a share of it settles."""
        fi, fj = self.X + self.uc * F(dt / self.dx), self.Y + self.vc * F(dt / self.dx)
        m = self.cloud.astype(np.float64).ravel()
        hold = (self.h <= THIN).ravel()
        fi, fj = np.where(hold, self.X.ravel(), fi.ravel()), np.where(hold, self.Y.ravel(), fj.ravel())
        i, j = np.floor(fi).astype(np.int64), np.floor(fj).astype(np.int64)
        a, b = fi - i, fj - j
        new = np.zeros(self.nx * self.ny)
        for di, dj, w in ((0, 0, (1 - a) * (1 - b)), (1, 0, a * (1 - b)), (0, 1, (1 - a) * b), (1, 1, a * b)):
            ii, jj = i + di, j + dj
            if self.closed:
                ii, jj = np.clip(ii, 0, self.nx - 1), np.clip(jj, 0, self.ny - 1)
            ok = (ii >= 0) & (jj >= 0) & (ii < self.nx) & (jj < self.ny)
            new += np.bincount((jj * self.nx + ii)[ok], (m * w)[ok], len(new))
        self.cloud_out += float(m.sum() - new.sum()) * self.dx ** 2
        fall = new * (1 - math.exp(-FALLS * dt))
        left = new - fall
        fall, left = fall + np.where(left < 1e-6, left, 0), np.where(left < 1e-6, 0, left)
        self.settled = fall.reshape(self.ny, self.nx).astype(F)
        self.cloud = left.reshape(self.ny, self.nx).astype(F)

    # ------------------------------------------------------------------------------------------ what is drawn

    def surface(self):
        """The water's height per cell as drawn: the app's own surface at the border."""
        if not self.awake:
            return self.app.copy()
        s = self.level()
        s = np.where(self.Tw > 0, np.minimum(s, self.s0 + F(1.0)), s)
        d = s - self.app
        if self.waves is not None:
            d = d + self.waves.z * (self.h > 0.02)
        thin = (self.h0 > 0) & (self.h0 <= F(0.006)) & (self.h < THIN)            # the app's own rim of water on a bank
        d = np.where(thin, np.minimum(self.h - self.h0, 0), d)
        dry = np.where(self.h0 > 0, np.minimum(self.B - F(0.02) - self.app, 0), 0)     # fallen dry: under the ground
        d = np.where((self.h > F(0.004)) | thin, d, dry)
        return self.app + d * self.show

    def _corners(self, A):
        a = np.pad(A, 1, mode="edge")
        return F(0.25) * (a[:-1, :-1] + a[1:, :-1] + a[:-1, 1:] + a[1:, 1:])

    def picture(self) -> dict:
        """What is drawn, on the cells' corners (ny + 1, nx + 1): ``z`` (m, world), ``depth`` (m), ``foam`` 0 … 1, ``stir``
        0 … 1 (how much the water differs from the app's), ``cloud`` (kg/m2), ``c1`` / ``c2`` (…, 2) and ``mix`` = the
        pattern's drift in its two phases and the first one's share; ``spray`` = (places n x 3, speeds n x 3, radii n)."""
        app = self.edge_app if self.edge_app is not None else self._corners(self.app)
        d, deep, foam = self.surface() - self.app, self.depth(), self.foam
        if self.awake:
            wet = self.h > 0.004
            foam, _w = _under(foam, wet, self.pier > 0.5)                # (it lies right up to the thing, not a cell off it)
            d, wet = _under(d, wet, np.maximum(self.Tw, self.al))        # (also in a standing pipe)
            # over a thing's flank the water looks as deep as beside it: the bed is under it, not the raised one
            deep = np.where(self.Tw > 0.02, np.maximum(self.app + d - self.b0, 0), deep).astype(F)
            # a wet cell beside a dry one keeps its own height at their corner (else the water's rim dips on a bank)
            w, g = np.pad(wet.astype(F), 1, mode="edge"), np.pad(np.where(wet, d, 0).astype(F), 1, mode="edge")
            n = w[:-1, :-1] + w[1:, :-1] + w[:-1, 1:] + w[1:, 1:]
            m = (g[:-1, :-1] + g[1:, :-1] + g[:-1, 1:] + g[1:, 1:]) / np.maximum(n, 1)
            z = np.where(n > 0, m, self._corners(d))
            z[0], z[-1], z[:, 0], z[:, -1] = 0, 0, 0, 0          # the border IS the app's water
            stir = np.clip(np.hypot(self.uc - self.u0c, self.vc - self.v0c) / F(1.5), 0, 1) * self.show * wet
            stir = self._corners(stir)
        else:
            z = stir = np.zeros((self.ny + 1, self.nx + 1), F)
        D = self.drops
        return dict(z=(app + z).astype(F), depth=self._corners(deep), foam=self._corners(foam * self.show), stir=stir,
                    cloud=self._corners(self.cloud), c1=np.stack([self._corners(self.c[0][..., k]) for k in (0, 1)], -1),
                    c2=np.stack([self._corners(self.c[1][..., k]) for k in (0, 1)], -1), mix=self.mix,
                    spray=(D.x.copy(), D.w.copy(), D.r.copy()))

    def volume(self) -> float:
        return float(self.h.sum(dtype=np.float64)) * self.dx ** 2

    def water(self) -> float:
        """Everything in the patch's books (m3): in the cells, in the air, and flown out over the side."""
        return self.volume() + self.drops.volume() + self.drops.lost

    # ------------------------------------------------------------------------------------------ keep / put back

    ARRAYS = ("h", "u", "v", "T", "al", "Tw", "cover", "pier", "foam", "cloud", "settled", "b0")
    PLAIN = ("k", "t", "mix", "border", "cloud_out", "awake", "calm", "empty", "nsub", "hulls")

    def state(self) -> dict:
        """Everything the next picture depends on. Its arrays are never written into again: they are shared, not copied."""
        d = {n: getattr(self, n) for n in self.ARRAYS + self.PLAIN}
        d["c"] = tuple(self.c)
        d["last"], d["full"], d["wins"] = dict(self.last), dict(self.full), dict(self.wins)
        d["waves"] = None if self.waves is None else (self.waves.z, self.waves.p)
        d["drops"] = self.drops.state()
        return d

    def put(self, d: dict):
        ground = d["b0"] is not self.b0 and not np.array_equal(d["b0"], self.b0)
        if ground:
            self.ground(d["b0"])
        for n in self.ARRAYS + self.PLAIN:
            setattr(self, n, d[n])
        self.c = list(d["c"])
        self.last, self.full, self.wins = dict(d["last"]), dict(d["full"]), dict(d["wins"])
        if self.waves is not None:
            self.waves.z, self.waves.p = d["waves"]
        self.drops.put(d["drops"])
        self.B = self.b0 + self.T
        self._middles()
        self._dips = {}
        self.steps_done += 1


def _between(thing, M0, M1, f):
    """A thing's place a share ``f`` of the way from M0 to M1: its middle on the straight line, its turn in step."""
    R0, K0 = MT._turn_stretch(M0[:3, :3])
    R1, K1 = MT._turn_stretch(M1[:3, :3])
    D = R1 @ R0.T
    ang = math.acos(min(max((float(np.trace(D)) - 1) / 2, -1.0), 1.0))
    if ang < 1e-9 or ang > math.pi - 1e-3:
        R = R1
    else:
        W = (D - D.T) / (2 * math.sin(ang))
        R = (np.eye(3) + math.sin(ang * f) * W + (1 - math.cos(ang * f)) * W @ W) @ R0
    M = np.eye(4)
    M[:3, :3] = R @ (K0 + (K1 - K0) * f)
    mid = thing.middle(M0) + (thing.middle(M1) - thing.middle(M0)) * f
    M[:3, 3] = mid - M[:3, :3] @ thing.mid
    return M


def _under(d, wet, T, passes=5):
    """Inside a thing the water is not seen: its height there comes from round it (else water climbs up in a wheel)."""
    m = T > 0.02
    if not m.any():
        return d, wet
    d, wet = d.copy(), wet.copy()
    J, I = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    q = (slice(max(J[0] - 2, 0), J[-1] + 3), slice(max(I[0] - 2, 0), I[-1] + 3))
    a, k, m = d[q], (wet[q] & ~m[q]).astype(F), m[q]
    a = np.where(m, 0, a * k)
    for _ in range(passes):
        P, K = np.pad(a, 1), np.pad(k, 1)
        n = K[:-2, 1:-1] + K[2:, 1:-1] + K[1:-1, :-2] + K[1:-1, 2:]
        s = P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]
        new = m & (k == 0) & (n > 0)
        a = np.where(new, s / np.maximum(n, 1), a)
        k = np.where(new, F(1), k)
    d[q] = np.where(m, a, d[q])
    wet[q] = np.where(m, k > 0, wet[q])
    return d, wet


class Waves:
    """Small waves with water's true speed for every wave length (deep or shallow), one Fourier pair per picture."""

    def __init__(self, patch, deep=None):
        """``deep`` = (depth, the river's speed x, y) they run with; None: the patch's own."""
        p = self.p_ = patch
        ny, nx, dx = p.ny, p.nx, p.dx
        given, deep = deep, p.h0 > 0.05
        self.H = float(np.median(p.h0[deep])) if deep.any() else 0.5
        self.U, self.V = (float(p.u0c[deep].mean()), float(p.v0c[deep].mean())) if deep.any() else (0.0, 0.0)
        if given is not None:
            self.H, self.U, self.V = (float(v) for v in given)
        KX, KY = np.meshgrid(2 * np.pi * np.fft.rfftfreq(nx, dx), 2 * np.pi * np.fft.fftfreq(ny, dx))
        K = np.hypot(KX, KY)
        g = K * np.tanh(np.minimum(K * self.H, 50))
        w = np.sqrt((G + 7.3e-5 * K * K) * g)                    # gravity + the skin of the water
        dt = 1.0 / p.fps
        with np.errstate(divide="ignore", invalid="ignore"):
            self.g_w = np.where(w > 0, g / w, dt).astype(F) * np.sin(w * dt).astype(F)       # z += g/w sin p
            self.w_g = np.where(g > 0, w / g, 0).astype(F) * np.sin(w * dt).astype(F)
        self.cos = np.cos(w * dt).astype(F)
        kh, top = np.maximum(K * self.H, 1e-6), np.pi / dx
        self.K = K.astype(F)
        self.flows = (np.tanh(kh) / kh).astype(F)                # the share of a push the flow itself turns into waves
        self.fine = np.exp(-(K / (0.45 * top)) ** 4).astype(F)
        damp = np.exp(-dt * (0.10 + 2.5 * (K / top) ** 2))
        self.go = (np.exp(-1j * dt * (KX * self.U + KY * self.V)) * damp).astype(np.complex64)       # with the river
        self.keep = np.clip(p.near_edge / F(max(0.1 * min(nx, ny), 1)), 0, 1) ** F(0.25)
        self.gain = 0.6
        self.still()

    def still(self):
        self.z = np.zeros((self.p_.ny, self.p_.nx), F)
        self.p = np.zeros_like(self.z)

    def frame(self, T0, T1, dt):
        p = self.p_
        there = T1.any() or T0.any()
        if not there and max(float(self.z.max()), -float(self.z.min())) < 1e-5:
            if self.z.any() or self.p.any():
                self.still()
            return
        zh = np.fft.rfft2(self.z).astype(np.complex64)
        ph = np.fft.rfft2(self.p).astype(np.complex64)
        if there:
            top = p.h0
            A, B = np.minimum(T0, top), np.minimum(T1, top)
            S = B - A
            M = F(0.5) * (A + B)
            gx, gy = np.zeros_like(M), np.zeros_like(M)
            gx[:, 1:-1] = (M[:, 2:] - M[:, :-2]) / F(2 * p.dx)
            gy[1:-1] = (M[2:] - M[:-2]) / F(2 * p.dx)
            S = S + F(dt) * (F(self.U) * gx + F(self.V) * gy)
            # Only what is near the surface makes small waves: a push as deep as ``d`` raises them (1 - e^-kd) / kd, the
            # flow has its share of that already, and a thing that stands on the bed is the flow's altogether.
            S = S * np.clip(1 - M / np.maximum(top, F(0.02)), 0, 1)
            a = np.abs(S)
            whole = float(a.sum())
            if whole > 0:
                kd = np.maximum(self.K * F(float((a * M).sum()) / whole), F(1e-4))
                src = np.maximum(-np.expm1(-kd) / kd - self.flows, 0) * self.fine
                most = min(1.2 * dt, 0.1)                        # m: a splash is no taller than that at once
                zh = zh + np.fft.rfft2(np.clip(S, -most, most) * F(self.gain)).astype(np.complex64) * src
        z = np.fft.irfft2((zh * self.cos + ph * self.g_w) * self.go, s=self.z.shape).astype(F)
        q = np.fft.irfft2((ph * self.cos - zh * self.w_g) * self.go, s=self.z.shape).astype(F)
        m = self.keep * np.where((p.h > 0.02) & (p.h0 > 0.05), F(1), F(0.5))
        self.z, self.p = z * m, q * m


class Drops:
    """Spray: points thrown off where a thing hits the water; their water comes from the cells and goes back."""

    MAX = 6000

    def __init__(self, patch):
        self.p_ = patch
        self.x, self.w, self.r = np.zeros((0, 3), F), np.zeros((0, 3), F), np.zeros(0, F)      # places, speeds, radii
        self.lost = 0.0                                          # m3 flown out over the patch's side

    def state(self):
        return self.x, self.w, self.r, self.lost

    def put(self, d):
        self.x, self.w, self.r, self.lost = d

    def volume(self) -> float:
        return float((4 / 3 * np.pi * self.r.astype(np.float64) ** 3).sum())

    def _thrown(self, rng, dt):
        p = self.p_
        top = p.level()
        for thing, d in p.marks:
            fast = d.speed + float(np.hypot(p.uc, p.vc)[d.win].max(initial=0))
            if fast < 1.0 or (getattr(thing, "hull", False) and p.dx > 0.15):    # (drops of millimetres beside a ship: not seen)
                continue
            j0, i0 = max(d.win[0].start - 1, 0), max(d.win[1].start - 1, 0)
            r = (slice(j0, min(d.win[0].stop + 1, p.ny)), slice(i0, min(d.win[1].stop + 1, p.nx)))
            grow = [(d.win[a].start - r[a].start, r[a].stop - d.win[a].stop) for a in (0, 1)]
            cells = np.pad(d.cover, grow) > 0.02
            if not cells.any():
                continue
            vx, vy = np.pad(d.vx * (d.cover > 0.02), grow), np.pad(d.vy * (d.cover > 0.02), grow)
            C, slam = np.pad(d.cover, grow), np.pad(d.fall * (d.cover > 0.02), grow)
            # the thing's speed and share at the wet cells beside it: from the neighbour it covers most
            best, bu, bv, bw = (np.zeros_like(C) for _ in range(4))
            for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
                n = np.roll(C, s, ax)
                if ax == 0:
                    n[0 if s > 0 else -1] = 0
                else:
                    n[:, 0 if s > 0 else -1] = 0
                take = n > best
                best = np.where(take, n, best)
                bu, bv, bw = (np.where(take, np.roll(new, s, ax), old) for new, old in ((vx, bu), (vy, bv), (slam, bw)))
            e = (best > 0.02) & ~cells & (p.h[r] > 0.03) & (p.lead[r] < 0.5) & (p.ring[r] == 0)
            j, i = np.nonzero(e)
            if not len(j):
                continue
            c = np.argwhere(cells).mean(0)
            out = np.stack([i - c[1], j - c[0]], -1).astype(F)
            out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
            rv = np.stack([bu[j, i] - p.uc[r][j, i], bv[j, i] - p.vc[r][j, i]], -1)
            speed = np.linalg.norm(rv, axis=1)
            hit = np.clip((rv * out).sum(1), 0, None)            # how fast the thing comes at this water
            speed = np.hypot(speed, bw[j, i])                    # (what falls in throws the water out all round)
            power = np.clip(hit + 0.14 * speed + 0.7 * bw[j, i] - 1.0, 0, None) * np.minimum(best[j, i] * 2, 1)
            want = power ** 2 * p.dx * dt * (900 if thing.wheel else 500) * p.spray_gain
            n = np.minimum(rng.poisson(np.minimum(want, 40)), 40)
            if not n.sum():
                continue
            k = np.repeat(np.arange(len(j)), n)
            m = len(k)
            rad = 0.0018 + 0.0045 * rng.random(m) ** 3
            w = np.zeros((m, 3), F)
            fan = (0.3 + 0.7 * rng.random(m)) * speed[k] * 0.75
            w[:, 0] = bu[j, i][k] * 0.45 + out[k, 0] * fan + rng.normal(0, 0.25, m)
            w[:, 1] = bv[j, i][k] * 0.45 + out[k, 1] * fan + rng.normal(0, 0.25, m)
            w[:, 2] = (0.25 + 0.75 * rng.random(m)) * np.sqrt(speed[k]) * np.minimum(speed[k], 6) ** 0.5
            jj, ii = j[k] + j0, i[k] + i0
            x = np.stack([p.x0 + (ii + rng.random(m)) * p.dx, p.y0 + (jj + rng.random(m)) * p.dx,
                          top[jj, ii] + 0.01], -1)
            yield x.astype(F), w, rad, jj * p.nx + ii

    def frame(self, dt):
        p = self.p_
        if len(self.r):
            drag = np.exp(-dt * 0.35 * 0.0012 / self.r * np.linalg.norm(self.w, axis=1))[:, None].astype(F)
            w = self.w * drag
            w[:, 2] -= F(G * dt)
            self.w, self.x = w, self.x + w * F(dt)
        if p.marks and p.awake and p.spray_gain > 0:
            rng = np.random.default_rng((p.seed, p.k % 2 ** 32))           # the same picture gives the same drops
            for x, w, rad, cell in list(self._thrown(rng, dt)):
                room = self.MAX - len(self.r)
                if room <= 0:
                    break
                x, w, rad, cell = x[:room], w[:room], rad[:room], cell[:room]
                vol = 4 / 3 * np.pi * rad ** 3 / p.dx ** 2
                take = np.bincount(cell, vol, p.nx * p.ny)
                have = 0.3 * p.h.ravel().astype(np.float64)      # a cell gives at most a third of its water
                less = np.minimum(have / np.maximum(take, 1e-30), 1.0)
                rad = (rad * np.cbrt(less[cell])).astype(F)
                ok = rad > 2e-4
                x, w, rad, cell = x[ok], w[ok], rad[ok], cell[ok]
                take = np.bincount(cell, 4 / 3 * np.pi * rad.astype(np.float64) ** 3 / p.dx ** 2, p.nx * p.ny)
                p.h = (p.h - take.reshape(p.h.shape)).astype(F)
                self.x, self.w = np.concatenate([self.x, x]), np.concatenate([self.w, w])
                self.r = np.concatenate([self.r, rad])
        if not len(self.r):
            return
        i = np.floor((self.x[:, 0] - p.x0) / p.dx).astype(np.int64)
        j = np.floor((self.x[:, 1] - p.y0) / p.dx).astype(np.int64)
        inn = (i >= 0) & (j >= 0) & (i < p.nx) & (j < p.ny)
        ii, jj = np.clip(i, 0, p.nx - 1), np.clip(j, 0, p.ny - 1)
        down = (self.w[:, 2] < 0) & (self.x[:, 2] <= p.level()[jj, ii])
        back = down & inn
        vol = 4 / 3 * np.pi * self.r.astype(np.float64) ** 3
        if back.any():
            add = np.bincount(jj[back] * p.nx + ii[back], vol[back] / p.dx ** 2, p.nx * p.ny).reshape(p.ny, p.nx)
            p.h = (p.h + add).astype(F)
            p.foam = np.clip(p.foam + (add > 0) * F(0.04 * p.foam_gain) * (1 - p.lead), 0, 1)
            p.awake = True
        gone = down | (self.x[:, 2] < p.least_bed - 2)
        self.lost += float(vol[gone & ~back].sum())
        self.x, self.w, self.r = self.x[~gone], self.w[~gone], self.r[~gone]


# ------------------------------------------------------------------------------------------------ the app's own water

def psi_of(n, width, discharge):
    """The stream function (m3/s) of a river with its water spread as n across it (left +): a natural profile."""
    a = np.clip(2 * np.asarray(n) / (width * 0.97), -1, 1)
    t = np.linspace(-1, 1, 2001)
    f = (1 - t * t) ** (5 / 3)
    c = np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(t))])
    return np.interp(a, t, c / c[-1]) * discharge


def _on_mesh(Z, x0, y0, step, x, y):
    """A height of the app's grid read as its water mesh draws it: two triangles per cell."""
    fx, fy = (x - x0) / step, (y - y0) / step
    i = np.clip(np.floor(fx + 1e-9).astype(np.int64), 0, Z.shape[1] - 2)
    j = np.clip(np.floor(fy + 1e-9).astype(np.int64), 0, Z.shape[0] - 2)
    fx, fy = fx - i, fy - j
    a, b, c, d = Z[j, i], Z[j, i + 1], Z[j + 1, i + 1], Z[j + 1, i]
    return np.where(fx >= fy, a + (b - a) * fx + (c - b) * fy, a + (d - a) * fy + (c - d) * fx)


def _on_lines(area, s, rect, dx) -> tuple:
    """(x0, y0, x1, y1, dx): ``rect`` on the terrain's grid lines (``s`` apart, over ``area``), ``dx`` a whole share of them –
    or, for a large hull (task 0862e), a whole number of them."""
    X0, Y0, X1, Y1 = area
    line = lambda v, o, top: min(max(o + round((v - o) / s) * s, o), top)          # noqa: E731
    x0, y0, x1, y1 = line(rect[0], X0, X1), line(rect[1], Y0, Y1), line(rect[2], X0, X1), line(rect[3], Y0, Y1)
    many = int(round(dx / s))
    if many < 2:
        return x0, y0, x1, y1, s / max(int(round(s / dx)), 1)
    dx = many * s

    def whole(a, b, o, top):                                     # as many whole cells as cover it, inside the terrain
        n = max(int(math.ceil((b - a) / dx - 1e-6)), 1)
        n = min(n, int((top - o) / dx + 1e-6))
        a = min(a, top - n * dx)
        a = o + round((a - o) / s) * s
        return a, a + n * dx
    (x0, x1), (y0, y1) = whole(x0, x1, X0, X1), whole(y0, y1, Y0, Y1)
    return x0, y0, x1, y1, dx


def bed_of(H, X0, Y0, s, x, y, dx, surface=None):
    """The ground at the cells' middles. A cell wider than the terrain's own is its mean – but a wall of dry ground in it (a quay)
    that takes up a third of it closes it: no water runs through a quay thinner than the cells (task 0862e)."""
    if dx < 1.5 * s:
        return _on_mesh(H, X0, Y0, s, x, y)
    n = max(int(round(dx / s)) * 2, 2)
    at = ((np.arange(n) + 0.5) / n - 0.5) * dx
    total, dry, high = np.zeros(x.shape), np.zeros(x.shape), np.full(x.shape, -np.inf)
    level = None if surface is None else np.asarray(surface, np.float64)
    top = (X0 + (H.shape[1] - 1) * s, Y0 + (H.shape[0] - 1) * s)
    for a in at:
        for b in at:
            X, Y = np.clip(x + a, X0, top[0]), np.clip(y + b, Y0, top[1])
            z = _on_mesh(H, X0, Y0, s, X, Y)
            total += z
            if level is not None:
                w = z > (_on_mesh(level, X0, Y0, s, X, Y) if level.ndim else level)
                dry += w
                high = np.where(w, np.maximum(high, z), high)
    return np.where(dry >= n * n / 3, np.maximum(high, total / (n * n)), total / (n * n))


def lay(t, water, water_id: str, rect, dx: float, cls=Patch, **kw) -> Patch:
    """A patch over one water of the terrain ``t`` (``core/terrain.py``; ``water`` = ``core/water.sync(t)``): ``rect`` (x0,
    y0, x1, y1) is moved onto the terrain's own grid lines, ``dx`` onto a whole share of its step, so sand (0861) and water
    lie cell on cell and the patch's border lies on edges of the app's water mesh. ``kw`` goes to the patch."""
    from . import water as W
    body = water.body(water_id)
    if body is None or not body.wet.any():
        raise W.WaterError(f"{water_id}: no water there")
    st, s = t.stamp(water_id), float(t.step)
    if not np.isfinite(rect).all():
        raise W.WaterError("The window for moving water has no place")
    if not (np.isfinite(dx) and dx > 0):
        raise W.WaterError("The water's cells need a size above 0")
    x0, y0, x1, y1, dx = _on_lines(t.rect, s, rect, dx)
    X0, Y0 = t.rect[:2]
    nx, ny = int(round((x1 - x0) / dx)), int(round((y1 - y0) / dx))
    if nx < 4 or ny < 4:
        raise W.WaterError(f"{water_id}: the window for moving water lies outside the ground or is too small")
    GX, GY = t.grid((slice(0, t.h.shape[0]), slice(0, t.h.shape[1])))
    H = t.h.astype(np.float64)
    SZ = np.array(st.surface(GX, GY), np.float64) if body.kind == "river" else np.full(H.shape, float(body.level))
    # only this water: ground beside it that lies lower than its level is dry land
    own = np.zeros(H.shape, bool)
    own[body.win] = body.wet
    P = np.pad(own, 1)
    beside = P[1:-1, 1:-1] | P[:-2, 1:-1] | P[2:, 1:-1] | P[1:-1, :-2] | P[1:-1, 2:]
    beside |= P[:-2, :-2] | P[:-2, 2:] | P[2:, :-2] | P[2:, 2:]
    SZ = np.where(beside, SZ, np.minimum(SZ, H - 0.05))
    XC, YC = np.meshgrid(x0 + (np.arange(nx) + 0.5) * dx, y0 + (np.arange(ny) + 0.5) * dx)
    XE, YE = np.meshgrid(x0 + np.arange(nx + 1) * dx, y0 + np.arange(ny + 1) * dx)
    if body.kind == "river" and hasattr(st, "speed"):
        kw.setdefault("psi", psi_of(st.flow(XE, YE)[1], st.width, st.speed() * 2 / 3 * st.width * st.depth))
    p = cls(x0, y0, dx, bed_of(H, X0, Y0, s, XC, YC, dx, SZ), _on_mesh(SZ, X0, Y0, s, XC, YC),
            edge=_on_mesh(SZ, X0, Y0, s, XE, YE), **kw)
    p.water_id = water_id
    p.rect = (x0, y0, x1, y1)
    return p


def outside(piece, x, y) -> np.ndarray:
    """How far (m) the points lie outside a four-cornered piece (anticlockwise, no corner standing in); inside it: below 0."""
    q = np.asarray(piece, np.float64)
    e = np.roll(q, -1, 0) - q
    size = np.maximum(np.linalg.norm(e, axis=1), 1e-9)
    side = np.stack([(e[k, 1] * (x - q[k, 0]) - e[k, 0] * (y - q[k, 1])) / size[k] for k in range(4)])
    far = np.full(np.shape(x), np.inf)
    for k in range(4):                                           # (beside a corner: as far as the nearest edge's end)
        u = np.clip(((x - q[k, 0]) * e[k, 0] + (y - q[k, 1]) * e[k, 1]) / size[k] ** 2, 0, 1)
        far = np.minimum(far, np.hypot(x - q[k, 0] - u * e[k, 0], y - q[k, 1] - u * e[k, 1]))
    return np.where(side.max(0) > 0, far, side.max(0))


def beside(pieces, xy, quads):
    """The window's drawn cells without the ``pieces`` a fall draws: (xy, quads). A cell across an edge stays, its corners
    inside put onto that edge, so the two waters meet without a gap and without lying on each other."""
    xy, quads = np.array(xy, np.float64), np.asarray(quads)
    for piece in pieces:
        d = outside(piece, xy[:, 0], xy[:, 1])
        quads = quads[(d[quads] > 1e-6).any(1)]
        at = np.zeros(len(xy), bool)
        at[quads.reshape(-1)] = True
        at &= d < 0
        if not at.any():
            continue
        q = np.asarray(piece, np.float64)
        e = np.roll(q, -1, 0) - q
        p, best, to = xy[at], np.full(int(at.sum()), np.inf), xy[at].copy()
        for k in range(4):
            u = np.clip(((p - q[k]) @ e[k]) / max(float(e[k] @ e[k]), 1e-18), 0, 1)
            on = q[k] + u[:, None] * e[k]
            r = np.linalg.norm(p - on, axis=1)
            nearer = r < best
            best[nearer], to[nearer] = r[nearer], on[nearer]
        xy[at] = to
    return xy, quads


def without(points, triangles, rects):
    """The app's own water mesh (``core/water.surface_mesh``) with a hole for every patch's ``rect``: the triangles that
    stay. Whoever writes that mesh calls this **every time** – a river edited later has the hole again."""
    V, T = np.asarray(points), np.asarray(triangles)
    c = V[T].mean(1) if len(T) else np.zeros((0, 3))
    keep = np.ones(len(T), bool)
    for x0, y0, x1, y1 in rects:
        keep &= ~((c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1))
    return T[keep]


# -------------------------------------------------------------------------------------------------------------- a film

def _bytes(d, seen) -> int:
    """What a kept state costs: arrays it shares with another one count once."""
    if isinstance(d, np.ndarray):
        if id(d) in seen:
            return 0
        seen.add(id(d))
        return d.nbytes
    if isinstance(d, dict):
        return sum(_bytes(v, seen) for v in d.values())
    if isinstance(d, (tuple, list)):
        return sum(_bytes(v, seen) for v in d)
    return 0


class Film:
    """The water at every picture of an animation. ``path``: {frame: [matrix per thing]} (every frame from the first to
    the last; None = not there); ``settle`` = how long the water has been flowing round the things before the first
    picture (s). ``ground`` / ``cloud``: functions of the frame -> the ground then / the soil stirred up in it, or None.

    The same input gives the same water, bit for bit, played or jumped to: a jump starts from the nearest state kept
    before it. ``keep_mb`` = the most it keeps, all together: the newest pictures first, and marks along the whole film,
    further apart the longer it is – never nothing, never more."""

    def __init__(self, patch: Patch, things, path=None, settle: float = 3.0, keep_mb: float = KEEP_MB, ground=None,
                 cloud=None, come=None):
        self.patch, self.things = patch, list(things)
        self.settle, self.keep_mb = float(settle), float(keep_mb)
        self.come, self.before = come, None  # (task 0862e) come(path, pictures) -> the places while it settles, or None: as at the first
        self.ground, self.cloud = ground, cloud
        self.path = {}
        self._new()
        if path:
            self.set_path(path)

    def _new(self):
        self.kept = {}                      # frame -> state after it
        self.cost = {}
        self.used = []                      # frames in the order they were last asked for
        self.every = 8                      # a mark is kept at least every so many frames, as long as it fits
        self.now = None                     # (frame, the patch's count): where the patch itself stands
        self.warm = 0                       # pictures of the settling done

    # ---- what it is made of

    @property
    def first(self):
        return min(self.path) if self.path else 1

    @property
    def last(self):
        return max(self.path) if self.path else 1

    def set_path(self, path):
        """The places of every frame, again: what they change is thrown away, from the first changed frame on. Returns
        that frame (None: nothing changed)."""
        new = {int(f): [None if m is None else np.array(m, np.float64) for m in ms] for f, ms in sorted(path.items())}
        for f in range(min(new), max(new)) if new else ():       # a frame that is not given: as the one before it
            new.setdefault(f, new.get(f - 1))
        if any(len(ms) != len(self.things) for ms in new.values()):
            raise ValueError("Every frame needs one place per thing")
        old, self.path = self.path, new
        if not new:
            self._new()
            return None
        was, self.before = self.before, self.come(new, self._settling()) if self.come is not None else None
        if (was is None) != (self.before is None) or was is not None and not all(
                _same(x, y) for a, b in zip(was, self.before) for x, y in zip(a, b)):
            self._new()
            return self.first
        if not old or min(old) != min(new):
            self._new()
            return self.first
        for f in range(min(new), max(max(new), max(old)) + 1):
            a, b = old.get(f, old[max(old)] if f > max(old) else None), new.get(f, new[max(new)] if f > max(new) else None)
            if a is None or b is None or not all(_same(x, y) for x, y in zip(a, b)):
                self.changed(f)
                return f
        return None

    def set_water(self, patch: Patch) -> bool:
        """The patch laid again after its river, its bed or its window changed. True = another water: everything kept is
        thrown away. The same water: nothing happens."""
        if patch is self.patch or patch.key() == self.patch.key():
            return False
        self.patch = patch
        self._new()
        return True

    def changed(self, frame):
        """Something changed at ``frame`` (a place, the ground): it and everything after it is worked out again."""
        if frame <= self.first:
            self._new()
            return
        for f in [f for f in self.kept if f >= frame]:
            self._drop(f)
        if self.now is not None and self.now[0] is not None and self.now[0] >= frame:
            self.now = None

    # ---- pictures

    def _clip(self, frame):
        return max(int(frame), self.first)

    def _from(self, frame):
        """The frame to start from (None: from before the first)."""
        old = max((f for f in self.kept if f <= frame), default=None)
        if self.now is not None and self.now[1] == self.patch.steps_done and self.now[0] is not None and \
                self.now[0] <= frame and (old is None or self.now[0] >= old):
            return self.now[0]
        return old

    def todo(self, frame) -> int:
        """How many pictures must be worked out before ``frame`` can be shown (0 = at once)."""
        frame = self._clip(frame)
        a = self._from(frame)
        if a is not None:
            return frame - a
        warm = self.warm if self.now is not None and self.now == (None, self.patch.steps_done) else 0
        return max(self._settling() - warm, 0) + frame - self.first + 1

    def _settling(self):
        return int(round(self.settle * self.patch.fps))

    def _things_at(self, f):
        ms = self.path.get(f)
        if ms is None and self.path:
            ms = self.path[min(max(f, self.first), self.last)]
        return list(zip(self.things, ms or []))

    def _one(self, frame):
        """One picture nearer to ``frame``; True = there."""
        p = self.patch
        a = self._from(frame)
        mine = self.now is not None and self.now[1] == p.steps_done
        if a is None:
            if not (mine and self.now[0] is None):
                if self.ground is not None:
                    bed = self.ground(self.first)
                    p.ground(p.b_ref if bed is None else bed)
                else:
                    p.ground(p.b_ref)
                p.start(self._things_at(self.first) if self.before is None else list(zip(self.things, self.before[0])))
                p.k, self.warm = -self._settling(), 0            # the first picture counts from 0
            if self.warm < self._settling() and p.awake:
                p.frame(self._things_at(self.first) if self.before is None else list(zip(self.things, self.before[self.warm])),
                        spray=False)
                self.warm += 1
                self.now = (None, p.steps_done)
                return False
            p.k, p.t, p.mix = 0, 0.0, p._mix_at(0)
            f = self.first
            self.now = (f, p.steps_done)
        else:
            if not (mine and self.now[0] == a):
                p.put(self.kept[a])
                self.now = (a, p.steps_done)
            if a == frame:
                return True
            f = a + 1
            p.frame(self._things_at(f), bed=None if self.ground is None else self.ground(f),
                    cloud=None if self.cloud is None else self.cloud(f))
            self.now = (f, p.steps_done)
        self._keep(f, p.state())
        return f == frame

    def work(self, frame, seconds: float = math.inf) -> bool:
        """Works towards ``frame`` for about ``seconds``; True = it is there (``at`` answers at once)."""
        import time
        frame = self._clip(frame)
        end = time.perf_counter() + seconds
        while not self._one(frame):
            if time.perf_counter() >= end:
                return False
        self._touch(frame)
        return True

    def at(self, frame) -> dict:
        """The picture at ``frame`` (``Patch.picture``), however long it takes."""
        self.work(frame)
        return self.patch.picture()

    # ---- what is kept

    def size_mb(self) -> float:
        seen = set()
        return sum(_bytes(s, seen) for s in self.kept.values()) / 1e6

    def _touch(self, f):
        if f in self.kept:
            if f in self.used:
                self.used.remove(f)
            self.used.append(f)

    def _drop(self, f):
        self.kept.pop(f, None)
        self.cost.pop(f, None)
        if f in self.used:
            self.used.remove(f)

    def _keep(self, f, state):
        self.kept[f] = state
        self.cost[f] = _bytes(state, set())
        self._touch(f)
        most = self.keep_mb * 1e6
        while sum(self.cost.values()) > most and len(self.kept) > 1:
            go = next((g for g in self.used if (g - self.first) % self.every and g != f), None)
            if go is None:                      # only marks are left: every second one goes
                self.every *= 2
                go = next((g for g in self.used if (g - self.first) % self.every and g != f), None)
                if go is None:
                    go = next(g for g in self.used if g != f)
            self._drop(go)


def _same(a, b):
    return (a is None and b is None) or (a is not None and b is not None and np.array_equal(a, b, equal_nan=True))
