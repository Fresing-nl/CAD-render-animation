"""Things that float (task 0840a; study 0597 D): containers, buoys, pallets, parts. No Blender, NumPy, all bodies at once.

How to use it: ``tasks/0840/FLOAT-API.md``. In short: ``Bodies([spec, …])`` -> ``Sea(sea.drawn(spec), wind=…)`` ->
``sim = Sim(bodies, sea)`` -> ``state = sim.start(xy)`` -> ``sim.run(state, frames, fps)`` = every body's place and
rotation per frame. SI units, the sea's own coordinates (z = 0 is the still water).

**The water** is ``core/sea.Drawn``'s: the height as drawn (crest push undone), and under it each wave's speed and
acceleration at the depth, also in shallow water and with a current. A wave shorter than a cell averages out over it.

**A body** is a box cut into a few cells. Where the water's surface cuts a cell is worked out in **closed form** (a box
cut by a plane, ``cut``): volume and middle of the wet part, whatever way up it lies. The water's push on a cell is then

    rho V (g up + the water's acceleration there)

which is the pressure over the wet surface summed up by Gauss. A tilted box in still water gets no sideways push at all
from this, however few cells it has.

**Why the study's container drifted too fast** (0.28 m/s with no wind or current). It summed the pressure over 54
rectangles of the box's skin and guessed how much of a rectangle at the waterline is wet. Its false push fell from 100
to 46 to 27 N with 3, 6 and 12 rectangles a side (3.96 s wave, 0.12 m), and with 12 a side and all damping off it was
0: the rough cut was the fault, not the waves. What is left here is real: a body that takes power P out of a wave of
speed c is pushed with P / c (``watch``, tests).

**Why the pallet drifted too slowly.** A small thing drifts as the water does (Stokes). Half of that comes from the
speed falling with depth, which is lost when the depth is counted from the wavy surface; the other half is taken away
by the crest push of the drawn sea. ``Sea.drift`` is exactly what is missing, in closed form; the drag and the damping
work relative to the water *with* it.

**What keeps the drift honest.** A force that brakes a body against the water's own motion also takes the wave's
momentum, not only its energy: the heave damping pushes square to the surface, the roll and pitch damping and the added
mass lean with the water's change from place to place (``Sea.along``), and a time step is half a drift, the push, half a
drift. Leave one out and the mean push no longer equals P / c.

**Where the numbers come from:** added mass = half of a flat plate's (pi/4 rho s^2 l, Pabst's factor for short plates);
heave damping = the waves the body makes (Haskind, at its own heave period); roll and pitch: 3 % of critical + eddies
at the sharp edges, ``EDDY`` set so that a 20 ft container of 10 t cargo rolls within +-11 degrees 95 % of the time at
Beaufort 4 (owner's pick, 0597). Ours: that 3 %, the slow brake ``SKIN`` per m^2 of wet skin (for the container as strong
as the study's), Cd 1, the floor's friction, the line's stretch.

**The ground and lines** are held after every step (``Sim._held``): no corner goes into the ground, with friction, and a
line pulls back; worked out together, so a thin plate lies flat on the ground and not in it.

The same input gives the same film, bit for bit, and a body moves the same alone or among others.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import sea as sea_core

G = 9.81
RHO = 1025.0             # sea water, kg/m^3
RHO_AIR = 1.225
STEP = 1.0 / 60.0        # s: the longest time step
SKIN = 10.7              # N per m^2 of wet skin per m/s: the slow brake on a slide through the water (ours: the study's
                         # 60 s for the loaded container; so a thin pallet has 3 s, a deep barge minutes)
ZETA = 0.03              # roll / pitch: share of critical, the waves it makes (ours)
EDDY = 3.0               # roll / pitch: eddies at the sharp edges (calibrated, see above)
CELL = 1.3               # m: a cell is at most this long, unless the body is longer than CELLS_MAX of them
CELLS_MAX = 8
SIZES = (0.05, 400.0)    # m: a side of a body
V_MAX = 40.0             # m/s: guard
W_MAX = 8.0              # rad/s: guard
DEEP = 350.0             # so many wave numbers down there is nothing left (and no number runs out of room)
FRICTION = 0.5           # on the floor
ROUNDS = 8               # corners on the floor: rounds of the solver (it starts from the step before)
REST = 0.01              # m/s: slower than this, and held by the ground, it lies still
LIFT_OUT = 1.0           # m/s: at most this fast out of ground it is found inside
TIE_HZ = 2.0             # a line's stretch: 6 cm at most under a float it holds down
HAUL = 2.0               # m/s: a body beyond its line's length is hauled in at most this fast


# ---- the box cut by the water's surface ---------------------------------------------------------------------------

def cut(q, d):
    """A box with half sides 1 cut by a plane. ``q`` (M, 3): how much the box rises along each of its axes from its
    middle to its face; ``d`` (M,): the plane's height over the middle. Returns the share below the plane (M,) and
    the first moments of that part (M, 3), in half sides (moment / share = its middle). Exact, up to a softening of
    1 % of the height at the edges."""
    a = np.abs(q)
    top = np.maximum(a.max(-1), 1e-12)
    low = 0.01 * top
    A, B, C = (np.maximum(a[:, i], low) / top for i in range(3))
    s = A + B + C
    # the part below the plane or the part above it: the smaller one, for the last digits
    d = d / top
    over = d > 0.0
    e = np.clip(np.where(over, -d, d), -s, 0.0)
    share = np.zeros(len(e))
    mom = np.zeros((len(e), 3))
    side = (A, B, C)
    for i in range(3):
        X, Y, Z = side[i], side[(i + 1) % 3], side[(i + 2) % 3]
        m = np.zeros(len(e))
        for sy in (1.0, -1.0):
            for sz in (1.0, -1.0):
                b = e + sy * Y + sz * Z
                hi, lo = np.maximum(b + X, 0.0), np.maximum(b - X, 0.0)
                h3, l3 = hi * hi * hi, lo * lo * lo
                m += sy * sz * ((h3 * hi - l3 * lo) / (12.0 * X * X) - (h3 + l3) / (3.0 * X))
                if i == 0:
                    share += sy * sz * (h3 - l3)
        # an axis lying (nearly) level has a moment in proportion to its rise
        mom[:, i] = m / (16.0 * Y * Z) * (q[:, i] / top) / X
    share = np.clip(share / (48.0 * A * B * C), 0.0, 1.0)
    # below the middle: the moment of the wet part; above it the whole box has none, so it is minus the dry part's,
    # and the dry part is the wet part mirrored: the same moment
    return np.where(over, 1.0 - share, share), mom


# ---- bodies --------------------------------------------------------------------------------------------------------

def _plate(s, l):
    """Half the added mass (per kg/m^3) of a flat plate s x l moving square to itself (Pabst's factor)."""
    s, l = np.minimum(s, l), np.maximum(s, l)
    r = l / np.maximum(s, 1e-12)
    return math.pi / 8.0 * s * s * l * (r / np.sqrt(1.0 + r * r)) * (1.0 - 0.425 * r / (1.0 + r * r))


def _numbers(name, what, v, n):
    try:
        a = np.array(v, float).reshape(-1)
    except (TypeError, ValueError):
        a = np.array([math.nan])
    if len(a) != n or not np.isfinite(a).all():
        raise ValueError("%s: %s must be %s" % (name, what, "a number" if n == 1 else "%d numbers" % n))
    return a


class Bodies:
    """What floats. Each spec is a dict:

    ``size`` (x, y, z) m of its box · ``mass`` kg – needed. ``name`` · ``cg`` (x, y, z) m: the centre of gravity from
    the box's middle · ``volume`` m^3 that keeps the water out (default: the whole box; a cylinder's is less) ·
    ``inertia`` (x, y, z) kg m^2 about the centre of gravity (default: an even box) · ``cd`` / ``cd_air`` drag in water
    / wind (1) · ``eddy`` (``EDDY``) · ``tie`` {"point": (x, y, z), "length": m, "at": (x, y, z) from the box's
    middle}: a line to a fixed point.
    """

    def __init__(self, specs):
        self.specs = []
        for i, s in enumerate(specs):
            if not isinstance(s, dict):
                raise ValueError("Body %d: it needs a size and a weight" % (i + 1))
            s = dict(s)
            if s.get("tie") is not None:
                if not isinstance(s["tie"], dict):
                    raise ValueError("%s: its line needs a point and a length" % (s.get("name") or "Body %d" % (i + 1)))
                s["tie"] = dict(s["tie"])
            self.specs.append(s)
        n = len(self.specs)
        self.names = [str(s.get("name") or "Body %d" % (i + 1)) for i, s in enumerate(self.specs)]
        self.size, self.cg, self.inertia = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros((n, 3))
        self.mass, self.volume, self.cd, self.cd_air, self.eddy = (np.zeros(n) for _ in range(5))
        self.tied = np.zeros(n, bool)
        self.tie_point, self.tie_at, self.tie_length = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros(n)
        cells, faces, count = [], [], np.zeros((n, 3), int)
        for i, (s, name) in enumerate(zip(self.specs, self.names)):
            size = _numbers(name, "its size", s.get("size"), 3)
            if size.min() < SIZES[0] or size.max() > SIZES[1]:
                raise ValueError("%s: a side must be between %g and %g m" % (name, *SIZES))
            m = _numbers(name, "its weight", s.get("mass"), 1)[0]
            box = float(size.prod())
            vol = _numbers(name, "its volume", box if s.get("volume") is None else s["volume"], 1)[0]
            if m <= 0.0:
                raise ValueError("%s: its weight must be more than 0" % name)
            if not 0.0 < vol <= box * 1.000001:
                raise ValueError("%s: its volume must be more than 0 and fit in its box" % name)
            self.size[i], self.mass[i], self.volume[i] = size, m, vol
            self.cg[i] = _numbers(name, "its centre of gravity", s.get("cg", (0.0, 0.0, 0.0)), 3)
            if (np.abs(self.cg[i]) > size / 2.0).any():
                raise ValueError("%s: its centre of gravity must lie inside its box" % name)
            sq = size * size
            even = m / 12.0 * (sq.sum() - sq)
            self.inertia[i] = _numbers(name, "its inertia", even if s.get("inertia") is None else s["inertia"], 3)
            if self.inertia[i].min() <= 0.0:
                raise ValueError("%s: its inertia must be more than 0" % name)
            for key in ("cd", "cd_air", "eddy"):
                v = _numbers(name, key, s.get(key, EDDY if key == "eddy" else 1.0), 1)[0]
                if v < 0.0:
                    raise ValueError("%s: %s cannot be less than 0" % (name, key))
                getattr(self, key)[i] = v
            if s.get("tie") is not None:
                tie = s["tie"]
                self.tied[i] = True
                self.tie_point[i] = _numbers(name, "the point its line is tied to", tie.get("point"), 3)
                self.tie_at[i] = _numbers(name, "its line's place on it", tie.get("at", (0.0, 0.0, 0.0)), 3) - self.cg[i]
                self.tie_length[i] = _numbers(name, "its line's length", tie.get("length"), 1)[0]
                if (np.abs(self.tie_at[i] + self.cg[i]) > size / 2.0 * 1.001).any():
                    raise ValueError("%s: its line's place must be on its box" % name)
                if self.tie_length[i] < 0.0:
                    raise ValueError("%s: its line's length cannot be less than 0" % name)
            # the cells, and the cells' faces on the box's skin
            long = size.max()
            c = min(max(CELL, long / CELLS_MAX), long / 1.999)
            nc = np.clip(np.ceil(size / c - 1e-9).astype(int), 1, CELLS_MAX)
            count[i] = nc
            half = size / 2.0 / nc
            first = len(cells)
            for a in np.ndindex(*nc):
                mid = (2.0 * np.array(a) + 1.0) * half - size / 2.0
                at = first + int(np.ravel_multi_index(a, nc))
                cells.append((i, *(mid - self.cg[i]), *half, vol / nc.prod()))
                for ax in range(3):
                    area = 4.0 * half.prod() / half[ax]
                    for sign, edge in ((-1.0, 0), (1.0, nc[ax] - 1)):
                        if a[ax] == edge:
                            p = mid.copy()
                            p[ax] += sign * half[ax]
                            faces.append((at, ax, sign, *(p - self.cg[i]), area, box / size[ax]))
        cells = np.array(cells, float).reshape(-1, 8)
        faces = np.array(faces, float).reshape(-1, 8)
        self.own = cells[:, 0].astype(int)
        self.mid, self.half, self.cell_volume = cells[:, 1:4], cells[:, 4:7], cells[:, 7]
        self.starts = np.searchsorted(self.own, np.arange(n))
        self.f_cell, self.f_axis, self.f_sign = faces[:, 0].astype(int), faces[:, 1].astype(int), faces[:, 2]
        self.f_mid, self.f_area, self.f_whole = faces[:, 3:6], faces[:, 6], faces[:, 7]
        self.f_own = self.own[self.f_cell] if n else self.f_cell
        self.f_starts = np.searchsorted(self.f_own, np.arange(n))
        self.cell_wide = (self.size / np.maximum(count, 1)) if n else self.size      # (N, 3) m

    def __len__(self):
        return len(self.names)

    def take(self, index) -> "Bodies":
        return Bodies([dict(self.specs[i], name=self.names[i]) for i in _index(index)])


def _index(index):
    """Numbers of bodies from numbers or a yes / no per body."""
    i = np.atleast_1d(np.asarray(index))
    return np.flatnonzero(i) if i.dtype == bool else i.astype(int)


def _sum(values, starts):
    """Per-body sums of a contiguous list (P,) or (P, k)."""
    if not len(starts):
        return np.zeros((0,) + values.shape[1:])
    return np.add.reduceat(values, starts, axis=0)


def _cross(a, b):
    return np.stack([a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1], a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2],
                     a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]], -1)


