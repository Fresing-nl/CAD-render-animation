"""What plain railway track is made of, as shapes (task 0904b): sleepers with their fastenings, joints, slab, paving. No Blender.

``tie(type_id, variant, level, age)`` = one sleeper with everything on it, both rails' fastenings included, in the frame of the
place it lies at: ``x`` along the track, ``y`` to the left, ``z`` up, the origin in the middle between the rail heads on their
tops. The rails themselves are ``rail_profiles`` along the line (``rail_track.py``), the ballast is ``rail_ballast.py``.

Every row of ``rail_types.TYPES`` works; a new sleeper or fastening = a function here. ``VARIANTS`` ties per kind: each lies a
little differently (``lie``: shifted, turned), its fastenings stay under the rails – so no two neighbours are alike and the
stones know where it lies. Sizes: ``tasks/0904/REF-track.md`` 1.4 – 1.6; what is not there is an estimate.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from . import rail_profiles as P
from . import rail_types as RT

VERSION = 2                 # raise when a shape changes: projects make theirs again
VARIANTS = 6
WOOD = {"us_timber": "timber_dark", "jp_timber": "timber_dark", "tarred": "timber_dark", "synthetic": "synthetic"}     # sleeper -> look, else "timber"
BEARER = 3.4                # m: the long sleeper of a turnout as it is drawn (each is stretched to its own length)
LEVELS = ("close", "near", "mid", "far")
AGES = ("NEW", "SLIGHT", "WORN")                  # 0848's words
OF_TYPE = {"new": "NEW", "used": "SLIGHT", "old": "WORN"}
MATS = ("rail", "concrete", "timber", "steel", "pad", "stone", "fines", "paving", "rubber", "weed", "steel_sleeper", "bed", "asphalt",
        "box", "yellow", "red", "white", "black", "lamp", "glass", "sand",
        "timber_dark", "synthetic", "green", "blue")                  # (0904d's, 0904h's; new ones only at the end)
MAT = {m: i for i, m in enumerate(MATS)}
PAD = 0.010                 # m between rail and sleeper
PLATE = 0.017               # m of plate on timber


@dataclass
class Shape:
    """A mesh being put together: points, faces of any number of corners, per face its material and whether it is smooth;
    ``u`` = a number per point the looks read (a stone's own chance number, a sleeper's place along itself …)."""
    v: list = field(default_factory=list)
    loops: list = field(default_factory=list)
    counts: list = field(default_factory=list)
    mats: list = field(default_factory=list)
    smooth: list = field(default_factory=list)
    u: list = field(default_factory=list)
    n: int = 0

    def add(self, V, F, mat: str, smooth=False, u=0.0) -> "Shape":
        """``F``: an (m, k) array, or a list of lists of corners."""
        V = np.asarray(V, float).reshape(-1, 3)
        if isinstance(F, np.ndarray):
            self.loops.append(F.astype(np.int64).ravel() + self.n)
            counts = np.full(len(F), F.shape[1])
        else:
            self.loops.append(np.concatenate([np.asarray(f, np.int64) for f in F]) + self.n)
            counts = np.array([len(f) for f in F])
        self.counts.append(counts)
        self.v.append(V)
        self.mats.append(np.full(len(counts), MAT[mat]))
        self.smooth.append(np.broadcast_to(np.asarray(smooth, bool), len(counts)))
        self.u.append(np.broadcast_to(np.asarray(u, float), len(V)))
        self.n += len(V)
        return self

    def join(self, other: "Shape", M=None) -> "Shape":
        a = other.arrays()
        if not len(a["co"]):
            return self
        V = a["co"] if M is None else a["co"] @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]
        self.v.append(V)
        loops = a["loops"]
        if M is not None and np.linalg.det(np.asarray(M)[:3, :3]) < 0:       # mirrored: the faces go round the other way
            end = np.cumsum(a["counts"])
            loops = loops[np.repeat(2 * end - a["counts"] - 1, a["counts"]) - np.arange(len(loops))]
        self.loops.append(loops + self.n)
        self.counts.append(a["counts"])
        self.mats.append(a["mat"])
        self.smooth.append(a["smooth"])
        self.u.append(a["u"])
        self.n += len(V)
        return self

    def arrays(self) -> dict:
        def cat(x, w=(), t=float):
            return np.concatenate(x) if x else np.zeros((0, *w), t)
        return dict(co=cat(self.v, (3,)), loops=cat(self.loops, (), np.int64), counts=cat(self.counts, (), np.int64),
                    mat=cat(self.mats, (), np.int64), smooth=cat(self.smooth, (), bool), u=cat(self.u))

    @property
    def triangles(self) -> int:
        return int(sum((c - 2).sum() for c in self.counts))


# --------------------------------------------------------------------------------------------------------------------
# small solids
# --------------------------------------------------------------------------------------------------------------------

def _loft(rings, closed_ring=True, caps=True):
    """Quads between rings of as many points each -> (V, F as a list). The rings go anti-clockwise seen from the far end."""
    R = np.asarray(rings, float)
    n, k = R.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k if closed_ring else k - 1), indexing="ij")
    a, b = i * k + j, i * k + (j + 1) % k
    F = np.stack([a, b, b + k, a + k], -1).reshape(-1, 4)
    faces = F.tolist()
    if caps:
        faces += [list(range(k))[::-1], list(range((n - 1) * k, n * k))]
    return R.reshape(-1, 3), faces


def _box(x0, x1, y0, y1, z0, z1, bevel=0.0, bottom=True):
    """An upright block; ``bevel`` on its upper edges and its corners."""
    b = min(bevel, 0.45 * (x1 - x0), 0.45 * (y1 - y0), 0.8 * (z1 - z0))

    def ring(d, z, c):
        a0, a1, b0, b1 = x0 + d, x1 - d, y0 + d, y1 - d
        if c <= 0:
            return [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)]
        return [(a0 + c, b0, z), (a1 - c, b0, z), (a1, b0 + c, z), (a1, b1 - c, z), (a1 - c, b1, z), (a0 + c, b1, z),
                (a0, b1 - c, z), (a0, b0 + c, z)]
    rings = [ring(0.0, z0, b), ring(0.0, z1 - b, b), ring(b, z1, 0.6 * b)] if b > 0 else [ring(0.0, z0, 0), ring(0.0, z1, 0)]
    V, F = _loft(rings)
    return V, F if bottom else F[:-2] + F[-1:]


def _prism(points, x0, x1):
    """An outline of (y, z), anti-clockwise seen from + x, from ``x0`` to ``x1``."""
    P_ = np.asarray(points, float)
    return _loft([[(x, y, z) for y, z in P_] for x in (x0, x1)])


def _turned(profile, n, at=(0, 0, 0), phase=0.0):
    """A turned piece standing up: ``profile`` = (radius, z) from below, ``n`` sides."""
    a = 2 * math.pi * np.arange(n) / n + phase
    rings = [[(at[0] + r * math.cos(t), at[1] + r * math.sin(t), at[2] + z) for t in a] for r, z in profile]
    return _loft(rings)


def _wire(points, r, sides, more=0):
    """Round bar along ``points`` (smoothed ``more`` times), closed at both ends."""
    p = np.asarray(points, float)
    for _ in range(more):                                      # corners cut (Chaikin): a bent bar has no kinks
        q = np.empty((2 * len(p) - 2, 3))
        q[0::2], q[1::2] = 0.75 * p[:-1] + 0.25 * p[1:], 0.25 * p[:-1] + 0.75 * p[1:]
        p = np.vstack([p[:1], q, p[-1:]])
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.cross(t[0], (0.0, 0.0, 1.0))
    n = n / np.linalg.norm(n) if np.linalg.norm(n) > 1e-6 else np.array([1.0, 0.0, 0.0])
    rings, a = [], 2 * math.pi * np.arange(sides) / sides
    for c, d in zip(p, t):
        n = n - d * (n @ d)
        n /= np.linalg.norm(n)
        b = np.cross(d, n)
        rings.append(c + r * (np.cos(a)[:, None] * n + np.sin(a)[:, None] * b))
    return _loft(rings)


def _noise(seed: int, n: int, waves: int = 6) -> np.ndarray:
    """A gentle wave over ``n`` places, about -1 … 1."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 1.0, n)
    y = sum(rng.normal() * np.sin(2 * math.pi * (k * t + rng.random())) / k ** 0.7 for k in range(1, waves + 1))
    return y / max(1.0, float(np.abs(y).max()))


