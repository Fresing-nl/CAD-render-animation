"""The small things on an overhead line's posts that only somebody close by sees (task 0904f2). No Blender.

More parts for ``rail_beside_shapes.PARTS``, in the same frame (``x`` along the track, ``y`` to the left, ``z`` up). Each sits on something
stretched – a post, a tube, a wire –, so it cannot be part of that shape's finest level; ``gone`` says from how far on it is left out.
``DIGITS`` are 1 m high, 1 m thick and face + y: squeezed to every board's size (``rail_wire_parts.Parts.text``)."""

from __future__ import annotations

import math

import numpy as np

from .rail_beside_shapes import _bar, _bolt, _fix, _gusset, _nut, _rivet, _spun, _weld, part
from .rail_shapes import _box, _loft, _wire

# ---------------------------------------------------------------------------------------------------- digits


def _arc(cx, cy, rx, ry, a, b, n):
    return [(cx + rx * math.cos(math.radians(t)), cy + ry * math.sin(math.radians(t))) for t in np.linspace(a, b, n)]


W = 0.15                     # how thick a stroke is
_T, _B, _R = 0.5 - W / 2, -0.5 + W / 2, 0.30 - W / 2


def _glyph(c: str, fine: bool) -> list:
    """The strokes of a sign, 1 high and about 0.6 wide, its middle at 0: [(points to the right and up, closed)]."""
    n = 9 if fine else 5
    r, h = _R, 0.25 - W / 4                                            # half a loop's height
    if c == "0":
        return [(_arc(0, _T - r, r, r, 0, 180, n) + _arc(0, _B + r, r, r, 180, 360, n), True)]
    if c == "1":
        return [([(-0.17, 0.27), (0.04, _T + 0.01), (0.04, -0.5)], False)]
    if c == "2":
        return [([*_arc(0, _T - r, r, r, 170, -30, n + 2), (-r, _B), (0.30, _B)], False)]
    if c == "3":
        return [(_arc(0, _T - h, r, h, 160, -90, n) + _arc(0, _B + h, r, h, 90, -160, n)[1:], False)]
    if c == "4":
        return [([(0.13, -0.5), (0.13, 0.46), (-0.24, -0.20), (0.31, -0.20)], False)]
    if c == "5":
        return [([(0.25, _T), (-0.19, _T), (-0.21, 0.04), *_arc(0, _B + 0.27, r, 0.27, 105, -160, n + 2)], False)]
    if c == "6":
        return [(_arc(0, _B + 0.26, r, 0.26, 180, 540, 2 * n)[:-1], True), ([*_arc(0.10, 0.0, r + 0.10, _T, 180, 95, n)], False)]
    if c == "7":
        return [([(-0.27, _T), (0.22, _T), (-0.07, -0.5)], False)]
    if c == "8":
        return [(_arc(0, _T - h, 0.92 * r, h, 0, 360, 2 * n)[:-1], True), (_arc(0, _B + h, r, h, 0, 360, 2 * n)[:-1], True)]
    if c == "9":
        return [(_arc(0, _T - 0.26, r, 0.26, 0, 360, 2 * n)[:-1], True), ([*_arc(-0.10, 0.0, r + 0.10, _T, 0, -85, n)], False)]
    if c == "-":
        return [([(-0.16, 0.0), (0.16, 0.0)], False)]
    raise KeyError(c)