def _out(R, v):
    """Body -> world, row by row (no BLAS: the same rounding for any number of bodies)."""
    return R[:, :, 0] * v[:, 0, None] + R[:, :, 1] * v[:, 1, None] + R[:, :, 2] * v[:, 2, None]


def _in(R, v):
    """World -> body."""
    return R[:, 0, :] * v[:, 0, None] + R[:, 1, :] * v[:, 1, None] + R[:, 2, :] * v[:, 2, None]


def _turned(R, w):
    """R turned by the rotation vector ``w`` (body frame, rad), kept square."""
    ang = np.sqrt((w * w).sum(-1))
    k = w / np.where(ang > 1e-12, ang, 1.0)[:, None]
    s, c = np.sin(ang)[:, None], (1.0 - np.cos(ang))[:, None]
    cols = []
    for i in range(3):
        e = np.zeros_like(w)
        e[:, i] = 1.0
        ke = _cross(k, e)
        cols.append(_out(R, e + s * ke + c * _cross(k, ke)))
    x = cols[0] / np.sqrt((cols[0] ** 2).sum(-1))[:, None]
    y = cols[1] - (cols[1] * x).sum(-1)[:, None] * x
    y = y / np.sqrt((y * y).sum(-1))[:, None]
    return np.stack([x, y, _cross(x, y)], -1)


def rotation(roll=0.0, pitch=0.0, yaw=0.0):
    """Rotation matrices (…, 3, 3) of Blender's XYZ Euler angles (rad)."""
    roll, pitch, yaw = np.broadcast_arrays(*(np.asarray(v, float) for v in (roll, pitch, yaw)))
    cr, sr, cp, sp, cy, sy = (np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch), np.cos(yaw), np.sin(yaw))
    rows = ((cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr),
            (sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr), (-sp, cp * sr, cp * cr))
    return np.stack([np.stack(r, -1) for r in rows], -2)