# --------------------------------------------------------------------------------------------------------------------
# how a tie lies
# --------------------------------------------------------------------------------------------------------------------

def seat(t: RT.TrackType) -> float:
    """m from the rail's top down to the sleeper's top under it."""
    r = RT.RAILS[t.rail]
    return r.height + (PLATE + 0.004 if t.fastening in ("plate", "spike") else PAD)


def rail_places(t: RT.TrackType) -> tuple:
    """Where the rails' middles lie across (m to the left), the third rail of a second gauge too."""
    a = 0.5 * (t.gauge + RT.RAILS[t.rail].head)
    return (a, -a, a - t.gauge2 - RT.RAILS[t.rail].head) if t.gauge2 > 0 else (a, -a)


def lie(t: RT.TrackType, variant: int, age: str) -> tuple:
    """(m along, m to the left, turn in radians) of a sleeper against the place it should have."""
    much = {"NEW": 0.25, "SLIGHT": 0.6, "WORN": 1.0}[age] * (1.7 if RT.SLEEPERS[t.sleeper].id.endswith("timber") else 1.0)
    rng = np.random.default_rng(9040 + variant)
    dx, dy, turn = np.clip(rng.normal(size=3), -1.6, 1.6)
    return float(0.008 * much * dx), float(0.018 * much * dy), float(math.radians(0.55) * much * turn)


