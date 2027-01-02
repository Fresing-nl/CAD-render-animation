"""The parts that stand beside and hang above a track, as shapes (task 0904f). No Blender.

``PARTS`` = name -> ``Part``; ``shape(name, level)`` = its mesh. **Each is made once and put down thousands of times**, turned and
stretched (``rail_wire_parts.py`` says where). A thing's own frame: ``x`` along the track, ``y`` to the left, ``z`` up; a part that is
stretched is 1 m long: posts and rods along ``z``, beams along ``y``, rails along ``x``.

**Three levels** (task 0904f2): "fine" – every bolt, weld and washer, for a camera a few metres away –, "close" and "far". A part's
function gets ``close`` = 2, 1 or 0. What sits on a part that is never stretched is made into its fine level and costs nothing further
away; what sits on a stretched one (a post, a rod) is a small part of its own, gone after some 20 – 60 m (``rail_mast_shapes.py``).

A new part = a function here (or in ``rail_mast_shapes.py`` / ``rail_side_shapes.py``) with ``@part``. Its steel takes the colour of the
place it stands at (material "finish"; "print" = flat paint in that colour)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import rail_shapes as RS
from .rail_shapes import _box, _loft, _turned, _wire

VERSION = 3
MATS = ("finish", "concrete", "porcelain", "composite", "copper", "wire", "iron", "alu", "steel", "yellow", "white", "black", "red", "timber", "print", "glass", "mesh", "lamp", "stone")
MAT = {m: i for i, m in enumerate(MATS)}
LEVELS = ("fine", "close", "far")


class Shape(RS.Shape):
    """``rail_shapes.Shape`` with this file's materials."""

    def add(self, V, F, mat: str, smooth=False, u=0.0) -> "Shape":
        super().add(V, F, "rail", smooth, u)
        self.mats[-1] = np.full(len(self.mats[-1]), MAT[mat])
        return self


@dataclass(frozen=True)
class Part:
    """``fine`` / ``near``: m up to which the finest and the detailed shape are shown (a 35 mm lens, 1,280 points wide), ``gone``:
    from where on nothing."""
    name: str
    make: object
    near: float = 45.0
    gone: float = 100000.0
    fine: float = 14.0


PARTS: dict = {}


def part(name, near=45.0, gone=100000.0, fine=14.0):
    def keep(fn):
        PARTS[name] = Part(name, fn, near, gone, min(fine, near))
        return fn
    return keep


@lru_cache(maxsize=None)
def _made(name: str, level: str) -> Shape:
    s = Shape()
    PARTS[name].make(s, 2 - LEVELS.index(level))
    return s


def shape(name: str, level: str = "close") -> Shape:
    return _made(name, level)


# ---------------------------------------------------------------------------------------------------- small solids

def _across(points, y0, y1):
    """An outline of (x, z), from ``y0`` to ``y1`` along y."""
    return _fix(_loft([[(x, y, z) for x, z in points] for y in (y0, y1)]))


def _up(points, z0, z1):
    """An outline of (x, y), anti-clockwise from above, standing from ``z0`` to ``z1``."""
    return _loft([[(x, y, z) for x, y in points] for z in (z0, z1)])


def _along(points, x0, x1):
    return RS._prism(points, x0, x1)


def _h(b, h, tw, tf, r=0.0):
    """An H outline (across, high), anti-clockwise: flanges ``b`` wide at ± h/2."""
    p = [(-b / 2, -h / 2), (b / 2, -h / 2), (b / 2, -h / 2 + tf)]
    if r:
        p += [(tw / 2 + r, -h / 2 + tf), (tw / 2, -h / 2 + tf + r), (tw / 2, h / 2 - tf - r), (tw / 2 + r, h / 2 - tf)]
    else:
        p += [(tw / 2, -h / 2 + tf), (tw / 2, h / 2 - tf)]
    p += [(b / 2, h / 2 - tf), (b / 2, h / 2), (-b / 2, h / 2), (-b / 2, h / 2 - tf)]
    if r:
        p += [(-tw / 2 - r, h / 2 - tf), (-tw / 2, h / 2 - tf - r), (-tw / 2, -h / 2 + tf + r), (-tw / 2 - r, -h / 2 + tf)]
    else:
        p += [(-tw / 2, h / 2 - tf), (-tw / 2, -h / 2 + tf)]
    return p + [(-b / 2, -h / 2 + tf)]


