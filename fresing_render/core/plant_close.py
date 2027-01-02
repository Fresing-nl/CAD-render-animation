"""The close-up form of a plant (task 0818c, the rule in ``tasks/0918``): for a camera 0.5 – 5 m away. Pure Python + NumPy.

``shape(plant id, variant, ground=None)`` → a :class:`CloseBuf`: the SAME plant as its near version – the same trunk, the same
branches, twigs and fronds at the same places (``plant_ways`` grows them, this file only draws them) – with

* bark that has depth of its own: furrows, plates, peeling layers, leaf scars, old leaf bases, thorns;
* branches that swell where they leave the wood and thin out in a curve;
* every leaf folded along its midrib, bent, twisted and coloured by itself – feathered and hand-shaped ones as such;
* roots that run into the ground, dead sticks, fruit, and fallen leaves lying on the ground.

**What a kind looks like up close is a row of numbers** (:class:`Close`; ``core/plant_sets.Plant.close``), as its way of growing
is. A plant without a row of its own gets its way's (``READY`` says which ones the owner has seen). ``ground(x, y)`` = the
ground's height round the foot (m, 0 at the foot): roots and fallen leaves follow it.

Every face carries a number (a leaf's own shade; below ``DRY`` dry), every face corner where it lies (``uv``: on bark metres round
and along, on a leaf -1 … 1 across and 0 … 1 along), every point how deep it lies in the bark (``deep`` 0 … 1) and a tone (``tone``).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from . import plant_shapes as P
from . import plant_ways as W
from .plant_shapes import _unit

MOST = 600_000                    # triangles of a tree at most (tasks/0918: the rule)
DRY = 0.05                        # leaves whose number is below this are dry
READY = ("coconut_palm", "date_palm", "umbrella_acacia", "river_red_gum", "kapok")    # drawn and looked at close by


@dataclass(frozen=True)
class Close:
    """What a kind looks like from close by. Sizes in m."""
    bark: str = "furrow"          # BARKS: furrow | peel | scar | boots | smooth
    depth: float = 0.012          # how deep its relief is
    cell: float = 0.035           # how wide a plate or a patch is
    long: float = 4.5             # … and how many times longer than wide
    twist: float = 0.0            # turns round the trunk per m
    rough_foot: float = 0.0       # peel: m of rough old bark at the foot
    tints: tuple = ()             # more colours of its bark (linear): patches, lichen
    lobes: int = 6                # swellings at the foot, each a root
    roots: float = 1.4            # m the roots run along the ground before they go under (0 = none to see)
    thorns: int = 0               # conical ones on the trunk
    spikes: float = 0.0           # m: long thorns in pairs on the twigs
    leaf: str = "blade"           # LEAVES: blade | feather (twice feathered) | hand
    sickle: float = 0.0           # how much a leaf curves sideways
    dry: float = 0.03             # share of dry leaves
    sticks: int = 45              # dead ones in the crown
    pods: int = 0                 # fruit in the crown
    pod: str = "nut"              # nut | coil | cup
    litter: int = 650             # fallen leaves
    litter_far: float = 3.2       # m round the foot
    strips: int = 0               # hanging strips of bark


BARKS = ("furrow", "peel", "scar", "boots", "smooth")
LEAVES = ("blade", "feather", "hand")


class CloseError(ValueError):
    """A plant without a close-up form, or a number that does not exist, in words."""


class CloseBuf(P.MeshBuf):
    """A ``MeshBuf`` that also knows where every face corner lies on its leaf or bark and how deep every point is."""

    def __init__(self):
        super().__init__()
        self._uv: list = []
        self._deep: list = []
        self._tone: list = []

    def add(self, verts, faces, mat, u=None, uv=None, deep=None, tone=None):
        verts = np.asarray(verts, np.float32).reshape(-1, 3)
        n = len(verts)
        for keep, a, plain in ((self._deep, deep, 0.0), (self._tone, tone, 0.5)):
            keep.append(np.full(n, plain, np.float32) if a is None else np.broadcast_to(np.asarray(a, np.float32), (n,)))
        base = self.n
        self.v.append(verts)
        self.n += n
        self.faces(faces, mat, base, u, uv)
        return base

    def faces(self, faces, mat, base=0, u=None, uv=None):
        faces = np.asarray(faces, np.int32)
        if len(faces):
            super().faces(faces, mat, base, u)
            self._uv.append(np.zeros((faces.size, 2), np.float32) if uv is None else np.asarray(uv, np.float32).reshape(-1, 2))

    def points(self) -> tuple:
        """(deep, tone) of every point."""
        return np.concatenate(self._deep), np.concatenate(self._tone)

    def corners(self) -> np.ndarray:
        return np.concatenate(self._uv)


# ---------------------------------------------------------------------------------------------- noise


def _hash(i, j, k, seed: int):
    """0 … 1 of whole numbers, the same on every PC."""
    h = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (seed * 2654435761 % (1 << 31))
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0x1000000)


def noise(p, seed: int = 0):
    """Smooth noise -1 … 1 at the points ``p`` (n x 3), one bump per 1."""
    c = np.floor(p).astype(np.int64)
    f = p - c
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if d else 1 - f[:, 2])
                out = out + w * _hash(c[:, 0] + a, c[:, 1] + b, c[:, 2] + d, seed)
    return 2.0 * out - 1.0


def fbm(p, seed: int = 0, octaves: int = 3):
    out, amp, whole = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * noise(p * 2.03 ** o, seed + 31 * o)
        whole += amp
        amp *= 0.5
    return out / whole


def cells(p, seed: int = 0):
    """(distance to the border between two cells 0 …, the cell's own number 0 … 1) at the points ``p``."""
    c = np.floor(p).astype(np.int64)
    n = len(p)
    d1, d2, own = np.full(n, 9.0), np.full(n, 9.0), np.zeros(n)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for e in (-1, 0, 1):
                q = c + np.array((a, b, e))
                at = np.stack([q[:, x] + 0.1 + 0.8 * _hash(q[:, 0], q[:, 1], q[:, 2], seed + 7 * x + 1) for x in range(3)], 1)
                d = np.sqrt(((p - at) ** 2).sum(1))
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                own = np.where(near, _hash(q[:, 0], q[:, 1], q[:, 2], seed + 99), own)
                d1 = np.where(near, d, d1)
    return d2 - d1, own


def _step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------- bark


def relief(c: Close, p, s, seed: int, r, extra=None):
    """(m out of the bark's middle, deep 0 … 1, tone 0 … 1) at the points ``p`` = (x, y round the branch, m along it)."""
    size = np.clip(np.asarray(r) / 0.12, 0.12, 1.0)              # a thin branch has a finer bark
    if c.twist:
        a = 2 * math.pi * c.twist * s
        p = np.column_stack([p[:, 0] * np.cos(a) - p[:, 1] * np.sin(a), p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a), p[:, 2]])
    if c.bark == "furrow":
        return _furrow(p, c.depth * size, c.cell, c.long, seed)
    if c.bark == "peel":
        h, deep, tone = _peel(p, c, seed)
        h = h * size
        if c.rough_foot:
            up = s - c.rough_foot * (1.0 + 0.5 * noise(p * np.array((3.2, 3.2, 0.5)), seed + 5) + 0.45 * noise(p * np.array((16.0, 16.0, 1.6)), seed + 6)
                                       + 0.15 * noise(p * np.array((50.0, 50.0, 6.0)), seed + 7))
            h2, d2, t2 = _furrow(p, 0.020 * size, 0.036, 5.0, seed + 3)
            k = 1.0 - _step(up, -0.06, 0.02)
            h = h * (1 - k) + (h2 + 0.016) * k
            deep = deep * (1 - k) + (0.45 + 0.55 * d2) * k
            tone = np.where(k > 0.5, 2.0 + t2, tone)               # above 1: the rough bark's own colour
        return h, deep, tone
    if c.bark in ("scar", "boots"):
        return _scars(p, s, c, seed, r, extra)
    q = p / np.array((0.10, 0.10, 0.030))                       # smooth: fine folds across, a few long shallow furrows
    f = fbm(q, seed, 3)
    long_ = noise(p / np.array((0.07, 0.07, 0.9)), seed + 9)
    rut = np.exp(-(long_ / 0.09) ** 2)
    pits, own = cells(p / np.array((0.032, 0.032, 0.014)), seed + 4)
    spot = np.where(own > 0.80, _step(pits, 0.30, 0.62), 0.0)     # corky spots in rows
    return c.depth * size * (0.45 * f - 0.6 * rut + 0.35 * spot), np.clip(0.10 + 0.55 * rut + 0.25 * spot - 0.2 * f, 0, 1), \
        np.clip(0.5 + 0.8 * fbm(p / np.array((0.22, 0.22, 0.6)), seed + 6), 0, 1)


def _furrow(p, depth, cell: float, long: float, seed: int):
    """Long cracks that run up the trunk, wander, part and meet again; between them flat ridges, split across now and then."""
    q = p / np.array((cell * 2.2, cell * 2.2, cell * 2.2 * long))
    q = q + 0.17 * np.column_stack([noise(q * np.array((0.9, 0.9, 2.2)) + 11, seed), noise(q * np.array((0.9, 0.9, 2.2)) + 37, seed + 1),
                                    noise(q * 0.8 + 5, seed + 2)])
    n1, n2 = noise(q, seed + 20), noise(q * np.array((1.9, 1.9, 1.0)) + 17, seed + 21)
    c1, c2 = np.exp(-(n1 / 0.12) ** 2), 0.75 * np.exp(-(n2 / 0.11) ** 2)      # wide and deep · narrower
    f, own = cells(p / np.array((cell * 1.4, cell * 1.4, cell * 4.2)) + 0.4 * n1[:, None], seed + 8)
    c3 = 0.40 * (1.0 - _step(f, 0.0, 0.09))                        # the ridges break across
    crack = np.maximum(np.maximum(c1, c2), c3)
    grain = fbm(p / np.array((0.005, 0.005, 0.040)), seed + 4, 2)
    lump = fbm(p / np.array((0.020, 0.020, 0.035)), seed + 5, 2)
    h = depth * (0.25 + 0.22 * own - 1.15 * crack + 0.12 * lump + 0.13 * grain)
    return h, np.clip(1.08 * crack - 0.05 + 0.16 * lump + 0.10 * grain, 0.0, 1.0), np.clip(0.22 + 0.55 * own + 0.25 * lump, 0, 1)