def _placed(s: Shape, dx, dy, turn) -> np.ndarray:
    c, n = math.cos(turn), math.sin(turn)
    return np.array([[c, -n, 0, dx], [n, c, 0, dy], [0, 0, 1, 0], [0, 0, 0, 1.0]])


# --------------------------------------------------------------------------------------------------------------------
# sleepers
# --------------------------------------------------------------------------------------------------------------------

def _concrete(s: RT.Sleeper, t: RT.TrackType, level: str, long=None, off=0.0, seats=None) -> Shape:
    """A cast sleeper (or one block of a two-block one): its sides lean in, the seats under the rails lie between low
    shoulders, it is lower and narrower in the middle, every edge is broken."""
    out, top = Shape(), -seat(t)
    L, w, h = long or s.long, s.wide, s.high
    e = 0.5 * L
    if level == "far":
        V, F = _box(-0.45 * w, 0.45 * w, off - e, off + e, top - h, top)
        return out.add(V, F[:4] + F[5:], "concrete")
    seats = [y for y in rail_places(t)[:2]] if seats is None else seats
    fine = level in ("close", "near")
    ys = {-e, -e + 0.035, e - 0.035, e, 0.0} if len(seats) > 1 else {-e, -e + 0.035, e - 0.035, e}
    shoulder = 0.016 if t.fastening in ("w_clip", "blade_clip") else 0.0
    for c in seats:
        c = c - off
        ys |= {c - 0.176, c + 0.176, c - 0.158, c + 0.158} if fine else {c - 0.16, c + 0.16}
        ys |= {c - 0.30, c + 0.30} if fine and abs(c) + 0.30 < e - 0.05 else set()
    ys = sorted(y for y in ys if -e <= y <= e)
    waist = 0.03 if len(seats) > 1 else 0.0

    def high(y):                                               # the top along the sleeper
        z = 0.0
        if not seats:
            return 0.0                                         # a turnout's long sleeper: level
        d = min(abs(y - (c - off)) for c in seats)
        if d <= 0.16:
            return 0.0 if shoulder == 0 or d < 0.1585 else shoulder
        z = shoulder - 0.05 * max(0.0, d - 0.18)
        return max(z, -waist if abs(y) < 0.7 else -0.030)
    c1, c2 = 0.012 if fine else 0.0, 0.10 * h                  # broken edge, how far a side leans in
    rings = []
    for k, y in enumerate(ys):
        end = k in (0, len(ys) - 1)
        z = top + high(y) - (0.012 if end else 0.0)
        half = 0.5 * w - (0.006 if end else 0.0)
        thin = 0.012 * math.exp(-(y / 0.35) ** 2) if len(seats) > 1 else 0.0
        b, a = half - thin, half - thin - c2
        # (its upper edges are broken twice: one sees a round, not a cut)
        ring = [(-b, top - h), (b, top - h), (b - 0.75 * c2, z - 1.6 * c1), (a - 0.35 * c1, z - 0.45 * c1), (a - 1.5 * c1, z),
                (-a + 1.5 * c1, z), (-a + 0.35 * c1, z - 0.45 * c1), (-b + 0.75 * c2, z - 1.6 * c1)] if fine else \
            [(-b, top - h), (b, top - h), (a, z), (-a, z)]
        # (rings go round against the clock seen from + y)
        rings.append([(-x, off + y, q) for x, q in ring])
    V, F = _loft(rings)
    return out.add(V, F, "concrete", False)


def _two_block(s: RT.Sleeper, t: RT.TrackType, level: str) -> Shape:
    out = Shape()
    a = rail_places(t)[0]
    for sg in (1, -1):
        out.join(_concrete(s, t, level, 0.76, sg * a, [sg * a]))
    top = -seat(t) - 0.07
    half = a - 0.36
    if level == "far":
        V, F = _box(-0.02, 0.02, -half, half, top - 0.09, top)
    else:                                                      # an angle bar
        q = [(-0.045, top - 0.09), (-0.037, top - 0.09), (-0.037, top - 0.008), (0.045, top - 0.008), (0.045, top), (-0.045, top)]
        V, F = _loft([[(-x, y, z) for x, z in q] for y in (-half, half)])
    return out.add(V, F, "steel")