def _bar(s: Shape, a, b, wide, thick, mat="finish", up=(0.0, 0.0, 1.0)):
    """A flat bar from ``a`` to ``b``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    e = np.cross(d, up)
    e /= np.linalg.norm(e)
    f = np.cross(e, d)
    ring = [e * x * wide / 2 + f * y * thick / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    s.add(*_fix(_loft([[a + r for r in ring], [b + r for r in ring]])), mat)


def _fix(vf):
    """Faces turned outwards (for a closed piece whose rings may go either way)."""
    V, F = vf
    vol = 0.0
    for f in F:
        for i in range(1, len(f) - 1):
            vol += float(np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]])))
    return (V, F) if vol >= 0 else (V, [f[::-1] for f in F])


def _angle(s: Shape, a, b, size, thick, sx, sy):
    """An angle bar standing between ``a`` and ``b``, its legs towards ``sx`` along x and ``sy`` along y."""
    p = [(0, 0), (sx * size, 0), (sx * size, sy * thick), (sx * thick, sy * thick), (sx * thick, sy * size), (0, sy * size)]
    s.add(*_fix(_loft([[(q[0] + x, q[1] + y, q[2]) for x, y in p] for q in (a, b)])), "finish")


def _rod(s: Shape, a, b, r, sides, mat):
    s.add(*_wire([a, b], r, sides), mat, sides > 5)


def _bolt(s: Shape, at, size=0.030, high=0.026, stud=0.05, mat="steel"):
    x, y, z = at
    s.add(*_turned([(size / math.sqrt(3) * 1.02, 0.0), (size / math.sqrt(3), high)], 6, at), mat)
    if stud:
        s.add(*_turned([(0.42 * size, 0.0), (0.42 * size, stud)], 6, at), mat)


def _nut(s: Shape, at, size=0.030, stud=0.05, z=(0.0, 0.0, 1.0), mat="steel", washer=True):
    """The finest bolt end: a washer, a nut with its corners taken off, a stud with its thread. From ``at`` towards ``z``."""
    r, h = size / math.sqrt(3), 0.8 * size
    w = 0.12 * size if washer else 0.0
    rows = [([(1.05 * size, 0.0), (1.05 * size, w)], 14)] if washer else []
    rows += [([(0.86 * r, w), (r, w + 0.09 * size), (r, w + h - 0.09 * size), (0.86 * r, w + h)], 6)]
    d, top = 0.46 * size, max(stud, w + h + 0.006)
    n = max(3, min(12, round((top - w - h) / 0.0045)))
    q = [w + h + (top - w - h) * i / n for i in range(n + 1)]
    rows += [([(d * (0.92 if i % 2 else 1.0), v) for i, v in enumerate(q)], 10)]
    e = np.asarray(z, float)
    a = np.cross(e, (0.0, 1.0, 0.0) if abs(e[1]) < 0.9 else (1.0, 0.0, 0.0))
    a /= np.linalg.norm(a)
    R = np.stack([a, np.cross(e, a), e], 1)
    for prof, k in rows:
        V, F = _turned(prof, k)
        s.add(V @ R.T + np.asarray(at, float), F, mat)


def _weld(s: Shape, points, r=0.0045, mat="finish"):
    """A bead of weld along ``points``."""
    s.add(*_wire(points, r, 5), mat, True)


def _gusset(s: Shape, corner, a, b, t, mat="finish"):
    """A triangular plate ``t`` thick: its corner, and its two legs as vectors (the third corner cut off a little)."""
    c, a, b = (np.asarray(v, float) for v in (corner, a, b))
    n = np.cross(a, b)
    n = n / np.linalg.norm(n) * t / 2
    ring = [c, c + a, c + a + 0.14 * b, c + b + 0.14 * a, c + b]
    s.add(*_fix(_loft([[p - n for p in ring], [p + n for p in ring]])), mat)


def _spun(s: Shape, profile, n, mat, smooth=True, at=(0, 0, 0)):
    s.add(*_turned(profile, n, at), mat, smooth)


# ---------------------------------------------------------------------------------------------------- posts

@part("post_h", 60.0)
def _post_h(s, close):
    """HE 240 B, 1 m."""
    s.add(*_up([(x, y) for x, y in _h(0.240, 0.240, 0.010, 0.017, 0.021 if close else 0.0)], 0.0, 1.0), "finish")


@part("post_round", 70.0)
def _post_round(s, close):
    n = (8, 20, 36)[close]
    _spun(s, [(0.090, 0.0), (0.090, 0.28), (0.075, 0.285), (0.062, 1.0)], n, "finish")


@part("post_concrete", 70.0)
def _post_concrete(s, close):
    _spun(s, [(0.200, 0.0), (0.125, 1.0)], (9, 24, 48)[close], "concrete")


@part("cap_round", 40.0, 500.0)
def _cap_round(s, close):
    _spun(s, [(0.070, -0.02), (0.070, 0.02), (0.045, 0.055), (0.012, 0.07)], (6, 16, 32)[close], "finish")


def _rivet(s: Shape, at, z, r=0.012):
    """The round head of a rivet, looking towards ``z``."""
    e = np.asarray(z, float)
    a = np.cross(e, (0.0, 1.0, 0.0) if abs(e[1]) < 0.9 else (1.0, 0.0, 0.0))
    R = np.stack([a / np.linalg.norm(a), np.cross(e, a / np.linalg.norm(a)), e], 1)
    V, F = _turned([(r, -0.002), (0.92 * r, 0.35 * r), (0.55 * r, 0.62 * r)], 8)
    s.add(V @ R.T + np.asarray(at, float), F, "finish", True)


LATTICE = 8.0                # m of a lattice post before it is stretched


@part("post_lattice", 90.0)
def _post_lattice(s, close):
    """Four angles that come closer upwards, flat bars crosswise; 8 m."""
    def half(z):
        t = z / LATTICE
        return 0.24 - 0.10 * t, 0.17 - 0.05 * t                      # along the beam (y), along the track (x)
    for sx in (-1, 1):
        for sy in (-1, 1):
            (b0, a0), (b1, a1) = half(0.0), half(LATTICE)
            _angle(s, (sx * a0, sy * b0, 0.0), (sx * a1, sy * b1, LATTICE), 0.075, 0.009 if close else 0.03, -sx, -sy)
    z, i = 0.25, 0
    while z < LATTICE - 0.3:
        step = 0.52 - 0.02 * z
        for face in range(4):
            sg = 1 if (i + face) % 2 else -1
            q = 1 if face % 2 else -1
            (b0, a0), (b1, a1) = half(z), half(z + step)
            if face < 2:
                a, b = (q * a0, -sg * b0, z), (q * a1, sg * b1, z + step)
                _bar(s, a, b, 0.045, 0.007 if close else 0.012, up=(1, 0, 0))
            else:
                a, b = (-sg * a0, q * b0, z), (sg * a1, q * b1, z + step)
                _bar(s, a, b, 0.045, 0.007 if close else 0.012, up=(0, 1, 0))
            if close > 1:                                              # a gusset and two rivets where a bar meets its angles
                for e in ((a, b) if i == 0 else (b,)):                 # (the next bar begins where this one ends)
                    e = np.array(e, float)
                    flat, out = (1, 0) if face < 2 else (0, 1)
                    inward = np.zeros(3)
                    inward[flat] = -math.copysign(0.036, e[flat])
                    e[out] += q * 0.0045
                    n = np.zeros(3)
                    n[out] = q
                    for j in (0.3, 1.3):
                        _rivet(s, e + inward * j + (0, 0, (0.022 if sg > 0 else -0.022) * (j - 0.8) * (1 if e[2] > z + 0.1 else -1)), n)
        z += step
        i += 1
    if close > 1:                                                      # plates that tie the angles together below and above
        for z in (0.10, LATTICE - 0.16):
            b, a = half(z)
            for q in (-1, 1):
                s.add(*_box(*sorted((q * a, q * (a + 0.008))), -b, b, z, z + 0.14), "finish")
                s.add(*_box(-a, a, *sorted((q * b, q * (b + 0.008))), z, z + 0.14), "finish")
                for v in (-1, 1):
                    for h in (0.035, 0.105):
                        _rivet(s, (q * (a + 0.008), v * (b - 0.036), z + h), (q, 0, 0))
                        _rivet(s, (v * (a - 0.036), q * (b + 0.008), z + h), (0, q, 0))
    b1, a1 = half(LATTICE)
    s.add(*_box(-a1 - 0.01, a1 + 0.01, -b1 - 0.01, b1 + 0.01, LATTICE - 0.01, LATTICE + 0.006), "finish")


def _block(s, close, a, b):
    """A concrete foundation block, its top at z = 0: from close by with a cast edge, the lines of its form, a tube for the earth cable."""
    s.add(*_box(-a, a, -b, b, -1.1, 0.0, 0.025 if close else 0.0), "concrete")
    if close > 1:
        for q in (-1, 1):                                              # where the boards of the form met
            for z in (-0.105, -0.215):
                s.add(*_box(-a + 0.03, a - 0.03, *sorted((q * b, q * (b + 0.0025))), z, z + 0.004), "concrete")
                s.add(*_box(*sorted((q * a, q * (a + 0.0025))), -b + 0.03, b - 0.03, z, z + 0.004), "concrete")
        _spun(s, [(0.021, -0.02), (0.021, 0.035)], 14, "black", at=(a - 0.075, b - 0.075, 0.0))


@part("foot_bridge", 45.0, 700.0)
def _foot_bridge(s, close):
    """The deck or the bracket carries the mast directly, without a buried block."""
    s.add(*_box(-0.27, 0.27, -0.295, 0.295, 0.0, 0.04, 0.002 if close > 1 else 0.0), "finish")
    if close:
        for x in (-0.22, 0.22):
            for y in (-0.20, 0.20):
                if close > 1:
                    _nut(s, (x, y, 0.04), 0.036, 0.075)
                else:
                    _bolt(s, (x, y, 0.04))


@part("foot_h", 45.0, 700.0)
def _foot_h(s, close):
    """A plate with its bolts on a concrete block that reaches into the ground; its top at z = 0."""
    _block(s, close, 0.36, 0.40)
    s.add(*_box(-0.20, 0.20, -0.21, 0.21, 0.018 if close else 0.0, 0.048, 0.002 if close > 1 else 0.0), "finish")
    if not close:
        return
    if close > 1:                                                      # mortar pressed out under the plate, rough and sloping
        rng = np.random.default_rng(14)
        ring = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 49)[:-1]]
        out = [[(x * w * k / max(abs(x), abs(y)), y * (w + 0.01) * k / max(abs(x), abs(y)), z) for (x, y), k in zip(ring, rng.uniform(0.985, 1.02, 48))]
               for w, z in ((0.245, -0.004), (0.215, 0.018), (0.205, 0.020))]
        s.add(*_loft(out), "concrete", True)
    else:
        s.add(*_box(-0.21, 0.21, -0.22, 0.22, -0.01, 0.019), "concrete")
    for x in (-0.155, 0.155):
        for y in (-0.165, 0.165):
            if close > 1:
                _nut(s, (x, y, 0.048), 0.046, 0.100)
                _nut(s, (x, y, 0.048 + 0.0415), 0.046, 0.075, washer=False)
            else:
                _bolt(s, (x, y, 0.048), 0.046, 0.034, 0.085)
    for q in (-1, 1):                                                  # stiff corners on the flanges and beside the web
        _gusset(s, (0.0, q * 0.118, 0.048), (0, q * 0.084, 0), (0, 0, 0.17), 0.012)
        _gusset(s, (q * 0.004, 0.0, 0.048), (q * 0.180, 0, 0), (0, 0, 0.15), 0.012)
    if close > 1:
        for q in (-1, 1):
            _weld(s, [(-0.12, q * 0.123, 0.051), (0.12, q * 0.123, 0.051)])
            _weld(s, [(q * 0.0085, -0.10, 0.051), (q * 0.0085, 0.10, 0.051)])
            _weld(s, [(0.008, q * 0.124, 0.055), (0.008, q * 0.124, 0.20)], 0.0035)
            _weld(s, [(-0.008, q * 0.124, 0.055), (-0.008, q * 0.124, 0.20)], 0.0035)
        s.add(*_box(0.075, 0.115, 0.118, 0.128, 0.20, 0.26, 0.002), "finish")         # the lug the earth cable is bolted to
        _nut(s, (0.095, 0.134, 0.23), 0.019, 0.022, (0, 1, 0))
        s.add(*_box(0.080, 0.110, 0.128, 0.134, 0.195, 0.245), "copper")


@part("foot_lattice", 45.0, 700.0)
def _foot_lattice(s, close):
    s.add(*_box(-0.42, 0.42, -0.50, 0.50, -1.1, 0.0, 0.03 if close else 0.0), "concrete")
    if close > 1:
        s.add(*_box(-0.30, 0.30, -0.37, 0.37, -0.01, 0.016, 0.012), "concrete")
    if close:
        for x in (-0.17, 0.17):
            for y in (-0.24, 0.24):
                sx, sy = (1 if x < 0 else -1), (1 if y < 0 else -1)
                s.add(*_box(x - 0.065, x + 0.085 if sx > 0 else x + 0.065, y - 0.065, y + 0.085 if sy > 0 else y + 0.065, 0.012, 0.028), "finish")
                at = (x + sx * 0.040, y + sy * 0.040, 0.028)
                if close > 1:
                    _nut(s, at, 0.036, 0.075)
                    s.add(*_box(*sorted((x, x + sx * 0.010)), *sorted((y, y + sy * 0.16)), 0.028, 0.20), "finish")     # a plate on each leg
                    for z in (0.07, 0.15):
                        _rivet(s, (x - sx * 0.002, y + sy * 0.045, z), (-sx, 0, 0))
                        _rivet(s, (x - sx * 0.002, y + sy * 0.12, z), (-sx, 0, 0))
                else:
                    _bolt(s, at, 0.036, 0.026, 0.06)


@part("foot_round", 45.0, 700.0)
def _foot_round(s, close):
    n = (8, 24, 48)[close]
    _spun(s, [(0.34, -1.0), (0.34, -0.02), (0.31, 0.0)], n, "concrete", False if close < 2 else [True] * n + [False] * (n + 2))
    if close > 1:                                                      # the post stands in a sleeve: a filled gap round it
        _spun(s, [(0.245, -0.004), (0.232, 0.028), (0.205, 0.032)], 40, "concrete", True)
        s.add(*_box(0.205, 0.235, -0.02, 0.02, 0.10, 0.16), "steel")               # where the earth cable leaves it
        _nut(s, (0.235, 0.0, 0.13), 0.019, 0.022, (1, 0, 0))
    elif close:
        _spun(s, [(0.245, -0.004), (0.232, 0.028), (0.205, 0.032)], 20, "concrete", False)


# ---------------------------------------------------------------------------------------------------- what goes across

@part("beam_h", 60.0)
def _beam_h(s, close):
    """HE 160 B lying from post to post, 1 m."""
    s.add(*_across(_h(0.160, 0.160, 0.008, 0.013, 0.015 if close else 0.0), 0.0, 1.0), "finish")


@part("beam_seat", 45.0, 600.0)
def _beam_seat(s, close):
    """Where a beam meets its post: a plate, a stiff corner, bolts. The post's middle at 0, the beam to +y."""
    s.add(*_box(-0.13, 0.13, 0.120, 0.142, -0.15, 0.15), "finish")
    s.add(*_fix(_loft([[(x, 0.142, -0.08), (x, 0.142, -0.36), (x, 0.42, -0.08)] for x in (-0.006, 0.006)])), "finish")
    if not close:
        return
    for x in (-0.09, 0.09):
        for z in (-0.115, 0.0, 0.115):
            if close > 1:
                _nut(s, (x, 0.142, z), 0.030, 0.036, (0, 1, 0))
                s.add(*_wire([(x, 0.103, z), (x, 0.088, z)], 0.0165, 6), "steel")
            else:
                s.add(*_wire([(x, 0.142, z), (x, 0.164, z)], 0.017, 6), "steel")
    s.add(*_box(-0.10, 0.10, 0.142, 0.156, -0.38, -0.36), "finish")
    if close > 1:
        for z in (-0.080, 0.080):                                      # plates in the post behind the beam's flanges, and their welds
            for q in (-1, 1):
                s.add(*_box(*sorted((q * 0.005, q * 0.115)), -0.103, 0.103, z - 0.006, z + 0.006), "finish")
                _weld(s, [(q * 0.110, 0.101, z + 0.008), (q * 0.012, 0.101, z + 0.008)])
            _weld(s, [(-0.080, 0.146, z + 0.004), (0.080, 0.146, z + 0.004)])
        _weld(s, [(0.010, 0.146, -0.085), (0.010, 0.146, -0.35)])
        _weld(s, [(0.010, 0.150, -0.083), (0.010, 0.41, -0.083)])
        _weld(s, [(-0.010, 0.146, -0.085), (-0.010, 0.146, -0.35)])