def _peel(p, c: Close, seed: int):
    """Smooth bark that comes off in patches: layers a few mm thick, each with its own colour and a sharp edge."""
    q = p / np.array((c.cell, c.cell, c.cell * c.long))
    q = q + 0.35 * np.column_stack([noise(q * 2.1, seed + 1), noise(q * 2.1 + 9, seed + 2), noise(q * 1.4 + 4, seed + 3)])
    f = 0.5 + 0.95 * fbm(q, seed, 3)
    x = np.clip(f, 0.0, 0.999) * 5.0
    level = np.floor(x)
    edge = x - level
    lip = _step(edge, 0.0, 0.07)                               # the edge of the layer above
    tone = _hash(level.astype(np.int64), level.astype(np.int64) * 0 + 3, level.astype(np.int64) * 0, seed + 5)
    fine = fbm(p / np.array((0.030, 0.030, 0.045)), seed + 6, 3)
    h = c.depth * (level - 1.0 + lip) + 0.0012 * fine + 0.004 * noise(p / 0.16, seed + 7)
    pits, own = cells(p / 0.020, seed + 8)
    pit = np.where(own > 0.86, _step(pits, 0.25, 0.6), 0.0)
    return h - 0.0012 * pit, np.clip(0.75 * np.exp(-(edge / 0.035) ** 2) + 0.5 * pit + 0.15 * fine, 0, 1), np.clip(tone + 0.10 * fine, 0, 0.999)


def _scars(p, s, c: Close, seed: int, r, step):
    """A palm's stem: the scar of every old leaf runs round it as a slanted, sickle-shaped band; long cracks near the foot."""
    step = step or 0.15
    n = int(max(float(s.max()), 1.0) / step) + 4
    rng = np.random.default_rng(seed + 400)
    z = -0.4 + np.cumsum(step * rng.uniform(0.72, 1.28, n))
    a = np.arctan2(p[:, 1], p[:, 0])
    i = np.clip(np.searchsorted(z, s) - 1, 0, n - 2)
    turn, tilt = rng.uniform(0, 6.28, n), step * rng.uniform(0.10, 0.30, n)
    wavy = 0.012 * noise(p / np.array((0.05, 0.05, 0.3)), seed + 2)
    x = s + wavy + tilt[i] * np.cos(a - turn[i])                   # each ring slants its own way
    i = np.clip(np.searchsorted(z, x) - 1, 0, n - 2)
    up = x - z[i]
    band = 0.020 + 0.016 * (0.5 + 0.5 * np.cos(a - turn[i]))        # widest where the leaf sat
    lip = np.exp(-((up - band) / 0.006) ** 2)
    scar = 1.0 - _step(up, band * 0.8, band * 1.15)
    arc = p[:, :2] / np.maximum(np.hypot(p[:, 0], p[:, 1]), 1e-6)[:, None] * np.asarray(r)[:, None]
    line = noise(np.column_stack([arc / 0.030, p[:, 2] / 0.42]), seed + 3)
    foot = 0.35 + 0.65 * np.exp(-np.maximum(s, 0) / 1.6)
    crack = np.exp(-(line / 0.075) ** 2) * _step(noise(np.column_stack([arc / 0.09, p[:, 2] / 0.5]) + 7, seed + 4), -0.25, 0.25) * foot
    grain = fbm(np.column_stack([arc / 0.006, p[:, 2] / 0.10]), seed + 5, 2)
    h = c.depth * (0.75 * lip - 0.55 * scar + 0.18 * grain - 1.5 * crack + 0.35 * noise(p / 0.10, seed + 6))
    return h, np.clip(0.55 * scar + crack + 0.12 * grain - 0.2 * lip, 0, 1), np.clip(0.5 + 0.5 * fbm(p / 0.17, seed + 7) + 0.12 * grain, 0, 1)


def _frames(line):
    """Two directions square to a line at every point, carried along it (no jump where it bends)."""
    d = _unit(np.gradient(line, axis=0))
    s = np.empty_like(line)
    a = np.array((1.0, 0.0, 0.0)) if abs(d[0][0]) < 0.9 else np.array((0.0, 1.0, 0.0))
    for i in range(len(line)):
        a = a - d[i] * float(a @ d[i])
        a = a / max(float(np.linalg.norm(a)), 1e-9)
        s[i] = a
    return s, np.cross(d, s)