def _timber(s: RT.Sleeper, t: RT.TrackType, level: str, variant: int, age: str) -> Shape:
    """A sawn sleeper: hardly ever quite straight; at arm's length its cracks are real grooves and its ends are split."""
    out, top, mat = Shape(), -seat(t), WOOD.get(s.id, "timber")
    L, w, h = s.long, s.wide, s.high
    rng = np.random.default_rng(770 + variant)
    L = L * (1.0 + 0.012 * rng.normal())
    w = w * (1.0 + 0.05 * float(np.clip(rng.normal(), -1.5, 1.5)))
    if level == "far":
        V, F = _box(-0.5 * w, 0.5 * w, -0.5 * L, 0.5 * L, top - h, top)
        return out.add(V, F[:4] + F[5:], mat)
    if level == "mid":
        V, F = _box(-0.5 * w, 0.5 * w, -0.5 * L, 0.5 * L, top - h, top, 0.012)
        return out.add(V, F, mat)
    worn = {"NEW": 0.15, "SLIGHT": 0.55, "WORN": 1.0}[age]
    nx, ny = (34, 74) if level == "close" else (7, 16)
    y = np.linspace(-0.5, 0.5, ny)
    y = np.sign(y) * (0.5 - (0.5 - np.abs(y)) ** 1.0) * L
    x = np.linspace(-1.0, 1.0, nx)
    X, Y = np.meshgrid(x, y, indexing="ij")
    bow = 0.006 * worn * _noise(10 + variant, ny, 2)
    r = 0.010 + 0.016 * worn * rng.random()                    # waney edges, rounded by the years
    edge = np.clip((np.abs(X) - (1 - 2 * r / w)) / (2 * r / w), 0, 1)
    Z = -r * (1 - np.sqrt(np.maximum(1 - edge ** 2, 0)))
    Z = Z + 0.004 * worn * (_noise(20 + variant, ny, 3)[None, :] * X)
    end = np.clip(1 - (0.5 * L - np.abs(Y)) / 0.02, 0, 1)
    Z = Z - 0.008 * end ** 2
    if level == "close":
        groove = np.zeros_like(Z)
        for _ in range(int(3 + 16 * worn)):                    # cracks: long, thin, along the grain, most from an end
            cx, long = rng.uniform(-0.85, 0.85), L * rng.uniform(0.08, 0.5)
            at = rng.choice([-1, 1]) * (0.5 * L - 0.35 * long) if rng.random() < 0.6 else rng.uniform(-0.4, 0.4) * L
            wide = rng.uniform(0.8, 1.6) / nx * 2
            wander = cx + 0.05 * np.interp(y, np.linspace(-0.5 * L, 0.5 * L, 9), rng.normal(size=9))
            across = np.exp(-((X - wander[None, :]) / wide) ** 2)
            groove += across * np.clip(1.15 - (np.abs(Y - at) / (0.5 * long)) ** 2, 0, 1) * rng.uniform(0.3, 1.0)
        Z = Z - 0.013 * worn * np.minimum(groove, 1.4) - 0.0012 * worn * rng.random(Z.shape)
        for c in rail_places(t)[:2]:                           # the plate has worn its bed
            Z = np.where(np.abs(Y - c) < 0.18, np.maximum(Z, -0.004) * 0.4, Z)
    Xm = X * 0.5 * w * (1 - 0.01 * end) + bow[None, :]
    if level == "close":
        Xm = Xm + 0.0015 * worn * rng.normal(size=Z.shape) * (np.abs(X) > 0.99)
    V = np.stack([Xm, Y, top + Z], -1)
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij")
    a = (i * ny + j).ravel()
    F = np.stack([a, a + ny, a + ny + 1, a + 1], 1)
    out.add(V.reshape(-1, 3), F, mat, True)
    # its sides and ends, down into the ballast
    rim = [*[(k, 0) for k in range(nx)], *[(nx - 1, k) for k in range(1, ny)], *[(k, ny - 1) for k in range(nx - 2, -1, -1)],
           *[(0, k) for k in range(ny - 2, 0, -1)]]
    up = np.array([V[q] for q in rim])
    low = up.copy()
    low[:, 2] = top - h
    V2, F2 = _loft([low, up], caps=False)
    return out.add(V2, F2, mat)


def _trough(s: RT.Sleeper, t: RT.TrackType, level: str) -> Shape:
    """A pressed steel sleeper: a trough upside down, its ends bent down into the ballast."""
    out, top = Shape(), -seat(t) + PLATE - 0.004
    e, w, h = 0.5 * s.long, s.wide, s.high
    if level == "far":
        V, F = _box(-0.4 * w, 0.4 * w, -e, e, top - h, top)
        return out.add(V, F[:4] + F[5:], "steel_sleeper")
    rings = []
    for y, d, k in ((-e, h, 1.05), (-e + 0.03, 0.7 * h, 1.04), (-e + 0.09, 0.10 * h, 1.0), (-e + 0.14, 0, 1.0), (e - 0.14, 0, 1.0),
                    (e - 0.09, 0.10 * h, 1.0), (e - 0.03, 0.7 * h, 1.04), (e, h, 1.05)):
        q = [(-0.5 * w, -h), (0.5 * w, -h), (0.36 * w, -0.25 * h), (0.27 * w, 0.0), (-0.27 * w, 0.0), (-0.36 * w, -0.25 * h)]
        rings.append([(-x * k, y, top - d + (z if d < 0.5 * h else 0.4 * z)) for x, z in q])
    V, F = _loft(rings)
    return out.add(V, F, "steel_sleeper")


# --------------------------------------------------------------------------------------------------------------------
# fastenings: one side of one rail. ``o`` = m from the rail's middle outwards, the foot's edge at ``f``
# --------------------------------------------------------------------------------------------------------------------