TRUSS = 1.0


@part("beam_lattice", 90.0)
def _beam_lattice(s, close):
    """One metre of a lattice beam: four angles, bars crosswise; 0.60 high, 0.45 wide, its middle at z = 0."""
    a, h, w, t = 0.225, 0.30, 0.060, 0.007 if close else 0.03
    for sx in (-1, 1):
        for sz in (-1, 1):
            p = [(0, 0), (-sx * w, 0), (-sx * w, -sz * t), (-sx * t, -sz * t), (-sx * t, -sz * w), (0, -sz * w)]
            s.add(*_fix(_loft([[(sx * a + x, y, sz * h + z) for x, z in p] for y in (0.0, TRUSS)])), "finish")
    k = 0.006 if close else 0.012
    for sx in (-1, 1):
        for y0, y1 in ((0.0, 0.5 * TRUSS), (TRUSS, 0.5 * TRUSS)):
            _bar(s, (sx * (a - 0.0045), y0, -h + 0.02), (sx * (a - 0.0045), y1, h - 0.02), 0.045, k, up=(1, 0, 0))
    for sz in (-1, 1):
        _bar(s, (-a + 0.02, 0.0, sz * (h - 0.0045)), (a - 0.02, TRUSS, sz * (h - 0.0045)), 0.040, k)
    if close > 1:                                                      # gussets with their rivets where the bars meet
        for sx in (-1, 1):
            for sz, y in ((-1, 0.0), (-1, TRUSS), (1, 0.5 * TRUSS)):
                x, lo, hi = sx * a, max(0.0, y - 0.11), min(TRUSS, y + 0.11)
                s.add(*_box(*sorted((x, x + sx * 0.007)), lo, hi, *sorted((sz * (h - 0.004), sz * (h - 0.135)))), "finish")
                for dy in (-0.075, -0.025, 0.025, 0.075):
                    if lo < y + dy < hi:
                        _rivet(s, (x + sx * 0.007, y + dy, sz * (h - 0.032)), (sx, 0, 0))
                        if abs(dy) > 0.05:
                            _rivet(s, (x + sx * 0.007, y + 0.75 * dy, sz * (h - 0.100)), (sx, 0, 0))
        for sz in (-1, 1):
            for x, y in ((-a + 0.035, 0.04), (a - 0.035, TRUSS - 0.04)):
                _rivet(s, (x, y, sz * h), (0, 0, sz))