def euler(R):
    """(roll, pitch, yaw) rad of rotation matrices: Blender's XYZ Euler."""
    return (np.arctan2(R[..., 2, 1], R[..., 2, 2]), -np.arcsin(np.clip(R[..., 2, 0], -1.0, 1.0)),
            np.arctan2(R[..., 1, 0], R[..., 0, 0]))


# ---- lying in still water ------------------------------------------------------------------------------------------

@dataclass
class Lying:
    """How each body lies in still water (arrays, one per body)."""
    R: np.ndarray            # (N, 3, 3)
    z: np.ndarray            # the centre of gravity over the water, m
    sinks: np.ndarray        # heavier than the water it can push away
    wet: np.ndarray          # share of its volume under water
    draught: np.ndarray      # m: its lowest point under the water
    freeboard: np.ndarray    # m: its highest point over the water
    tilt: np.ndarray         # rad: how far it turned from the way it was put in


def lying(b: Bodies, R=None, rho: float = RHO) -> Lying:
    """How each body comes to lie in still water when put in as ``R`` (N, 3, 3) (default: upright). A body that
    cannot stay that way up turns over. One that sinks keeps ``R``, just under the surface."""
    n = len(b)
    R0 = np.broadcast_to(np.eye(3), (n, 3, 3)).copy() if R is None else np.array(R, float).reshape(n, 3, 3)
    half = b.size / 2.0
    share = b.mass / (rho * b.volume)
    sinks = share > 1.0
    want = np.minimum(share, 1.0)

    def level(R, i, rounds=48):
        """Bodies ``i``: the water's height over the box's middle for the right wet share, and the wet part's middle
        (body axes, from the centre of gravity)."""
        q = R[:, 2, :] * half[i]
        reach = np.abs(q).sum(-1)
        lo, hi = -reach, reach.copy()
        for _ in range(rounds):
            d = (lo + hi) / 2.0
            deep = cut(q, d)[0] > want[i]
            hi, lo = np.where(deep, d, hi), np.where(deep, lo, d)
        d = np.where(want[i] >= 1.0, reach, (lo + hi) / 2.0)
        f, m = cut(q, d)
        return d, half[i] * m / np.maximum(f, 1e-12)[:, None] - b.cg[i]

    # each body by itself: turned until it no longer wants to turn
    i = np.flatnonzero(~sinks)
    R1, tilt = R0.copy(), np.zeros(n)
    R1[i] = _turned(R0[i], np.broadcast_to([0.02, 0.013, 0.0], (len(i), 3)))
    long, T = b.size.max(-1), want * half.min(-1) * 2.0
    # a stiffness no softer than any of its axes has: the steps never overshoot
    gain = np.repeat((1.0 / (long * long / (12.0 * np.maximum(T, 1e-9)) + long))[:, None], 3, axis=1)
    last = np.zeros((n, 3))
    for _ in range(600):
        if not len(i):
            break
        _, c = level(R1[i], i, 30)
        turn = _cross(c, R1[i, 2, :])
        # an axis that keeps turning the same way takes longer steps, one that swings shorter ones
        gain[i] = np.where(turn * last[i] >= 0.0, gain[i] * 1.3, gain[i] * 0.4)
        last[i] = turn
        go = np.abs(turn).max(-1) >= 1e-7 * long[i]
        i, turn = i[go], turn[go]
        R1[i] = _turned(R1[i], np.clip(turn * gain[i], -0.15, 0.15))
    if n:
        moved = np.arccos(np.clip((R1[:, 2, :] * R0[:, 2, :]).sum(-1), -1.0, 1.0))
        stays = (moved < 2e-3) | sinks                        # it came back: exactly as it was put in
        R1 = np.where(stays[:, None, None], R0, R1)
        tilt = np.where(stays, 0.0, moved)
    d, _ = level(R1, np.arange(n))
    z = -d + _out(R1, b.cg)[:, 2]                             # the water is d over the box's middle
    reach = np.abs(R1[:, 2, :] * half).sum(-1)
    return Lying(R1, z, sinks, want, d + reach, reach - d, tilt)


# ---- the water -----------------------------------------------------------------------------------------------------

