"""The parts that stand beside and hang above a track, as shapes (task 0904f). No Blender.

``PARTS`` = name -> ``Part``; ``shape(name, level)`` = its mesh. **Each is made once and put down thousands of times**, turned and
stretched (``rail_wire_parts.py`` says where). A thing's own frame: ``x`` along the track, ``y`` to the left, ``z`` up; a part that is
stretched is 1 m long: posts and rods along ``z``, beams along ``y``, rails along ``x``.

A new part = a function here with ``@part``. Its steel takes the colour of the place it stands at (material "finish")."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import rail_shapes as RS
from .rail_shapes import _box, _loft, _turned, _wire

VERSION = 1
MATS = ("finish", "concrete", "porcelain", "composite", "copper", "wire", "iron", "alu", "steel", "yellow", "white", "black", "red", "timber")
MAT = {m: i for i, m in enumerate(MATS)}
LEVELS = ("close", "far")


class Shape(RS.Shape):
    """``rail_shapes.Shape`` with this file's materials."""

    def add(self, V, F, mat: str, smooth=False, u=0.0) -> "Shape":
        super().add(V, F, "rail", smooth, u)
        self.mats[-1] = np.full(len(self.mats[-1]), MAT[mat])
        return self


@dataclass(frozen=True)
class Part:
    """``near``: m up to which the detailed shape is shown (a 35 mm lens, 1,280 points wide), ``gone``: from where on nothing."""
    name: str
    make: object
    near: float = 45.0
    gone: float = 100000.0


PARTS: dict = {}


def part(name, near=45.0, gone=100000.0):
    def keep(fn):
        PARTS[name] = Part(name, fn, near, gone)
        return fn
    return keep


@lru_cache(maxsize=None)
def _made(name: str, level: str) -> Shape:
    s = Shape()
    PARTS[name].make(s, level == "close")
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


def _spun(s: Shape, profile, n, mat, smooth=True, at=(0, 0, 0)):
    s.add(*_turned(profile, n, at), mat, smooth)


# ---------------------------------------------------------------------------------------------------- posts

@part("post_h", 60.0)
def _post_h(s, close):
    """HE 240 B, 1 m."""
    s.add(*_up([(x, y) for x, y in _h(0.240, 0.240, 0.010, 0.017, 0.021 if close else 0.0)], 0.0, 1.0), "finish")


@part("post_round", 70.0)
def _post_round(s, close):
    n = 20 if close else 8
    _spun(s, [(0.090, 0.0), (0.090, 0.28), (0.075, 0.285), (0.062, 1.0)], n, "finish")


@part("post_concrete", 70.0)
def _post_concrete(s, close):
    _spun(s, [(0.200, 0.0), (0.125, 1.0)], 24 if close else 9, "concrete")


@part("cap_round", 40.0, 500.0)
def _cap_round(s, close):
    _spun(s, [(0.070, -0.02), (0.070, 0.02), (0.045, 0.055), (0.012, 0.07)], 16 if close else 6, "finish")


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
        z += step
        i += 1
    b1, a1 = half(LATTICE)
    s.add(*_box(-a1 - 0.01, a1 + 0.01, -b1 - 0.01, b1 + 0.01, LATTICE - 0.01, LATTICE + 0.006), "finish")


@part("foot_h", 45.0, 700.0)
def _foot_h(s, close):
    """A plate with its bolts on a concrete block that reaches into the ground; its top at z = 0."""
    s.add(*_box(-0.36, 0.36, -0.40, 0.40, -1.1, 0.0, 0.025 if close else 0.0), "concrete")
    s.add(*_box(-0.20, 0.20, -0.21, 0.21, 0.018 if close else 0.0, 0.048), "finish")
    if close:
        s.add(*_box(-0.21, 0.21, -0.22, 0.22, -0.01, 0.019), "concrete")
        for x in (-0.155, 0.155):
            for y in (-0.165, 0.165):
                _bolt(s, (x, y, 0.048), 0.046, 0.034, 0.085)


@part("foot_lattice", 45.0, 700.0)
def _foot_lattice(s, close):
    s.add(*_box(-0.42, 0.42, -0.50, 0.50, -1.1, 0.0, 0.03 if close else 0.0), "concrete")
    if close:
        for x in (-0.17, 0.17):
            for y in (-0.24, 0.24):
                s.add(*_box(x - 0.055, x + 0.055, y - 0.055, y + 0.055, -0.005, 0.012), "finish")
                _bolt(s, (x + (0.03 if x < 0 else -0.03), y + (0.03 if y < 0 else -0.03), 0.012), 0.03, 0.022, 0.05)