# ---------------------------------------------------------------------------------------------------- rods, insulators, clamps

for _mat in ("finish", "alu", "steel", "copper", "wire"):
    @part(f"rod_{_mat}", 25.0)
    def _rod_part(s, close, mat=_mat):
        """A round bar 1 m long and 1 m in radius: every one is squeezed to its own."""
        n = (5, 14, 28)[close]
        _spun(s, [(1.0, 0.0), (1.0, 1.0)], n, mat, [True] * n + [False, False])


def _sheds(s, close, long, r, shed, n, mat, cap=0.045, rc=0.030):
    """An insulator standing along z from 0 to ``long``: a core with ``n`` skirts, a metal cap at both ends."""
    k = (7, 18, 36)[close]
    if not close:
        _spun(s, [(r, 0.0), (0.8 * shed, 0.06 * long), (0.8 * shed, 0.94 * long), (r, long)], k, mat)
        return
    prof = [(r, cap)]
    step = (long - 2 * cap) / n
    for i in range(n):
        z = cap + step * (i + 0.5)
        w = shed if n < 5 or i % 2 == 0 or close < 2 else 0.82 * shed  # many skirts: a wide and a narrow one in turn
        if close > 1:                                                  # rounded edges, a drip rim below
            prof += [(r, z - 0.44 * step), (r + 0.3 * (w - r), z - 0.30 * step), (0.95 * w, z - 0.13 * step), (w, z - 0.07 * step), (w, z - 0.01 * step),
                     (0.95 * w, z + 0.03 * step), (r + 0.35 * (w - r), z + 0.16 * step), (r, z + 0.38 * step)]
        else:
            prof += [(r, z - 0.42 * step), (w, z - 0.10 * step), (w, z + 0.02 * step), (r, z + 0.36 * step)]
    prof += [(r, long - cap)]
    _spun(s, prof, k, mat)
    for a, b in ((0.0, cap + 0.004), (long - cap - 0.004, long)):
        if close > 1:                                                  # cast caps with a shoulder, a ring of cement at the skirts' end
            mid = 0.5 * (a + b)
            e = 1.0 if a == 0.0 else -1.0
            _spun(s, sorted([(0.72 * rc, mid - e * 0.5 * (b - a)), (0.80 * rc, mid - e * 0.30 * (b - a)), (rc, mid - e * 0.12 * (b - a)), (rc, mid + e * 0.42 * (b - a)),
                             (0.94 * rc, mid + e * 0.5 * (b - a))], key=lambda q: q[1]), k, "steel", True)
            s.add(*_wire([(0, -1.25 * rc, mid - e * 0.2 * (b - a)), (0, 1.25 * rc, mid - e * 0.2 * (b - a))], 0.006, 8), "steel")
        else:
            _spun(s, [(rc, a), (rc, b)], k, "steel", [True] * k + [False, False])


@part("insulator_short", 30.0, 900.0)
def _insulator_short(s, close):
    """1,500 V: a brown ceramic one with three skirts, 0.20 m."""
    _sheds(s, close, 0.20, 0.034, 0.072, 3, "porcelain")


@part("insulator_long", 30.0, 900.0)
def _insulator_long(s, close):
    """15,000 V and more: 0.52 m with many skirts."""
    _sheds(s, close, 0.52, 0.026, 0.062, 11, "composite", 0.06)