class Sea:
    """The water, wind and floor the bodies feel. ``drawn``: a ``core/sea.Drawn`` (None: still water). ``wind`` (x, y)
    m/s. ``floor``: the height of the ground (z, m) as a number or ``fn(x, y) -> z``; default the sea's own depth, or
    none in deep water; not a number = no ground there. ``more``: other waves (a passing ship's), each ``fn(x, y, t) ->
    (height, vx, vy, k)``: at the surface the height (m) and the water's level speed (m/s, without the current), and how
    fast it fades with depth (exp(-k z), rad/m), all arrays or numbers; x, y, t of the scene, also in a current. One that says
    ``fn.many = True`` is given a time per place and gives arrays: six times quicker."""

    def __init__(self, drawn=None, wind=(0.0, 0.0), floor=None, more=(), rho: float = RHO):
        drawn = sea_core.as_drawn(()) if drawn is None else drawn
        rows = [r for r in drawn.rows if r[0] != 0.0]
        a = np.array([tuple(r[:5]) for r in rows], float).reshape(-1, 5)
        self.amp, dx, dy, self.k, self.phase = a.T
        self.lam, self.depth = float(drawn.lam), max(float(drawn.depth or 0.0), 0.0)
        self.current = np.array(drawn.current, float)
        self.omega = np.array([sea_core.row_omega(r) for r in rows], float)
        self.omega_w = self.omega - self.k * (dx * self.current[0] + dy * self.current[1])      # in the water
        self.wind = _numbers("The sea", "its wind", wind, 2)
        self.floor = floor if floor is not None else (-self.depth if self.depth > 0.0 else None)
        self.more, self.rho = tuple(more), float(rho)
        if not np.isfinite(np.concatenate([self.wind, self.current, a.ravel()])).all():
            raise ValueError("The sea, its current or the wind holds something that is not a number")
        self.e2 = np.exp(-2.0 * np.minimum(self.k * self.depth, DEEP)) if self.depth else np.zeros_like(self.k)
        inv = 1.0 / (1.0 - self.e2)
        ak, aw = self.amp * self.k, self.amp * self.omega_w * inv
        self.kx, self.ky, self.px, self.py = self.k * dx, self.k * dy, self.amp * dx, self.amp * dy
        self.sx, self.sy = ak * dx, ak * dy
        self.jxx, self.jxy, self.jyy = -ak * dx * dx, -ak * dx * dy, -ak * dy * dy
        self.cu, self.cv, self.cw = aw * dx, aw * dy, -aw
        self.au, self.av, self.aw = -aw * self.omega_w * dx, -aw * self.omega_w * dy, -aw * self.omega_w
        s = 0.5 * self.amp ** 2 * self.omega_w * self.k
        self.stx, self.sty = s * dx, s * dy

    def soften(self, wide):
        """(N, rows): what is left of each wave averaged over a cell ``wide`` (N, 2) m."""
        return np.exp(-np.multiply.outer((wide * wide).sum(-1), self.k * self.k) / 48.0)

    def _phase(self, x0, y0, t):
        p = np.multiply.outer(x0, self.kx)
        p += np.multiply.outer(y0, self.ky)
        p += self.phase - self.omega * t
        return p

    def rest(self, x, y, t, steps: int = 4, start=None):
        """The rest points of drawn points: the crest push undone (``Drawn.rest``)."""
        x0, y0 = (x, y) if start is None else start
        if not self.lam or not len(self.amp):
            return x, y
        lam = self.lam
        for _ in range(steps):
            p = self._phase(x0, y0, t)
            cs = np.cos(p)
            sn = np.sin(p, out=p)
            rx = x0 + lam * np.einsum("pr,r->p", cs, self.px) - x
            ry = y0 + lam * np.einsum("pr,r->p", cs, self.py) - y
            a = 1.0 + lam * np.einsum("pr,r->p", sn, self.jxx)
            b = lam * np.einsum("pr,r->p", sn, self.jxy)
            d = 1.0 + lam * np.einsum("pr,r->p", sn, self.jyy)
            det = a * d - b * b
            x0 = x0 - (d * rx - b * ry) / det
            y0 = y0 - (a * ry - b * rx) / det
        return x0, y0

    def surface(self, x, y, t, soft=None, start=None, steps: int = 4, wide=None):
        """Height (m) and slope (dh/dx, dh/dy) of the drawn surface at world points (P,), and what ``below`` needs.
        ``soft`` = ``soften(wide)``; ``wide`` (P, 2) m does the same for the waves of ``more``."""
        p = self._phase(*self.rest(x, y, t, steps, start), t)
        sn = np.sin(p)
        cs = np.cos(p, out=p)
        if soft is not None:
            sn *= soft
            cs *= soft
        h = np.einsum("pr,r->p", sn, self.amp)
        hx, hy = np.einsum("pr,r->p", cs, self.sx), np.einsum("pr,r->p", cs, self.sy)
        if self.lam:
            a = 1.0 + self.lam * np.einsum("pr,r->p", sn, self.jxx)
            b = self.lam * np.einsum("pr,r->p", sn, self.jxy)
            d = 1.0 + self.lam * np.einsum("pr,r->p", sn, self.jyy)
            det = a * d - b * b
            hx, hy = (d * hx - b * hy) / det, (a * hy - b * hx) / det
        extra = []
        for fn in self.more:
            m = self._other(fn, x, y, t, wide)
            h, hx, hy = h + m[0], hx + m[1], hy + m[2]
            extra.append(m)
        return h, hx, hy, (sn, cs, extra)

    def _other(self, fn, x, y, t, wide=None, e=0.05, dt=0.02):
        """Another wave at points (P,): height, slope x and y, k, speed (P, 3) and acceleration (P, 3) at the surface,
        and how the level speed changes along x and along y, (P, 2) each – by differences. The change with time is
        taken going along with the current, as the sea's own waves have it (``omega_w``): a drop of water in a current
        passes through the wave (task 0866f); where the water itself runs past the scene (``fn.flow``, m/s: a vessel that
        sails on the spot, task 0840c) with that too. ``wide``: averaged over so many metres, as ``soften`` does by the wave's k."""
        cx, cy = (self.current + getattr(fn, "flow", 0.0)) * dt
        places = [(x, y, t), (x - cx, y - cy, t - dt), (x + cx, y + cy, t + dt), (x + e, y, t), (x - e, y, t), (x, y + e, t),
                  (x, y - e, t)]
        if getattr(fn, "many", False):                    # all in one go: ``t`` an array too
            o, a, b, xp, xm, yp, ym = np.moveaxis(np.reshape(fn(
                np.concatenate([p[0] for p in places]), np.concatenate([p[1] for p in places]),
                np.repeat([p[2] for p in places], len(x))), (4, 7, len(x))), 1, 0)
        else:
            o, a, b, xp, xm, yp, ym = (np.array([np.broadcast_to(np.asarray(v, float), x.shape) for v in fn(*p)])
                                       for p in places)
        by_x, by_y = (xp - xm) / (2.0 * e), (yp - ym) / (2.0 * e)
        by_t = (b - a) / (2.0 * dt)
        k = np.maximum(o[3], 0.0)
        f = 1.0 if wide is None else np.exp(-(wide * wide).sum(-1) * k * k / 48.0)
        return (o[0] * f, by_x[0] * f, by_y[0] * f, k, (np.stack([o[1], o[2], by_t[0]]) * f).T,
                (np.stack([by_t[1], by_t[2], (a[0] + b[0] - 2.0 * o[0]) / (dt * dt)]) * f).T,
                (by_x[1:3] * f).T, (by_y[1:3] * f).T)

    def below(self, under, kept):
        """The water's speed (P, 3) with the current and its acceleration (P, 3) at ``under`` m below the surface."""
        sn, cs, extra = kept
        z = np.maximum(under, 0.0)
        if self.depth:
            z = np.minimum(z, self.depth)
        ez = np.exp(np.maximum(np.multiply.outer(-z, self.k), -DEEP))
        if self.depth:
            em = self.e2 / ez
            level, upright = ez + em, ez - em
        else:
            level = upright = ez
        vel, acc = np.empty((len(z), 3)), np.empty((len(z), 3))
        s, c = sn * level, cs * level
        vel[:, 0] = np.einsum("pr,r->p", s, self.cu) + self.current[0]
        vel[:, 1] = np.einsum("pr,r->p", s, self.cv) + self.current[1]
        acc[:, 0], acc[:, 1] = np.einsum("pr,r->p", c, self.au), np.einsum("pr,r->p", c, self.av)
        s, c = (sn * upright, cs * upright) if self.depth else (s, c)
        vel[:, 2], acc[:, 2] = np.einsum("pr,r->p", c, self.cw), np.einsum("pr,r->p", s, self.aw)
        for m in extra:
            f = np.exp(-m[3] * np.maximum(under, 0.0))[:, None]
            vel += m[4] * f
            acc += m[5] * f
        return vel, acc

    def drift(self, under, soft=None):
        """(P, 2) m/s: the part of the waves' own drift (Stokes) that a body following the drawn water misses, ``under``
        m below the surface. With C = cosh k(z+h) / sinh kh and S = sinh k(z+h) / sinh kh a wave's drift is
        a^2 w k (C^2 + S^2) / 2; the drawn water, read from its rest points at a depth below the wavy surface, gives
        (C^2 - lam C) / 2 of it."""
        z = np.maximum(np.asarray(under, float), 0.0)
        if self.depth:
            z = np.minimum(z, self.depth)
        ez = np.exp(np.maximum(np.multiply.outer(-z, self.k), -DEEP))
        em = self.e2 / ez if self.depth else 0.0
        inv = 1.0 / (1.0 - self.e2)
        f = ((ez - em) * inv) ** 2 + self.lam * (ez + em) * inv
        if soft is not None:
            f = f * soft * soft
        return np.stack([np.einsum("pr,r->p", f, self.stx), np.einsum("pr,r->p", f, self.sty)], -1)

    def along(self, x, y, under, t, soft, start, wide=None):
        """For bodies as a whole, ``under`` m below the surface: what the water carried along adds to its acceleration
        (N, 3), and how its speed changes from place to place, [n, j, i] = d u_j / d x_i – of the water as it is read
        here (from the rest points, at a depth below the wavy surface), seen from the current. And how the water's
        slope and its up-down speed bend, (N, 3) each: d2 / dxx, dxy, dyy."""
        out = self._along(x, y, under, t, soft, start)
        for fn in self.more:
            # (its own waves only; that a ship's waves are carried along by the sea's evens out)
            h, hx, hy, k, v, _, by_x, by_y = self._other(fn, x, y, t, wide)
            f = np.exp(-k * np.maximum(under, 0.0))[:, None]
            # how it bends: -k^2 of itself, along the way it runs (its slope and its level speed both point there, and
            # one is largest where the other is nothing)
            way = np.stack([hx * hx + k / G * v[:, 0] ** 2, hx * hy + k / G * v[:, 0] * v[:, 1],
                            hy * hy + k / G * v[:, 1] ** 2], -1)
            way *= (-k * k / np.maximum(way[:, 0] + way[:, 2], 1e-30))[:, None] * f
            out[2][:] += way * h[:, None]
            out[3][:] += way * v[:, 2:]
            k = k[:, None]
            by_z = k * v * f                                  # no eddies: d w / dx = d u / dz
            gx = np.column_stack([by_x, k * v[:, :1]]) * f - hx[:, None] * by_z
            gy = np.column_stack([by_y, k * v[:, 1:2]]) * f - hy[:, None] * by_z
            u = v * f
            out[0][:] += gx * u[:, :1] + gy * u[:, 1:2] + by_z * (u[:, 2:] - v[:, 2:])
            out[1][:] += np.stack([gx, gy, by_z], -1)
        return out

    def other_drift(self, x, y, under, t, wide=None):
        """What ``drift`` is for the waves of ``more``."""
        d = np.zeros((len(x), 2))
        for fn in self.more:
            _, hx, hy, k, v, *_ = self._other(fn, x, y, t, wide)
            d -= np.stack([hx, hy], -1) * (v[:, 2] * np.exp(-2.0 * k * np.maximum(under, 0.0)))[:, None]
        return d

    def _along(self, x, y, under, t, soft, start):
        n = len(x)
        if not len(self.amp):
            return np.zeros((n, 3)), np.zeros((n, 3, 3)), np.zeros((n, 3)), np.zeros((n, 3))
        x0, y0 = self.rest(x, y, t, 2, start)
        p = self._phase(x0, y0, t)
        sn, cs = np.sin(p) * soft, np.cos(p) * soft
        z = np.maximum(under, 0.0)
        z = np.minimum(z, self.depth) if self.depth else z
        ez = np.exp(np.maximum(np.multiply.outer(-z, self.k), -DEEP))
        em = self.e2 / ez if self.depth else 0.0
        level, upright = ez + em, ez - em
        add = lambda a, c: np.einsum("pr,r->p", a, c)
        cl, su, sl, cu_ = cs * level, sn * upright, sn * level, cs * upright
        u = np.stack([add(sl, self.cu), add(sl, self.cv), add(cu_, self.cw)], -1)
        by_x0 = np.stack([add(cl, self.cu * self.kx), add(cl, self.cv * self.kx), -add(su, self.cw * self.kx)], -1)
        by_y0 = np.stack([add(cl, self.cu * self.ky), add(cl, self.cv * self.ky), -add(su, self.cw * self.ky)], -1)
        by_z = np.stack([add(su, self.cu * self.k), add(su, self.cv * self.k), add(cl, self.cw * self.k)], -1)
        a = 1.0 + self.lam * add(sn, self.jxx)
        b = self.lam * add(sn, self.jxy)
        d = 1.0 + self.lam * add(sn, self.jyy)
        det = a * d - b * b
        inv = lambda f, g: ((d * f - b * g) / det, (a * g - b * f) / det)
        hx0, hy0 = add(cs, self.sx), add(cs, self.sy)
        # the rest point and the depth of a drop of water, as it moves
        mx, my = inv(u[:, 0] - self.lam * add(sn, self.px * self.omega_w),
                     u[:, 1] - self.lam * add(sn, self.py * self.omega_w))
        mz = u[:, 2] + add(cs, self.amp * self.omega_w) - hx0 * mx - hy0 * my
        carried = by_x0 * mx[:, None] + by_y0 * my[:, None] + by_z * mz[:, None]
        hx, hy = inv(hx0, hy0)
        gx, gy = inv(by_x0.T, by_y0.T)
        two = (self.kx * self.kx, self.kx * self.ky, self.ky * self.ky)
        return (carried, np.stack([gx.T - hx[:, None] * by_z, gy.T - hy[:, None] * by_z, by_z], -1),
                np.stack([-add(su, self.amp * q) for q in two], -1), np.stack([-add(cu_, self.cw * q) for q in two], -1))

    def floor_at(self, x, y):
        if self.floor is None:
            return None
        if callable(self.floor):
            return np.asarray(self.floor(x, y), float)
        return np.full(np.shape(x), float(self.floor))