@part("foot_round", 45.0, 700.0)
def _foot_round(s, close):
    _spun(s, [(0.34, -1.0), (0.34, -0.02), (0.31, 0.0)], 24 if close else 8, "concrete", False)
    if close:
        _spun(s, [(0.19, -0.005), (0.19, 0.022)], 20, "finish", False)
        for i in range(6):
            t = math.pi * i / 3
            _bolt(s, (0.150 * math.cos(t), 0.150 * math.sin(t), 0.022), 0.03, 0.022, 0.05)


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
    if close:
        for x in (-0.09, 0.09):
            for z in (-0.11, 0.0, 0.11):
                s.add(*_wire([(x, 0.142, z), (x, 0.164, z)], 0.017, 6), "steel")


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
            _bar(s, (sx * (a - 0.004), y0, -h + 0.02), (sx * (a - 0.004), y1, h - 0.02), 0.045, k, up=(1, 0, 0))
    for sz in (-1, 1):
        _bar(s, (-a + 0.02, 0.0, sz * (h - 0.004)), (a - 0.02, TRUSS, sz * (h - 0.004)), 0.040, k)


# ---------------------------------------------------------------------------------------------------- rods, insulators, clamps

for _mat in ("finish", "alu", "steel", "copper", "wire"):
    @part(f"rod_{_mat}", 25.0)
    def _rod_part(s, close, mat=_mat):
        """A round bar 1 m long and 1 m in radius: every one is squeezed to its own."""
        n = 14 if close else 5
        _spun(s, [(1.0, 0.0), (1.0, 1.0)], n, mat, [True] * n + [False, False])


def _sheds(s, close, long, r, shed, n, mat, cap=0.045, rc=0.030):
    """An insulator standing along z from 0 to ``long``: a core with ``n`` skirts, a metal cap at both ends."""
    k = 18 if close else 7
    if not close:
        _spun(s, [(r, 0.0), (0.8 * shed, 0.06 * long), (0.8 * shed, 0.94 * long), (r, long)], k, mat)
        return
    prof = [(r, cap)]
    step = (long - 2 * cap) / n
    for i in range(n):
        z = cap + step * (i + 0.5)
        prof += [(r, z - 0.42 * step), (shed, z - 0.10 * step), (shed, z + 0.02 * step), (r, z + 0.36 * step)]
    prof += [(r, long - cap)]
    _spun(s, prof, k, mat)
    for a, b in ((0.0, cap + 0.004), (long - cap - 0.004, long)):
        _spun(s, [(rc, a), (rc, b)], k, "steel", [True] * k + [False, False])


@part("insulator_short", 30.0, 900.0)
def _insulator_short(s, close):
    """1,500 V: a brown ceramic one with three skirts, 0.20 m."""
    _sheds(s, close, 0.20, 0.034, 0.072, 3, "porcelain")


@part("insulator_long", 30.0, 900.0)
def _insulator_long(s, close):
    """15,000 V and more: 0.52 m with many skirts."""
    _sheds(s, close, 0.52, 0.026, 0.062, 11, "composite", 0.06)


@part("clamp_contact", 18.0, 60.0)
def _clamp_contact(s, close):
    """Two jaws on the contact wire's shoulders; the wire at z = 0, along x."""
    for sy in (-1, 1):
        s.add(*_box(-0.030, 0.030, *sorted((sy * 0.004, sy * 0.016)), 0.0, 0.050), "copper")
    s.add(*_wire([(0, -0.024, 0.032), (0, 0.024, 0.032)], 0.007, 6), "steel")


@part("saddle", 22.0, 90.0)
def _saddle(s, close):
    """What the carrying wire lies in: a cast shoe with a clamp; the wire at z = 0, along x."""
    s.add(*_box(-0.075, 0.075, -0.022, 0.022, -0.026, -0.008, 0.004), "steel")
    s.add(*_box(-0.030, 0.030, -0.026, 0.026, 0.004, 0.022, 0.004), "steel")
    if close:
        for x in (-0.018, 0.018):
            _bolt(s, (x, 0.0, 0.022), 0.018, 0.012, 0.02)
    s.add(*_box(-0.007, 0.007, -0.022, 0.022, 0.020, 0.090), "steel")


@part("ring", 22.0, 120.0)
def _ring(s, close):
    """A clamp round a tube of 60 mm, the tube along z."""
    _spun(s, [(0.040, -0.03), (0.040, 0.03)], 14 if close else 6, "steel", False)
    s.add(*_box(-0.012, 0.012, 0.036, 0.075, -0.022, 0.022), "steel")


@part("steady", 25.0, 260.0)
def _steady(s, close):
    """The light bent arm that holds the contact wire to one side: from the wire at 0 to its joint 1 m to the left, 0.27 higher."""
    p = [(0, 0, 0.045), (0, 0.10, 0.085), (0, 0.38, 0.165), (0, 0.72, 0.232), (0, 1.0, 0.27)]
    s.add(*_wire(p, 0.0135, 10 if close else 5, 2 if close else 0), "alu", True)
    if close:
        s.add(*_box(-0.017, 0.017, 0.975, 1.03, 0.245, 0.295), "steel")


@part("post_ring", 35.0, 220.0)
def _post_ring(s, close):
    """The bracket on a post an arm turns on; the post's middle at 0, the arm to +y."""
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
            _spun(s, [(0.150, 0.0), (0.158, 0.010), (0.158, step - 0.016), (0.150, step - 0.006)], k, "concrete", False, (dx, dy, z))
    else:
        _spun(s, [(0.156, -0.28 - high), (0.156, -0.28)], k, "concrete", False)
    _rod(s, (0, 0, -0.32 - high), (0, 0, 0.0), 0.011, 6, "steel")
    _spun(s, [(0.07, -0.30 - high), (0.07, -0.28 - high)], 10, "steel", False)