@part("clamp_contact", 18.0, 60.0, 9.0)
def _clamp_contact(s, close):
    """Two jaws on the contact wire's shoulders; the wire at z = 0, along x."""
    for sy in (-1, 1):
        if close > 1:
            jaw = [(sy * y, z) for y, z in ((0.0035, 0.000), (0.0085, -0.001), (0.013, 0.008), (0.016, 0.022), (0.016, 0.040), (0.011, 0.050), (0.004, 0.050), (0.004, 0.012))]
            s.add(*_fix(_along(jaw, -0.030, 0.030)), "copper")
        else:
            s.add(*_box(-0.030, 0.030, *sorted((sy * 0.004, sy * 0.016)), 0.0, 0.050), "copper")
    if close > 1:
        for x in (-0.014, 0.014):
            _nut(s, (x, 0.016, 0.030), 0.013, 0.020, (0, 1, 0))
            _nut(s, (x, -0.016, 0.030), 0.013, 0.013, (0, -1, 0))
        s.add(*_wire([(0, 0, 0.046), (0, 0, 0.066)], 0.006, 8), "copper")
    else:
        s.add(*_wire([(0, -0.024, 0.032), (0, 0.024, 0.032)], 0.007, 6), "steel")


@part("saddle", 22.0, 90.0, 10.0)
def _saddle(s, close):
    """What the carrying wire lies in: a cast shoe with a clamp; the wire at z = 0, along x."""
    if close > 1:                                                      # a boat: turned up at its ends, a keeper with two bolts, a fork above
        rows = []
        for x in np.linspace(-0.085, 0.085, 9):
            t = abs(x) / 0.085
            w, lo = 0.024 - 0.010 * t * t, -0.027 + 0.016 * t * t
            rows.append([(x, y, z) for y, z in ((-0.6 * w, lo), (0.6 * w, lo), (w, lo + 0.008), (w, 0.004), (0.6 * w, 0.002), (0.45 * w, -0.007), (-0.45 * w, -0.007),
                                                (-0.6 * w, 0.002), (-w, 0.004), (-w, lo + 0.008))])
        s.add(*_fix(_loft(rows)), "steel")
        s.add(*_box(-0.034, 0.034, -0.026, 0.026, 0.006, 0.018, 0.003), "steel")
        for x in (-0.020, 0.020):
            for y in (-0.017, 0.017):
                _nut(s, (x, y, 0.018), 0.013, 0.024)
        for y in (-0.030, 0.026):
            s.add(*_box(-0.010, 0.010, y, y + 0.004, -0.012, 0.094), "steel")
        s.add(*_wire([(0, -0.036, 0.080), (0, 0.036, 0.080)], 0.006, 8), "steel")
        s.add(*_wire([(0, 0.034, 0.086), (0.004, 0.034, 0.070), (0.012, 0.034, 0.066)], 0.0015, 5), "steel")      # the split pin
        return
    s.add(*_box(-0.075, 0.075, -0.022, 0.022, -0.026, -0.008, 0.004), "steel")
    s.add(*_box(-0.030, 0.030, -0.026, 0.026, 0.004, 0.022, 0.004), "steel")
    if close:
        for x in (-0.018, 0.018):
            _bolt(s, (x, 0.0, 0.022), 0.018, 0.012, 0.02)
    s.add(*_box(-0.007, 0.007, -0.022, 0.022, 0.020, 0.090), "steel")


@part("ring", 22.0, 120.0, 10.0)
def _ring(s, close):
    """A clamp round a tube of 60 mm, the tube along z."""
    if close > 1:                                                      # two half shells, their ears and bolts, an eye
        _spun(s, [(0.036, -0.030), (0.041, -0.026), (0.041, 0.026), (0.036, 0.030)], 28, "steel", True)
        for q in (-1, 1):
            for v in (-0.0095, 0.0035):
                s.add(*_box(*sorted((q * 0.034, q * 0.068)), v, v + 0.006, -0.024, 0.024, 0.003), "steel")
            for z in (-0.013, 0.013):
                _nut(s, (q * 0.056, 0.0095, z), 0.012, 0.020, (0, 1, 0))
        for x in (-0.012, 0.006):
            s.add(*_box(x, x + 0.006, 0.036, 0.080, -0.018, 0.018, 0.004), "steel")
        s.add(*_wire([(-0.018, 0.066, 0), (0.018, 0.066, 0)], 0.006, 8), "steel")
        return
    _spun(s, [(0.040, -0.03), (0.040, 0.03)], 14 if close else 6, "steel", False)
    s.add(*_box(-0.012, 0.012, 0.036, 0.075, -0.022, 0.022), "steel")


@part("steady", 25.0, 260.0, 12.0)
def _steady(s, close):
    """The light bent arm that holds the contact wire to one side: from the wire at 0 to its joint 1 m to the left, 0.27 higher."""
    p = [(0, 0, 0.045), (0, 0.10, 0.085), (0, 0.38, 0.165), (0, 0.72, 0.232), (0, 1.0, 0.27)]
    s.add(*_wire(p, 0.0135, (5, 10, 18)[close], 2 if close else 0), "alu", True)
    if close > 1:                                                      # the eye with its hook, sleeves pressed on both ends, a wind wire
        for a, b in (((0, -0.004, 0.0435), (0, 0.052, 0.068)), ((0, 0.93, 0.262), (0, 1.0, 0.270))):
            s.add(*_wire([a, b], 0.0175, 14), "alu", True)
        t = np.linspace(0, 2 * math.pi, 17)
        s.add(*_wire([(0.0, 1.025 + 0.022 * math.cos(q), 0.272 + 0.022 * math.sin(q)) for q in t[:-1]], 0.0065, 8), "steel", True)
        s.add(*_box(-0.020, 0.020, 1.040, 1.052, 0.245, 0.300, 0.004), "steel")
        s.add(*_wire([(-0.016, 0.0, 0.045), (0.016, 0.0, 0.045)], 0.006, 8), "steel")
        _nut(s, (0.0, 1.052, 0.272), 0.016, 0.022, (0, 1, 0))
    elif close:
        s.add(*_box(-0.017, 0.017, 0.975, 1.03, 0.245, 0.295), "steel")


@part("post_ring", 35.0, 220.0, 12.0)
def _post_ring(s, close):
    """The bracket on a post an arm turns on; the post's middle at 0, the arm to +y."""
    if close > 1:                                                      # a fork with its hinge pin, long bolts round the post, a plate behind
        s.add(*_box(-0.15, 0.15, 0.121, 0.133, -0.050, 0.050, 0.003), "steel")
        s.add(*_box(-0.15, 0.15, -0.133, -0.121, -0.032, 0.032, 0.003), "steel")
        for x in (-0.138, 0.138):
            for z in (-0.028, 0.028):
                s.add(*_wire([(x, -0.140, z * 0.6), (x, 0.140, z)], 0.0075, 8), "steel")
                _nut(s, (x, 0.133, z), 0.019, 0.028, (0, 1, 0))
        for z in (-0.036, 0.024):
            s.add(*_box(-0.026, 0.026, 0.131, 0.182, z, z + 0.012, 0.004), "steel")
        _weld(s, [(-0.030, 0.136, 0.0), (0.030, 0.136, 0.0)])
        s.add(*_wire([(0, 0.160, -0.052), (0, 0.160, 0.052)], 0.010, 12), "steel")
        _nut(s, (0, 0.160, 0.040), 0.026, 0.030)
        s.add(*_wire([(-0.018, 0.160, -0.046), (0.018, 0.160, -0.046)], 0.002, 5), "steel")
        return
    s.add(*_box(-0.15, 0.15, 0.112, 0.126, -0.045, 0.045), "steel")
    s.add(*_box(-0.030, 0.030, 0.126, 0.175, -0.030, 0.030), "steel")
    if close:
        s.add(*_box(-0.15, 0.15, -0.132, -0.120, -0.03, 0.03), "steel")
        for x in (-0.138, 0.138):
            s.add(*_wire([(x, -0.145, 0.0), (x, 0.145, 0.0)], 0.009, 6), "steel")