# ---- moving ----------------------------------------------------------------------------------------------------------

@dataclass
class State:
    """Where the bodies are: the centre of gravity, body -> world, speed (world), turn rate (body axes, rad/s)."""
    pos: np.ndarray
    R: np.ndarray
    vel: np.ndarray
    turn: np.ndarray
    water: tuple = field(default=None, repr=False)      # the water that moves along at the last step (added mass)
    touch: np.ndarray = field(default=None, repr=False)  # (N, 8, 3) N s: what the floor gave each corner in that step

    def copy(self) -> "State":
        return State(self.pos.copy(), self.R.copy(), self.vel.copy(), self.turn.copy(),
                     None if self.water is None else tuple(a.copy() for a in self.water),
                     None if self.touch is None else self.touch.copy())

    def take(self, index) -> "State":
        i = _index(index)
        return State(self.pos[i].copy(), self.R[i].copy(), self.vel[i].copy(), self.turn[i].copy(),
                     None if self.water is None else tuple(a[i].copy() for a in self.water),
                     None if self.touch is None else self.touch[i].copy())


def _solve(m, A, f):
    """(m + A) v = f for symmetric A (N, 6: xx yy zz xy xz yz)."""
    a, b, c = A[:, 0] + m, A[:, 1] + m, A[:, 2] + m
    d, e, g = A[:, 3], A[:, 4], A[:, 5]
    i, j, k = b * c - g * g, e * g - d * c, d * g - b * e
    l, n, o = a * c - e * e, d * e - a * g, a * b - d * d
    det = a * i + d * j + e * k
    return np.stack([i * f[:, 0] + j * f[:, 1] + k * f[:, 2], j * f[:, 0] + l * f[:, 1] + n * f[:, 2],
                     k * f[:, 0] + n * f[:, 1] + o * f[:, 2]], -1) / det[:, None]


def _times(A, v):
    return np.stack([A[:, 0] * v[:, 0] + A[:, 3] * v[:, 1] + A[:, 4] * v[:, 2],
                     A[:, 3] * v[:, 0] + A[:, 1] * v[:, 1] + A[:, 5] * v[:, 2],
                     A[:, 4] * v[:, 0] + A[:, 5] * v[:, 1] + A[:, 2] * v[:, 2]], -1)