@part("wheel", 45.0, 900.0)
def _wheel(s, close):
    """The wheel the rope runs over, Ø 0.50, turning about y, its middle at 0; with the fork that holds it to -x."""
    n = 28 if close else 10
    prof = [(0.215, -0.030), (0.250, -0.030), (0.236, -0.012), (0.236, 0.012), (0.250, 0.030), (0.215, 0.030)]
    V, F = _turned(prof, n)
    V = V[:, [0, 2, 1]] * (1, 1, -1)
    s.add(V, F[:-2], "steel", False)
    inner = _turned([(0.215, 0.030), (0.215, -0.030)], n)
    s.add(inner[0][:, [0, 2, 1]] * (1, 1, -1), inner[1][:-2], "steel", False)
    for i in range(3 if close else 2):
        t = math.pi * i / 3 + 0.2
        c = np.array([math.cos(t), 0, math.sin(t)]) * 0.22
        _bar(s, -c, c, 0.035, 0.012, "steel", up=(0, 1, 0))
    for y in (-0.055, 0.055):
        s.add(*_box(-0.32, 0.04, y - 0.006, y + 0.006, -0.03, 0.03), "finish")
    s.add(*_wire([(0, -0.07, 0), (0, 0.07, 0)], 0.018, 8), "steel")


@part("yoke", 25.0, 200.0)
def _yoke(s, close):
    """The plate two wires pull at: the rope's eye at 0, the wires' at -x, 0.55 apart."""
    s.add(*_fix(_loft([[(0.04, y, 0.0), (-0.10, y, 0.31), (-0.15, y, 0.31), (-0.15, y, -0.31), (-0.10, y, -0.31)] for y in (-0.007, 0.007)])), "steel")


@part("switch", 45.0, 900.0)
def _switch(s, close):
    """A switch on a post's top: two insulators on a frame, a blade between; the frame at z = 0."""
    s.add(*_box(-0.40, 0.40, -0.05, 0.05, 0.0, 0.05), "finish")
    for x in (-0.33, 0.33):
        n = 12 if close else 6
        _spun(s, [(0.035, 0.05), (0.075, 0.09), (0.035, 0.12), (0.075, 0.16), (0.035, 0.19), (0.075, 0.23), (0.035, 0.27)], n, "porcelain", True, (x, 0, 0))
        s.add(*_box(x - 0.04, x + 0.04, -0.03, 0.03, 0.27, 0.31), "copper")
    s.add(*_box(-0.35, 0.35, -0.010, 0.010, 0.31, 0.34), "copper")


@part("switch_box", 45.0, 300.0)
def _switch_box(s, close):
    """The box with its lever low on the post; the post's middle at 0, the box to +x."""
    s.add(*_box(0.135, 0.33, -0.14, 0.14, -0.24, 0.24, 0.01 if close else 0.0), "finish")
    if close:
        s.add(*_box(0.33, 0.338, -0.11, 0.11, -0.20, 0.20), "finish")
        s.add(*_wire([(0.34, 0.07, 0.02), (0.375, 0.07, 0.02), (0.375, 0.07, -0.10)], 0.009, 6), "black")


@part("warn", 30.0, 120.0)
def _warn(s, close):
    """The yellow triangle on a post, facing +y; the post's middle at 0."""
    for size, y, mat in ((0.127, 0.123, "alu"), (0.125, 0.124, "black"), (0.100, 0.1245, "yellow")):
        p = [(size * math.sin(t), size * math.cos(t)) for t in (0.0, -2 * math.pi / 3, 2 * math.pi / 3)]
        s.add(*_fix(_loft([[(x, yy, z) for x, z in p] for yy in (0.118, y)])), mat)
    bolt = [(0.010, 0.052), (-0.022, -0.004), (0.001, -0.002), (-0.008, -0.045), (0.022, 0.012), (0.002, 0.010)]
    s.add(*_fix(_loft([[(x, yy, z) for x, z in bolt] for yy in (0.1235, 0.1252)])), "black")


@part("number", 30.0, 150.0)
def _number(s, close):
    """The post's number plate, facing +y (its digits are grey lines from here)."""
    s.add(*_box(-0.09, 0.09, 0.118, 0.123, -0.13, 0.13), "white")
    if close:
        for z, w in ((0.065, 0.055), (0.0, 0.045), (-0.065, 0.060)):
            s.add(*_box(-w, w, 0.1225, 0.1242, z - 0.020, z + 0.020), "black")


@part("stay_block", 45.0, 300.0)
def _stay_block(s, close):
    """The concrete block a stay is tied to; its top at z = 0."""
    s.add(*_box(-0.30, 0.30, -0.30, 0.30, -0.8, 0.0, 0.03 if close else 0.0), "concrete")
    s.add(*_box(-0.09, 0.09, -0.010, 0.010, -0.01, 0.12), "steel")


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