# ---------------------------------------------------------------------------------------------------- where a wire ends

@part("weights", 45.0, 1500.0)
def _weights(s, close):
    """A stack of concrete discs on a rod, 1.45 m; the top of the rod at z = 0."""
    n, high = 12, 1.45
    step = high / n
    k = 22 if close else 8
    if close:
        rng = np.random.default_rng(904)
        for i in range(n):
            z = -0.28 - step * (i + 1)
            dx, dy = rng.normal(size=2) * 0.006
            if close > 1:                                              # cast discs with a slot, each laid on turned a little further
                a = 0.4 + 2.4 * i + rng.normal() * 0.3
                t = a + np.linspace(0.11, 2 * math.pi - 0.11, 41)
                ring = [(math.cos(q), math.sin(q)) for q in t]
                slot = [(0.022 * math.cos(a) - q * 0.016 * math.sin(a), 0.022 * math.sin(a) + q * 0.016 * math.cos(a)) for q in (-1, 1)]
                rows = [[(dx + r * x, dy + r * y, z + h) for x, y in ring] + [(dx + x, dy + y, z + h) for x, y in slot]
                        for r, h in ((0.150, 0.0), (0.158, 0.008), (0.158, step - 0.015), (0.151, step - 0.006))]
                s.add(*_fix(_loft(rows)), "concrete")
            else:
                _spun(s, [(0.150, 0.0), (0.158, 0.010), (0.158, step - 0.016), (0.150, step - 0.006)], k, "concrete", False, (dx, dy, z))
    else:
        _spun(s, [(0.156, -0.28 - high), (0.156, -0.28)], k, "concrete", False)
    _rod(s, (0, 0, -0.32 - high), (0, 0, 0.0), 0.011, 6, "steel")
    _spun(s, [(0.07, -0.30 - high), (0.07, -0.28 - high)], 10, "steel", False)
    if close > 1:                                                      # an eye with a shackle on top, a locking plate, nuts below
        _nut(s, (0, 0, -0.30 - high), 0.030, 0.045, (0, 0, -1))
        _spun(s, [(0.045, -0.272), (0.045, -0.262)], 16, "steel", False)
        _nut(s, (0, 0, -0.262), 0.026, 0.030)
        t = np.linspace(0, 2 * math.pi, 17)[:-1]
        s.add(*_wire([(0.024 * math.cos(q), 0.0, -0.010 + 0.028 * math.sin(q)) for q in t], 0.008, 8), "steel", True)
        for x in (-1, 1):                                              # shoes that slide on the guide on both sides
            s.add(*_box(*sorted((x * 0.012, x * 0.205)), -0.022, 0.022, -0.236, -0.226), "steel")
            s.add(*_box(*sorted((x * 0.195, x * 0.210)), -0.030, 0.030, -0.262, -0.200, 0.004), "steel")


@part("wheel", 45.0, 900.0)
def _wheel(s, close):
    """The wheel the rope runs over, Ø 0.50, turning about y, its middle at 0; with the fork that holds it to -x."""
    n = (10, 28, 64)[close]

    def about(V):                                                      # turned about z -> about y
        return V[:, [0, 2, 1]] * (1, 1, -1)
    if close > 1:
        prof = [(0.212, -0.030), (0.250, -0.032), (0.252, -0.026), (0.240, -0.014), (0.234, 0.0), (0.240, 0.014), (0.252, 0.026), (0.250, 0.032), (0.212, 0.030),
                (0.206, 0.020), (0.206, -0.020), (0.212, -0.030)]
    else:
        prof = [(0.215, -0.030), (0.250, -0.030), (0.236, -0.012), (0.236, 0.012), (0.250, 0.030), (0.215, 0.030)]
    V, F = _turned(prof, n)
    s.add(about(V), F[:-2], "steel", False)
    if close < 2:
        inner = _turned([(0.215, 0.030), (0.215, -0.030)], n)
        s.add(about(inner[0]), inner[1][:-2], "steel", False)
    if close > 1:                                                      # a cast wheel: six spokes with a rib, a hub, a small drum, teeth that lock
        for i in range(6):
            t = math.pi * i / 3 + 0.2
            c = np.array([math.cos(t), 0.0, math.sin(t)])
            _bar(s, 0.03 * c, 0.21 * c, 0.036, 0.010, "steel", up=(0, 1, 0))
            _bar(s, 0.03 * c, 0.21 * c, 0.010, 0.034, "steel", up=(0, 1, 0))
        for r, y0, y1 in ((0.045, -0.042, 0.042), (0.092, 0.030, 0.050)):
            V, F = _turned([(r, y0), (r, y1)], 28)
            s.add(about(V), F, "steel", False)
        for i in range(40):
            t = 2 * math.pi * i / 40
            c, e = np.array([math.cos(t), 0.0, math.sin(t)]), np.array([-math.sin(t), 0.0, math.cos(t)])
            s.add(*_fix(_loft([[c * 0.214 - e * 0.014 + (0, y, 0), c * 0.244 - e * 0.004 + (0, y, 0), c * 0.214 + e * 0.012 + (0, y, 0)] for y in (-0.044, -0.032)])), "steel")
        _bar(s, (-0.30, -0.038, -0.02), (-0.246, -0.038, -0.02), 0.012, 0.030, "steel")
    else:
        for i in range(3 if close else 2):
            t = math.pi * i / 3 + 0.2
            c = np.array([math.cos(t), 0, math.sin(t)]) * 0.22
            _bar(s, -c, c, 0.035, 0.012, "steel", up=(0, 1, 0))
    for y in (-0.055, 0.055):
        s.add(*_box(-0.32, 0.04, y - 0.006, y + 0.006, -0.03, 0.03, 0.004 if close > 1 else 0.0), "finish")
    s.add(*_wire([(0, -0.07, 0), (0, 0.07, 0)], 0.018, 8), "steel")
    if close > 1:
        for q in (-1, 1):
            _nut(s, (0, q * 0.061, 0), 0.036, 0.034, (0, q, 0))
        s.add(*_box(-0.335, -0.32, -0.11, 0.11, -0.09, 0.09, 0.004), "finish")
        for y in (-0.085, 0.085):
            for z in (-0.06, 0.06):
                _nut(s, (-0.32, y, z), 0.024, 0.030, (1, 0, 0))


