"""Task 0796 prototype (never merged): water that moves round things – the solver, NumPy only, no Blender.

A PATCH is a square window of cells laid over the app's water (a river of ``core/water.py``, a lake, the sea near a quay).

1. THE FLOW: the shallow-water equations on a staggered grid (depth ``h`` in the cells, ``u`` / ``v`` on their edges),
   momentum-conserving advection (Stelling & Duinmeijer's form) with van Leer limited upwinding, wet and dry cells,
   Manning friction. Water is only ever moved from cell to cell: none is made or lost.
2. A THING IN THE WATER is a raised bed: every cell knows the thickness ``T`` of the thing under the water. A rock blocks,
   a hull with room under its keel lets water through below, a wheel that rolls on lifts the water it meets (it runs off:
   the bow wave) and leaves a hole behind (it closes: the trail).
3. THE APP'S RIVER STAYS WHAT IT IS: the push that keeps the app's own river standing still is worked out once and added
   at every step (``_hold``). With nothing in it the patch IS the river to rounding: no seam, whatever the river's shape.
4. SHORT WAVES (the V behind a hull; shallow-water waves cannot make it): a second layer of small waves with water's true
   speed for each wave length, by FFT, carried along by the river, pushed by the things (thin-ship source).
5. FOAM and the drift of the surface's pattern are carried by the flow; SPRAY is points that fly and fall back, their
   water taken from and given back to the cells.
"""
from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor

import numpy as np

G = 9.81
F = np.float32
PHASE = 1.4            # s: how long the surface's pattern is carried along before it starts afresh
EPS = F(1e-4)          # m: a thinner film does not flow
CFL = 0.55


THREADS = 1            # more threads made it slower (small pieces, Python's lock): measured, 4 cores
STRIP, HALO = 64, 6    # rows a strip works out, and the rows beside it that it only reads
_POOL = None


def _pool():
    global _POOL
    if _POOL is None:
        _POOL = ThreadPoolExecutor(THREADS, thread_name_prefix="fr_water")
    return _POOL


JA, JB, JC, JD, JE = 0.30, 0.7, 1.6, 0.45, 5.0     # foam: water running together, water running up a step, how fast
DD = 0.45                                            # m/s: damps grid-size ripples: only where water is squeezed, never swirls
NU = 0.010                                           # the wake's own mixing (eddies smaller than what the grid shows), x speed x depth
FADE = 0.38                                          # share of the foam left after 1 s


def _vl(a, b):
    """van Leer's limited slope of two neighbouring differences (0 where they disagree)."""
    p = a * b
    s = a + b
    return np.where(p > 0, 2 * p / np.where(s == 0, F(1), s), F(0))


def _mix(w):
    """How far the four neighbours run faster than each one (a neighbour that stands still because it is dry or a wall
    does not count)."""
    out = np.zeros_like(w)
    d = w[:, 1:] - w[:, :-1]
    d = np.where((w[:, 1:] != 0) & (w[:, :-1] != 0), d, F(0))
    out[:, :-1] += d
    out[:, 1:] -= d
    d = w[1:] - w[:-1]
    d = np.where((w[1:] != 0) & (w[:-1] != 0), d, F(0))
    out[:-1] += d
    out[1:] -= d
    return out


class Body:
    """A thing in the water: points on its surface (its own coordinates), ``place`` puts them in the world."""

    def __init__(self, points, name="", wheel=0.0):
        self.P = np.asarray(points, F)
        self.name = name
        self.wheel = float(wheel)          # > 0: a rolling wheel's radius (its tread throws water)
        self.reach = float(np.linalg.norm(self.P, axis=1).max()) if len(self.P) else 0.0       # farthest point from its origin