def _hex(s: Shape, at, size, high, sides=6, mat="steel", washer=0.0, phase=0.0):
    x, y, z = at
    if washer:
        s.add(*_turned([(0.5 * washer, 0.0), (0.5 * washer, 0.004)], 14, (x, y, z)), mat)
        z += 0.004
    r = size / math.sqrt(3) if sides == 6 else size / math.sqrt(2)
    s.add(*_turned([(r, 0.0), (r, 0.8 * high), (0.86 * r, high)], sides, (x, y, z), phase), mat)


def _w_clip(rail: RT.Rail, level: str) -> Shape:
    """A bent spring under one big screw, on a guide plate: its two arms press on the rail's foot."""
    s, f = Shape(), 0.5 * rail.foot
    base = -rail.height - PAD
    toe = -rail.height + 0.011                                 # the foot's top at its edge
    if level == "mid":
        s.add(*_box(-0.055, 0.055, f + 0.004, f + 0.078, base, base + 0.028), "steel")
        s.add(*_box(-0.02, 0.02, f + 0.015, f + 0.05, base + 0.028, base + 0.055), "steel")
        return s
    # the guide plate: low at the rail, up to the shoulder of the sleeper
    s.add(*_prism([(f + 0.002, base), (f + 0.088, base), (f + 0.088, base + 0.018), (f + 0.070, base + 0.020), (f + 0.062, base + 0.012),
                   (f + 0.048, base + 0.012), (f + 0.040, base + 0.020), (f + 0.002, base + 0.016)], -0.054, 0.054), "pad")
    a = [(-0.034, -0.016, toe + 0.008), (-0.050, 0.002, toe + 0.010), (-0.064, 0.030, base + 0.028), (-0.058, 0.055, base + 0.019),
         (-0.040, 0.062, base + 0.020), (-0.024, 0.052, base + 0.026), (-0.019, 0.026, base + 0.034), (-0.017, 0.002, toe + 0.022),
         (-0.008, -0.011, toe + 0.023)]
    path = [(x, f + o, z) for x, o, z in a] + [(-x, f + o, z) for x, o, z in a[::-1]]
    s.add(*_wire(path, 0.0066, 8 if level == "close" else 5, 2 if level == "close" else 0), "steel", True)
    at = (0.0, f + 0.024, base + 0.0415)
    if level == "close":
        s.add(*_turned([(0.012, -0.040), (0.012, 0.002)], 10, at), "steel", True)
    _hex(s, at, 0.039, 0.024, 6, washer=0.052 if level == "close" else 0.0, phase=0.3)
    return s


def _e_clip(rail: RT.Rail, level: str) -> Shape:
    """A curled bar driven along the rail into a cast shoulder: its toe presses on the foot."""
    s, f = Shape(), 0.5 * rail.foot
    base, toe = -rail.height - PAD, -rail.height + 0.012
    if level == "mid":
        s.add(*_box(-0.05, 0.05, f - 0.012, f + 0.06, base, base + 0.045), "steel")
        return s
    s.add(*_box(-0.030, 0.034, f + 0.004, f + 0.062, base, base + 0.040, 0.006), "steel")
    s.add(*_box(-0.024, 0.026, f + 0.022, f + 0.060, base + 0.036, base + 0.052, 0.008), "steel")
    a = [(-0.048, 0.042, 0.030), (0.040, 0.042, 0.030), (0.074, 0.042, 0.036), (0.082, 0.030, 0.056), (0.066, 0.012, 0.070),
         (0.038, 0.004, 0.066), (0.010, 0.016, 0.062), (-0.018, 0.046, 0.060), (-0.044, 0.050, 0.062), (-0.054, 0.026, 0.060),
         (-0.042, 0.000, 0.047), (-0.018, -0.020, toe - base + 0.011), (0.008, -0.022, toe - base + 0.010)]
    s.add(*_wire([(x, f + o, base + z) for x, o, z in a], 0.0098, 8 if level == "close" else 5, 2 if level == "close" else 0), "steel", True)
    s.add(*_box(-0.045, 0.045, f - 0.026, f + 0.002, toe - 0.001, toe + 0.007), "pad")        # its nylon insulator
    return s