def _resample(pts, radii, step: float):
    """The line as a smooth curve through its points, a point about every ``step`` m: (points, radii, m along it)."""
    pts, radii = np.asarray(pts, float), np.asarray(radii, float)
    L = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    keep = np.concatenate([[True], L > 1e-5])
    pts, radii = pts[keep], radii[keep]
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    if len(pts) < 2:
        return pts, radii, s
    m = np.gradient(pts, s, axis=0) if len(pts) > 2 else np.repeat((pts[1:] - pts[:1]) / s[-1], 2, 0)
    x = np.linspace(0, s[-1], max(int(math.ceil(s[-1] / step)), 1) + 1)
    x = np.unique(np.concatenate([x, s])) if step > float(np.diff(s).min()) * 0.6 else x
    i = np.clip(np.searchsorted(s, x, side="right") - 1, 0, len(s) - 2)
    h = (s[i + 1] - s[i])[:, None]
    t = ((x - s[i])[:, None]) / h
    Q = (2 * t ** 3 - 3 * t ** 2 + 1) * pts[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (-2 * t ** 3 + 3 * t ** 2) * pts[i + 1] \
        + (t ** 3 - t ** 2) * h * m[i + 1]
    return Q, np.interp(x, s, radii), x


def skin(b: CloseBuf, line, radii, along, mat: str, sides: int, c: Close | None, seed: int, body=None, extra=None, lift=0.0, cap=True,
         taper_in=0.0):
    """A round body along ``line`` with the bark's relief in its shape. ``body(angle, m along)`` → x its radius (root lobes)."""
    line, radii = np.asarray(line, float), np.asarray(radii, float)
    k = len(line)
    s, q = _frames(line)
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    A, Z = np.tile(a, k), np.repeat(np.asarray(along, float), sides)
    r = np.repeat(radii, sides)
    if body is not None:
        r = r * body(A, Z)
    ca, sa = np.cos(A), np.sin(A)
    deep = tone = None
    out = r
    if c is not None:
        h, deep, tone = relief(c, np.column_stack([r * ca, r * sa, Z]), Z, seed, r, extra)
        if taper_in:                                           # its first metres lie inside the wood it leaves
            h = h * _step(Z - float(along[0]), 0.0, taper_in)
        out = r + np.minimum(h, 0.5 * r) + lift
    V = np.repeat(line, sides, 0) + (out * ca)[:, None] * np.repeat(s, sides, 0) + (out * sa)[:, None] * np.repeat(q, sides, 0)
    j, i = np.meshgrid(np.arange(k - 1), np.arange(sides), indexing="ij")
    j, i = j.ravel(), i.ravel()
    i2 = (i + 1) % sides
    F = np.stack([j * sides + i, j * sides + i2, (j + 1) * sides + i2, (j + 1) * sides + i], 1)
    R = radii[j] * 2 * math.pi / sides
    al = np.asarray(along, float)
    uv = np.stack([np.stack([i * R, al[j]], 1), np.stack([(i + 1) * R, al[j]], 1), np.stack([(i + 1) * R, al[j + 1]], 1),
                   np.stack([i * R, al[j + 1]], 1)], 1)
    end = line[-1:] + (line[-1:] - line[-2:-1]) * 0.25
    base = b.add(np.concatenate([V, end]), F, mat, None, uv, None if deep is None else np.append(deep, 0.5),
                 None if tone is None else np.append(tone, 0.5))
    if cap:
        i = np.arange(sides)
        b.faces(np.stack([(k - 1) * sides + i, (k - 1) * sides + (i + 1) % sides, np.full(sides, k * sides)], 1), mat, base)
    return V.reshape(k, sides, 3)


def trunk(b: CloseBuf, line, radii, mat: str, c: Close, seed: int, tris: int, body=None, extra=None, top_mat=None, top: float = 0.0):
    """A stem: its first 2.6 m with most of the ``tris``, what is above them coarser and coarser."""
    line, radii = np.asarray(line, float), np.asarray(radii, float)
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    L = L + line[0, 2]                                          # m along it, 0 at the ground
    cuts = [L[0], 0.35, 2.6, 7.0, L[-1]]
    parts = [(lo, hi, share) for lo, hi, share in zip(cuts, cuts[1:], (0.15, 0.65, 0.13, 0.07)) if hi - lo > 0.05 and lo < L[-1] - 0.05]
    for lo, hi, share in parts:
        hi = min(hi, L[-1])
        far = min(hi + (0.02 if hi < L[-1] else 0.0), L[-1])
        r_mid = float(np.interp((lo + hi) / 2, L, radii))
        r_max = max(float(np.interp(lo, L, radii)), r_mid)
        area = 2 * math.pi * r_max * (hi - lo)
        res = max(math.sqrt(2.0 * area / (tris * share)), 0.004)
        sides = int(np.clip(round(2 * math.pi * r_max / res), 12, 420))
        n = max(int((far - lo) / (res * 1.25)), 3)
        x = np.linspace(lo, far, n + 1)
        at, _r, _x = _spline(L, line, x)
        m = top_mat if top_mat is not None and lo > top else mat
        skin(b, at, np.interp(x, L, radii), x, m, sides, c, seed, body, extra, cap=far >= L[-1] - 1e-6)


def _spline(L, line, x):
    """The line's points at ``x`` m along it, as a smooth curve."""
    keep = np.concatenate([[True], np.diff(L) > 1e-6])
    L, line = L[keep], line[keep]
    m = np.gradient(line, L, axis=0)
    i = np.clip(np.searchsorted(L, x, side="right") - 1, 0, len(L) - 2)
    h = (L[i + 1] - L[i])[:, None]
    t = (x - L[i])[:, None] / h
    Q = (2 * t ** 3 - 3 * t ** 2 + 1) * line[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (-2 * t ** 3 + 3 * t ** 2) * line[i + 1] \
        + (t ** 3 - t ** 2) * h * m[i + 1]
    return Q, None, x


def _lobes(c: Close, rng, high: float):
    """(the angles of the swellings at the foot, a function of (angle, m along) → x the radius)."""
    az = rng.uniform(0, 6.28) + np.arange(c.lobes) * 2 * math.pi / max(c.lobes, 1) + rng.normal(0, 0.25, c.lobes)
    ph = float(rng.uniform(0, 6.28))
    size, wide = rng.uniform(0.25, 0.60, c.lobes), rng.uniform(0.22, 0.42, c.lobes)

    def body(a, z):
        up = np.exp(-np.maximum(z, 0.0) / high)
        out = np.zeros_like(a)
        for k in range(c.lobes):
            d = np.angle(np.exp(1j * (a - az[k])))
            out = np.maximum(out, size[k] * np.exp(-(d / wide[k]) ** 2))
        return 1.0 + (out - 0.12) * up + 0.035 * np.sin(3 * a + 1.3 * z + ph) + 0.02 * np.sin(5 * a - 0.7 * z)
    return az, body


def _roots(b: CloseBuf, c: Close, rng, foot, r: float, az, mat: str, seed: int, ground):
    """Roots that leave the foot's swellings, wind along the ground half buried, fork, and go under it."""
    own = replace(c, rough_foot=99.0, twist=0.0) if c.bark == "peel" else c
    for k, a in enumerate(az):
        long_ = c.roots * rng.uniform(0.5, 1.25)
        fork_at = rng.uniform(0.25, 0.5)
        for fork in range(3 if rng.random() < 0.5 else 2):
            n = 30
            t = np.linspace(0.0, 1.0, n)
            w = rng.uniform(0, 6.28, 2)
            aa = a + 0.20 * (np.sin(w[0] + 3.0 * t) - math.sin(w[0])) + 0.07 * (np.sin(w[1] + 9.0 * t) - math.sin(w[1]))
            thick = r * rng.uniform(0.17, 0.27) * (1.0 - 0.80 * t ** 0.8)
            if fork:
                aa = aa + (-1) ** fork * 0.9 * np.maximum(t - fork_at, 0) ** 0.8
                thick = thick * 0.65
            d = r * 0.55 + long_ * (0.8 if fork else 1.0) * t
            x, y = foot[0] + np.cos(aa) * d, foot[1] + np.sin(aa) * d
            up = thick * (0.35 - 1.6 * t ** 1.6 + 0.35 * np.sin(w[0] + t * 6.0)) + r * 0.45 * np.exp(-t * long_ / (0.55 * r))
            line, rad, s = _resample(np.column_stack([x, y, ground(x, y) + up - 0.05 * t ** 2.5]), thick, 0.045 if c.leaf == "feather" else 0.03)
            skin(b, line, rad, s + 3.0 * k + fork, mat, 12, own if c.bark != "scar" else None, seed + 50 + k)


def _thorn_cones(b: CloseBuf, c: Close, rng, line, radii, mat: str, body):
    """Conical thorns on a trunk, each on a round corky foot."""
    n = c.thorns
    z = 0.35 + (min(float(line[-1][2]), 14.0) - 0.35) * rng.random(n) ** 1.4
    a = rng.uniform(0, 6.28, n)
    size = rng.uniform(0.014, 0.034, n)
    at = np.column_stack([np.interp(z, line[:, 2], line[:, k]) for k in range(3)])
    r = np.interp(z, line[:, 2], radii) * body(a, z) * 0.985
    o = np.column_stack([np.cos(a), np.sin(a), np.zeros(n)])
    s = np.column_stack([-np.sin(a), np.cos(a), np.zeros(n)])
    up = np.array((0.0, 0.0, 1.0))
    ang = np.linspace(0, 2 * math.pi, 9, endpoint=False)
    rings = ((1.0, 0.0), (0.80, 0.35), (0.42, 0.80), (0.13, 1.45))
    V = np.stack([at + o * (r + size * h)[:, None] + up * (size * h * 0.25)[:, None] + (size * w * math.cos(x))[:, None] * s
                  + (size * w * 1.15 * math.sin(x))[:, None] * up for w, h in rings for x in ang], 1)
    tip = at + o * (r + size * 1.75)[:, None] + up * (size * 0.5)[:, None]
    V = np.concatenate([V, tip[:, None]], 1)
    F = [(q * 9 + i, q * 9 + (i + 1) % 9, (q + 1) * 9 + (i + 1) % 9, (q + 1) * 9 + i) for q in range(3) for i in range(9)]
    m = V.shape[1]
    base = (np.arange(n) * m)[:, None, None]
    deep = np.tile(np.repeat((0.55, 0.30, 0.45, 0.85, 1.0), (9, 9, 9, 9, 1)), n)
    b0 = b.add(V.reshape(-1, 3), (np.asarray(F)[None] + base).reshape(-1, 4), mat, deep=deep, tone=np.repeat(rng.random(n), m))
    b.faces((np.array([(27 + i, 27 + (i + 1) % 9, 36) for i in range(9)])[None] + base).reshape(-1, 3), mat, b0)


def _strips(b: CloseBuf, c: Close, rng, line, radii, mat: str):
    """Long strips of bark that hang from the trunk and the first limbs, curled over."""
    for _ in range(c.strips):
        z = rng.uniform(1.3, min(float(line[-1][2]), 7.0))
        a, L, w = rng.uniform(0, 6.28), rng.uniform(0.35, 1.3), rng.uniform(0.018, 0.050)
        at = np.array([np.interp(z, line[:, 2], line[:, k]) for k in range(3)])
        r = float(np.interp(z, line[:, 2], radii))
        n = 14
        t = np.linspace(0, 1, n)
        o, s = np.array((math.cos(a), math.sin(a), 0.0)), np.array((-math.sin(a), math.cos(a), 0.0))
        off = 0.006 + 0.16 * L * t ** 2 * rng.uniform(0.3, 1.0) + 0.02 * np.sin(t * 9)
        mid = at + o * (r + off)[:, None] - np.array((0, 0, 1.0)) * (L * t)[:, None] + s * (0.05 * np.sin(t * 4 + a))[:, None]
        turn = rng.uniform(-2.5, 2.5) * t ** 2
        x = np.array((-1.0, -0.4, 0.4, 1.0))
        side = s * np.cos(turn)[:, None] + o * np.sin(turn)[:, None]
        nor = o * np.cos(turn)[:, None] - s * np.sin(turn)[:, None]
        wide = w * (1.0 - 0.6 * t ** 3) * (1 + 0.2 * np.sin(t * 13 + a))
        V = mid[:, None] + side[:, None] * (wide[:, None] * x)[:, :, None] - nor[:, None] * ((wide * 0.55)[:, None] * x ** 2)[:, :, None]
        F = [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(n - 1) for i in range(3)]
        b.add(V.reshape(-1, 3), F, mat, uv=[((q % 4) * w, L * (q // 4) / n) for f in F for q in f], deep=0.25 + 0.4 * rng.random(),
              tone=2.0 + rng.random())


# ---------------------------------------------------------------------------------------------- wood and twigs


def wood(b: CloseBuf, starts, Q, par, main, R, c: Close, mat: str, seed: int, tris: int, mat_top=None, top: float = 0.0):
    """The branches that begin at ``starts``: each a smooth curve that swells where it leaves the wood, thick ones with their
    bark's relief."""
    found = []
    for i in starts:
        chain, rad = ([Q[par[i]]], [R[i]]) if par[i] >= 0 else ([], [])
        while i >= 0:
            chain.append(Q[i])
            rad.append(R[i])
            i = main[i]
        if len(chain) > 1:
            found.append((np.array(chain), np.array(rad)))
    size = np.array([float(np.mean(r)) * float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) for p, r in found])
    thick = np.array([r[0] for _p, r in found])
    big = thick > 0.030
    room = tris * 0.55
    whole = size[big].sum() if big.any() else 1.0
    for k, (pts, rad) in enumerate(found):
        if big[k]:
            res = float(np.clip(math.sqrt(2 * 2 * math.pi * size[k] / max(room * size[k] / whole, 60)), 0.010, 0.09))
            line, r, s = _resample(pts, rad, res * 1.5)
            r = r * (1.0 + 0.45 * np.exp(-s / (1.6 * rad[0] + 0.02))) * (1.0 + 0.05 * np.sin(s * 9 + k))
            sides = int(np.clip(2 * math.pi * rad[0] / res, 8, 64))
            m = mat_top if mat_top is not None and pts[0][2] > top else mat
            skin(b, line, r, s + 9.0 + 3.7 * k, m, sides, replace(c, rough_foot=0.0, bark=c.bark), seed + 11 * k, taper_in=3 * rad[0])
        else:
            line, r, s = _resample(pts, rad, 0.16 if rad[0] > 0.012 else 0.4)
            r = r * (1.0 + 0.6 * np.exp(-s / (2.5 * rad[0] + 0.004)))
            skin(b, line, r, s, mat_top if mat_top is not None and pts[0][2] > top else mat, 6 if rad[0] > 0.012 else 4, None, seed)


def _dead_sticks(b: CloseBuf, rng, n: int, Q, par, R, base: float, H: float):
    """Dry twigs without leaves, forked, broken off – in the lower half of the crown."""
    k = np.flatnonzero((par >= 0) & (R < 0.05) & (Q[:, 2] < base + 0.55 * (H - base)))
    if not len(k) or not n:
        return
    for i in rng.choice(k, n):
        d = _unit(_unit(Q[i] - Q[par[i]]) + rng.normal(0, 0.7, 3))
        L, p, r = rng.uniform(0.25, 0.85), Q[i], rng.uniform(0.0022, 0.0055)
        t = np.linspace(0, 1, 7)[:, None]
        kink = np.cumsum(rng.normal(0, 0.035, (7, 3)), 0) * L
        line = p + d * L * t + kink - np.array((0, 0, 0.18)) * L * t ** 2
        skin(b, line, r * (1 - 0.6 * t[:, 0]), t[:, 0] * L, "bark_dead", 5, None, 0)
        for j in rng.integers(1, 6, 3):
            e = _unit(d + rng.normal(0, 0.8, 3))
            q = np.linspace(0, 1, 4)[:, None]
            line2 = line[j] + e * q * L * rng.uniform(0.15, 0.45) + np.cumsum(rng.normal(0, 0.02, (4, 3)), 0) * L
            skin(b, line2, r * 0.6 * (1 - 0.6 * q[:, 0]), q[:, 0], "bark_dead", 4, None, 0)


def _spikes(b: CloseBuf, rng, tw, long_: float, most: int):
    """Long pale thorns in pairs where the leaves sit."""
    n = min(len(tw[0]) * 3, most // 10)
    order = np.argsort(tw[0][:, 2])
    i = order[np.minimum((rng.random(n) ** 1.6 * len(order)).astype(int), len(order) - 1)]
    p, d = P._on_twig(tw, i, rng.uniform(0.05, 0.95, n))
    s, u = P._frames(d)
    a = rng.uniform(0, 6.28, n)
    o = np.cos(a)[:, None] * s + np.sin(a)[:, None] * u
    e = np.cross(d, o)
    short = rng.random(n) < 0.45                             # the other pairs: short and hooked
    L = np.where(short, 0.006, long_ * rng.uniform(0.25, 1.0, n))
    r = np.where(short, 0.0012, 0.0018)
    for sgn in (1.0, -1.0):
        w = _unit(o * 0.75 + e * sgn * 0.8 + d * 0.15)
        x, y = P._frames(w)
        ring = [p + r[:, None] * (math.cos(q) * x + math.sin(q) * y) for q in (0.0, 2.094, 4.189)]
        V = np.stack([*ring, p + w * L[:, None]], 1).reshape(-1, 3)
        F = (np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3)])[None] + (np.arange(n) * 4)[:, None, None]).reshape(-1, 3)
        b.add(V, F, "thorn")


# ---------------------------------------------------------------------------------------------- leaves


def blades(b: CloseBuf, p, way, normal, L, wide, mat: str, u, rng, m: int, outline="oval", sickle=0.0, curl=0.16, fold=0.32, wave=0.05,
           stalk=0.0, keep=None):
    """Leaves as bent, folded surfaces: a sharp midrib, two halves of ``m`` rows, each leaf's curl, twist and curve its own.
    ``p`` the foot, ``way`` where it points, ``normal`` its upper side, ``L`` m long, ``wide`` x that wide."""
    n = len(p)
    if not n:
        return
    ts = np.linspace(0.0, 1.0, m + 1)
    if m > 3:
        ts = ts ** 0.9
    O = np.array(P.OUTLINES[outline])
    prof = np.interp(ts, O[:, 0], O[:, 1])
    if m > 3:                                                  # rounder than its few corners
        prof = 0.5 * prof + 0.5 * np.interp(ts, O[:, 0], O[:, 1]).max() * np.sin(math.pi * np.clip(ts, 0, 1) ** 0.72) ** 0.8
    prof[0] = max(prof[0], 0.02)
    prof[-1] = 0.0
    L = np.asarray(L, float)
    across = _unit(np.cross(normal, way))
    dry = u < DRY
    c1 = curl * rng.uniform(0.2, 1.9, n) + np.where(dry, rng.uniform(0.3, 1.3, n), 0.0)
    tw = rng.normal(0, 0.30, n) + np.where(dry, rng.normal(0, 1.0, n), 0.0)
    fo = fold * rng.uniform(0.5, 1.5, n) + np.where(dry, 0.6, 0.0)
    si = sickle * rng.uniform(0.4, 1.4, n) * np.where(rng.random(n) < 0.5, 1, -1)
    wv, ph = wave * rng.uniform(0.3, 1.6, n), rng.uniform(0, 6.28, n)
    w = np.broadcast_to(np.asarray(wide, float), (n,)) * rng.uniform(0.86, 1.12, n) * np.where(dry, 0.75, 1.0)
    rows = []
    for j, t in enumerate(ts):
        bend = c1 * t                                          # it curls over along its length
        mid = p + way * (L * (stalk + t * (1 - 0.18 * bend ** 2)))[:, None] - normal * (L * c1 * t * t * 0.5)[:, None] \
            + across * (L * si * t * t * 0.5)[:, None]
        a = tw * t
        x = across * np.cos(a)[:, None] + normal * np.sin(a)[:, None]
        up = normal * np.cos(a)[:, None] - across * np.sin(a)[:, None]
        h = L * w * prof[j]
        rip = L * wv * np.sin(ph + t * 9.0) * (0.0 if prof[j] == 0 else 1.0) * w * 2
        lift = h * fo
        right = mid + x * (h * np.cos(fo * 0.6))[:, None] + up * (lift + rip)[:, None]
        left = mid - x * (h * np.cos(fo * 0.6))[:, None] + up * (lift - rip)[:, None]
        rows.append(np.stack([right, mid, mid, left], 1))
    # The final row tapers to a point. Only the two middle vertices have
    # faces, one on either side of the sharp fold.
    k = m * 4 + 2
    V = np.concatenate(rows[:-1] + [rows[-1][:, 1:3]], axis=1)
    base = (np.arange(n) * k)[:, None]
    quads, tris_ = [], []
    for j in range(m):
        o = j * 4
        for lo, hi, right in ((0, 1, True), (2, 3, False)):
            if j == m - 1:
                tris_.append((o + lo, o + hi, o + 4 + (0 if right else 1)))
            else:
                quads.append((o + lo, o + hi, o + 4 + hi, o + 4 + lo))
    xs = np.r_[np.tile((1.0, 0.0, 0.0, -1.0), m), 0.0, 0.0]
    uv = np.column_stack([xs, np.repeat(ts, 4)[:k]])
    q, t3 = np.array(quads).reshape(-1, 4), np.array(tris_)
    b0 = b.add(V.reshape(-1, 3), (base[:, None] + q[None]).reshape(-1, 4), mat, np.repeat(u, len(q)), np.tile(uv[q].reshape(-1, 2), (n, 1)))
    b.faces((base[:, None] + t3[None]).reshape(-1, 3), mat, b0, np.repeat(u, len(t3)), np.tile(uv[t3].reshape(-1, 2), (n, 1)))


def _tiers(near, costs, room: int):
    """How the leaves share ``room`` triangles: (which are drawn, the version 0 … of each). The nearest to a person's eyes
    (``near``, small = near) get the first version; when even the last costs too much some are left out evenly."""
    n = len(near)
    costs = np.asarray(costs, float)
    drawn = np.arange(n)
    if n * costs[-1] > room:
        drawn = np.unique(np.linspace(0, n - 1, max(int(room / costs[-1]), 1)).astype(int))
    m = len(drawn)
    what = np.full(m, len(costs) - 1)
    left = room - m * costs[-1]
    order = np.argsort(near[drawn], kind="stable")
    for k in range(len(costs) - 1):
        share = 1.0 if k == len(costs) - 2 else 0.30
        extra = costs[k] - costs[-1]
        free = order[what[order] == len(costs) - 1]
        q = min(int(left * share / extra), len(free))
        what[free[:q]] = k
        left -= q * extra
    return drawn, what


def leaves(b: CloseBuf, tw, rng, n: W.Crown, c: Close, per: int, room: int, ground):
    """Every leaf of the near version's twigs at its real size."""
    k = len(tw[0]) * per
    i = np.repeat(np.arange(len(tw[0])), per)
    t = 0.10 + 0.90 * (np.tile(np.arange(per), len(tw[0])) + rng.random(k)) / per
    turn = np.arange(k) * 2.4 + rng.normal(0, 0.35, k)
    L = n.leaf * rng.uniform(0.60, 1.25, k)
    nod, u, fwd = rng.normal(0, 1, (k, 3)), rng.random(k), rng.uniform(0.25, 0.75, k)
    p, d = P._on_twig(tw, i, t)
    costs = {"blade": (24, 10, 6, 2), "feather": (26, 8, 6), "hand": (76, 48, 10, 6)}[c.leaf]
    drawn, what = _tiers(p[:, 2] - 0.15 * np.hypot(p[:, 0], p[:, 1]), costs, room)
    grow = math.sqrt(k / max(len(drawn), 1))
    i, t, turn, L, nod, u, fwd, p, d = (a[drawn] for a in (i, t, turn, L * grow, nod, u, fwd, p, d))
    s, q = P._frames(d)
    way = _unit(np.cos(turn)[:, None] * s + np.sin(turn)[:, None] * q + fwd[:, None] * d + np.array((0, 0, -n.droop)) + 0.18 * nod)
    normal = nod * 0.45 + np.array((0.0, 0.0, n.face))
    normal = _unit(normal - (normal * way).sum(1)[:, None] * way)
    u = np.where(u < c.dry, u / c.dry * DRY * 0.98, DRY + (1 - DRY) * (u - c.dry) / (1 - c.dry))
    for v in range(len(costs)):
        w = np.flatnonzero(what == v)
        if len(w):
            _draw_leaf(b, c, n.outline, n.wide, n.mat, p[w], way[w], normal[w], L[w], u[w], rng, v)


def _draw_leaf(b, c: Close, outline: str, wide: float, mat: str, p, way, normal, L, u, rng, v: int, flat=False):
    """Leaves of the kind's own form in version ``v`` (0 = finest)."""
    curl, n = (0.16 if not flat else 0.10), len(p)
    if c.leaf == "blade" and v == 3:
        _kites(b, p + way * (0.10 * L)[:, None], way, normal, L, wide, mat, u)
        return
    if c.leaf == "blade":
        blades(b, p + way * (0.10 * L)[:, None], way, normal, L, wide, mat, u, rng, (5, 3, 2)[v], outline, c.sickle, curl)
        if v == 0:                                             # its stalk
            _stalks(b, p, p + way * (0.11 * L)[:, None], 0.0011, mat, u)
        return
    if c.leaf == "hand":                                       # leaflets from the end of a long stalk
        many, m = ((7, 3), (7, 2), (5, 1), (3, 1))[v]
        end = p + way * (0.42 * L)[:, None]
        if v < 2:
            _stalks(b, p, end, 0.0016, mat, u)
        across = np.cross(normal, way)
        a = np.tile(np.linspace(-2.15, 2.15, many), n) + rng.normal(0, 0.09, n * many)
        j = np.repeat(np.arange(n), many)
        w = _unit(way[j] * np.cos(a)[:, None] + across[j] * np.sin(a)[:, None] - normal[j] * 0.30)
        size = 0.60 * L[j] * (1.0 - 0.10 * np.abs(a)) * rng.uniform(0.9, 1.1, len(j))
        nn = _unit(normal[j] + way[j] * 0.3 - (normal[j] * w).sum(1)[:, None] * w)
        nn = _unit(nn - (nn * w).sum(1)[:, None] * w)
        if m == 1:
            _kites(b, end[j], w, nn, size, 0.27, mat, u[j])
        else:
            blades(b, end[j], w, nn, size, 0.26, mat, u[j], rng, m, outline, 0.0, 0.25, 0.30)
        return
    # feather: a middle stalk with pairs of feathered side leaves, each a narrow strip its leaflets are drawn on
    pairs, L = (5, 4, 3)[v], 0.80 * L
    if v == 0:
        _stalks(b, p, p + way * L[:, None] - normal * (0.10 * L)[:, None], 0.0007, mat, u)
    across = np.cross(normal, way)
    j = np.repeat(np.arange(n), pairs * 2)
    t = np.tile(np.repeat(np.linspace(0.25, 1.0, pairs), 2), n)
    sgn = np.tile((1.0, -1.0), n * pairs)
    foot = p[j] + way[j] * (L[j] * t)[:, None] - normal[j] * (0.10 * L[j] * t * t)[:, None]
    w = _unit(across[j] * sgn[:, None] + way[j] * (0.45 + 0.6 * t)[:, None] + normal[j] * rng.normal(0.05, 0.25, len(j))[:, None])
    nn = _unit(normal[j] - (normal[j] * w).sum(1)[:, None] * w)
    size = 0.56 * L[j] * np.sin(math.pi * (0.25 + 0.6 * t)) * rng.uniform(0.8, 1.2, len(j))
    if v == 0:
        _kites(b, foot, w, nn, size, 0.20, mat, u[j])
        return
    x = np.cross(nn, w) * (size * (0.13, 0.13, 0.21)[v])[:, None]                 # one long triangle each, on its stalk's side
    V = np.stack([foot + w * (0.12 * size)[:, None] - x, foot + w * (0.12 * size)[:, None] + x, foot + w * size[:, None] - nn * (0.12 * size)[:, None]],
                 1).reshape(-1, 3)
    b.add(V, np.arange(len(V)).reshape(-1, 3), mat, u[j], np.tile(((-0.9, 0.0), (0.9, 0.0), (0.0, 1.0)), (len(j), 1)))


def _kites(b, p, way, normal, L, wide: float, mat: str, u):
    """The leanest leaf: two triangles folded along the middle."""
    x = np.cross(normal, way) * (L * wide * 0.92)[:, None]
    mid = p + way * (0.45 * L)[:, None] + normal * (0.07 * L)[:, None]
    V = np.stack([p, mid + x, p + way * L[:, None] - normal * (0.10 * L)[:, None], mid - x], 1).reshape(-1, 3)
    n = len(p)
    F = np.concatenate([np.arange(n)[:, None] * 4 + np.array([[0, 1, 2]]), np.arange(n)[:, None] * 4 + np.array([[0, 2, 3]])])
    uv = np.concatenate([np.tile(((0, 0), (1, 0.45), (0, 1)), (n, 1)), np.tile(((0, 0), (0, 1), (-1, 0.45)), (n, 1))])
    b.add(V, F, mat, np.concatenate([u, u]), uv)


def _stalks(b, p0, p1, r: float, mat: str, u):
    """Thin three-sided leaf stalks."""
    s, q = P._frames(p1 - p0)
    n = len(p0)
    ring = [(math.cos(a) * s + math.sin(a) * q) * r for a in (0.0, 2.094, 4.189)]
    V = np.stack([p0 + x for x in ring] + [p1 + x * 0.7 for x in ring], 1).reshape(-1, 3)
    F = (np.array([(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])[None] + (np.arange(n) * 6)[:, None, None]).reshape(-1, 4)
    b.add(V, F, mat, np.repeat(np.maximum(u, 0.6), 3), np.zeros((n * 12, 2)))


def _solids(b, at, axis, r, long_, mat: str, u, level: int = 1, ribs: int = 0, pinch: float = 0.0):
    """Rounded bodies (nuts, dates, gum cups): ``r`` thick, ``long_`` half their length along ``axis``."""
    V, F = P.icosphere(level)
    ang = np.arctan2(V[:, 1], V[:, 0])
    w = 1.0 + (0.07 * np.cos(ribs * ang) if ribs else 0.0) - pinch * V[:, 2]
    n = len(at)
    s, q = P._frames(axis)
    r, long_ = np.broadcast_to(r, (n,)), np.broadcast_to(long_, (n,))
    X = at[:, None] + (V[:, 0] * w)[None, :, None] * (s * r[:, None])[:, None] + (V[:, 1] * w)[None, :, None] * (q * r[:, None])[:, None] \
        + V[:, 2][None, :, None] * (_unit(axis) * long_[:, None])[:, None]
    F = np.asarray(F)
    uv = np.column_stack([ang / math.pi, 0.5 + 0.5 * V[:, 2]])
    b.add(X.reshape(-1, 3), (F[None] + (np.arange(n) * len(V))[:, None, None]).reshape(-1, 3), mat, np.repeat(u, len(F)),
          np.tile(uv[F].reshape(-1, 2), (n, 1)))


def _coils(b, at, axis, rng, mat: str, u):
    """Pods wound up like a spring."""
    n = 26
    t = np.linspace(0, 1, n)
    for k in range(len(at)):
        turns, R, high = rng.uniform(2.0, 3.6), rng.uniform(0.010, 0.017), rng.uniform(0.022, 0.045)
        s, q = P._frames(axis[k:k + 1])
        a = t * turns * 6.283
        line = at[k] + (np.cos(a) * R)[:, None] * s + (np.sin(a) * R)[:, None] * q + _unit(axis[k]) * (high * t)[:, None]
        wide = _unit(axis[k]) * 0.0036
        V = np.stack([line - wide, line + wide], 1).reshape(-1, 3)
        F = np.arange(n - 1)[:, None] * 2 + np.array([[0, 1, 3, 2]])
        b.add(V, F, mat, np.full(n - 1, u[k]))


# ---------------------------------------------------------------------------------------------- on the ground


def _settle(b: CloseBuf, first: int, ground, each: int = 0):
    """What was added from the buffer's piece ``first`` on lies on the ground, not in it (``each`` points = one leaf, lifted whole)."""
    for V in b.v[first:]:
        g = ground(V[:, 0], V[:, 1]) + 0.002
        if each:
            V[:, 2] += np.repeat(0.6 * np.maximum((g - V[:, 2]).reshape(-1, each).max(1), 0.0), each)
        V[:, 2] = np.maximum(V[:, 2], g)


def litter(b: CloseBuf, c: Close, rng, ground, r0: float, outline: str, wide: float, leaf: float, mat: str, count: int | None = None):
    """Fallen leaves and twigs, dry, curled, lying on the ground – many by the trunk, fewer further out."""
    n = c.litter if count is None else count
    if not n:
        return

    def spots(m):
        a, d = rng.uniform(0, 6.28, m), r0 * 0.9 + (c.litter_far - r0) * rng.random(m) ** 0.85
        d = d * (1 + 0.25 * np.sin(3 * a + r0 * 40))
        x, y = np.cos(a) * d, np.sin(a) * d
        e = 0.03
        nor = _unit(np.column_stack([ground(x - e, y) - ground(x + e, y), ground(x, y - e) - ground(x, y + e), np.full(m, 2 * e)]))
        return np.column_stack([x, y, ground(x, y)]), nor
    at, nor = spots(n)
    nor = _unit(nor + rng.normal(0, 0.16, (n, 3)))
    a = rng.uniform(0, 6.28, n)
    way = np.column_stack([np.cos(a), np.sin(a), np.zeros(n)])
    way = _unit(way - (way * nor).sum(1)[:, None] * nor)
    flip = np.where(rng.random(n) < 0.5, 1.0, -1.0)[:, None]        # half of them lie on their face
    L = leaf * rng.uniform(0.6, 1.15, n)
    u = np.where(rng.random(n) < 0.90, rng.random(n) * DRY * 0.98, rng.random(n))
    at = at + nor * (0.004 + 0.05 * L * (flip[:, 0] > 0))[:, None]
    if c.leaf == "hand":
        L = L * 0.6
        wide = 0.27
    if c.leaf == "feather":
        L, wide = np.maximum(L * 0.35, 0.018), 0.28
    first = len(b.v)
    blades(b, at, way, nor * flip, L, wide, mat, u, rng, 4, outline, c.sickle, 0.25, 0.25, 0.10)
    _settle(b, first, ground, 4 * 4 + 2)
    m = max(n // 14, 4)                                          # sticks
    at, _n = spots(m)
    for k in range(m):
        a, L1, r = rng.uniform(0, 6.28), rng.uniform(0.10, 0.55), rng.uniform(0.002, 0.007)
        t = np.linspace(-0.5, 0.5, 6)
        x = at[k, 0] + np.cos(a) * L1 * t + np.cumsum(rng.normal(0, 0.012, 6))
        y = at[k, 1] + np.sin(a) * L1 * t + np.cumsum(rng.normal(0, 0.012, 6))
        skin(b, np.column_stack([x, y, ground(x, y) + r * 0.8]), r * (1 - 0.5 * (t + 0.5)), t * L1, "bark_dead", 5, None, 0)


# ---------------------------------------------------------------------------------------------- the two ways


def _fins(b: CloseBuf, n: W.Crown, c: Close, rng, stem, r_stem, seed: int, ground, tris: int):
    """Buttress roots as in the near version – the same boards – with thickness, a rounded edge, a foot that spreads into the
    ground and a fillet where they meet the trunk."""
    az = rng.uniform(0, 6.28) + np.arange(n.fins) * 2 * math.pi / n.fins + rng.normal(0, 0.16, n.fins)
    high, out = n.fin_high * rng.uniform(0.70, 1.05, n.fins), n.fin_out * rng.uniform(0.72, 1.08, n.fins)
    bend = rng.normal(0, 0.16, n.fins)
    for j in range(n.fins):
        cols = max(int(math.sqrt(tris / n.fins / 4 / 0.9)), 12)
        rows = int(cols * 0.9)
        t = np.linspace(0.0, 1.0, cols) ** 1.15
        z = high[j] * (1.0 - t) ** 2.4 + 0.03
        inner = np.interp(z, stem[:, 2], r_stem) * 0.80
        d = np.maximum(inner, inner[0] + (out[j] - inner[0]) * t ** 1.15)
        a = az[j] + bend[j] * t ** 2 + 0.05 * np.sin(t * 7 + j) * t
        o = np.column_stack([np.cos(a), np.sin(a), np.zeros(cols)])
        s = np.column_stack([-np.sin(a), np.cos(a), np.zeros(cols)])
        at = np.column_stack([np.interp(z, stem[:, 2], stem[:, k]) for k in (0, 1)] + [np.zeros(cols)])
        gx = at + o * d[:, None]
        g = ground(gx[:, 0], gx[:, 1]) - 0.22
        v = np.linspace(-1.0, 1.0, 2 * rows + 1)                # from one foot over the edge to the other
        f = 1.0 - np.abs(v)                                     # 0 at the ground, 1 at the edge
        f = f ** 0.75
        zz = g[:, None] + (z - g)[:, None] * f[None]
        half = n.trunk * (0.085 - 0.045 * t)[:, None] * (0.75 + 1.3 * np.exp(-np.maximum(zz - g[:, None] - 0.2, 0) / 0.28))
        gap = np.maximum(d[:, None] - np.interp(zz, stem[:, 2], r_stem), 0.0)
        room = _step(z[:, None] - zz, 0.0, 0.22 * high[j])          # … none along its upper edge: it runs out into the trunk
        half = half + 0.34 * n.trunk * np.exp(-gap / 0.24) * room   # the fillet at the trunk
        half = half * np.sqrt(np.clip(1.0 - t ** 9, 0.02, 1.0))[:, None]
        zz = zz - (0.16 * t ** 9)[:, None]                         # its end goes under the ground
        edge = np.sqrt(np.clip(1.0 - ((f - 0.90) / 0.10).clip(0, 1) ** 2, 0, 1))
        x = half * edge[None] * np.sign(v)[None]
        zi, di = zz.ravel(), np.repeat(d, len(v))
        flat = np.column_stack([di, x.ravel() * 0.3 + 5 * j, zi])
        h, deep, tone = relief(c, flat, zi, seed + 70 + j, np.full(len(zi), 0.12))
        x = x + (h.reshape(x.shape) + (0.085 * noise(flat / np.array((0.55, 0.55, 0.9)), seed + j) + 0.034 * noise(flat / np.array((0.30, 0.30, 0.085)), seed + j + 9)
                                          + 0.016 * fbm(flat / np.array((0.10, 0.10, 0.045)), seed + j + 5, 3)).reshape(x.shape) * (half > 0.02)) * np.sign(v)[None]
        V = gx[:, None] + s[:, None] * x[:, :, None]
        V[:, :, 2] = zz
        w = len(v)
        jj, ii = np.meshgrid(np.arange(cols - 1), np.arange(w - 1), indexing="ij")
        jj, ii = jj.ravel(), ii.ravel()
        F = np.stack([jj * w + ii, jj * w + ii + 1, (jj + 1) * w + ii + 1, (jj + 1) * w + ii], 1)[:, ::-1]
        V = V.reshape(-1, 3)
        b.add(V, F, n.bark, None, np.stack([np.stack([d[q // w], zi[q]], 1) for q in F.T], 1), deep, tone)


def _tree(c: Close, ground):
    """What ``plant_ways.crown`` calls with the wood it grew."""
    def draw(n: W.Crown, seed: int, rng, Q, par, main, R, stems, nf, top, H, phase):
        b = CloseBuf()
        own = np.random.default_rng(9100 + seed)
        if n.roots:
            W._stilts(P.MeshBuf(), n, rng, Q[stems[0]], "DETAILED", phase)      # the same chance numbers as the near version
        fine = 130_000 if n.fins else 165_000 if c.leaf == "feather" else 230_000
        runs = set()
        for k, cut in enumerate(stems):
            i, chain = cut.start, []
            while i >= 0:                                     # the stem runs on into its thickest limb
                chain.append(i)
                runs.add(i)
                i = main[i]
            line, r = Q[chain], R[chain]
            r = np.minimum.accumulate(r)
            az, body = _lobes(c if not n.fins else replace(c, lobes=0), own, 0.20 + 0.9 * n.trunk)
            trunk(b, line, r, n.bark, c, seed * 3 + k, fine // len(stems), body, None, n.bark_top or None, n.bark_from)
            foot = np.array([np.interp(0.0, line[:, 2], line[:, x]) for x in (0, 1)])
            r0 = float(np.interp(0.05, line[:, 2], r))
            if c.roots and not n.fins and not n.roots:
                _roots(b, c, own, foot, r0 / (1 + n.flare * 0.3), az, n.bark, seed + k, ground)
            if c.thorns and k == 0:
                _thorn_cones(b, c, own, line, r, n.bark, body)
            if c.strips and k == 0:
                _strips(b, c, own, line, r, n.bark)
        if n.fins:
            _fins(b, n, c, np.random.default_rng(8000 + seed), Q[stems[0]], R[stems[0]], seed, ground, 110_000)
        starts = [i for i in range(len(Q)) if i not in runs and (par[i] < 0 or main[par[i]] != i)]
        wood(b, starts, Q, par, main, R, c, n.bark, seed, 45_000 if c.leaf == "feather" else 70_000, n.bark_top or None, n.bark_from)
        tw, long_ = W._crown_twigs(n, rng, Q, par, R, nf, top, H)
        twig = 0.0030 * (n.height / 12.0) ** 0.5
        twigs = [tw] if long_ is None else [tw, long_]
        sticks = P.MeshBuf()
        for q in twigs:
            P._sticks(sticks, q, twig, "x", True, True, 10 if q is long_ else 0)
        _take(b, sticks, n.bark_top or n.bark)
        _dead_sticks(b, own, c.sticks, Q, par, R, n.base, H)
        if c.spikes:
            _spikes(b, own, tw, c.spikes, 24_000)
        if c.pods:
            _pods(b, c, own, tw)
        litter(b, c, own, ground, n.trunk * 1.2 if not n.fins else n.trunk, n.outline, n.wide, n.leaf, n.mat)
        room = int(0.985 * MOST) - b.tris
        for q, per in zip(twigs, [n.per] if long_ is None else [max(n.per // 4, 3), n.per]):
            leaves(b, q, rng, n, c, per, room // len(twigs), ground)
        return b
    return draw


def _take(b: CloseBuf, other: P.MeshBuf, mat: str):
    """Another buffer's shape in one material."""
    V = other.verts()
    base = b.add(V, np.zeros((0, 4), int), mat, tone=0.4)
    for f, _m, u in other._f:
        b.faces(f, mat, base, u)


def _pods(b, c: Close, rng, tw):
    n = c.pods
    order = np.argsort(tw[0][:, 2])
    i = order[np.minimum((rng.random(n) ** 1.5 * len(order)).astype(int), len(order) - 1)]
    p, d = P._on_twig(tw, i, rng.uniform(0.6, 1.0, n))
    down = _unit(d * 0.5 + np.array((0, 0, -1.0)) + rng.normal(0, 0.3, (n, 3)))
    if c.pod == "coil":
        _coils(b, p + down * 0.012, down, rng, "pod", rng.random(n))
        return
    # gum cups: a few together at the end of a stalk
    j = np.repeat(np.arange(n), 5)
    at = p[j] + down[j] * 0.03 + rng.normal(0, 0.008, (len(j), 3))
    _stalks(b, p[j], at, 0.0008, "pod", np.full(len(j), 0.5))
    _solids(b, at, _unit(at - p[j]), 0.0035, 0.0038, "pod", rng.random(len(j)), 0)


def _stem_foot(b, rng, r: float, mat: str, ground, foot):
    """The mass of thin roots round a palm's foot."""
    for a in rng.uniform(0, 6.28, 620):
        z = 0.02 + 0.17 * rng.random() ** 1.3 * (1.0 + 0.6 * math.sin(3 * a + r * 30))
        t = np.linspace(0, 1, 6)
        d = r * (0.93 + 0.10 * rng.random()) + (0.015 + 0.60 * z) * t ** 2.2
        aa = a + rng.normal(0, 0.14) * t + 0.04 * np.sin(t * 7 + a * 9)
        x, y = foot[0] + np.cos(aa) * d, foot[1] + np.sin(aa) * d
        g = ground(x, y)
        skin(b, np.column_stack([x, y, g + z * (1 - t ** 1.3) - 0.03 * t]), np.full(6, rng.uniform(0.0030, 0.0065)), t, mat, 4, None, 0)


def _boots(b: CloseBuf, rng, n: W.Palm, stem, H: float, rad, mat: str):
    """The sawn-off feet of the old fronds in close spirals round a date palm's stem: worn round at the foot, sharp and
    fibrous under the crown."""
    wide, rise = 0.135, 0.135
    per_m = 2 * math.pi * n.trunk / (wide * rise)
    m = int((H - 0.02) * per_m)
    z = 0.02 + np.arange(m) / per_m
    a = np.arange(m) * 2.39996 + rng.normal(0, 0.05, m)
    old = np.clip(1.0 - z / H, 0, 1)                           # 1 at the ground
    size = rng.uniform(0.86, 1.12, m)
    o = np.column_stack([np.cos(a), np.sin(a), np.zeros(m)])
    s = np.column_stack([-np.sin(a), np.cos(a), np.zeros(m)])
    up = np.array((0.0, 0.0, 1.0))
    at = stem(z) + o * (rad(z) * 0.80)[:, None]
    slant, worn = rng.normal(0, 0.020, (m, 1)), rng.uniform(0.35, 1.0, m) ** (1 + 1.5 * old)
    lean = (0.30 + 0.30 * (1 - old)) * rng.uniform(0.75, 1.3, m)     # how far it stands off
    long_ = rise * (1.25 + 0.55 * (1 - old)) * size * rng.uniform(0.8, 1.15, m)
    ts = np.array((-0.25, 0.10, 0.45, 0.78, 0.95, 1.0))
    ring = np.linspace(0, 2 * math.pi, 14, endpoint=False)
    cx, cy = np.sign(np.cos(ring)) * np.abs(np.cos(ring)) ** 0.75, np.sign(np.sin(ring)) * np.abs(np.sin(ring)) ** 0.75
    skew = rng.normal(0, 0.12, m)
    rows = []
    for q, t in enumerate(ts):
        w = wide * 0.56 * size * (1.0 - 0.40 * max(t, 0.0)) * (0.90 if t == 1.0 else 1.0)
        th = 0.030 * (1.0 - 0.25 * t) * (1.0 - 0.35 * old) * (0.85 if t == 1.0 else 1.0)
        c = at + up * (long_ * t)[:, None] + o * (long_ * lean * max(t, 0.0) ** 1.3 + 0.022)[:, None] + s * (skew * long_ * t)[:, None]
        rough = 1.0 + 0.11 * rng.normal(0, 1, (m, 14))
        w, th = w * (0.72 + 0.28 * worn), th * (0.65 + 0.35 * worn)
        out = o * math.cos(0.35) - up * math.sin(0.35)
        belly = (1.0 - cx ** 2) * 0.35                          # hollow inside, round outside
        rows.append(c[:, None] + (w[:, None] * cx[None] * rough)[:, :, None] * s[:, None]
                    + (th[:, None] * (cy + belly)[None] * rough)[:, :, None] * out[:, None]
                    + (max(t, 0.0) ** 6 * (slant * cx[None] + rng.normal(0, 0.007, (m, 14)) * (1 + old[:, None])))[:, :, None] * up)
    V = np.stack(rows, 1).reshape(m, -1, 3)
    mid = V[:, -14:].mean(1, keepdims=True) - up * 0.008
    V = np.concatenate([V, V[:, -14:] , mid], 1)                # the cut face has edges of its own
    k = V.shape[1]
    base = (np.arange(m) * k)[:, None, None]
    q, i = np.meshgrid(np.arange(5), np.arange(14), indexing="ij")
    q, i = q.ravel(), i.ravel()
    F = np.stack([q * 14 + i, q * 14 + (i + 1) % 14, (q + 1) * 14 + (i + 1) % 14, (q + 1) * 14 + i], 1)
    x = (wide * 0.5) * i / 7.0
    uv = np.stack([np.stack([x, q * 0.03], 1), np.stack([x + 0.0096, q * 0.03], 1), np.stack([x + 0.0096, q * 0.03 + 0.03], 1),
                   np.stack([x, q * 0.03 + 0.03], 1)], 1)
    deep = np.tile(np.concatenate([np.repeat((1.0, 0.75, 0.35, 0.12, 0.05, 0.10), 14), np.full(15, 0.0)]), m)
    tone = np.repeat(np.clip(0.55 * (1 - old) + 0.45 * rng.random(m), 0, 1), k)
    cap = np.tile(np.concatenate([np.zeros(84), np.full(15, 2.2)]), m)
    b0 = b.add(V.reshape(-1, 3), (F[None] + base).reshape(-1, 4), mat, None, np.tile(uv.reshape(-1, 2), (m, 1)), deep,
               np.maximum(tone, cap))
    j = np.arange(14)
    C = np.stack([84 + j, 84 + (j + 1) % 14, np.full(14, 98)], 1)
    b.faces((C[None] + base).reshape(-1, 3), mat, b0, None, np.tile(np.array([(0.0, 0.0), (0.02, 0.0), (0.01, 0.02)] * 14), (m, 1)))


def _gauze(b: CloseBuf, rng, stem, H: float, r: float, many: int):
    """The brown, torn cloth of fibres round the feet of the fronds."""
    for _ in range(many):
        a0, w, z0 = rng.uniform(0, 6.28), rng.uniform(0.5, 1.1), H - rng.uniform(0.05, 0.55)
        n, m = 9, 8
        a = a0 + np.linspace(-w / 2, w / 2, n)
        t = np.linspace(0, 1, m)
        ragged = 0.22 + 0.20 * rng.random(n)
        off = r * (1.10 + 0.55 * t[:, None] + 0.05 * rng.normal(0, 1, (m, n)))
        z = z0 + t[:, None] * ragged[None]
        c = stem(np.array([z0]))[0]
        V = np.stack([c[0] + np.cos(a)[None] * off, c[1] + np.sin(a)[None] * off, z], 2).reshape(-1, 3)
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]
        b.add(V, F, "gauze", None, [((q % n) * 0.02, (q // n) * 0.04) for f in F for q in f], 0.4, rng.random())


def _palm(c: Close, ground):
    """What ``plant_ways.palm`` calls with the stem and the fronds it placed."""
    def draw(n: W.Palm, seed: int, rng, H, stem, r_stem, z_stem, heart, at, side, out, long_, tint, down, a0):
        b = CloseBuf()
        own = np.random.default_rng(9200 + seed)

        def rad(z):
            return np.interp(z, z_stem, r_stem)
        z = np.concatenate([[-0.3], np.linspace(0.0, H, max(int(H / 0.35), 6))])
        ph = own.uniform(0, 6.28, 3)

        def body(a, s):
            return 1.0 + 0.035 * np.sin(2 * a + ph[0] + 0.5 * s) + 0.03 * np.sin(3 * a + ph[1]) * np.exp(-np.maximum(s, 0) / 0.6)
        boots = c.bark == "boots"
        trunk(b, stem(z), rad(z) * (0.86 if boots else 1.0), n.bark, c, seed, 190_000 if not boots else 36_000, body, n.rings)
        if boots:
            _boots(b, own, n, stem, H, rad, n.bark)
        foot = stem(np.array([0.0]))[0]
        _stem_foot(b, own, float(rad(0.05)), n.bark, ground, foot)
        if n.shaft:
            zs = np.linspace(H - n.shaft, H + 0.10, 24)
            q = np.linspace(0, 1, 24)
            skin(b, stem(zs), n.trunk * (0.98 - 0.42 * q ** 1.6), zs, n.shaft_mat, 40, None, seed)
        else:
            _gauze(b, own, stem, H, n.trunk, 16)
        _fronds(b, n, rng, own, at, side, long_, tint)
        _palm_fruit(b, n, c, own, heart, a0, seed)
        _palm_litter(b, n, c, own, ground)
        return b
    return draw


def _fronds(b: CloseBuf, n: W.Palm, rng, own, at, side, long_, tint):
    kk = len(tint)
    up = np.array((0.0, 0.0, 1.0))
    cuts = 26
    end = 1.0 if not n.fan else 1.0 - n.blade
    ts = np.linspace(0.0, end, cuts)
    big = n.frond / 4.8
    ring = np.linspace(0, 2 * math.pi, 10, endpoint=False)
    prof = np.where(np.sin(ring) > 0, 0.35, 1.0) * np.sin(ring)     # flat, a little hollow on top, round below
    for i in range(kk):                                         # the middle stalk: broad where it clasps the stem
        line, d = at(np.full(cuts, i), ts)
        w = big * (0.075 * np.exp(-ts / 0.055) + 0.026 * (1 - ts / max(end, 1e-6)) ** 0.8 + 0.003)
        th = big * (0.020 * np.exp(-ts / 0.10) + 0.019 * (1 - ts / max(end, 1e-6)) ** 0.8 + 0.002)
        q = _unit(np.cross(side[i][None], d))
        q = q * np.where(q[:, 2:3] < 0, -1.0, 1.0) if abs(q[0, 2]) > 0.05 else q
        V = line[:, None] + (w[:, None] * np.cos(ring)[None])[:, :, None] * side[i] + (th[:, None] * prof[None])[:, :, None] * q[:, None]
        F = [(j * 10 + e, j * 10 + (e + 1) % 10, (j + 1) * 10 + (e + 1) % 10, (j + 1) * 10 + e) for j in range(cuts - 1) for e in range(10)]
        uv = [((x % 10) / 5.0 - 1.0, x // 10 / cuts) for f in F for x in f]
        b.add(V.reshape(-1, 3), F, "stalk" if tint[i] >= 0 else "stalk_dry", np.full(len(F), max(tint[i], 0.0)), uv)
    q = n.leaflets
    i = np.repeat(np.arange(kk), 2 * q)
    j = np.tile(np.repeat(np.arange(q), 2), kk)
    sgn = np.tile(np.array((1.0, -1.0)), kk * q)
    m = len(i)
    s = (j + 0.5) / q
    if not n.fan:                                              # the near version's leaflets, each at its place
        t = n.stalk + (1.0 - n.stalk) * s + own.normal(0, 0.0016, m)
        p, d = at(i, np.clip(t, 0, 1))
        L = n.leaflet * np.sin(math.pi * np.clip(0.16 + 0.80 * s, 0, 1)) ** 0.7 * rng.uniform(0.9, 1.1, m)
        torn = rng.normal(0, 1, (m, 3))
        way = _unit(side[i] * sgn[:, None] + d * (n.sweep + 0.9 * s ** 3)[:, None] + up * (0.35 - 0.2 * n.hang) + torn * 0.09)
        drop = n.hang * rng.uniform(0.7, 1.4, m)
        across = _unit(d - way * (d * way).sum(1)[:, None])
        w = n.wide * 0.5 * np.minimum(1.0, 0.5 + s * 4)
        p = p + side[i] * (sgn * big * 0.018 * (1 - s))[:, None]
    else:
        p, d = at(i, np.full(m, end))
        a = (s * 2.45) * sgn
        roll, nod = rng.normal(0, 0.45, kk)[i][:, None], rng.uniform(0.15, 0.85, kk)[i][:, None]
        flat_ = _unit(np.cross(d, side[i]))
        wing = _unit(side[i] * np.cos(roll) + flat_ * np.sin(roll))
        flat_ = _unit(np.cross(d, wing))
        d = _unit(d * np.cos(nod) - flat_ * np.sin(nod) * np.sign(flat_[:, 2:3] + 1e-9))
        flat_ = _unit(np.cross(d, wing))
        way = _unit(d * np.cos(a)[:, None] + wing * np.sin(a)[:, None] - flat_ * (0.10 + 0.30 * np.abs(np.sin(a)))[:, None]
                    * np.sign(flat_[:, 2:3] + 1e-9))
        L = n.frond * n.blade * (0.72 + 0.28 * np.cos(a * 0.6)) * rng.uniform(0.94, 1.05, m)
        drop = np.full(m, n.hang * 0.5)
        across = _unit(np.cross(flat_, way))
        w = n.wide * 0.5 * np.ones(m)
    dead = tint[i] < 0
    u = np.clip(np.repeat(np.clip(tint, 0, 1), 2 * q) * 0.75 + 0.35 * rng.random(m), DRY * 1.05, 1.0)
    oldest = np.argsort(np.argsort(-at(np.arange(kk), np.full(kk, 0.6))[0][:, 2])) / kk     # the lowest fronds dry out first
    sick = own.random(m) < 0.008 + 0.06 * np.maximum(oldest[i] - 0.72, 0) / 0.28
    u = np.where(dead | sick, own.random(m) * DRY * 0.98, u)
    broken = own.random(m) < np.where(dead, 0.45, 0.05)            # torn off somewhere along it
    L = L * np.where(broken, own.uniform(0.35, 0.8, m), 1.0)
    drop = np.where(own.random(m) < 0.05, drop * 2.2 + 0.25, drop) + np.where(dead, 0.3, 0.0)
    _leaflets(b, p, way, across, L, w, drop, u, own, n.mat, broken, 8 if m < 6500 else 6)


def _leaflets(b: CloseBuf, p, way, across, L, w, drop, u, rng, mat: str, broken, rows: int):
    """A palm's leaflets: long, folded to a V along their rib, hanging over at the end, many split at the tip."""
    n = len(p)
    up = np.array((0.0, 0.0, 1.0))
    nor = _unit(np.cross(way, across))
    nor = nor * np.where(nor[:, 2:3] < 0, -1.0, 1.0)
    fold = rng.uniform(0.35, 0.75, n) + np.where(u < DRY, 0.45, 0.0)
    twist = rng.normal(0, 0.35, n) + np.where(u < DRY, rng.normal(0, 1.2, n), 0.0)
    split = np.where(rng.random(n) < 0.35, rng.uniform(0.004, 0.016, n), 0.0)
    kink = rng.normal(0, 0.035, n)
    ts = np.linspace(0, 1, rows + 1) ** 0.9
    lay = []
    for t in ts:
        wd = w * min(1.0, 0.30 + 5.5 * t) * (1.0 - max(t - 0.42, 0.0) / 0.58 * 0.93)
        wd = np.where(broken, w * min(1.0, 0.3 + 5.5 * t) * (1.0 - 0.35 * t), wd)
        mid = p + way * (L * t * (0.95 - 0.05 * t))[:, None] - up * (drop * L * t ** 2.0)[:, None] + across * (L * kink * math.sin(3.1 * t))[:, None]
        a = twist * t
        x = across * np.cos(a)[:, None] + nor * np.sin(a)[:, None]
        z = nor * np.cos(a)[:, None] - across * np.sin(a)[:, None]
        f = fold * (1 - 0.35 * t)
        gap = x * (split * max(t - 0.72, 0) / 0.28)[:, None]
        r = mid + x * (wd * np.cos(f))[:, None] + z * (wd * np.sin(f))[:, None]
        lft = mid - x * (wd * np.cos(f))[:, None] + z * (wd * np.sin(f))[:, None]
        lay.append(np.stack([r + gap, mid + gap, mid - gap, lft - gap], 1))
    V = np.stack(lay, 1)
    k = (rows + 1) * 4
    F = np.array([(o + x, o + x + 1, o + x + 5, o + x + 4) for o in range(0, rows * 4, 4) for x in (0, 2)])
    uv = np.column_stack([np.tile((1.0, 0.0, 0.0, -1.0), rows + 1), np.repeat(ts, 4)])
    b.add(V.reshape(-1, 3), (F[None] + (np.arange(n) * k)[:, None, None]).reshape(-1, 4), mat, np.repeat(u, len(F)),
          np.tile(uv[F].reshape(-1, 2), (n, 1)))


def _palm_fruit(b, n: W.Palm, c: Close, rng, heart, a0: float, seed: int):
    if not n.fruit:
        return
    f = np.arange(n.fruit)
    a = f * 2.4 + a0
    far = n.trunk + n.fruit_size * 0.8
    at = heart + np.column_stack([np.cos(a) * far, np.sin(a) * far, -0.18 - 0.10 * (f % 3)])       # where the near version has them
    o = np.column_stack([np.cos(a), np.sin(a), np.zeros(len(a))])
    if c.pod == "nut":
        more = [at]
        for k in range(n.fruit):                                # each with a few more on its stalk
            e = _unit(rng.normal(0, 1, (4, 3)) + np.array((0, 0, -0.5)))
            more.append(at[k] + e * n.fruit_size * 1.75 + o[k] * 0.06)
        P2 = np.concatenate(more)
        small = np.concatenate([np.ones(n.fruit), rng.uniform(0.55, 1.0, len(P2) - n.fruit)])
        ax = _unit(np.repeat(np.array(((0.0, 0.0, -1.0),)), len(P2), 0) + rng.normal(0, 0.35, (len(P2), 3)))
        _solids(b, P2, ax, n.fruit_size * 0.80 * small, n.fruit_size * 1.10 * small, "nut", rng.random(len(P2)), 3, 3, 0.10)
        top = P2 - ax * (n.fruit_size * 1.05 * small)[:, None]
        for q in range(len(P2)):
            line, r, s = _resample([heart + o[q % n.fruit] * n.trunk * 0.4 + (0, 0, 0.1), heart + o[q % n.fruit] * far * 0.8 + (0, 0, 0.10), top[q]],
                                   [0.016, 0.012, 0.007], 0.05)
            skin(b, line, r, s, "stalk", 6, None, 0)
        return
    for k in range(n.fruit):                                    # dates: a curved stalk, many strands, dates along each
        start = heart + o[k] * n.trunk * 0.5
        head = start + o[k] * 0.55 + np.array((0, 0, 0.10))
        line, r, s = _resample([start, start + o[k] * 0.30 + (0, 0, 0.14), head], [0.022, 0.018, 0.013], 0.05)
        skin(b, line, r, s, "stalk_fruit", 8, None, 0)
        m, each = 34, 17
        d = _unit(rng.normal(0, 0.55, (m, 3)) + o[k] * 0.9 + np.array((0, 0, -0.35)))
        L = rng.uniform(0.40, 0.72, m)
        t = np.linspace(0, 1, 7)
        for q in range(m):
            ln = head + d[q] * (L[q] * 0.55 * t)[:, None] - np.array((0, 0, 1.0)) * (L[q] * 0.75 * t ** 1.6)[:, None]
            skin(b, ln, np.full(7, 0.0022), t, "stalk_fruit", 3, None, 0, cap=False)
            x = np.sort(rng.uniform(0.28, 1.0, each))
            pos = np.column_stack([np.interp(x, t, ln[:, w]) for w in range(3)])
            e = _unit(rng.normal(0, 1, (each, 3)) + np.array((0, 0, -0.7)))
            _solids(b, pos + e * 0.012, e, 0.0105, 0.0185, n.fruit_mat, rng.random(each), 1 if q % 6 == 0 else 0)


def _palm_litter(b, n: W.Palm, c: Close, rng, ground):
    """A fallen frond, broken leaflets, a few fruits, on the ground."""
    c2 = replace(c, leaf="blade")
    litter(b, c2, rng, ground, n.trunk * n.foot * 1.2, "narrow", 0.085, n.leaflet * 0.55, n.mat)
    a, d0 = rng.uniform(0, 6.28), n.trunk * n.foot + rng.uniform(0.5, 0.9)
    L = n.frond * 0.62
    o, turn = np.array((math.cos(a), math.sin(a), 0.0)), a + rng.choice((-1, 1)) * rng.uniform(1.2, 1.9)
    e = np.array((math.cos(turn), math.sin(turn), 0.0))
    x = np.array((-e[1], e[0], 0.0))

    def lie(i, t):
        q = o * d0 + e * (L * (t - 0.35))[:, None] + x * (0.10 * L * t * t)[:, None]
        q[:, 2] = ground(q[:, 0], q[:, 1]) + 0.03 + 0.05 * np.sin(t * 5)
        return q, np.repeat((e + x * 0.2 * 1.0)[None] / 1.02, len(q), 0)
    m = replace(n, leaflets=max(int(n.leaflets * 0.62), 3), frond=n.frond * 0.62, hang=0.03, leaflet=n.leaflet * 0.8)
    if not n.fan:
        first = len(b.v)
        _fronds(b, m, rng, rng, lie, x[None], np.array([L]), np.array([-1.0]))
        _settle(b, first, ground)
    k = 3 if n.fruit and c.pod == "nut" else 0
    if k:
        a = rng.uniform(0, 6.28, k)
        d = rng.uniform(0.6, 1.9, k)
        px, py = np.cos(a) * d, np.sin(a) * d
        r = n.fruit_size * 0.78
        _solids(b, np.column_stack([px, py, ground(px, py) + r * 0.75]), _unit(np.column_stack([np.cos(a + 1), np.sin(a + 1), np.full(k, 0.1)])),
                r, r * 1.35, "nut", np.full(k, 0.02), 3, 3, 0.10)


# ---------------------------------------------------------------------------------------------- the door


# colours of the pieces only a close-up form has: as ``plant_sets`` ``MATS``
MATS = {"stalk": ("stalk", (0.130, 0.165, 0.040), (0.260, 0.270, 0.085)), "stalk_dry": ("stalk", (0.130, 0.085, 0.045), (0.240, 0.170, 0.100)),
        "stalk_fruit": ("stalk", (0.420, 0.230, 0.040), (0.560, 0.340, 0.075)), "thorn": ("stalk", (0.560, 0.520, 0.430), (0.720, 0.690, 0.610)),
        "bark_dead": ("bark", (0.110, 0.098, 0.086), (0.290, 0.270, 0.245)), "gauze": ("gauze", (0.120, 0.070, 0.034), (0.270, 0.175, 0.095)),
        "nut": ("skin", (0.095, 0.150, 0.022), (0.270, 0.230, 0.040)), "pod": ("skin", (0.170, 0.095, 0.045), (0.330, 0.210, 0.105))}
BY_WAY = {"palm": Close(bark="scar", depth=0.009, lobes=0, roots=0.0)}


def flat(x, y):
    return np.zeros(np.shape(x))


def numbers(name: str) -> Close:
    """What a plant looks like close by: its own numbers on top of its way's."""
    from . import plant_sets as S
    p = S.plants().get(name)
    if p is None:
        raise CloseError(f"There is no plant '{name}'")
    if not isinstance(W.WAYS.get(p.way), (W.Crown, W.Palm)):
        raise CloseError(f"{p.name}: no close-up form yet for the way '{p.way}'")
    base = BY_WAY.get(p.way, Close())
    bad = sorted(set(p.close) - set(base.__dataclass_fields__))
    if bad:
        raise CloseError(f"{p.name}: a close-up form has no number '{bad[0]}'")
    c = replace(base, **p.close)
    if c.bark not in BARKS or c.leaf not in LEAVES:
        raise CloseError(f"{p.name}: bark is one of {', '.join(BARKS)}, leaf one of {', '.join(LEAVES)}")
    return c


def shape(name: str, variant: int = 0, ground=None) -> CloseBuf:
    """The close-up form of a plant's shape ``variant``. ``ground(x, y)`` = the ground's height round its foot (0 at it)."""
    from . import plant_sets as S
    c = numbers(name)
    p = S.plants()[name]
    if isinstance(variant, bool) or not 0 <= int(variant) < p.shapes:
        raise CloseError(f"{p.name} has the shapes 0 … {p.shapes - 1}, not {variant!r}")
    n, seed, ground = W.numbers(p.way, p.grow), S._seed(name, int(variant)), ground or flat
    if isinstance(n, W.Palm):
        if n.stems > 1:
            raise CloseError(f"{p.name}: no close-up form yet for several stems from one foot")
        b = W.palm(n, seed, "DETAILED", close=_palm(c, ground))
    else:
        b = W.crown(n, seed, "DETAILED", close=_tree(c, ground))
    if b.tris > MOST:
        raise CloseError(f"{p.name}: {b.tris:,} triangles close up, {MOST:,} at most")
    return b