class Patch:
    def __init__(self, x0, y0, dx, bed, surf0, u0=None, v0=None, fps=24.0, manning=0.03, hold=True, ring=8, psi=None, vmax=4.0,
                 waves=True, seed=1, closed=False):
        """``bed`` / ``surf0`` (ny, nx): ground and the app's own water surface at the cells' middles; ``u0`` (ny, nx+1) /
        ``v0`` (ny+1, nx): the app's own flow through the edges (see ``river_flow``)."""
        self.x0, self.y0, self.dx, self.fps = float(x0), float(y0), float(dx), float(fps)
        self.b0 = np.asarray(bed, F)
        ny, nx = self.b0.shape
        self.ny, self.nx = ny, nx
        self.app = np.asarray(surf0, F)                              # the app's surface, also where it is under ground
        self.s0 = np.maximum(self.app, self.b0)
        self.h0 = self.s0 - self.b0
        self.u0 = np.zeros((ny, nx + 1), F) if u0 is None else np.asarray(u0, F).copy()
        self.v0 = np.zeros((ny + 1, nx), F) if v0 is None else np.asarray(v0, F).copy()
        self.n2 = F(G * manning ** 2)
        self.closed = closed
        self.h, self.u, self.v = self.h0.copy(), self.u0.copy(), self.v0.copy()
        self.T = np.zeros((ny, nx), F)
        self.Tw = self.T
        self.B = self.b0.copy()
        self.foam = np.zeros((ny, nx), F)
        X = (np.arange(nx) + 0.5) * dx
        Y = (np.arange(ny) + 0.5) * dx
        self.X, self.Y = np.meshgrid(X.astype(F), Y.astype(F))       # patch coordinates
        self.c = [np.zeros((ny, nx, 2), F) for _ in range(2)]        # how far the pattern has drifted, two phases
        self.t = 0.0
        # the ring at the border: the patch is led back to the app's water there
        d = np.minimum(np.minimum(np.arange(nx), np.arange(nx)[::-1])[None, :],
                       np.minimum(np.arange(ny), np.arange(ny)[::-1])[:, None]).astype(F)
        self.edge = d
        r = np.clip(1 - d / F(ring), 0, 1) ** 2
        self.ring = np.zeros_like(r) if closed else r
        self.show = np.clip((d - 1) / F(ring * 1.5), 0, 1)
        self.show = self.show * self.show * (3 - 2 * self.show)      # what is drawn: 0 at the border
        self.border = 0.0                                            # m3 that came in (+) through the border ring
        self.fu = np.zeros_like(self.u)
        self.fv = np.zeros_like(self.v)
        self.fh = np.zeros_like(self.h)
        self.nsub = 0
        if psi is not None:
            self._flow_of(np.asarray(psi, np.float64), vmax)
        if hold and not closed:
            self._hold()
        self.v2 = F(2.56) * ((F(.5) * (self.u0[:, 1:] + self.u0[:, :-1])) ** 2 + (F(.5) * (self.v0[1:] + self.v0[:-1])) ** 2)
        self.waves = Waves(self) if waves else None
        self.drops = Drops(self, seed)
        self._tops = None
        self._vel = np.zeros(2, F)

    def _flow_of(self, psi, vmax):
        """The app's river as speeds on the edges from a stream function at the cells' corners (m3/s): what flows in
        flows out, cell by cell."""
        for _ in range(12):                                          # a river's bend is a corner in the app: rounded here
            p = np.pad(psi, 1, mode="edge")
            psi = 0.25 * (p[1:-1, :-2] + p[1:-1, 2:] + p[:-2, 1:-1] + p[2:, 1:-1])
        qx = ((psi[1:, :] - psi[:-1, :]) / self.dx).astype(F)
        qy = (-(psi[:, 1:] - psi[:, :-1]) / self.dx).astype(F)
        u, v = np.zeros_like(self.u0), np.zeros_like(self.v0)
        h = self.h0

        def lim(w, h):                                               # the thin film on a bank does not race
            m = np.minimum(np.sqrt(F(G) * np.maximum(h, 0)) * F(0.9), F(vmax))
            return np.clip(w, -m, m)

        u[:, 1:-1] = qx[:, 1:-1]
        v[1:-1] = qy[1:-1]
        for _ in range(3):
            _s, _bx, _by, hx, hy = self._faces(self.b0, h, u, v)
            u[:, 1:-1] = np.where(hx > 0.01, lim(qx[:, 1:-1] / np.maximum(hx, F(0.01)), hx), 0)
            v[1:-1] = np.where(hy > 0.01, lim(qy[1:-1] / np.maximum(hy, F(0.01)), hy), 0)
        for a, q, hh in ((0, qx[:, 0], h[:, 0]), (-1, qx[:, -1], h[:, -1])):
            u[:, a] = np.where(hh > 0.01, lim(q / np.maximum(hh, F(0.01)), hh), 0)
        for a, q, hh in ((0, qy[0], h[0]), (-1, qy[-1], h[-1])):
            v[a] = np.where(hh > 0.01, lim(q / np.maximum(hh, F(0.01)), hh), 0)
        self.u0, self.v0 = u, v
        self.u, self.v = u.copy(), v.copy()

    # ------------------------------------------------------------------------------------------ things in the water

    def raster(self, bodies):
        """[(Body, 4x4 world matrix, (vx, vy))] -> the thickness under water per cell (and each body's cells)."""
        ny, nx, dx = self.ny, self.nx, self.dx
        T = np.zeros((ny, nx), F)
        self.marks = []
        for b, M, vel in bodies:
            M = np.asarray(M, np.float64)
            P = b.P @ M[:3, :3].T.astype(F) + (M[:3, 3] - (self.x0, self.y0, 0)).astype(F)
            # on cells of half the size, then the mean of four: a thing that creeps on does not flicker from cell to cell
            i = np.floor(P[:, 0] / F(dx / 2)).astype(np.int64)
            j = np.floor(P[:, 1] / F(dx / 2)).astype(np.int64)
            ok = (i >= 0) & (j >= 0) & (i < 2 * nx) & (j < 2 * ny) & np.isfinite(P).all(1)
            if not ok.any():
                continue
            i, j, z = i[ok], j[ok], P[ok, 2]
            i0, i1, j0, j1 = int(i.min()) // 2, int(i.max()) // 2 + 1, int(j.min()) // 2, int(j.max()) // 2 + 1
            w, q = i1 - i0, j1 - j0                               # only the window round the thing
            k = (j - 2 * j0) * (2 * w) + i - 2 * i0
            top = np.full(4 * w * q, -1e9, F)
            bot = np.full(4 * w * q, 1e9, F)
            np.maximum.at(top, k, z)
            np.minimum.at(bot, k, z)
            top, bot = top.reshape(2 * q, 2 * w), bot.reshape(2 * q, 2 * w)
            R = (slice(j0, j1), slice(i0, i1))
            two = lambda A: np.repeat(np.repeat(A[R], 2, 0), 2, 1)          # noqa: E731
            b0, s0, h0 = two(self.b0), two(self.s0), two(self.h0)
            sp2 = float(vel[0] ** 2 + vel[1] ** 2)           # (a river: 1.6 x its own speed, as beside a pile)
            # where it stands on the bed the water may pile up this high before it; with room below, only to its level
            stands = np.clip(1 - (bot - b0) / np.maximum(h0 * F(0.2), F(0.02)), 0, 1)
            cap = s0 + stands * np.clip(np.maximum(F(sp2), two(self.v2)) / F(2 * G), F(0.25), F(1.5))
            t = np.minimum(top, cap) - np.maximum(bot, b0)
            t = np.where((top > -1e8) & (np.maximum(bot, b0) < s0 + F(0.02)), np.maximum(t, 0), F(0))
            t = t.reshape(q, 2, w, 2).mean((1, 3))
            wet = np.zeros((ny, nx), bool)
            wet[R] = t > 0
            T[R] = np.maximum(T[R], t)
            if wet.any():
                self.marks.append((b, wet, np.asarray(vel, F), M))
        return T

    def soften(self, T):
        """A thing with water under it pushes long waves only: its shape spread over about half the water left under it
        (a thing that stands on the bed stays as sharp as it is)."""
        if not T.any():
            return T
        room = np.where(T > 0, np.maximum(self.h0 - T, 0), 0)
        r = int(round(0.5 * float(room.max()) / self.dx))
        if r < 1:
            return T
        r = min(r, min(self.nx, self.ny) // 8)
        share = np.clip(room / np.maximum(self.h0, F(0.05)) * 2, 0, 1)     # 0 = blocks the water, 1 = floats over it
        A = (T * share).astype(np.float64)
        for _ in range(2):
            for ax in (0, 1):
                c = np.cumsum(np.concatenate([np.zeros_like(np.take(A, [0], ax)), A], ax), ax)
                n = A.shape[ax]
                hi, lo = np.minimum(np.arange(n) + r + 1, n), np.maximum(np.arange(n) - r, 0)
                A = (np.take(c, hi, ax) - np.take(c, lo, ax)) / (2 * r + 1)
        out = T * (1 - share) + A.astype(F)
        return np.where(out > 1e-4, np.minimum(out, np.maximum(self.h0 * F(0.9), T)), F(0))

    # ------------------------------------------------------------------------------------------ the flow

    @staticmethod
    def _faces(B, h, u, v):
        """Depth on the edges (limited upwind of the surface, over the higher bed) and the water through them."""
        s = h + B
        dsx = s[:, 1:] - s[:, :-1]
        gx = _vl(dsx[:, 1:], dsx[:, :-1])                      # slope in cells 1 .. nx-2
        sl = s[:, :-1].copy()
        sr = s[:, 1:].copy()
        sl[:, 1:] += F(0.5) * gx
        sr[:, :-1] -= F(0.5) * gx
        bx = np.maximum(B[:, :-1], B[:, 1:])
        ui = u[:, 1:-1]
        hx = np.maximum(np.where(ui > 0, sl, sr) - bx, 0)
        hx = np.minimum(hx, np.where(ui > 0, h[:, :-1], h[:, 1:]) * F(1.5) )
        dsy = s[1:] - s[:-1]
        gy = _vl(dsy[1:], dsy[:-1])
        sl = s[:-1].copy()
        sr = s[1:].copy()
        sl[1:] += F(0.5) * gy
        sr[:-1] -= F(0.5) * gy
        by = np.maximum(B[:-1], B[1:])
        vi = v[1:-1]
        hy = np.maximum(np.where(vi > 0, sl, sr) - by, 0)
        hy = np.minimum(hy, np.where(vi > 0, h[:-1], h[1:]) * F(1.5))
        return s, bx, by, hx, hy

    def _step(self, dt, hold=True, strips=True):
        """One step of the whole patch, worked out in strips of rows (they fit the processor's cache) side by side."""
        ny = self.ny
        if not strips or ny <= STRIP + HALO:
            return self._core(slice(0, ny), dt, hold)
        h2, u2, v2 = np.empty_like(self.h), np.empty_like(self.u), np.empty_like(self.v)

        def work(a):
            b = min(a + STRIP, ny)
            lo, hi = max(a - HALO, 0), min(b + HALO, ny)
            h, u, v = self._core(slice(lo, hi), dt, hold)
            h2[a:b], u2[a:b] = h[a - lo:b - lo], u[a - lo:b - lo]
            e = b + 1 if b == ny else b
            v2[a:e] = v[a - lo:e - lo]

        rows = range(0, ny, STRIP)
        if THREADS > 1:
            list(_pool().map(work, rows))
        else:
            for a in rows:
                work(a)
        return h2, u2, v2

    def _core(self, R, dt, hold):
        E = slice(R.start, R.stop + 1)
        h, u, v, B, dx = self.h[R], self.u[R], self.v[E], self.B[R], F(self.dx)
        fh, fu, fv = self.fh[R], self.fu[R], self.fv[E]
        dt = F(dt)
        r = dt / dx
        s, bx, by, hx, hy = self._faces(B, h, u, v)
        qx = np.zeros_like(u)
        qy = np.zeros_like(v)
        qx[:, 1:-1] = hx * u[:, 1:-1]
        qy[1:-1] = hy * v[1:-1]
        if not self.closed:                                       # the border's edges carry the app's own flow
            qx[:, 0], qx[:, -1] = u[:, 0] * h[:, 0], u[:, -1] * h[:, -1]
            qy[0], qy[-1] = v[0] * h[0], v[-1] * h[-1]
        # a cell never gives more than it has
        out = (np.maximum(qx[:, 1:], 0) - np.minimum(qx[:, :-1], 0) + np.maximum(qy[1:], 0) - np.minimum(qy[:-1], 0)) * r
        k = np.where(out > h, h / np.maximum(out, F(1e-12)), F(1))
        if (k < 1).any():
            qx[:, 1:-1] *= np.where(qx[:, 1:-1] > 0, k[:, :-1], k[:, 1:])
            qy[1:-1] *= np.where(qy[1:-1] > 0, k[:-1], k[1:])
            qx[:, 0] *= np.where(qx[:, 0] < 0, k[:, 0], 1)
            qx[:, -1] *= np.where(qx[:, -1] > 0, k[:, -1], 1)
            qy[0] *= np.where(qy[0] < 0, k[0], 1)
            qy[-1] *= np.where(qy[-1] > 0, k[-1], 1)
        dh = (qx[:, :-1] - qx[:, 1:] + qy[:-1] - qy[1:]) * r
        h = np.maximum(h + dh, 0)
        if hold:
            h = h + dt * fh * (h > EPS)
        s = h + B
        # speeds: the surface's slope, what the water carries along, friction
        ui, vi = u[:, 1:-1], v[1:-1]
        px = np.maximum(s[:, 1:], bx) - np.maximum(s[:, :-1], bx)
        py = np.maximum(s[1:], by) - np.maximum(s[:-1], by)
        hmx = F(0.5) * (h[:, :-1] + h[:, 1:])
        hmy = F(0.5) * (h[:-1] + h[1:])
        # u carried along x: water through the cell's middle, u taken from the upwind edge (limited)
        qc = F(0.5) * (qx[:, :-1] + qx[:, 1:])                    # (ny, nx) cell middles
        dux = u[:, 1:] - u[:, :-1]                                # (ny, nx)
        lim = np.zeros_like(u)
        lim[:, 1:-1] = _vl(dux[:, 1:], dux[:, :-1])
        uc = np.where(qc > 0, u[:, :-1] + F(0.5) * lim[:, :-1], u[:, 1:] - F(0.5) * lim[:, 1:])
        ax = qc[:, 1:] * (uc[:, 1:] - ui) - qc[:, :-1] * (uc[:, :-1] - ui)
        # u carried along y: at the corners
        qk = F(0.5) * (qy[:, :-1] + qy[:, 1:])                    # (ny+1, nx-1) corners, inner x
        duy = ui[1:] - ui[:-1]                                    # (ny-1, nx-1)
        lim = np.zeros_like(ui)
        lim[1:-1] = _vl(duy[1:], duy[:-1])
        uk = np.where(qk[1:-1] > 0, ui[:-1] + F(0.5) * lim[:-1], ui[1:] - F(0.5) * lim[1:])
        ay = np.zeros_like(ui)
        ay[:-1] += qk[1:-1] * (uk - ui[:-1])
        ay[1:] -= qk[1:-1] * (uk - ui[1:])
        # v the same way round
        qc = F(0.5) * (qy[:-1] + qy[1:])
        dvy = v[1:] - v[:-1]
        lim = np.zeros_like(v)
        lim[1:-1] = _vl(dvy[1:], dvy[:-1])
        vc = np.where(qc > 0, v[:-1] + F(0.5) * lim[:-1], v[1:] - F(0.5) * lim[1:])
        by_ = qc[1:] * (vc[1:] - vi) - qc[:-1] * (vc[:-1] - vi)
        qk = F(0.5) * (qx[:-1] + qx[1:])                          # (ny-1, nx+1)
        dvx = vi[:, 1:] - vi[:, :-1]
        lim = np.zeros_like(vi)
        lim[:, 1:-1] = _vl(dvx[:, 1:], dvx[:, :-1])
        vk = np.where(qk[:, 1:-1] > 0, vi[:, :-1] + F(0.5) * lim[:, :-1], vi[:, 1:] - F(0.5) * lim[:, 1:])
        bx_ = np.zeros_like(vi)
        bx_[:, :-1] += qk[:, 1:-1] * (vk - vi[:, :-1])
        bx_[:, 1:] -= qk[:, 1:-1] * (vk - vi[:, 1:])
        hsx = np.maximum(hmx, F(0.01))
        hsy = np.maximum(hmy, F(0.01))
        un = ui - r * (F(G) * px + (ax + ay) / hsx)
        vn = vi - r * (F(G) * py + (by_ + bx_) / hsy)
        # (faces without water count as "as fast as I am": a wall does not brake)
        va = F(0.25) * (v[:-1, :-1] + v[:-1, 1:] + v[1:, :-1] + v[1:, 1:])
        ua = F(0.25) * (u[:-1, :-1] + u[1:, :-1] + u[:-1, 1:] + u[1:, 1:])
        su, sv = np.sqrt(ui * ui + va * va), np.sqrt(vi * vi + ua * ua)
        un += np.minimum(F(NU) * r / dx * su * hmx, F(0.2)) * _mix(u)[:, 1:-1]
        vn += np.minimum(F(NU) * r / dx * sv * hmy, F(0.2)) * _mix(v)[1:-1]
        D = (dux + dvy) * (h > F(0.01))
        un += F(DD) * r * (D[:, 1:] - D[:, :-1])
        vn += F(DD) * r * (D[1:] - D[:-1])
        if hold:
            un += dt * fu[:, 1:-1]
            vn += dt * fv[1:-1]
        # friction, taken in (never turns the flow round); |speed| from both parts
        un /= 1 + dt * self.n2 * su / (hsx * np.cbrt(hsx))
        vn /= 1 + dt * self.n2 * sv / (hsy * np.cbrt(hsy))
        lim = F(0.45) * dx / dt
        un = np.where((hx > EPS) | (px != 0) & (hmx > EPS), np.clip(un, -lim, lim), F(0))
        vn = np.where((hy > EPS) | (py != 0) & (hmy > EPS), np.clip(vn, -lim, lim), F(0))
        un = np.where((np.maximum(s[:, :-1], s[:, 1:]) - bx) > EPS, un, F(0))
        vn = np.where((np.maximum(s[:-1], s[1:]) - by) > EPS, vn, F(0))
        u2, v2 = u.copy(), v.copy()
        u2[:, 1:-1], v2[1:-1] = un, vn
        return h, u2, v2

    def _hold(self):
        """What must be added so that the app's own water stands still (its step undone), once."""
        dt = 1e-3
        h, u, v = self._step(dt, hold=False)
        self.fh = (self.h0 - h) / F(dt)
        self.fh[np.abs(self.fh) < 1e-6] = 0
        self.fu = np.clip((self.u0 - u) / F(dt), -30, 30)
        self.fv = np.clip((self.v0 - v) / F(dt), -30, 30)

    def _dt(self):
        hc = np.maximum(self.h, 0)
        sp = np.maximum(np.abs(self.u[:, 1:]), np.abs(self.u[:, :-1])) + np.maximum(np.abs(self.v[1:]), np.abs(self.v[:-1]))
        return CFL * self.dx / max(float((sp + np.sqrt(F(G) * hc) * F(1.2)).max()), 0.3)

    # ------------------------------------------------------------------------------------------ one frame

    def substeps(self, bodies=()):
        """Steps for the coming frame, fixed at its start (both solvers count the same): the fastest wave now, with
        room for what a thing on the move adds."""
        vm = max([math.hypot(*vel[:2]) for _b, _m, vel in bodies] or [0.0])
        dt = min(self._dt(), CFL * self.dx / max(vm * 1.5, 0.3)) / 1.15
        return int(min(max(math.ceil(1.0 / self.fps / dt), 1), 200))

    def _run(self, T0, T1, n, dt, moved):
        for i in range(n):
            if moved:
                self.B = self.b0 + T0 + (T1 - T0) * F((i + 1) / n)
            self.h, self.u, self.v = self._step(dt)
            if not self.closed:
                a = self.ring * F(min(dt * 12, 1))                 # led back to the app's water in the ring
                dh = a * (self.s0 - self.B - self.h) * (self.T == 0)
                dh = np.maximum(dh, -self.h)
                self.h += dh
                self.border += float(dh.sum(dtype=np.float64)) * self.dx ** 2
                self.u[:, 1:-1] += np.maximum(a[:, 1:], a[:, :-1]) * (self.u0 - self.u)[:, 1:-1]
                self.v[1:-1] += np.maximum(a[1:], a[:-1]) * (self.v0 - self.v)[1:-1]

    def frame(self, bodies=(), spray=True):
        """One picture further. ``bodies``: [(Body, matrix, (vx, vy[, w]))] at the END of the frame; ``w`` = how fast it goes
        up or down, or its farthest point swings (m/s)."""
        dtf = 1.0 / self.fps
        self.Tw1 = self.raster(bodies)                 # the thing's true shape (short waves, spray, foam)
        T1 = self.soften(self.Tw1)                     # as the flow feels it
        T0 = self.T
        Tw0 = getattr(self, "Tw", self.Tw1)
        # a slow thing covers a new cell little by little, not in one picture (else each new cell throws up a splash)
        v = max((math.hypot(*b[2]) for b in bodies), default=0.0)       # with its up / down and swinging speed
        a = min(0.12 + 1.5 * v * dtf / self.dx, 1.0)
        Tv1 = self.Tw1
        if a < 1:
            d = T1 - T0
            T1 = np.where(np.abs(d) < F(2e-4), T1, T0 + F(a) * d)
            Tv1 = Tw0 + F(a) * (self.Tw1 - Tw0)
        moved = bool((T1 != T0).any())
        n = self.substeps(bodies)
        self._run(T0, T1, n, dtf / n, moved)
        self.nsub = n
        self.T, self.B, self.Tw = T1, self.b0 + T1, self.Tw1
        uc = F(0.5) * (self.u[:, 1:] + self.u[:, :-1])
        vc = F(0.5) * (self.v[1:] + self.v[:-1])
        self.uc, self.vc = uc, vc
        if self.waves is not None:
            self.waves.frame(Tw0, Tv1, uc, vc, dtf)
        self._surface(uc, vc, dtf)
        if spray:
            self.drops.frame(uc, vc, dtf)
        self.t += dtf

    def _back(self, uc, vc, dt):
        """Where each cell's surface water came from: whole cells + shares for a bilinear read."""
        fi = np.clip(self.X / F(self.dx) - F(0.5) - uc * F(dt / self.dx), 0, self.nx - 1.001)
        fj = np.clip(self.Y / F(self.dx) - F(0.5) - vc * F(dt / self.dx), 0, self.ny - 1.001)
        i, j = fi.astype(np.int32), fj.astype(np.int32)
        a, b = fi - i, fj - j
        return j * self.nx + i, a, b

    def _read(self, A, bk):
        k, a, b = bk
        nx = self.nx
        if A.ndim == 3:
            a, b, A = a[..., None], b[..., None], A.reshape(-1, A.shape[2])
        else:
            A = A.reshape(-1)
        return (A[k] * (1 - a) + A[k + 1] * a) * (1 - b) + (A[k + nx] * (1 - a) + A[k + nx + 1] * a) * b

    def _surface(self, uc, vc, dt):
        """Foam made where the water breaks (it runs together, or a step stands in it), carried along, fading."""
        bk = self._back(uc, vc, dt)
        h = self.h
        s = h + self.B
        dx = F(self.dx)
        div = (self.u[:, 1:] - self.u[:, :-1] + self.v[1:] - self.v[:-1]) / dx
        sp = np.sqrt(uc * uc + vc * vc)
        wet = h > 0.01
        gx = np.zeros_like(h)
        gy = np.zeros_like(h)
        gx[:, 1:-1] = (s[:, 2:] - s[:, :-2]) / (2 * dx)
        gy[1:-1] = (s[2:] - s[:-2]) / (2 * dx)
        up = -(gx * uc + gy * vc)                                   # > 0: the water runs up a step (a jump)
        jump = np.clip(np.clip(-div, 0, None) * sp * F(JA) - F(JB), 0, 1) + np.clip(-up * F(JC) - F(JD), 0, 1)
        near = self.Tw > 0.02
        # only where the thing changed the water: the app's river by itself makes no foam
        du = uc - F(0.5) * (self.u0[:, 1:] + self.u0[:, :-1])
        dv = vc - F(0.5) * (self.v0[1:] + self.v0[:-1])
        stir = np.clip(np.sqrt(du * du + dv * dv) * F(2) - F(0.4), 0, 1)
        jump = np.where(wet & ~near, jump * stir, 0)
        f = self._read(self.foam, bk) * F(FADE ** dt)
        self.foam = np.clip(f + jump * (1 - f) * F(dt * JE), 0, 1) * (1 - self.ring)
        # the pattern's drift: two phases of 1.4 s, half a turn apart, each starts again when it shows nothing
        for p in (0, 1):
            ph0 = (self.t / PHASE + 0.5 * p) % 1.0
            ph1 = ((self.t + dt) / PHASE + 0.5 * p) % 1.0
            c = np.zeros_like(self.c[p]) if ph1 < ph0 else self._read(self.c[p], bk)
            c[..., 0] += uc * F(dt)
            c[..., 1] += vc * F(dt)
            self.c[p] = c
        ph = ((self.t + dt) / PHASE) % 1.0
        self.mix = 1 - abs(2 * ph - 1)                              # the first phase's share

    # ------------------------------------------------------------------------------------------ what is drawn

    def surface(self):
        """The water's height per cell as drawn: the app's own surface at the border."""
        wet = self.h > F(0.004)
        s = self.h + self.B
        s = np.where(self.Tw > 0, np.minimum(s, self.s0 + F(1.0)), s)
        d = s - self.app
        if self.waves is not None:
            d = d + self.waves.z * (self.h > 0.02)
        thin = (self.h0 > 0) & (self.h0 <= F(0.006)) & (self.h < F(0.01))         # the app's own rim of water on the bank
        d = np.where(thin, np.minimum(self.h - self.h0, 0), d)
        d = np.where(wet | thin, d, np.minimum(self.B - F(0.02) - self.app, 0))      # dry ground: the water lies under it
        return self.app + d * self.show

    def volume(self):
        return float(self.h.sum(dtype=np.float64)) * self.dx ** 2

    # ------------------------------------------------------------------------------------------ keep / put back

    KEEP = ("h", "u", "v", "T", "Tw", "B", "foam")

    def state(self):
        d = {k: getattr(self, k).copy() for k in self.KEEP}
        d["c"] = [c.copy() for c in self.c]
        d["t"], d["border"] = self.t, self.border
        d["mix"] = getattr(self, "mix", 1.0)
        if self.waves is not None:
            d["w"] = (self.waves.z.copy(), self.waves.p.copy())
        d["drops"] = self.drops.state()
        return d

    def put(self, d):
        for k in self.KEEP:
            setattr(self, k, d[k].copy())
        self.c = [c.copy() for c in d["c"]]
        self.t, self.border, self.mix = d["t"], d["border"], d["mix"]
        if self.waves is not None:
            self.waves.z, self.waves.p = d["w"][0].copy(), d["w"][1].copy()
        self.drops.put(d["drops"])


class Waves:
    """Small waves with water's true speed for every wave length (deep or shallow), one FFT pair per frame."""

    def __init__(self, patch):
        p = self.p_ = patch
        ny, nx, dx = p.ny, p.nx, p.dx
        wet = p.h0 > 0.05
        self.H = float(np.median(p.h0[wet])) if wet.any() else 0.5
        kx = 2 * np.pi * np.fft.rfftfreq(nx, dx)
        ky = 2 * np.pi * np.fft.fftfreq(ny, dx)
        KX, KY = np.meshgrid(kx, ky)
        K = np.hypot(KX, KY)
        self.KX, self.KY = KX.astype(F), KY.astype(F)
        g = K * np.tanh(np.minimum(K * self.H, 50))
        w = np.sqrt((G + 7.3e-5 * K * K) * g)                       # gravity + the skin of the water
        dt = 1.0 / p.fps
        self.cos = np.cos(w * dt).astype(F)
        self.sin = np.sin(w * dt).astype(F)
        with np.errstate(divide="ignore", invalid="ignore"):
            self.g_w = np.where(w > 0, g / w, dt).astype(F)          # z += g/w sin p
            self.w_g = np.where(g > 0, w / g, 0).astype(F)
        kh = np.maximum(K * self.H, 1e-6)
        kmax = np.pi / dx
        hp = 1 - np.tanh(kh) / kh                                    # what the flow layer cannot do
        self.src = (hp * np.exp(-(K / (0.45 * kmax)) ** 4)).astype(F)
        self.damp = np.exp(-dt * (0.10 + 2.5 * (K / kmax) ** 2)).astype(F)
        self.z = np.zeros((ny, nx), F)
        self.p = np.zeros((ny, nx), F)
        self.keep = np.clip(p.edge / F(0.1 * min(nx, ny)), 0, 1) ** F(0.25)
        self.gain = 0.6

    def frame(self, T0, T1, uc, vc, dt):
        p = self.p_
        nx, dx = p.nx, F(p.dx)
        wet = p.h0 > 0.05
        U, V = (float(p.uc[wet].mean()), float(p.vc[wet].mean())) if wet.any() else (0.0, 0.0)
        any_ = T1.any() or T0.any()
        if not any_ and max(abs(float(self.z.max())), abs(float(self.z.min()))) < 1e-5:
            self.z[:] = 0
            self.p[:] = 0
            return
        zh = np.fft.rfft2(self.z)
        ph = np.fft.rfft2(self.p)
        if any_:
            cap = np.maximum(p.s0 - p.b0, 0)
            A, B = np.minimum(T0, cap), np.minimum(T1, cap)
            S = (B - A)
            M = F(0.5) * (A + B)
            gx = np.zeros_like(M)
            gy = np.zeros_like(M)
            gx[:, 1:-1] = (M[:, 2:] - M[:, :-2]) / (2 * dx)
            gy[1:-1] = (M[2:] - M[:-2]) / (2 * dx)
            S = S + F(dt) * (F(U) * gx + F(V) * gy)
            S = np.clip(S, -0.05, 0.05)
            zh = zh + np.fft.rfft2(S * F(self.gain)) * self.src
        ph = ph.astype(np.complex64)
        zh = zh.astype(np.complex64)
        z2 = zh * self.cos + ph * self.g_w * self.sin
        p2 = ph * self.cos - zh * self.w_g * self.sin
        k = np.exp(-1j * dt * (self.KX * U + self.KY * V)).astype(np.complex64) * self.damp     # carried by the river, exactly
        z = np.fft.irfft2(z2 * k, s=self.z.shape).astype(F)
        q = np.fft.irfft2(p2 * k, s=self.z.shape).astype(F)
        m = self.keep * np.where((p.h > 0.02) & wet, F(1), F(0.5))
        self.z, self.p = z * m, q * m


class Drops:
    """Spray: points thrown off where a thing hits the water; their water comes from the cells and goes back."""

    MAX = 6000

    def __init__(self, patch, seed):
        self.p_ = patch
        self.seed = seed
        self.x = np.zeros((0, 3), F)
        self.w = np.zeros((0, 3), F)
        self.r = np.zeros(0, F)
        self.lost = 0.0

    def state(self):
        return self.x.copy(), self.w.copy(), self.r.copy(), self.lost

    def put(self, d):
        self.x, self.w, self.r, self.lost = d[0].copy(), d[1].copy(), d[2].copy(), d[3]

    def volume(self):
        return float((4 / 3 * np.pi * self.r.astype(np.float64) ** 3).sum())

    def frame(self, uc, vc, dt):
        p = self.p_
        rng = np.random.default_rng((self.seed, int(round(p.t * p.fps))))     # the same picture gives the same drops
        if len(self.r):
            drag = np.exp(-dt * 0.35 * 0.0012 / self.r * np.linalg.norm(self.w, axis=1))[:, None]
            self.w *= drag.astype(F)
            self.w[:, 2] -= F(G * dt)
            self.x += self.w * F(dt)
        new = []
        for b, cells, vel, M in getattr(p, "marks", ()):
            rel = np.stack([vel[0] - uc, vel[1] - vc], -1)
            e = np.zeros_like(cells)                                  # wet cells beside the thing
            e[1:] |= cells[:-1]
            e[:-1] |= cells[1:]
            e[:, 1:] |= cells[:, :-1]
            e[:, :-1] |= cells[:, 1:]
            e &= ~cells & (p.h > 0.03) & (p.ring == 0)
            j, i = np.nonzero(e)
            if not len(j):
                continue
            c = np.argwhere(cells).mean(0)
            out = np.stack([i - c[1], j - c[0]], -1).astype(F)
            out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
            rv = rel[j, i]
            speed = np.linalg.norm(rv, axis=1)
            hit = np.clip((rv * out).sum(1), 0, None)                 # how fast the thing comes at this water
            side = speed * 0.35
            power = np.clip(hit + 0.4 * side - 1.0, 0, None)
            want = power ** 2 * F(p.dx * dt * (900 if b.wheel else 500))
            n = rng.poisson(np.minimum(want, 40))
            n = np.minimum(n, 40)
            if not n.sum():
                continue
            k = np.repeat(np.arange(len(j)), n)
            m = len(k)
            r = (0.0018 + 0.0045 * rng.random(m) ** 3).astype(F)
            up = (0.25 + 0.75 * rng.random(m)) * np.sqrt(speed[k]) * np.minimum(speed[k], 6) ** 0.5
            w = np.zeros((m, 3), F)
            fan = (0.3 + 0.7 * rng.random(m)) * speed[k] * 0.75
            w[:, 0] = vel[0] * 0.45 + out[k, 0] * fan + rng.normal(0, 0.25, m)
            w[:, 1] = vel[1] * 0.45 + out[k, 1] * fan + rng.normal(0, 0.25, m)
            w[:, 2] = up
            s = (p.h + p.B)[j[k], i[k]]
            x = np.stack([p.x0 + (i[k] + rng.random(m)) * p.dx, p.y0 + (j[k] + rng.random(m)) * p.dx, s + 0.01], -1)
            new.append((x.astype(F), w, r, j[k] * p.nx + i[k]))
        for x, w, r, cell in new:
            room = self.MAX - len(self.r)
            if room <= 0:
                break
            x, w, r, cell = x[:room], w[:room], r[:room], cell[:room]
            vol = (4 / 3 * np.pi * r.astype(np.float64) ** 3) / p.dx ** 2
            take = np.bincount(cell, vol, p.nx * p.ny).reshape(p.ny, p.nx)
            p.h = np.maximum(p.h.astype(np.float64) - take, 0).astype(F)
            self.x, self.w, self.r = np.concatenate([self.x, x]), np.concatenate([self.w, w]), np.concatenate([self.r, r])
        if len(self.r):
            i = np.floor((self.x[:, 0] - p.x0) / p.dx).astype(int)
            j = np.floor((self.x[:, 1] - p.y0) / p.dx).astype(int)
            inn = (i >= 0) & (j >= 0) & (i < p.nx) & (j < p.ny)
            ii, jj = np.clip(i, 0, p.nx - 1), np.clip(j, 0, p.ny - 1)
            down = (self.w[:, 2] < 0) & (self.x[:, 2] <= (p.h + p.B)[jj, ii])
            back = down & inn
            vol = 4 / 3 * np.pi * self.r.astype(np.float64) ** 3
            if back.any():
                add = np.bincount(jj[back] * p.nx + ii[back], vol[back] / p.dx ** 2, p.nx * p.ny).reshape(p.ny, p.nx)
                p.h = (p.h + add).astype(F)
                p.foam = np.clip(p.foam + (add > 0) * F(0.04), 0, 1)
            gone = down | (self.x[:, 2] < float(p.b0.min()) - 2)
            self.lost += float(vol[gone & ~back].sum())
            keep = ~gone
            self.x, self.w, self.r = self.x[keep], self.w[keep], self.r[keep]


def psi_of(n, width, discharge):
    """The stream function (m3/s) of a river with its water spread as n across it (left +): a natural profile."""
    a = np.clip(2 * n / (width * 0.97), -1, 1)
    t = np.linspace(-1, 1, 2001)
    f = (1 - t * t) ** (5 / 3)
    c = np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(t))])
    return np.interp(a, t, c / c[-1]) * discharge