def _blade_clip(rail: RT.Rail, level: str) -> Shape:
    """One curved spring blade under a bolt with its nut."""
    s, f = Shape(), 0.5 * rail.foot
    base, toe = -rail.height - PAD, -rail.height + 0.012
    if level == "mid":
        s.add(*_box(-0.035, 0.035, f - 0.02, f + 0.08, base, base + 0.04), "steel")
        return s
    s.add(*_box(-0.045, 0.045, f + 0.002, f + 0.024, base, toe + 0.004, 0.003), "pad")
    s.add(*_box(-0.045, 0.045, f - 0.022, f + 0.004, toe, toe + 0.007), "pad")
    o = np.linspace(-0.020, 0.082, 9 if level == "close" else 5)
    z = toe + 0.008 + 0.014 * np.sin(np.pi * np.clip((o + 0.020) / 0.102, 0, 1)) - (toe - base) * 0.62 * np.clip(o / 0.082, 0, 1)
    up = [(f + a, b + 0.008) for a, b in zip(o, z)]
    down = [(f + a, b) for a, b in zip(o, z)]
    s.add(*_prism(down + up[::-1], -0.032, 0.032), "steel")
    k = float(np.interp(0.036, o, z)) + 0.008
    s.add(*_turned([(0.011, -0.03), (0.011, 0.046), (0.009, 0.050)], 10, (0, f + 0.036, k)), "steel", True)
    _hex(s, (0, f + 0.036, k), 0.036, 0.022, washer=0.044)
    return s


def _plate_side(rail: RT.Rail, level: str, screws: bool = True) -> Shape:
    """A ribbed plate's half: rib, stiff clamp under a T-bolt with its spring ring, two coach screws in the timber."""
    s, f = Shape(), 0.5 * rail.foot
    low, top = -rail.height - PLATE - 0.004, -rail.height - 0.004                 # under and on the plate
    toe, end = -rail.height + 0.011, 0.176
    if level == "mid":
        s.add(*_box(-0.08, 0.08, 0.0, end, low, top), "steel")
        s.add(*_box(-0.03, 0.03, f - 0.015, f + 0.045, top, top + 0.055), "steel")
        return s
    s.add(*_box(-0.080, 0.080, 0.0, end, low, top, 0.003), "steel")
    s.add(*_box(-0.080, 0.080, f + 0.002, f + 0.024, top, top + 0.036, 0.004), "steel")
    # the clamp stands on the plate behind the rib and on the foot in front of it
    c = [(f - 0.020, toe + 0.002), (f + 0.001, toe + 0.002), (f + 0.001, top + 0.040), (f + 0.026, top + 0.040),
         (f + 0.026, top), (f + 0.046, top), (f + 0.046, top + 0.044), (f + 0.038, top + 0.053), (f - 0.010, top + 0.053), (f - 0.020, top + 0.046)]
    s.add(*_prism(c, -0.032, 0.032), "steel")
    at = (0.0, f + 0.013, top + 0.053)
    s.add(*_turned([(0.011, 0.0), (0.011, 0.055), (0.0085, 0.060)], 8 if level == "near" else 12, at), "steel", True)
    if level == "close":
        s.add(*_wire([(0.0155 * math.cos(q), at[1] + 0.0155 * math.sin(q), at[2] + 0.005 + 0.0016 * q) for q in np.linspace(0, 6.0, 15)],
                     0.0045, 6), "steel", True)
    _hex(s, (0.0, at[1], at[2] + (0.013 if level == "close" else 0.008)), 0.036, 0.024, phase=0.4)
    if screws:
        for k, x in enumerate((-0.052, 0.052)):
            y = end - 0.030
            s.add(*_turned([(0.021, 0.0), (0.021, 0.005), (0.014, 0.009)], 10 if level == "near" else 16, (x, y, top)), "steel", True)
            _hex(s, (x, y, top + 0.008), 0.024, 0.026, 4, phase=0.35 + 0.8 * k)
    return s


def _spike_side(rail: RT.Rail, level: str) -> Shape:
    """A rolled tie plate's half with its shoulder, and two cut spikes whose heads reach over the foot."""
    s, f = Shape(), 0.5 * rail.foot
    low, top = -rail.height - PLATE - 0.004, -rail.height - 0.001
    if level == "mid":
        s.add(*_box(-0.10, 0.10, 0.0, 0.17, low, top - 0.004), "steel")
        for x in (-0.055, 0.055):
            s.add(*_box(x - 0.014, x + 0.014, f - 0.014, f + 0.022, top, top + 0.026), "steel")
        return s
    s.add(*_prism([(0.0, low), (0.178, low), (0.178, low + 0.009), (f + 0.030, top + 0.001), (f + 0.018, top + 0.011), (f + 0.003, top + 0.011),
                   (f + 0.003, top), (0.0, top)], -0.099, 0.099), "steel")
    for k, x in enumerate((-0.055, 0.055)):
        up = 0.004 + 0.007 * k                                 # one of them has worked up a little
        s.add(*_box(x - 0.008, x + 0.008, f + 0.003, f + 0.019, low, top + 0.014 + up), "steel")
        z = top + 0.013 + up
        V, F = _prism([(f - 0.018, z), (f + 0.020, z + 0.001), (f + 0.026, z + 0.012), (f + 0.012, z + 0.021), (f - 0.006, z + 0.014)],
                      x - 0.0135, x + 0.0135)
        s.add(V, F, "steel")
    return s


FASTENINGS = {"w_clip": _w_clip, "e_clip": _e_clip, "blade_clip": _blade_clip, "plate": _plate_side, "spike": _spike_side}