@part("yoke", 25.0, 200.0)
def _yoke(s, close):
    """The plate two wires pull at: the rope's eye at 0, the wires' at -x, 0.55 apart."""
    s.add(*_fix(_loft([[(0.04, y, 0.0), (-0.10, y, 0.31), (-0.15, y, 0.31), (-0.15, y, -0.31), (-0.10, y, -0.31)] for y in (-0.007, 0.007)])), "steel")
    if close > 1:
        for x, z in ((0.012, 0.0), (-0.125, 0.275), (-0.125, -0.275)):
            _nut(s, (x, 0.007, z), 0.024, 0.026, (0, 1, 0))
            _nut(s, (x, -0.007, z), 0.024, 0.020, (0, -1, 0))


@part("switch", 45.0, 900.0)
def _switch(s, close):
    """A switch on a post's top: two insulators on a frame, a blade between; the frame at z = 0."""
    s.add(*_box(-0.40, 0.40, -0.05, 0.05, 0.0, 0.05), "finish")
    for x in (-0.33, 0.33):
        n = (6, 12, 28)[close]
        if close > 1:
            prof = [(0.048, 0.05), (0.048, 0.068), (0.034, 0.072)]
            for z in (0.100, 0.145, 0.190, 0.235):
                prof += [(0.034, z - 0.022), (0.070, z - 0.010), (0.076, z - 0.004), (0.074, z + 0.002), (0.034, z + 0.012)]
            _spun(s, prof + [(0.034, 0.262), (0.042, 0.264), (0.042, 0.276)], n, "porcelain", True, (x, 0, 0))
            for q in (-1, 1):
                _nut(s, (x + q * 0.055, 0.0, 0.05), 0.018, 0.025)
        else:
            _spun(s, [(0.035, 0.05), (0.075, 0.09), (0.035, 0.12), (0.075, 0.16), (0.035, 0.19), (0.075, 0.23), (0.035, 0.27)], n, "porcelain", True, (x, 0, 0))
        s.add(*_box(x - 0.04, x + 0.04, -0.03, 0.03, 0.27, 0.31), "copper")
    s.add(*_box(-0.35, 0.35, -0.010, 0.010, 0.31, 0.34), "copper")
    if close > 1:                                                      # jaws, two horns the spark climbs, the crank that turns one insulator
        for y in (-0.022, 0.012):
            s.add(*_box(0.25, 0.37, y, y + 0.010, 0.300, 0.352, 0.003), "copper")
        for q in (-1, 1):
            s.add(*_wire([(q * 0.33, 0.0, 0.33), (q * 0.30, 0.0, 0.45), (q * 0.36, 0.0, 0.60)], 0.005, 8, 2), "copper", True)
        s.add(*_wire([(-0.33, 0.0, 0.0), (-0.33, 0.0, -0.06)], 0.014, 10), "steel")
        _bar(s, (-0.33, 0.0, -0.05), (-0.16, 0.0, -0.05), 0.036, 0.010, "steel")
        for y in (-0.05, 0.044):
            s.add(*_box(-0.13, 0.13, y, y + 0.006, -0.10, 0.0), "finish")


@part("switch_box", 45.0, 300.0)
def _switch_box(s, close):
    """The box with its lever low on the post; the post's middle at 0, the box to +x."""
    s.add(*_box(0.135, 0.33, -0.14, 0.14, -0.24, 0.24, 0.01 if close else 0.0), "finish")
    if close:
        s.add(*_box(0.33, 0.338, -0.11, 0.11, -0.20, 0.20), "finish")
        s.add(*_wire([(0.34, 0.07, 0.02), (0.375, 0.07, 0.02), (0.375, 0.07, -0.10)], 0.009, 6), "black")
    if close > 1:                                                      # a rain edge, hinges, a padlock, straps round the post, a small warning sign
        s.add(*_box(0.125, 0.352, -0.152, 0.152, 0.236, 0.246), "finish")
        for z in (-0.14, 0.14):
            s.add(*_wire([(0.338, -0.115, z - 0.03), (0.338, -0.115, z + 0.03)], 0.008, 8), "steel")
            for q in (-1, 1):
                s.add(*_box(-0.125, 0.140, *sorted((q * 0.121, q * 0.126)), z - 0.015, z + 0.015), "steel")
            _nut(s, (0.125, 0.126, z), 0.016, 0.020, (0, 1, 0))
        s.add(*_box(0.345, 0.360, 0.045, 0.080, -0.155, -0.120, 0.004), "copper")
        s.add(*_wire([(0.352, 0.050, -0.122), (0.352, 0.052, -0.100), (0.352, 0.073, -0.100), (0.352, 0.075, -0.122)], 0.003, 6), "steel")
        for r, x, m in ((0.052, 0.3390, "black"), (0.042, 0.3396, "yellow")):
            s.add(*_fix(_loft([[(xx, r * math.sin(t), 0.10 + r * math.cos(t)) for t in (0.0, -2 * math.pi / 3, 2 * math.pi / 3)] for xx in (0.337, x)])), m)
        _spun(s, [(0.022, -0.26), (0.022, -0.235)], 12, "black", at=(0.23, 0.0, 0.0))


def _corners(size, r, n=5):
    """A triangle standing on its base with round corners: (x, z), anti-clockwise seen from +y … as a sign faces you."""
    out = []
    for t in (0.0, -2 * math.pi / 3, 2 * math.pi / 3):
        c = np.array([math.sin(t), math.cos(t)]) * (size - 2 * r)
        out += [(c[0] + r * math.sin(t + q), c[1] + r * math.cos(t + q)) for q in np.linspace(math.pi / 3, -math.pi / 3, n)]
    return out


@part("warn", 30.0, 120.0, 10.0)
def _warn(s, close):
    """The yellow triangle on a post, facing +y; the post's middle at 0."""
    if close:
        for size, r, y, mat in ((0.150, 0.016, 0.1235, "alu"), (0.146, 0.015, 0.1242, "black"), (0.112, 0.006, 0.1248, "yellow")):
            s.add(*_fix(_loft([[(x, yy, z) for x, z in _corners(size, r)] for yy in (0.1212, y)])), mat)
    else:
        for size, y, mat in ((0.146, 0.1242, "black"), (0.112, 0.1248, "yellow")):
            p = [(size * math.sin(t), size * math.cos(t)) for t in (0.0, -2 * math.pi / 3, 2 * math.pi / 3)]
            s.add(*_fix(_loft([[(x, yy, z) for x, z in p] for yy in (0.118, y)])), mat)
    bolt = [(0.010, 0.052), (-0.022, -0.004), (0.001, -0.002), (-0.008, -0.045), (0.022, 0.012), (0.002, 0.010)]
    s.add(*_fix(_loft([[(x, yy, z) for x, z in bolt] for yy in (0.1240, 0.1256)])), "black")
    if close > 1:
        for z in (-0.050, 0.095):
            _nut(s, (0.0, 0.1248, z), 0.009, 0.006, (0, 1, 0))