def _stroke(points, closed: bool, w: float) -> list:
    """The outline(s) of a line ``w`` wide with sharp corners: a row of quads as (left, right) points."""
    P = np.asarray(points, float)
    d = np.diff(np.vstack([P, P[:1]]) if closed else P, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    before, after = (np.roll(d, 1, 0), d) if closed else (np.vstack([d[:1], d]), np.vstack([d, d[-1:]]))
    n = np.stack([-(before + after)[:, 1], (before + after)[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    far = 0.5 * w / np.maximum(0.45, (n * np.stack([-after[:, 1], after[:, 0]], 1)).sum(1))
    return P + n * far[:, None], P - n * far[:, None]


def digit(s, c: str, fine: bool, mat: str = "black"):
    """A sign standing out of its board: its back at y = 0, its face at y = 1, looking to + y."""
    for pts, closed in _glyph(c, fine):
        a, b = _stroke(pts, closed, W)
        n = len(a)
        V = np.array([(-x, y, z) for y in (0.0, 1.0) for row in (a, b) for x, z in row])
        F = []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            F.append([2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i])     # the face
            F += [[i, j, 2 * n + j, 2 * n + i], [n + j, n + i, 3 * n + i, 3 * n + j]]
        if not closed:
            F += [[0, 2 * n, 3 * n, n], [n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1]]
        s.add(V, F, mat)


for _c in "0123456789-":
    @part(f"digit_{_c}", 16.0, 60.0, 9.0)
    def _digit(s, close, c=_c):
        digit(s, c, close > 1, "print")


# ---------------------------------------------------------------------------------------------------- on posts

@part("clamp_beam", 30.0, 90.0, 12.0)
def _clamp_beam(s, close):
    """How a hanging bar holds on to a beam: a plate below the flange, two bent bolts over it. The flange's underside at z = 0, the beam
    along y, the bar along x under it."""
    s.add(*_box(-0.105, 0.105, -0.045, 0.045, -0.012, 0.0, 0.002 if close > 1 else 0.0), "steel")
    for y in (-0.030, 0.030):
        for q in (-1, 1):
            s.add(*_wire([(q * 0.092, y, -0.075), (q * 0.092, y, 0.030), (q * 0.060, y, 0.030)], 0.007, 10 if close > 1 else 5), "steel")
            if close:
                _nut(s, (q * 0.092, y, -0.060), 0.019, 0.026, (0, 0, -1)) if close > 1 else None
    s.add(*_box(-0.105, 0.105, -0.045, 0.045, -0.070, -0.060), "steel")


@part("splice", 35.0, 160.0, 14.0)
def _splice(s, close):
    """Where two lengths of a beam are bolted together: plates over the flanges and the web; the beam's middle at 0, along y, HE 160."""
    for q in (-1, 1):
        s.add(*_box(-0.075, 0.075, -0.18, 0.18, *sorted((q * 0.080, q * 0.090))), "finish")
        s.add(*_box(*sorted((q * 0.004, q * 0.012)), -0.13, 0.13, -0.048, 0.048), "finish")
        if close:
            for x in (-0.050, 0.050):
                for y in (-0.14, -0.06, 0.06, 0.14):
                    if close > 1:
                        _nut(s, (x, y, q * 0.090), 0.024, 0.026 if q > 0 else 0.014, (0, 0, q))
                    else:
                        s.add(*_wire([(x, y, q * 0.088), (x, y, q * 0.106)], 0.014, 6), "steel")


@part("lattice_seat", 60.0, 900.0)
def _lattice_seat(s, close):
    """Where a lattice beam (0.60 high, 0.45 wide) meets its post: four corner plates and the angles that hold it. The post's middle at 0,
    the beam to + y, its middle at z = 0."""
    for q in (-1, 1):
        x = q * 0.140
        for z, up in ((-0.30, -1), (0.30, 1)):
            _gusset(s, (x, 0.02, z), (0, 0.40, 0), (0, 0, up * 0.34), 0.010)
            s.add(*_box(*sorted((x + q * 0.001, x + q * 0.060)), 0.021, 0.45, *sorted((z - up * 0.001, z + up * 0.008))), "finish")
            if close > 1:
                for y in (0.07, 0.15, 0.23, 0.31):
                    _rivet(s, (x + q * 0.005, y, z + up * 0.04), (q, 0, 0))
                for v in (0.11, 0.19, 0.27):
                    _rivet(s, (x + q * 0.005, 0.055, z + up * v), (q, 0, 0))
        s.add(*_box(*sorted((x - q * 0.001, x + q * 0.008)), -0.10, 0.12, -0.33, 0.33), "finish")


@part("band", 35.0, 160.0, 12.0)
def _band(s, close):
    """Two steel half rings bolted round a post of 0.15 m radius (made wider or narrower with it), the post along z, their bolts at ± x."""
    n = (12, 24, 48)[close]
    _spun(s, [(0.150, -0.034), (0.157, -0.034), (0.157, 0.034), (0.150, 0.034)], n, "steel", False)
    for q in (-1, 1):
        for v in (-0.016, 0.006):
            s.add(*_box(*sorted((q * 0.150, q * 0.205)), v, v + 0.010, -0.033, 0.033, 0.004 if close > 1 else 0.0), "steel")
        if close:
            _nut(s, (q * 0.183, 0.016, 0.0), 0.019, 0.030, (0, 1, 0)) if close > 1 else None


@part("post_door", 35.0, 140.0, 12.0)
def _post_door(s, close):
    """The little door low in a tram's post, facing +y; the post's middle at 0 (0.09 m radius), the door's middle at z = 0."""
    t = np.linspace(-0.62, 0.62, 9)
    for r, w, h, mat in ((0.0925, 1.0, 0.205, "finish"), (0.0945, 0.88, 0.190, "finish")):
        rows = [[(r * math.sin(w * a), r * math.cos(w * a), z) for a in t] + [(0.080 * math.sin(w * a), 0.080 * math.cos(w * a), z) for a in t[::-1]] for z in (-h, h)]
        s.add(*_fix(_loft(rows)), mat)
    if close > 1:
        for z in (-0.13, 0.13):
            _nut(s, (0.0, 0.0940, z), 0.013, 0.008, (0, 1, 0))


@part("foot_tram", 45.0, 400.0)
def _foot_tram(s, close):
    """A tram post's foot in the street: a round plate with four bolts and ribs, its underside at z = 0, on a block out of sight."""
    n = (10, 24, 48)[close]
    _spun(s, [(0.24, -0.70), (0.24, 0.0)], n, "concrete", False)
    _spun(s, [(0.185, -0.005), (0.185, 0.022)], n, "finish", False)
    if close:
        for i in range(4):
            t = math.pi * (0.25 + 0.5 * i)
            c, d = math.cos(t), math.sin(t)
            _nut(s, (0.148 * c, 0.148 * d, 0.022), 0.030, 0.048) if close > 1 else _bolt(s, (0.148 * c, 0.148 * d, 0.022), 0.03, 0.022, 0.045)
            t += math.pi / 4
            _gusset(s, (0.088 * math.cos(t), 0.088 * math.sin(t), 0.022), (0.075 * math.cos(t), 0.075 * math.sin(t), 0), (0, 0, 0.11), 0.008)


@part("post_collar", 35.0, 140.0, 12.0)
def _post_collar(s, close):
    """The ring over the step where a tram's post gets thinner; the post along z, 0.09 m radius."""
    _spun(s, [(0.092, -0.030), (0.097, -0.022), (0.097, 0.006), (0.078, 0.022)], (12, 24, 48)[close], "finish", True)


@part("bird_guard", 20.0, 55.0, 10.0)
def _bird_guard(s, close):
    """A comb of stiff wires on a post's bracket, so that no bird lands where it would touch the live tube; 0.30 m along x, from z = 0 up."""
    s.add(*_box(-0.15, 0.15, -0.012, 0.012, 0.0, 0.010), "steel")
    for i in range(12 if close else 5):
        x = -0.14 + 0.28 * i / (11 if close else 4)
        for q in ((-1, 1) if close > 1 else (1 if i % 2 else -1,)):
            s.add(*_wire([(x, 0.0, 0.008), (x + 0.05 * (x / 0.14), q * 0.045, 0.165)], 0.0018, 5), "steel")


@part("weight_guard", 45.0, 260.0)
def _weight_guard(s, close):
    """The cage round the lowest part of the weights where people come: 0.56 wide, 0.50 deep, 1.30 high, open towards the post (- x)."""
    x0, x1, w, h = -0.23, 0.25, 0.28, 1.30
    r = 0.010
    k = 8 if close > 1 else 5
    for z in (0.0, h):
        s.add(*_wire([(x0, -w, z), (x1, -w, z), (x1, w, z), (x0, w, z)], r, k), "finish")
    n = 9 if close else 4
    for i in range(n + 1):
        y = -w + 2 * w * i / n
        s.add(*_wire([(x1, y, 0.0), (x1, y, h)], 0.0045 if 0 < i < n else r, k), "finish")
    for q in (-w, w):
        for i in range(n if close else 3):
            x = x0 + (x1 - x0) * i / (n if close else 3)
            s.add(*_wire([(x, q, 0.0), (x, q, h)], 0.0045 if i else r, k), "finish")
    if close > 1:                                                      # a small warning sign tied to the bars
        s.add(*_box(x1 + 0.010, x1 + 0.013, -0.10, 0.10, 0.85, 1.05), "yellow")
        s.add(*_box(x1 + 0.013, x1 + 0.0142, -0.012, 0.012, 0.92, 1.03), "black")
        s.add(*_box(x1 + 0.013, x1 + 0.0142, -0.012, 0.012, 0.875, 0.90), "black")


@part("rod_guide", 25.0, 90.0, 10.0)
def _rod_guide(s, close):
    """What a switch's rod slides through on its way down: an arm from the post (- x, 0.05 long) with an eye; the rod along z at 0."""
    s.add(*_box(-0.060, -0.018, -0.012, 0.012, -0.004, 0.004), "steel")
    if close:
        _spun(s, [(0.018, -0.012), (0.024, -0.012), (0.024, 0.012), (0.018, 0.012)], 20 if close > 1 else 10, "steel", False)
    if close > 1:
        _nut(s, (-0.045, 0.0, 0.004), 0.013, 0.014)


@part("rod_insulated", 25.0, 120.0, 10.0)
def _rod_insulated(s, close):
    """The piece of a switch's rod that carries no current, 0.45 m along z from 0 on, with a metal socket at both ends."""
    _spun(s, [(0.019, 0.05), (0.019, 0.40)], (6, 14, 24)[close], "red", True)
    for a, b in ((0.0, 0.07), (0.38, 0.45)):
        _spun(s, [(0.023, a), (0.023, b)], (6, 14, 24)[close], "steel", False)


# ---------------------------------------------------------------------------------------------------- on tubes and wires

@part("tube_cap", 16.0, 45.0, 8.0)
def _tube_cap(s, close):
    """The cap on a tube's end, for a tube of 1 m radius (squeezed to it), the tube's end at z = 0, along + z."""
    n = 24 if close > 1 else 10
    _spun(s, [(1.0, -1.2), (1.14, -1.2), (1.14, 0.06), (0.80, 0.30)], n, "black", [True] * n * 2 + [False] * (n + 2) if close > 1 else False)


@part("clip_low", 10.0, 24.0, 6.0)
def _clip_low(s, close):
    """The clip that ties a dropper to the contact wire; the wire along x at z = 0, the dropper up."""
    for q in (-1, 1):
        s.add(*_box(-0.015, 0.015, *sorted((q * 0.003, q * 0.009)), 0.0, 0.026, 0.002 if close > 1 else 0.0), "copper")
    s.add(*_wire([(0.0, 0.0, 0.012), (0.0, 0.0, 0.055)], 0.0042, 8 if close else 5), "copper")
    if close > 1:
        _nut(s, (0.0, 0.009, 0.016), 0.010, 0.013, (0, 1, 0))


@part("clip_high", 10.0, 24.0, 6.0)
def _clip_high(s, close):
    """The clip on the carrying wire a dropper hangs in; the wire along x at z = 0, the dropper down."""
    s.add(*_box(-0.014, 0.014, -0.011, 0.011, -0.013, 0.011, 0.004 if close > 1 else 0.0), "copper")
    s.add(*_wire([(0.0, 0.0, -0.008), (0.0, 0.0, -0.050)], 0.0042, 8 if close else 5), "copper")
    if close > 1:
        _nut(s, (0.0, 0.0, 0.011), 0.011, 0.014)


@part("wire_grip", 18.0, 60.0, 9.0)
def _wire_grip(s, close):
    """The wedge clamp a wire's end sits in, 0.16 m along z, thin towards the wire (+ z)."""
    n = (6, 12, 24)[close]
    _spun(s, [(0.012, -0.03), (0.022, -0.01), (0.024, 0.06), (0.012, 0.14)], n, "steel", True)
    if close > 1:
        _nut(s, (0.020, 0.0, 0.02), 0.014, 0.018, (1, 0, 0))


@part("turnbuckle", 25.0, 90.0, 10.0)
def _turnbuckle(s, close):
    """What a stay is pulled tight with: two threaded eyes in a long open frame, 0.52 m along z from 0 on."""
    n = 14 if close > 1 else 6
    for q in (-1, 1):
        s.add(*_wire([(q * 0.019, 0.0, 0.10), (q * 0.022, 0.0, 0.14), (q * 0.022, 0.0, 0.38), (q * 0.019, 0.0, 0.42)], 0.008, n), "steel")
    for z in (0.09, 0.40):
        _spun(s, [(0.026, z), (0.026, z + 0.035)], n, "steel", False)
    for a, b in ((0.0, 0.20), (0.32, 0.52)):
        s.add(*_wire([(0, 0, a), (0, 0, b)], 0.010, n), "steel")


@part("bond", 12.0, 45.0, 7.0)
def _bond(s, close):
    """Where the earth cable is bolted to the rail's web; the web's face at y = 0, the cable to + y, its middle at z = 0."""
    s.add(*_box(-0.022, 0.022, 0.0, 0.006, -0.022, 0.022, 0.002 if close > 1 else 0.0), "copper")
    s.add(*_wire([(0.0, 0.006, 0.0), (0.0, 0.034, 0.0)], 0.010, 6), "steel")
    if close > 1:
        _nut(s, (0.0, 0.006, 0.0), 0.022, 0.030, (0, 1, 0))
        _weld(s, [(0.022, 0.008, 0.0), (0.050, 0.012, -0.012)], 0.010, "black")


@part("strap", 20.0, 60.0, 9.0)
def _strap(s, close):
    """Two steel strips round an H post that hold a sign on; the post's middle at 0."""
    w = 0.128
    for z in (-0.050, 0.050):
        for a, b in (((-w, 0.1210), (w, 0.1210)), ((w, 0.1210), (w, -0.1215)), ((-w, 0.1210), (-w, -0.1215)), ((-w, -0.1215), (w, -0.1215))):
            _bar(s, (*a, z), (*b, z), 0.0014, 0.013, "steel", up=(0, 0, 1))
        if close > 1:
            _nut(s, (w, -0.10, z), 0.012, 0.016, (1, 0, 0))


@part("post_fork", 35.0, 220.0, 12.0)
def _post_fork(s, close):
    """What an arm turns on at a round post, on its band (``band``); the band's face at y = 0, the arm to + y."""
    s.add(*_box(-0.075, 0.075, -0.040, 0.010, -0.045, 0.045, 0.004 if close > 1 else 0.0), "steel")
    for z in (-0.036, 0.024):
        s.add(*_box(-0.026, 0.026, 0.008, 0.061, z, z + 0.012, 0.004 if close > 1 else 0.0), "steel")
    if close:
        s.add(*_wire([(0, 0.039, -0.052), (0, 0.039, 0.052)], 0.010, 12 if close > 1 else 6), "steel")
    if close > 1:
        _nut(s, (0, 0.039, 0.040), 0.026, 0.030)
        for x in (-0.055, 0.055):
            _nut(s, (x, 0.010, 0.0), 0.019, 0.026, (0, 1, 0))