def _anchor(rail: RT.Rail, wide: float) -> Shape:
    """A rail anchor: a bar clipped round the foot, hard against the sleeper."""
    s, f, x = Shape(), 0.5 * rail.foot, 0.5 * wide + 0.012
    z = -rail.height
    s.add(*_wire([(x, -f - 0.012, z + 0.022), (x, -f - 0.014, z - 0.004), (x, -0.5 * f, z - 0.013), (x, 0.5 * f, z - 0.013),
                  (x, f + 0.014, z - 0.004), (x, f + 0.012, z + 0.022), (x, f - 0.020, z + 0.030)], 0.009, 6, 1), "steel", True)
    return s


def fastened(t: RT.TrackType, level: str) -> Shape:
    """All fastenings of one tie, both sides of every rail, leaning with the rails."""
    out = Shape()
    make = FASTENINGS.get(t.fastening)
    if make is None or level == "far":
        return out
    rail = RT.RAILS[t.rail]
    half = make(rail, level)
    flip = np.diag([-1.0, -1.0, 1.0, 1.0])                     # half a turn about the rail
    for y in rail_places(t):
        sg = 1.0 if y > 0 else -1.0
        a = sg * math.atan(1.0 / t.lean) if t.lean else 0.0    # the rail's top leans to the middle
        c, n = math.cos(a), math.sin(a)
        M = np.array([[1, 0, 0, 0], [0, c, -n, y], [0, n, c, 0], [0, 0, 0, 1.0]])
        out.join(half, M)
        out.join(half, M @ flip)
        if t.fastening in ("w_clip", "e_clip", "blade_clip") and level in ("close", "near"):
            f = 0.5 * rail.foot                                # the pad under the foot: a dark line
            pad = Shape().add(*_box(-0.085, 0.085, -f + 0.002, f - 0.002, -rail.height - PAD, -rail.height + 0.0005), "pad")
            out.join(pad, M)
        if t.fastening == "spike" and level == "close" and t.id.startswith("us"):
            out.join(_anchor(rail, RT.SLEEPERS[t.sleeper].wide), M)
    return out


@lru_cache(maxsize=256)
def _tie(type_id: str, variant: int, level: str, age: str) -> Shape:
    t = RT.need(RT.TYPES, type_id, "kind of track")
    s = RT.SLEEPERS[t.sleeper]
    out = Shape()
    if not s.long:
        if t.bed != "slab":
            return out                                         # in paving: nothing to see
        for y in rail_places(t)[:2]:                           # slab track: a block under each rail
            b = RT.Sleeper("block", "", 0.62, 0.30, 0.16)
            out.join(_concrete(b, t, level, 0.62, y, [y]))
        return out.join(fastened(t, level))
    if s.blocks == 2:
        body = _two_block(s, t, level)
    elif s.id in RT.SAWN:
        body = _timber(s, t, level, variant, age)
    elif s.id == "steel":
        body = _trough(s, t, level)
    else:
        body = _concrete(s, t, level)
    out.join(body, _placed(body, *lie(t, variant, age)))
    return out.join(fastened(t, level))


def tie(type_id: str, variant: int = 0, level: str = "close", age: str = "") -> Shape:
    """One sleeper with its fastenings (see the module's text). ``age``: NEW, SLIGHT, WORN; "" = the kind's usual one."""
    return _tie(type_id, int(variant) % VARIANTS, level, age or OF_TYPE[RT.TYPES[type_id].age])


def bearer(type_id: str, level: str = "close", age: str = "") -> Shape:
    """A turnout's long sleeper, ``BEARER`` m, without fastenings."""
    t = RT.need(RT.TYPES, type_id, "kind of track")
    s = RT.SLEEPERS[t.sleeper]
    if not s.long:
        return Shape()
    long = RT.Sleeper(s.id, s.words, BEARER, s.wide, s.high) if s.blocks != 2 and s.id != "steel" else RT.Sleeper("plain", "", BEARER, 0.30, 0.20)
    if s.id in RT.SAWN:
        return _timber(long, t, level, 0, age or OF_TYPE[t.age])
    return _concrete(long, t, level, BEARER, 0.0, [])


# --------------------------------------------------------------------------------------------------------------------
# weeds
# --------------------------------------------------------------------------------------------------------------------