@part("number", 30.0, 150.0, 10.0)
def _number(s, close):
    """The post's number plate, facing +y: two rows (the digits are parts of their own, ``rail_mast_shapes.py``)."""
    if close:
        s.add(*_box(-0.100, 0.100, 0.1212, 0.1230, -0.125, 0.125), "white")
        for a, b in (((-0.100, -0.125), (0.100, -0.125)), ((0.100, -0.125), (0.100, 0.125)), ((0.100, 0.125), (-0.100, 0.125)), ((-0.100, 0.125), (-0.100, -0.125))):
            _bar(s, (a[0], 0.1231, a[1]), (b[0], 0.1231, b[1]), 0.0016, 0.006, "black", up=(1, 0, 0) if a[0] == b[0] else (0, 0, 1))
        s.add(*_box(-0.080, 0.080, 0.1222, 0.1236, -0.002, 0.002), "black")
    else:
        s.add(*_box(-0.100, 0.100, 0.118, 0.123, -0.125, 0.125), "white")
    if close > 1:
        for x in (-0.086, 0.086):
            for z in (-0.111, 0.111):
                _nut(s, (x, 0.1230, z), 0.009, 0.006, (0, 1, 0))


@part("stay_block", 45.0, 300.0)
def _stay_block(s, close):
    """The concrete block a stay is tied to; its top at z = 0."""
    s.add(*_box(-0.30, 0.30, -0.30, 0.30, -0.8, 0.0, 0.03 if close else 0.0), "concrete")
    s.add(*_box(-0.09, 0.09, -0.010, 0.010, -0.01, 0.12), "steel")
    if close > 1:
        s.add(*_box(-0.13, 0.13, -0.10, 0.10, -0.01, 0.014, 0.002), "steel")
        for x in (-0.10, 0.10):
            for y in (-0.07, 0.07):
                _nut(s, (x, y, 0.014), 0.024, 0.045)
        s.add(*_wire([(0, -0.03, 0.08), (0, 0.03, 0.08)], 0.012, 10), "steel")


@part("stick", 25.0, 300.0)
def _stick(s, close):
    """The insulating stick in a wire where a siding can be switched off, 1.2 m along x."""
    s.add(*_wire([(-0.60, 0.05, 0.02), (0.60, 0.05, 0.02)], 0.012, 8), "composite", True)
    s.add(*_wire([(-0.60, -0.05, 0.02), (0.60, -0.05, 0.02)], 0.012, 8), "composite", True)
    for x in (-0.60, 0.0, 0.60):
        s.add(*_box(x - 0.02, x + 0.02, -0.07, 0.07, 0.0, 0.045), "copper")


# ---------------------------------------------------------------------------------------------------- third rail (x along, 1 m)

@part("third_rail", 60.0)
def _third_rail(s, close):
    """The flat rail the train slides on from above; its top at z = 0."""
    p = [(-0.040, -0.105), (0.040, -0.105), (0.040, -0.093), (0.012, -0.080), (0.012, -0.045), (0.036, -0.032), (0.036, -0.004), (0.031, 0.0),
         (-0.031, 0.0), (-0.036, -0.004), (-0.036, -0.032), (-0.012, -0.045), (-0.012, -0.080), (-0.040, -0.093)]
    s.add(*_along(p, 0.0, 1.0), "iron")
    s.add(*_box(0.0, 1.0, -0.029, 0.029, -0.001, 0.0006), "steel")


@part("third_end", 60.0)
def _third_end(s, close):
    """Its end that dips, 1 m from x = 0 on, so that a shoe climbs up it."""
    p = np.array([(-0.036, -0.105), (0.036, -0.105), (0.036, 0.0), (-0.036, 0.0)])
    s.add(*_fix(_loft([[(0.0, y, z) for y, z in p], [(1.0, y, z - (0.075 if z < -0.05 else 0.095)) for y, z in p]])), "iron")


@part("third_foot", 40.0, 500.0)
def _third_foot(s, close):
    """The white insulator under it, from the sleeper's end up; the rail's foot at z = 0."""
    n = 14 if close else 6
    _spun(s, [(0.075, -0.175), (0.075, -0.150), (0.050, -0.135), (0.066, -0.105), (0.046, -0.085), (0.060, -0.055), (0.045, -0.030), (0.045, 0.0)], n, "white")


@part("third_seat", 40.0, 500.0)
def _third_seat(s, close):
    """What a foot stands on where it does not reach down: a block, 1 m high, its underside at z = 0."""
    s.add(*_box(-0.11, 0.11, -0.11, 0.05, -0.02, 1.0), "concrete")


@part("third_hood", 60.0)
def _third_hood(s, close):
    """A rail with the train's shoe under it, in a plastic hood; the face the shoe touches at z = 0, the track to -y."""
    s.add(*_along([(-0.030, 0.0), (0.030, 0.0), (0.030, 0.022), (0.010, 0.030), (0.010, 0.072), (0.028, 0.080), (0.028, 0.092), (-0.028, 0.092),
                   (-0.028, 0.080), (-0.010, 0.072), (-0.010, 0.030), (-0.030, 0.022)], 0.0, 1.0), "alu")
    out = [(-0.085, 0.020), (-0.080, 0.105), (-0.062, 0.124), (0.062, 0.124), (0.085, 0.100), (0.092, -0.030)]
    t = 0.006
    ins = [(0.086, -0.030), (0.079, 0.097), (0.059, 0.124 - t), (-0.059, 0.124 - t), (-0.074, 0.102), (-0.079, 0.020)]
    s.add(*_fix(_along(out + ins, 0.0, 1.0)), "yellow")


@part("third_arm", 40.0, 500.0)
def _third_arm(s, close):
    """What holds the hooded rail: a bent bracket on the sleeper's end; the face at z = 0, the track to -y."""
    p = [(0.10, -0.32), (0.15, -0.32), (0.15, 0.145), (-0.02, 0.145), (-0.02, 0.127), (0.115, 0.127), (0.115, -0.30), (0.10, -0.30)]
    s.add(*_fix(_along(p, -0.030, 0.030)), "steel")
    s.add(*_box(-0.09, 0.09, -0.06, 0.20, -0.34, -0.315), "steel")


@part("third_board", 45.0, 500.0)
def _third_board(s, close):
    """A timber board beside the open rail, 1 m; the rail's top at z = 0, the track to -y."""
    s.add(*_box(0.0, 1.0, 0.075, 0.110, -0.13, 0.045), "timber")