class Sim:
    """Bodies in a sea. ``start`` puts them in, ``step`` / ``frames`` / ``run`` move them, ``push`` hits one."""

    def __init__(self, bodies: Bodies, sea: Sea):
        self.b, self.sea = bodies, sea
        b, rho, n = bodies, sea.rho, len(bodies)
        self.clamped = 0                                       # how often the guard held a speed back
        wide = np.sort(b.cell_wide, axis=-1)[:, 1:]            # a cell's two longer sides
        self.wide, self.wide_cells, self.wide_whole = wide, wide[b.own], np.sort(b.size, axis=-1)[:, 1:]
        self.soft = sea.soften(wide)
        self.soft_cells = self.soft[b.own]
        self.soft_whole = sea.soften(self.wide_whole)
        self.v_still = np.minimum(b.mass / rho, b.volume)      # the water it pushes away, floating
        self.up_mass = np.zeros((n, 3))                        # added mass moving up, with body axis i upright
        self.up_brake, self.up_k = np.zeros((n, 3)), np.zeros((n, 3))      # N s/m, and those waves' number
        self.turn_mass = np.zeros((n, 3, 3))                   # [i, j]: added inertia about j with i upright
        self.lin, self.quad = np.zeros((2, n, 3, 3)), np.zeros((2, n, 3, 3))      # [0]: axis i up, [1]: down
        th = (np.arange(24) + 0.5) * math.pi / 24.0
        for q in range(n):
            size, m, vol = b.size[q], b.mass[q], b.volume[q]
            thick = vol / size.prod()
            for i in range(3):
                j, k = (i + 1) % 3, (i + 2) % 3
                area = size[j] * size[k] * thick
                T = min(self.v_still[q] / area, size[i])
                ma = rho * float(_plate(size[j], size[k]))
                self.up_mass[q, i] = ma
                stiff = rho * G * area
                w = math.sqrt(stiff / (m + ma))
                kw = w * w / G
                X = stiff * math.exp(-kw * T) * (np.sinc(kw * size[j] / 2.0 * np.cos(th) / math.pi)
                                                 * np.sinc(kw * size[k] / 2.0 * np.sin(th) / math.pi))
                self.up_k[q, i] = kw
                self.up_brake[q, i] = kw * w / (2.0 * rho * G * G) * float((X * X).mean())
                for r, s in ((j, k), (k, j)):                  # turning about r: ``B`` across it, ``L`` along it
                    B, L = size[s], size[r]
                    if B <= L:
                        ia = math.pi / 256.0 * rho * B ** 4 * L
                    else:
                        x = B / L
                        J = (x / math.sqrt(1.0 + x * x)) * (1.0 - 0.425 * x / (1.0 + x * x))
                        ia = math.pi / 96.0 * rho * L * L * B ** 3 * J * J
                    self.turn_mass[q, i, r] = ia
                    for way, sign in enumerate((1.0, -1.0)):
                        kg = size[i] / 2.0 + sign * b.cg[q, i]
                        gm = T / 2.0 + B * B / (12.0 * T) - kg
                        self.lin[way, q, i, r] = 2.0 * ZETA * math.sqrt((b.inertia[q, r] + ia) * m * G * abs(gm))
                        zz = np.linspace(-T, 0.0, 101) - (kg - T)
                        side = float(np.trapezoid(np.abs(zz) ** 3, dx=T / 100.0))
                        cd = max(b.eddy[q] - 0.5 * b.cd[q], 0.0)
                        self.quad[way, q, i, r] = 0.5 * rho * cd * L * (B ** 4 / 32.0 + 2.0 * side)
                self.lin[:, q, i, i] = SKIN * (area + 2.0 * (size[j] + size[k]) * T) * (size[j] ** 2 + size[k] ** 2) / 12.0
        half = b.size / 2.0
        signs = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
        self.corners = (half[:, None, :] * signs[None] - b.cg[:, None, :]).reshape(-1, 3)      # (N x 8, 3)

    # -- putting in --

    def start(self, xy, yaw=0.0, R=None, t: float = 0.0, z=None) -> State:
        """The bodies at ``xy`` (N, 2), lying as they do in still water, on the wave there and moving with the water (where
        the ground is higher: on the ground).
        ``R``: which way up they are put in. ``z`` (N,): the centre of gravity's height instead, at rest and turned
        exactly as ``R`` (let go from there: hanging, on the ground)."""
        n = len(self.b)
        xy = np.array(xy, float)
        if xy.size != 2 * n:
            raise ValueError("%d bodies need %d places (x, y)" % (n, n))
        xy = xy.reshape(n, 2)
        turn = rotation(yaw=np.broadcast_to(np.asarray(yaw, float), (n,)))
        R = turn if R is None else np.einsum("nij,njk->nik", turn, np.array(R, float).reshape(n, 3, 3))
        vel, still = np.zeros((n, 3)), np.zeros((n, 3))
        if z is not None:
            return self._wet(State(np.column_stack([xy, np.broadcast_to(np.asarray(z, float), (n,))]), R, vel, still), t)
        lie = lying(self.b, R, self.sea.rho)
        if n:
            h, _, _, kept = self.sea.surface(xy[:, 0], xy[:, 1], t, self.soft, wide=self.wide)
            deep = np.maximum(lie.draught, 0.0) / 2.0
            vel = self.sea.below(deep, kept)[0]
            vel[:, :2] += self.sea.drift(deep, self.soft) + self.sea.other_drift(xy[:, 0], xy[:, 1], deep, t, self.wide)
        else:
            h = np.zeros(0)
        s = State(np.column_stack([xy, lie.z + h]), lie.R, vel, still)
        if n and self.sea.floor is not None:                   # aground: on the ground, not in it
            p = np.repeat(s.pos, 8, axis=0) + _out(np.repeat(s.R, 8, axis=0), self.corners)
            up = np.nan_to_num(self.sea.floor_at(p[:, 0], p[:, 1]) - p[:, 2], nan=0.0).reshape(n, 8).max(-1)
            s.pos[:, 2] += np.maximum(up, 0.0)
            s.vel[up > 0.0] = 0.0
        return self._wet(s, t)

    def _wet(self, s, t):
        """The water that moves along with a body just put in (a hit before the first step has to move it too)."""
        if len(self.b):
            clamped, s.water = self.clamped, self.step(s, t, 1e-9).water
            self.clamped = clamped
        return s

    # -- one step --

    def step(self, s: State, t: float, dt: float = STEP, watch: dict | None = None) -> State:
        """The state ``dt`` later. ``watch``: gets ``power`` (N,) W, what drag and damping take out of the motion."""
        b, sea, own = self.b, self.sea, self.b.own
        n, rho = len(b), sea.rho
        if not n:
            return s.copy()
        # half a step on, the forces there, the other half: no lag between the waves and the push
        s = State(s.pos + 0.5 * dt * s.vel, _turned(s.R, 0.5 * dt * s.turn), s.vel, s.turn, s.water)
        t, R = t + 0.5 * dt, s.R
        Rc = R[own]
        arm = _out(Rc, b.mid)
        at = s.pos[own] + arm
        # the water at each cell: the body's middle first, its cells from there
        x0, y0 = sea.rest(s.pos[:, 0], s.pos[:, 1], t, 3)
        sx, sy = x0 - s.pos[:, 0], y0 - s.pos[:, 1]
        start = (at[:, 0] + sx[own], at[:, 1] + sy[own])
        h, hx, hy, kept = sea.surface(at[:, 0], at[:, 1], t, self.soft_cells, start, 3, self.wide_cells)
        q = (Rc[:, 2, :] - hx[:, None] * Rc[:, 0, :] - hy[:, None] * Rc[:, 1, :]) * b.half
        share, mom = cut(q, h - at[:, 2])
        vol = b.cell_volume * share
        mid = _out(Rc, b.half * mom / np.maximum(share, 1e-9)[:, None])      # the wet part's middle, from the cell's
        under = np.where(share > 0.0, h + hx * mid[:, 0] + hy * mid[:, 1] - at[:, 2] - mid[:, 2], 0.0)
        uc, ac = sea.below(under, kept)
        arm_w = arm + mid
        V = _sum(vol, b.starts)
        V1 = np.maximum(V, 1e-12)[:, None]
        push = rho * vol[:, None] * (ac + np.array([0.0, 0.0, G]))
        F = _sum(push, b.starts)
        M = _sum(_cross(arm_w, push), b.starts)
        F[:, 2] -= b.mass * G
        # the water's own speed carried along: on the water pushed away, and on the water that moves with the body
        off = _sum(vol[:, None] * arm_w, b.starts) / V1
        deep = _sum(vol * under, b.starts) / V1[:, 0]
        px, py = s.pos[:, 0] + off[:, 0], s.pos[:, 1] + off[:, 1]
        carried, grad, bend, bend_w = sea.along(px, py, deep, t, self.soft_whole, (px + sx, py + sy), self.wide_whole)
        carry = rho * V[:, None] * carried
        F += carry
        M += _cross(off, carry)
        # the water at the body as a whole
        uw = _sum(vol[:, None] * uc, b.starts) / V1
        # (whole from half its floating draught on: a thin pallet bobs by a large share of its own)
        wetted = np.clip(2.0 * V / np.maximum(self.v_still, 1e-12), 0.0, 1.0)
        # (only a body in the water drifts with it)
        drift = np.zeros((n, 3))
        drift[:, :2] = sea.drift(deep, self.soft) + sea.other_drift(px, py, deep, t, self.wide)
        wt = _in(R, np.stack([grad[:, 2, 1], -grad[:, 2, 0], np.zeros(n)], -1))      # how the water's surface turns
        # drag of the water and the wind on the skin, each piece that moves into it
        c, ax, fo = b.f_cell, b.f_axis, b.f_own
        Rf = R[fo]
        rows = np.arange(len(c))
        nrm = Rf[rows, :, ax] * b.f_sign[:, None]
        fa = _out(Rf, b.f_mid)
        W = _out(R, s.turn)
        v = s.vel[fo] + _cross(W[fo], fa)
        rise = np.abs(Rf[:, 2, :]) * b.half[c]
        rise = np.maximum(rise.sum(-1) - rise[rows, ax], 1e-6)
        to = fa - arm[c]
        above = h[c] + hx[c] * to[:, 0] + hy[c] * to[:, 1] - at[c, 2] - to[:, 2]
        wet = np.clip((above + rise) / (2.0 * rise), 0.0, 1.0)
        sp = np.maximum(((v - uc[c] - drift[fo]) * nrm).sum(-1), 0.0)
        kd = 0.5 * rho * b.cd[fo] * wet * sp
        heavy = (b.mass + 0.4 * rho * V)[fo]                   # with at least so much water that moves along
        pull = kd * b.f_area * sp / (1.0 + dt * kd * b.f_whole / heavy)
        air = v.copy()
        air[:, :2] -= sea.wind
        sp_a = np.maximum((air * nrm).sum(-1), 0.0)
        kd = 0.5 * RHO_AIR * b.cd_air[fo] * (1.0 - wet) * sp_a
        pull_a = kd * b.f_area * sp_a / (1.0 + dt * kd * b.f_whole / heavy)
        skin = -(pull + pull_a)[:, None] * nrm
        F += _sum(skin, b.f_starts)
        M += _sum(_cross(fa, skin), b.f_starts)
        # the water that moves along (added mass), by which way up the body lies
        up2 = R[:, 2, :] ** 2
        flat = 1.0 - up2
        over = np.maximum((up2 * (b.size.prod(-1)[:, None] / b.size)).sum(-1), 1e-12)
        T = np.minimum(V / over, (up2 * b.size).sum(-1))
        a = np.empty((n, 3))
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            across = (b.size[:, j] * flat[:, j] + b.size[:, k] * flat[:, k]) / np.maximum(flat[:, j] + flat[:, k], 1e-9)
            a[:, i] = wetted * (up2[:, i] * self.up_mass[:, i] + flat[:, i] * rho * _plate(2.0 * T, across))
        A = np.stack([(R[:, p, :] * R[:, r, :] * a).sum(-1) for p, r in ((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))],
                     -1)
        ia = wetted[:, None] * (up2[:, :, None] * self.turn_mass).sum(1)
        A0, u0, ia0, wt0 = (A, uw, ia, wt) if s.water is None else s.water
        # leaving the water, a body leaves water behind that keeps its own speed; it does not hand it over
        A0 = A0 * np.minimum(A[:, :3].sum(-1) / np.maximum(A0[:, :3].sum(-1), 1e-12), 1.0)[:, None]
        ia0 = np.minimum(ia0, ia)
        F -= (grad * _times(A, s.vel - uw)[:, :, None]).sum(1)
        w = s.turn
        I = b.inertia
        # (a body spinning freely keeps its energy: the turn half way, found in a few rounds)
        half = w
        for _ in range(4):
            half = w + 0.5 * dt * _cross(I * half, half) / I
        gyro = _cross(I * half, half)
        turn = (I * w + ia0 * (w - wt0) + dt * (_in(R, M) + gyro) + ia * wt) / (I + ia)
        # damping, relative to the water (implicit: never overshoots)
        down = (R[:, 2, :] < 0.0)[:, :, None]
        lin = (up2[:, :, None] * np.where(down, self.lin[1], self.lin[0])).sum(1)
        quad = (up2[:, :, None] * np.where(down, self.quad[1], self.quad[0])).sum(1)
        rel = turn - wt
        cb = (lin + quad * np.abs(rel)) * wetted[:, None]
        k = cb * dt / (I + ia)
        turn = wt + rel / (1.0 + k)
        # a torque that works against the water's own turning takes the wave's momentum along with its energy
        for q, about in ((bend, _out(R, -rel * k / (1.0 + k) * (I + ia) / dt)), (bend_w, _out(R, ia * (w - wt)))):
            F[:, 0] -= about[:, 0] * q[:, 1] - about[:, 1] * q[:, 0]
            F[:, 1] -= about[:, 0] * q[:, 2] - about[:, 1] * q[:, 1]
        # d/dt [m v + A (v - u)] = F: the water's acceleration pushes the added mass by itself
        vel = _solve(b.mass, A, b.mass[:, None] * s.vel + _times(A0, s.vel - u0) + dt * F + _times(A, uw))
        sunk = np.maximum(deep - 0.5 * (up2 * b.size).sum(-1), 0.0)        # deep down it makes no waves
        ch = (up2 * self.up_brake * np.exp(-2.0 * self.up_k * sunk[:, None])).sum(-1) * wetted
        kz = ch * dt / (b.mass + A[:, 2])
        ks = SKIN * _sum(b.f_area * wet, b.f_starts) * dt / (b.mass + 0.5 * (A[:, 0] + A[:, 1]))
        kk = np.stack([ks, ks, kz], -1)
        goal = uw + drift
        slip = vel - goal
        vel = goal + slip / (1.0 + kk)
        # the waves a heaving body makes push it square to the water's surface, not straight up: with the lost power
        # goes the wave's momentum
        lean = _sum(vol[:, None] * ac[:, :2], b.starts) / V1 / G
        vel[:, :2] -= (slip[:, 2] * kz / (1.0 + kz))[:, None] * lean
        if watch is not None:
            watch["power"] = (_sum(pull * sp, b.f_starts) + (cb * (rel / (1.0 + k)) ** 2).sum(-1)
                              + ch * (slip[:, 2] / (1.0 + kz)) ** 2)
            watch["wet"] = V / b.volume
            watch["water"] = uw
        vel, turn = self._guard(vel, turn, s.pos, t)
        touch = self._held(s, vel, turn, A, ia, dt)
        vel, turn = self._guard(vel, turn, s.pos, t)
        return State(s.pos + 0.5 * dt * vel, _turned(R, 0.5 * dt * turn), vel, turn, (A, uw, ia, wt), touch)

    def _guard(self, vel, turn, pos, t):
        bad = ~(np.isfinite(vel).all(-1) & np.isfinite(turn).all(-1) & np.isfinite(pos).all(-1))
        if bad.any():
            raise FloatingPointError("%s: its motion is not a number at %.2f s"
                                     % (", ".join(np.array(self.b.names, object)[bad]), t))
        for v, most in ((vel, V_MAX), (turn, W_MAX)):
            size = np.sqrt((v * v).sum(-1))
            fast = size > most
            if fast.any():
                self.clamped += int(fast.sum())
                v[fast] *= (most / size[fast])[:, None]
        return vel, turn

    def _held(self, s, vel, turn, A, ia, dt):
        """The ground under the corners and the lines: changes ``vel`` and ``turn`` so that no corner goes into the
        ground in the step to come (with friction) and no line gets longer (a stiff spring). Returns ``State.touch``."""
        b, n = self.b, len(self.b)
        line = np.zeros(n, bool)
        if b.tied.any():
            arm = _out(s.R, b.tie_at)
            d = s.pos + arm - b.tie_point
            far = np.sqrt((d * d).sum(-1))
            u = d / np.maximum(far, 1e-9)[:, None]
            out = ((vel + _cross(_out(s.R, turn), arm)) * u).sum(-1)
            line = b.tied & (far - b.tie_length + dt * np.maximum(out, 0.0) > 0.0)
        r = _out(np.repeat(s.R, 8, axis=0), self.corners)
        p = np.repeat(s.pos, 8, axis=0) + r
        ground = self.sea.floor_at(p[:, 0], p[:, 1])
        near = np.zeros(8 * n, bool)
        if ground is not None:
            v = np.repeat(vel, 8, axis=0) + _cross(np.repeat(_out(s.R, turn), 8, axis=0), r)
            # (on a slope a corner may come nearer sideways too; not a number: no ground there)
            near = p[:, 2] - ground < 0.01 + 2.0 * dt * np.sqrt((v * v).sum(-1))
        near = near.reshape(n, 8)
        lies = near.any(-1)
        touch = np.zeros((n, 8, 3)) if lies.any() else None
        # bodies on a line only have one answer; those on the ground go round
        for who, rounds in ((np.flatnonzero(line & ~lies), 1), (np.flatnonzero(lies), ROUNDS)):
            if not len(who):
                continue
            m, R = b.mass[who], s.R[who]
            v, W = vel[who], _out(R, turn[who])
            light = lambda f: _solve(m, A[who], f)                               # speed from a push
            spin = lambda f: _out(R, _in(R, f) / (b.inertia[who] + ia[who]))     # turn from a torque
            rows = []                                                            # per corner: what it needs
            if rounds > 1:
                rr = r.reshape(n, 8, 3)[who]
                for c in range(8):
                    on = near[who, c]
                    if not on.any():
                        continue
                    x, y = p.reshape(n, 8, 3)[who, c, 0], p.reshape(n, 8, 3)[who, c, 1]
                    e = 0.05
                    g = [np.nan_to_num((self.sea.floor_at(x + ax, y + ay) - self.sea.floor_at(x - ax, y - ay)) / (2.0 * e))
                         for ax, ay in ((e, 0.0), (0.0, e))]
                    up = np.stack([-g[0], -g[1], np.ones(len(who))], -1)
                    up /= np.sqrt((up * up).sum(-1))[:, None]
                    gap = np.where(on, p.reshape(n, 8, 3)[who, c, 2] - ground.reshape(n, 8)[who, c], 1.0) * up[:, 2]
                    # so fast it may come nearer: just to the ground; from inside it: slowly out
                    least = np.where(gap > 0.0, -gap / dt, np.minimum(np.maximum(-gap - 1e-3, 0.0) * 0.2 / dt, LIFT_OUT))
                    side = _cross(up, np.where(np.abs(up[:, :1]) < 0.7, [[1.0, 0.0, 0.0]], [[0.0, 1.0, 0.0]]))
                    side /= np.sqrt((side * side).sum(-1))[:, None]
                    ways = []
                    for way in (up, side, _cross(up, side)):
                        q = _cross(rr[:, c], way)
                        dv, dw = light(way), spin(q)
                        ways.append((way, q, dv, dw, 1.0 / ((way * dv).sum(-1) + (q * dw).sum(-1))))
                    J = [np.zeros(len(who)) for _ in range(3)]
                    if s.touch is not None:                    # from the step before
                        old = s.touch[who, c]
                        J = [np.where(on, (old * w[0]).sum(-1), 0.0) for w in ways]
                        J[0] = np.maximum(J[0], 0.0)
                        for j, w in zip(J, ways):
                            v = v + w[2] * j[:, None]
                            W = W + w[3] * j[:, None]
                    rows.append((c, on, least, ways, J))
            if line[who].any():
                ua = u[who]
                q = _cross(arm[who], ua)
                dv, dw = light(ua), spin(q)
                im = (ua * dv).sum(-1) + (q * dw).sum(-1)
                w1 = 2.0 * math.pi * TIE_HZ
                k = (m + self.sea.rho * b.volume[who]) * w1 * w1
                more = np.minimum(far - b.tie_length, HAUL / w1)[who]
                pull = np.zeros(len(who))
            for _ in range(rounds):
                if line[who].any():
                    free = (v * ua).sum(-1) + (W * q).sum(-1) + im * pull
                    new = (free * (k / w1 + k * dt) + k * more) * dt / (1.0 + im * dt * (k / w1 + k * dt))
                    new = np.where(line[who], np.maximum(new, 0.0), 0.0)
                    v, W, pull = (v - dv * (new - pull)[:, None], W - dw * (new - pull)[:, None], new)
                for c, on, least, ways, J in rows:
                    for a in (0, 1):
                        old, new = J, list(J)
                        for i in ((0,) if a == 0 else (1, 2)):
                            way, qw, _, _, heavy = ways[i]
                            fast = (v * way).sum(-1) + (W * qw).sum(-1)
                            new[i] = np.where(on, J[i] + ((least if i == 0 else 0.0) - fast) * heavy, 0.0)
                        if a == 0:
                            new[0] = np.maximum(new[0], 0.0)
                        else:
                            most = FRICTION * J[0]
                            f = np.minimum(1.0, most / np.maximum(np.hypot(new[1], new[2]), 1e-30))
                            new[1], new[2] = new[1] * f, new[2] * f
                        for i in ((0,) if a == 0 else (1, 2)):
                            v = v + ways[i][2] * (new[i] - old[i])[:, None]
                            W = W + ways[i][3] * (new[i] - old[i])[:, None]
                        J[:] = new
            for c, on, least, ways, J in rows:
                touch[who, c] = sum(w[0] * j[:, None] for w, j in zip(ways, J))
            if rows:
                # at rest: three corners carry it, friction has some to spare, nothing pushes it out and what is left of
                # its speed is only what the rounds did not solve
                carry, slip, calm = np.zeros(len(who)), np.zeros((len(who), 3)), ~line[who]
                on3 = np.zeros(len(who))
                for c, on, least, ways, J in rows:
                    speed = v + _cross(W, rr[:, c])
                    calm &= ~on | ((least <= 0.0) & ((speed * speed).sum(-1) < REST * REST))
                    on3 += J[0] > 0.0
                    carry += J[0]
                    slip += ways[1][0] * J[1][:, None] + ways[2][0] * J[2][:, None]
                calm &= (on3 >= 3.0) & (np.sqrt((slip * slip).sum(-1)) < 0.98 * FRICTION * carry)
                v, W = np.where(calm[:, None], 0.0, v), np.where(calm[:, None], 0.0, W)
            vel[who], turn[who] = v, _in(R, W)
        return touch

    def push(self, s: State, i: int, impulse, point):
        """A hit: body ``i`` gets ``impulse`` (x, y, z) N s at the world ``point``; ``s`` is changed."""
        i = range(len(self.b))[i]
        J, r = np.array(impulse, float)[None], np.array(point, float)[None] - s.pos[i:i + 1]
        A = np.zeros((1, 6)) if s.water is None else s.water[0][i:i + 1]
        ia = 0.0 if s.water is None else s.water[2][i:i + 1]
        s.vel[i] += _solve(self.b.mass[i:i + 1], A, J)[0]
        s.turn[i] += (_in(s.R[i:i + 1], _cross(r, J)) / (self.b.inertia[i:i + 1] + ia))[0]

    # -- a film --

    def frames(self, s: State, count: int, fps: float, t: float = 0.0, held=None, after=None):
        """Yields the state at frame 0 … ``count`` (``t`` s is frame 0), one at a time: stop whenever you like.
        ``held(t)`` -> None or (indices, pos, R, vel, turn): bodies something else moves just now (hanging in a crane);
        let go, they go on from there. ``after(state, t)``: called after every step, may change the state (hits)."""
        def hold(s, t):
            got = held(t) if held else None
            if got is not None and len(got[0]):
                i = _index(got[0])
                s.pos[i], s.R[i], s.vel[i], s.turn[i] = (np.asarray(a, float) for a in got[1:])
            return s
        if not fps > 0.0:
            raise ValueError("The frames per second must be more than 0")
        sub = max(int(math.ceil(1.0 / (fps * STEP) - 1e-9)), 1)
        dt = 1.0 / (fps * sub)
        s = hold(s.copy(), t)
        yield s
        for f in range(int(count)):
            for i in range(sub):
                s = self.step(s, t + (f * sub + i) * dt, dt)
                now = t + (f * sub + i + 1) * dt
                s = hold(s, now)
                if after:
                    after(s, now)
            yield s

    def run(self, s: State, count: int, fps: float, t: float = 0.0, held=None, after=None):
        """``frames`` to the end: places (count + 1, N, 3), rotations (count + 1, N, 3, 3), the last state."""
        P, R = np.empty((count + 1, len(self.b), 3)), np.empty((count + 1, len(self.b), 3, 3))
        for f, s in enumerate(self.frames(s, count, fps, t, held, after)):
            P[f], R[f] = s.pos, s.R
        return P, R, s