def weed(variant: int, level: str = "close") -> Shape:
    """A weed 1 high: grass (0, 1), an upright plant with narrow leaves (2, 3), a low broad one (4, 5)."""
    from . import ground_pieces as G
    rng = np.random.default_rng(700 + variant)
    out = Shape()
    if variant < 2:
        V, F, _k = G.tuft(40 + variant)
        F = np.asarray(F)
        return out.add(V, F, "weed", False, np.repeat(rng.random(len(V) // 7 + 1), 7)[:len(V)])
    stems = 5 if variant < 4 else 9
    leaves = {"close": 16, "near": 11, "mid": 6}.get(level, 6)
    for q in range(stems):
        a = 2 * math.pi * (q + rng.random()) / stems
        lean, high = (0.22, rng.uniform(0.55, 1.0)) if variant < 4 else (1.15, rng.uniform(0.5, 0.95))
        d = np.array([math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean)])
        side = np.array([-math.sin(a), math.cos(a), 0.0])
        s = np.linspace(0, 1, 5)
        way = s[:, None] * d * high + (s ** 2)[:, None] * np.array([0, 0, -0.18 * high * math.sin(lean)])
        w = 0.010 * (1.2 - s)
        V = np.concatenate([way - side * w[:, None], way + side * w[:, None]])
        i = np.arange(4)
        out.add(V, np.stack([i, i + 5, i + 6, i + 1], 1), "weed", False, rng.random())
        for k in range(leaves):
            u = 0.12 + 0.88 * (k + rng.random()) / leaves
            at = np.array([np.interp(u, s, way[:, c]) for c in range(3)])
            b = a + rng.uniform(-2.6, 2.6)
            long = (0.20 if variant < 4 else 0.30) * (1.25 - 0.7 * u) * rng.uniform(0.7, 1.2)
            wide = long * (0.16 if variant < 4 else 0.30)
            e = np.array([math.cos(b), math.sin(b), rng.uniform(0.1, 0.8)])
            e /= np.linalg.norm(e)
            f = np.cross(e, (0, 0, 1.0))
            f /= np.linalg.norm(f)
            drop = np.array([0, 0, -0.25 * long])
            V = np.array([at, at + e * 0.45 * long + f * wide, at + e * long + drop, at + e * 0.45 * long - f * wide])
            out.add(V, np.array([[0, 1, 2], [0, 2, 3]]), "weed", False, rng.random())
    return out


# --------------------------------------------------------------------------------------------------------------------
# joints
# --------------------------------------------------------------------------------------------------------------------

def fishplates(rail_id: str, level: str = "close") -> Shape:
    """A bolted joint at x = 0: two plates in the web, four bolts with their nuts; the rail's gap is the rail's own."""
    r = RT.need(RT.RAILS, rail_id, "rail")
    d = P.DRAWN.get(rail_id, P.Drawing())
    s, H = Shape(), r.height
    half = 0.23 if H < 0.15 else 0.26
    w = 0.5 * r.web
    up = -(d.deep or 310 * H) / 1000 + 0.030 / d.under - 0.001
    low = -H + d.rise / 1000 - 0.034 / d.foot_in + 0.001
    if level in ("mid", "far"):
        for sg in (1, -1):
            s.add(*_box(-half, half, *sorted((sg * w, sg * (w + 0.026))), low, up), "steel")
        return s
    for sg in (1, -1):
        q = [(w + 0.030, low), (w + 0.032, low + 0.012), (w + 0.017, low + 0.024), (w + 0.015, up - 0.018), (w + 0.024, up - 0.009),
             (w + 0.026, up), (w + 0.001, up - 0.008), (w + 0.001, low + 0.010)]
        if sg < 0:
            q = [(-y, z) for y, z in q[::-1]]
        V, F = _prism(q, -half, half)
        s.add(V, F, "steel")
    z = 0.5 * (low + up)
    for k, x in enumerate((-0.19 if H > 0.15 else -0.17, -0.06, 0.06, 0.19 if H > 0.15 else 0.17)):
        sg = 1 if k % 2 else -1                                # nuts and heads by turns
        for side, size, high in ((sg, 0.036, 0.024), (-sg, 0.034, 0.015)):
            b = Shape()
            if side == sg:
                b.add(*_turned([(0.011, 0.0), (0.011, 0.042), (0.009, 0.045)], 10, (0, 0, 0)), "steel", True)
            _hex(b, (0, 0, 0), size, high, 6 if side == sg else 4, washer=0.042, phase=0.7 * k)
            # stand the bolt sideways: its z to the plate's side
            M = np.array([[1, 0, 0, x], [0, 0, side, side * (w + 0.016)], [0, -side, 0, z], [0, 0, 0, 1.0]])
            s.join(b, M)
    return s


# --------------------------------------------------------------------------------------------------------------------
# which joints lie where
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Joints:
    """``long`` m of rail between two joints; ``gap`` m open; ``bolted`` or welded (a ground patch); ``staggered``: the right
    rail's joints half a rail further."""
    long: float
    gap: float = 0.0
    bolted: bool = False
    staggered: bool = False


def joints_of(t: RT.TrackType) -> Joints:
    """The usual ones of a kind of track (REF 1.6; which old track has bolted joints: 1.10)."""
    if t.bed != "ballast":
        return Joints(120.0)
    if t.id.startswith("us") and t.fastening == "spike":
        return Joints(11.9, 0.007, True, True) if t.age == "old" else Joints(120.0)
    if t.fastening in ("plate", "spike") and t.age == "old":
        return Joints(18.3 if t.id.startswith("uk") else 15.0, 0.007, True)
    if RT.RAILS[t.rail].mass < 25:
        return Joints(9.0, 0.006, True)
    return Joints(120.0)
