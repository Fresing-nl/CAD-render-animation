"""The things beside a track as shapes (task 0904f2): signals, boards, beacons, cabinets, troughs, fences, noise walls and what stands on a
platform. No Blender. More parts for ``rail_beside_shapes.PARTS``; how to add one: its first lines.

**What has a face looks to its own + y** – signals, boards, cabinets' doors, a shelter's open side –, ``z`` up, so somebody in front of it sees + x
on the left. What goes along a track lies along ``x`` from 0 on. Heights: from the ground or from what it stands on, unless said."""

from __future__ import annotations

import math

import numpy as np

from .rail_beside_shapes import _bar, _fix, _nut, _rod, _spun, part
from .rail_shapes import _box, _loft, _wire

VERSION = 2

# ---------------------------------------------------------------------------------------------------- outlines of boards


def _round(w, h, r, n):
    """A board's outline (x, z), ``w`` wide, ``h`` high, its corners ``r`` round."""
    out = []
    for cx, cz, a in ((w / 2 - r, h / 2 - r, 0.0), (-w / 2 + r, h / 2 - r, 90.0), (-w / 2 + r, -h / 2 + r, 180.0), (w / 2 - r, -h / 2 + r, 270.0)):
        out += [(cx + r * math.cos(math.radians(a + t)), cz + r * math.sin(math.radians(a + t))) for t in np.linspace(0.0, 90.0, n)]
    return out


def _plate(s, outline, y0, y1, mat, at=(0.0, 0.0)):
    s.add(*_fix(_loft([[(x + at[0], y, z + at[1]) for x, z in outline] for y in (y0, y1)])), mat)


# ---------------------------------------------------------------------------------------------------- signals

def _head(s, close, w, h, r, rim, box=None):
    """A signal's board, its middle at 0, its face at y = 0: black, with a white edge ``rim`` wide; the case behind it."""
    n = (2, 4, 9)[close] if r < 0.2 else (4, 9, 16)[close]             # (a round one asks for more)
    if rim:
        _plate(s, _round(w, h, r, n), -0.006, 0.0, "white")
        _plate(s, _round(w - 2 * rim, h - 2 * rim, max(r - rim, 0.01), n), -0.004, 0.0025, "black")
    else:
        _plate(s, _round(w, h, r, n), -0.006, 0.0025, "black")
    bw, bh = box or (0.62 * w, 0.90 * h)
    s.add(*_box(-bw / 2, bw / 2, -0.21, -0.006, -bh / 2, bh / 2, 0.012 if close else 0.0), "black")
    if close:                                                          # what holds it to the post behind
        for z in (-0.30 * bh, 0.30 * bh):
            s.add(*_box(-0.05, 0.05, -0.30, -0.20, z - 0.025, z + 0.025), "finish")
    if close > 1:
        for x in (-bw / 2 - 0.004, bw / 2 + 0.004):
            for z in (-0.32 * bh, 0.0, 0.32 * bh):
                s.add(*_wire([(x, -0.17, z - 0.03), (x, -0.17, z + 0.03)], 0.008, 8), "steel")
        for z in (-0.40 * bh, 0.40 * bh):
            for x in (-0.42 * w, 0.42 * w):
                _nut(s, (x, 0.0025, z), 0.010, 0.006, (0, 1, 0))
        s.add(*_wire([(0.10, -0.10, -bh / 2), (0.10, -0.12, -bh / 2 - 0.10), (0.04, -0.24, -bh / 2 - 0.20), (0.02, -0.27, -bh / 2 - 0.45)], 0.014, 10, 2), "black", True)


for _n, _a in (("head_rim", (0.56, 1.42, 0.10, 0.035)), ("head_square", (0.80, 1.06, 0.03, 0.0)), ("head_wide", (0.74, 1.50, 0.12, 0.045)),
               ("head_oval", (0.60, 1.32, 0.299, 0.030)), ("head_stack", (0.42, 1.52, 0.02, 0.0))):
    @part(_n, 70.0, 6000.0)
    def _head_part(s, close, a=_a):
        """A main signal's board with its case."""
        _head(s, close, *a)


@part("head_disc", 70.0, 6000.0)
def _head_disc(s, close):
    """A single round disc for one lamp."""
    _head(s, close, 0.56, 0.56, 0.279, 0.0, (0.26, 0.26))


@part("low_box", 40.0, 900.0)
def _low_box(s, close):
    """The small signal on the ground: a black box with sloping shoulders, its lamps' middle at 0, its face at y = 0; on two short legs."""
    n = (2, 3, 7)[close]
    out = [(-0.21, -0.20), (0.21, -0.20), (0.21, 0.08), *[(0.21 - 0.13 + 0.13 * math.cos(t), 0.10 + 0.13 * math.sin(t)) for t in np.linspace(0.0, 0.5 * math.pi, n)],
           *[(-0.21 + 0.13 - 0.13 * math.sin(t), 0.10 + 0.13 * math.cos(t)) for t in np.linspace(0.0, 0.5 * math.pi, n)], (-0.21, 0.08)]
    _plate(s, out, -0.24, 0.0, "black")
    if close:
        _plate(s, [(x * 1.05, z * 1.05 + 0.002) for x, z in out], -0.250, -0.236, "black")
    for x in (-0.12, 0.12):
        s.add(*_box(x - 0.02, x + 0.02, -0.16, -0.12, -0.60, -0.20), "finish")
    s.add(*_box(-0.22, 0.22, -0.30, 0.02, -1.10, -0.54, 0.02 if close else 0.0), "concrete")
    if close > 1:
        for x in (-0.12, 0.12):
            s.add(*_box(x - 0.06, x + 0.06, -0.20, -0.08, -0.54, -0.53), "finish")
            for q in (-0.045, 0.045):
                _nut(s, (x + q, -0.14, -0.53), 0.016, 0.022)


@part("lens", 70.0, 1500.0, 22.0)
def _lens(s, close):
    """A lamp's dark glass with its ring and the hood over it, for a glass of 1 m (squeezed to its own); the board's face at y = 0."""
    n = (8, 16, 36)[close]
    t = np.linspace(0, 2 * math.pi, n + 1)[:-1]

    def ring(r, y):
        return [(r * math.cos(a), y, r * math.sin(a)) for a in t]
    s.add(*_fix(_loft([ring(0.50, 0.0), ring(0.50, 0.035), ring(0.30, 0.10 if close > 1 else 0.05)])), "glass" if close > 1 else "black", close > 1)
    if close:
        V, F = _loft([ring(0.50, 0.0), ring(0.62, 0.0), ring(0.62, 0.12), ring(0.50, 0.12), ring(0.50, 0.0)], caps=False)
        s.add(*_fix((V, F)), "black")
    a = np.linspace(math.radians(-18), math.radians(198), (6, 12, 26)[close])        # the hood: long above, short at its sides

    def deep(q):
        return 0.10 + 1.15 * max(0.0, math.sin(q)) ** 0.7 if math.sin(q) > 0 else 0.10
    rows = [[(r * math.cos(q), y if y == 0.0 else deep(q), r * math.sin(q)) for q in a] for r, y in ((0.60, 0.0), (0.60, 1.0), (0.64, 1.0), (0.64, 0.0))]
    V = np.array(rows).reshape(-1, 3)
    k, F = len(a), []
    for i in range(3):
        F += [[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for j in range(k - 1)]
    s.add(*_fix((V, F)), "black")


@part("lamp_disc", 60.0, 100000.0)
def _lamp_disc(s, close):
    """What shines: a disc of 1 m, facing + y, a little domed so that it is seen from the side too."""
    n = (10, 16, 24)[close]
    t = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    s.add(*_fix(_loft([[(r * math.cos(a), y, r * math.sin(a)) for a in t] for r, y in ((0.49, 0.0), (0.49, 0.06), (0.30, 0.13))])), "lamp", True)


@part("ladder", 40.0, 700.0)
def _ladder(s, close):
    """One metre of ladder behind a post, its rungs along x; the post's middle at 0, the ladder 0.30 behind it (- y)."""
    k = (4, 6, 10)[close]
    for x in (-0.17, 0.17):
        s.add(*_wire([(x, -0.30, 0.0), (x, -0.30, 1.0)], 0.014, k), "finish")
    for i in range(4 if close else 2):
        z = 0.125 + (0.25 if close else 0.5) * i
        _rod(s, (-0.17, -0.30, z), (0.17, -0.30, z), 0.009, k, "finish")
    if close:
        for x in (-0.17, 0.17):
            _bar(s, (x, -0.30, 0.5), (0.35 * x, -0.02, 0.5), 0.030, 0.005, "finish")


@part("sig_stage", 50.0, 1500.0)
def _sig_stage(s, close):
    """The small stage behind a signal's head to change its lamps from: a grating and a rail round it; the post's middle at 0, the floor at z = 0."""
    k = (4, 6, 8)[close]
    for x in (-0.40, 0.40):
        _bar(s, (x, -0.95, -0.03), (x, 0.0, -0.03), 0.008, 0.06, "finish")
    _bar(s, (-0.396, -0.95, -0.031), (0.396, -0.95, -0.031), 0.008, 0.06, "finish")
    if close:
        for i in range(27 if close > 1 else 9):
            y = -0.93 + 0.90 * i / (26 if close > 1 else 8)
            _bar(s, (-0.40, y, -0.012), (0.40, y, -0.012), 0.003 if close > 1 else 0.012, 0.024, "finish")
        if close > 1:
            for x in np.linspace(-0.30, 0.30, 7):
                _rod(s, (x, -0.95, -0.003), (x, 0.0, -0.003), 0.003, 5, "finish")
    else:
        s.add(*_box(-0.396, 0.396, -0.946, 0.0, -0.02, -0.002), "finish")
    for z in (0.50, 1.0):
        s.add(*_wire([(-0.40, -0.06, z), (-0.40, -0.95, z), (0.40, -0.95, z), (0.40, -0.06, z)], 0.015, k), "finish")
    for x, y in ((-0.40, -0.95), (0.40, -0.95), (-0.40, -0.06), (0.40, -0.06)):
        _rod(s, (x, y, -0.03), (x, y, 1.0), 0.015, k, "finish")
    for x in (-0.40, 0.40):
        _bar(s, (x, -0.80, -0.05), (0.1 * x, -0.03, -0.60), 0.030, 0.006, "finish")


@part("sig_foot", 40.0, 500.0)
def _sig_foot(s, close):
    """A light post's foot: a plate with four bolts on a small block, its top at z = 0."""
    s.add(*_box(-0.24, 0.24, -0.24, 0.24, -0.90, 0.0, 0.02 if close else 0.0), "concrete")
    s.add(*_box(-0.15, 0.15, -0.15, 0.15, 0.0, 0.018, 0.002 if close > 1 else 0.0), "finish")
    if close:
        for x in (-0.11, 0.11):
            for y in (-0.11, 0.11):
                _nut(s, (x, y, 0.018), 0.027, 0.050) if close > 1 else s.add(*_box(x - 0.014, x + 0.014, y - 0.014, y + 0.014, 0.018, 0.045), "steel")


@part("mast_board", 45.0, 700.0)
def _mast_board(s, close):
    """The tall white-red-white plate on a signal's post: what a driver may do when it stays dark. Its middle at 0, facing + y."""
    for z0, z1, m in ((-0.42, -0.14, "white"), (-0.14, 0.14, "red"), (0.14, 0.42, "white")):
        s.add(*_box(-0.10, 0.10, 0.075, 0.079, z0, z1), m)


@part("digit_box", 60.0, 2500.0)
def _digit_box(s, close):
    """The square case for a lit number under a signal's head, 0.52 wide; its middle at 0, its face at y = 0."""
    _head(s, close, 0.52, 0.56, 0.02, 0.0, (0.46, 0.50))


# ---------------------------------------------------------------------------------------------------- boards

def _clips(s, close, w):
    if close > 1:
        for z in (-0.12, 0.12):
            s.add(*_box(-0.40 * w, 0.40 * w, -0.020, -0.004, z - 0.015, z + 0.015), "alu")
            _spun(s, [(0.034, z - 0.014), (0.034, z + 0.014)], 16, "steel", False, at=(0.0, -0.050, 0.0))


@part("board_square", 45.0, 900.0)
def _board_square(s, close):
    """A square board of 0.50 in the colour of its place with a black edge, facing + y, its face at y = 0; the post behind it at y = -0.05."""
    n = (1, 3, 6)[close]
    if close:
        _plate(s, _round(0.50, 0.50, 0.03, n), -0.003, 0.0, "black")
        _plate(s, _round(0.47, 0.47, 0.02, n), -0.001, 0.0012, "print")
        _plate(s, _round(0.498, 0.498, 0.03, n), -0.0045, -0.0028, "alu")
    else:
        s.add(*_box(-0.25, 0.25, -0.004, 0.0, -0.25, 0.25), "print")
    _clips(s, close, 0.5)


@part("board_round", 45.0, 900.0)
def _board_round(s, close):
    """A round board of 0.60 with a red ring."""
    n = (4, 6, 14)[close]
    _plate(s, _round(0.60, 0.60, 0.299, n), -0.004, 0.0, "red")
    _plate(s, _round(0.46, 0.46, 0.229, n), -0.002, 0.0014, "print")
    _clips(s, close, 0.5)


@part("board_km", 35.0, 400.0)
def _board_km(s, close):
    """A kilometre board, 0.30 x 0.42, white with a line across; its face at y = 0, its middle at 0."""
    n = (1, 3, 6)[close]
    _plate(s, _round(0.30, 0.42, 0.02 if close else 0.001, max(n, 2)), -0.004, 0.0, "white")
    if close:
        s.add(*_box(-0.11, 0.11, -0.001, 0.0011, -0.0225, -0.0175), "black")
    _clips(s, close, 0.3)


@part("board_end", 60.0, 900.0)
def _board_end(s, close):
    """The red board behind a buffer stop, 0.60 x 0.34 with a white edge, facing + y; its lamp sits in the middle (``lens``)."""
    _plate(s, _round(0.60, 0.34, 0.03, (2, 4, 7)[close]), -0.005, 0.0, "white")
    _plate(s, _round(0.53, 0.27, 0.02, (2, 4, 7)[close]), -0.002, 0.0016, "red")
    s.add(*_box(-0.09, 0.09, -0.14, -0.005, -0.09, 0.09, 0.01 if close else 0.0), "black")
    _clips(s, close, 0.5)


# ---------------------------------------------------------------------------------------------------- on and beside the track

@part("balise", 35.0, 350.0)
def _balise(s, close):
    """A yellow box on a sleeper between the rails, 0.40 along the track (x), 0.50 across, 0.07 high, on z = 0."""
    b = (0.0, 0.012, 0.018)[close]
    s.add(*_box(-0.20, 0.20, -0.25, 0.25, 0.028, 0.092, b), "yellow")
    s.add(*_box(-0.05, 0.05, -0.31, 0.31, 0.0, 0.028), "steel")
    if close:
        for y in (-0.285, 0.285):
            _nut(s, (0.0, y, 0.028), 0.020, 0.030) if close > 1 else s.add(*_box(-0.012, 0.012, y - 0.012, y + 0.012, 0.028, 0.045), "steel")
    if close > 1:
        s.add(*_box(-0.09, 0.09, -0.055, 0.055, 0.0915, 0.0935), "alu")
        for x in (-0.16, 0.16):
            for y in (-0.21, 0.21):
                s.add(*_wire([(x, y, 0.090), (x, y, 0.0945)], 0.011, 10), "black")
        for y in (-0.10, 0.10):
            s.add(*_box(-0.19, 0.19, y - 0.004, y + 0.004, 0.0905, 0.0945), "yellow")


@part("cabinet", 50.0, 900.0)
def _cabinet(s, close):
    """A steel box 1.10 wide, 0.50 deep, 1.45 high on a concrete foot, its two doors to + y; the ground at z = 0."""
    s.add(*_box(-0.58, 0.58, -0.28, 0.28, -0.60, 0.10, 0.015 if close else 0.0), "concrete")
    s.add(*_box(-0.55, 0.55, -0.25, 0.25, 0.10, 1.48, 0.008 if close else 0.0), "finish")
    s.add(*_fix(_loft([[(x, -0.30, 1.48), (x, 0.30, 1.48), (x, 0.30, 1.51), (x, 0.0, 1.56), (x, -0.30, 1.51)] for x in (-0.60, 0.60)])), "finish")
    if not close:
        return
    for a, b in ((-0.535, -0.004), (0.004, 0.535)):
        s.add(*_box(a, b, 0.24, 0.268, 0.14, 1.45, 0.0), "finish")
        for z in (0.24, 1.22):                                          # slits for the air
            for i in range(5):
                s.add(*_box(a + 0.12, b - 0.12, 0.266, 0.274, z + 0.028 * i, z + 0.028 * i + 0.012), "finish")
    s.add(*_box(0.020, 0.050, 0.268, 0.300, 0.72, 0.90, 0.006), "black")
    _warnplate(s, close, 0.30, 1.05, 0.268)
    if close > 1:
        for x in (-0.54, 0.54):
            for z in (0.30, 0.80, 1.30):
                s.add(*_wire([(x, 0.262, z - 0.04), (x, 0.262, z + 0.04)], 0.010, 10), "steel")
        for x in (-0.50, 0.50):
            for y in (-0.20, 0.20):
                s.add(*_wire([(x, y, 1.50), (x, y, 1.575)], 0.010, 8), "steel")
        s.add(*_box(-0.40, -0.18, 0.268, 0.2705, 1.03, 1.10), "white")


def _warnplate(s, close, x, z, y, r=0.075):
    for q, d, m in ((r, 0.0025, "black"), (0.78 * r, 0.0036, "yellow")):
        s.add(*_fix(_loft([[(x + q * math.sin(t), yy, z + q * math.cos(t)) for t in (0.0, -2 * math.pi / 3, 2 * math.pi / 3)] for yy in (y - 0.002, y + d)])), m)
    if close > 1:
        bolt = [(0.10, 0.52), (-0.22, -0.04), (0.01, -0.02), (-0.08, -0.45), (0.22, 0.12), (0.02, 0.10)]
        s.add(*_fix(_loft([[(x + 0.75 * r * a, yy, z + 0.75 * r * b) for a, b in bolt] for yy in (y + 0.003, y + 0.0046)])), "black")


@part("house", 80.0, 100000.0, 25.0)
def _house(s, close):
    """A small concrete house for switchgear, 3.4 wide, 2.5 deep, 2.8 high; its steel door to + y, the ground at z = 0."""
    s.add(*_box(-1.75, 1.75, -1.30, 1.30, -0.80, 0.16, 0.02 if close else 0.0), "concrete")
    s.add(*_box(-1.70, 1.70, -1.25, 1.25, 0.16, 2.70, 0.02 if close else 0.0), "concrete")
    s.add(*_box(-1.86, 1.86, -1.41, 1.41, 2.70, 2.86, 0.02 if close else 0.0), "concrete")
    s.add(*_box(-1.30, -0.30, 1.23, 1.272, 0.20, 2.32), "finish")
    s.add(*_box(0.20, 1.30, 1.23, 1.268, 1.55, 2.15), "finish")
    if not close:
        return
    for x in (-0.57, 0.57):                                            # where the wall's pieces meet
        s.add(*_box(x - 0.006, x + 0.006, -1.254, -1.249, 0.16, 2.70), "black")
    for a, b, c, d in ((-1.36, -1.30, 0.16, 2.32), (-0.30, -0.24, 0.16, 2.32), (-1.36, -0.24, 2.32, 2.38)):
        s.add(*_box(a, b, 1.23, 1.285, c, d), "finish")
    for i in range(11 if close > 1 else 6):
        z = 1.58 + i * (0.052 if close > 1 else 0.095)
        s.add(*_fix(_loft([[(x, 1.266, z), (x, 1.300, z), (x, 1.300, z + 0.006), (x, 1.266, z + 0.042)] for x in (0.23, 1.27)])), "finish")
    for i in range(6 if close > 1 else 4):
        z = 0.42 + i * (0.045 if close > 1 else 0.07)
        s.add(*_fix(_loft([[(x, 1.270, z), (x, 1.284, z), (x, 1.270, z + 0.03)] for x in (-1.10, -0.50)])), "finish")
    _warnplate(s, close, -0.80, 1.72, 1.272, 0.11)
    s.add(*_box(-0.42, -0.37, 1.272, 1.325, 1.06, 1.24, 0.008), "black")
    s.add(*_box(-0.95, -0.65, 1.25, 1.36, 2.45, 2.57, 0.02), "white")
    s.add(*_box(-1.50, -0.10, 1.30, 2.05, -0.60, 0.10, 0.02), "concrete")
    if close > 1:
        for z in (0.50, 1.26, 2.05):
            s.add(*_wire([(-1.295, 1.280, z - 0.06), (-1.295, 1.280, z + 0.06)], 0.012, 10), "steel")
        for x in (-1.70, 1.70):                                        # lifting eyes, a down pipe
            s.add(*_wire([(0.96 * x, -1.0, 2.86), (0.96 * x, -1.0, 2.93), (0.96 * x, -0.94, 2.93), (0.96 * x, -0.94, 2.86)], 0.008, 8), "steel")
        s.add(*_wire([(1.62, 1.30, 2.70), (1.62, 1.30, 0.30), (1.62, 1.42, 0.18)], 0.035, 14), "finish", True)


@part("trough", 40.0, 600.0)
def _trough(s, close):
    """2 m of a concrete gutter with four loose lids, 0.34 wide, along x round 0; its lids' tops at z = 0.05, the ground at z = 0."""
    if close:
        s.add(*_box(-1.0, 1.0, -0.170, -0.125, -0.24, 0.0), "concrete")
        s.add(*_box(-1.0, 1.0, 0.125, 0.170, -0.24, 0.0), "concrete")
        rng = np.random.default_rng(35)
        for i in range(4):
            x = -1.0 + 0.5 * i
            dy, dz, t = rng.normal(size=3) * (0.004, 0.0025, 0.006)
            V, F = _box(x + 0.004, x + 0.496, -0.172, 0.172, dz, 0.05 + dz, 0.006 if close > 1 else 0.003)
            c, d = math.cos(t), math.sin(t)
            V = (V - (x + 0.25, 0, 0)) @ np.array([[c, d, 0], [-d, c, 0], [0, 0, 1]]) + (x + 0.25, dy, 0)
            s.add(V, F, "concrete")
            if close > 1:                                              # the grip to lift it by
                s.add(*_box(x + 0.21, x + 0.29, dy - 0.012, dy + 0.012, 0.049 + dz, 0.0508 + dz), "black")
    else:
        s.add(*_box(-1.0, 1.0, -0.172, 0.172, -0.24, 0.05), "concrete")


# ---------------------------------------------------------------------------------------------------- fences (a panel along x from 0, a post at x = 0)

@part("fence_mesh", 26.0, 700.0, 9.0)
def _fence_mesh(s, close):
    """2.50 x 1 m (stretched to its height) of welded steel mesh; from further away a grey veil."""
    if not close:
        s.add([(0, 0, 0.03), (2.5, 0, 0.03), (2.5, 0, 1), (0, 0, 1)], [[0, 1, 2, 3]], "mesh")
        return
    k = 6 if close > 1 else 3
    for i in range(51):
        _rod(s, (0.05 * i, 0.0, 0.03), (0.05 * i, 0.0, 1.0), 0.0028, k, "finish")
    for i in range(10):
        z = 0.05 + 0.105 * i
        for y in ((-0.0055, 0.0055) if close > 1 else (0.0055,)):
            _bar(s, (0.0, y, z), (2.5, y, z), 0.006, 0.0035, "finish")


@part("fence_post", 40.0, 700.0)
def _fence_post(s, close):
    """A box post 0.06 x 0.04, 1 m high, in the ground below z = 0, with a cap."""
    s.add(*_box(-0.020, 0.020, -0.030, 0.030, -0.25, 1.0), "finish")
    if close:
        s.add(*_box(-0.022, 0.022, -0.032, 0.032, 0.998, 1.004), "black")


@part("fence_pales", 45.0, 900.0)
def _fence_pales(s, close):
    """2.75 x 1 m (stretched) of upright pales on two rails, each with a cut point."""
    for z in (0.16, 0.84):
        _bar(s, (0.0, 0.020, z), (2.75, 0.020, z), 0.045, 0.030, "finish")
    n = 17 if close else 9
    for i in range(n):
        x = (i + 0.5) * 2.75 / n
        w = 0.034 if close else 0.040
        if close:                                                      # bent like a W, three points on top
            p = [(-w, 0.0), (-0.45 * w, -0.012), (0.0, -0.003), (0.45 * w, -0.012), (w, 0.0)]
            q = [(a, b - 0.003) for a, b in p]
            top = [0.94, 0.985, 0.955, 0.985, 0.94]
            V = [(x + a, b, z) for z in (0.02,) for a, b in p + q] + [(x + a, b, h) for (a, b), h in zip(p + q, top + top)]
            F = []
            for j in range(4):
                F += [[j, j + 1, j + 11, j + 10], [j + 6, j + 5, j + 15, j + 16], [j + 10, j + 11, j + 16, j + 15]]
            F += [[0, 10, 15, 5], [4, 9, 19, 14]]
            s.add(V, F, "finish")
            if close > 1:
                for z in (0.16, 0.84):
                    s.add(*_wire([(x, -0.010, z), (x, -0.003, z)], 0.008, 8), "steel")
        else:
            s.add(*_box(x - w, x + w, -0.012, 0.0, 0.02, 0.97), "finish")


@part("fence_wood", 45.0, 900.0)
def _fence_wood(s, close):
    """2.50 x 1 m of three half-round rails and the round post they are nailed to."""
    n = (5, 9, 16)[close]
    _spun(s, [(0.055, -0.40), (0.055, 0.985), (0.045, 1.0)], n, "timber", close > 1)
    for i, z in enumerate((0.26, 0.56, 0.86)):
        t = np.linspace(0.0, math.pi, n // 2 + 1)
        ring = [(0.045 * math.cos(a), 0.035 * math.sin(a)) for a in t]
        rows = [[(x, 0.052 + b, z + a + d) for a, b in ring] for x, d in ((-0.06, 0.004 * (i - 1)), (2.56, -0.004 * (i - 1)))]
        s.add(*_fix(_loft(rows)), "timber", False)
        if close > 1:
            for x in (0.0,):
                s.add(*_wire([(x, 0.080, z), (x, 0.090, z)], 0.006, 8), "steel")


@part("fence_stake", 45.0, 900.0)
def _fence_stake(s, close):
    """The last post of a timber fence."""
    _spun(s, [(0.055, -0.40), (0.055, 0.985), (0.045, 1.0)], (5, 9, 16)[close], "timber", close > 1)


@part("fence_rail", 45.0, 900.0)
def _fence_rail(s, close):
    """2.00 x 1 m of tube railing: a post at x = 0, a hand rail, a knee rail and thin bars."""
    n = (5, 9, 16)[close]
    _rod(s, (0, 0, -0.02), (0, 0, 1.0), 0.022, n, "finish")
    for z in (1.0, 0.12):
        _rod(s, (0, 0, z), (2.0, 0, z), 0.022 if z > 0.5 else 0.015, n, "finish")
    for i in range(1, 16 if close else 6):
        x = 2.0 * i / (16 if close else 6)
        _rod(s, (x, 0, 0.12), (x, 0, 1.0), 0.007, max(4, n // 2), "finish")
    if close:
        s.add(*_box(-0.06, 0.06, -0.06, 0.06, 0.0, 0.010), "finish")
    if close > 1:
        for x in (-0.042, 0.042):
            for y in (-0.042, 0.042):
                _nut(s, (x, y, 0.010), 0.014, 0.022)


# ---------------------------------------------------------------------------------------------------- noise walls (a panel along x from 0: 4 m long, 0.50 high)

@part("wall_post", 60.0, 100000.0)
def _wall_post(s, close):
    """HE 160 A standing, 1 m, its flanges across the wall (the panels slide between them)."""
    for q in (-1, 1):
        s.add(*_box(-0.080, 0.080, *sorted((q * 0.067, q * 0.076)), 0.0, 1.0), "finish")
    s.add(*_box(-0.003, 0.003, -0.067, 0.067, 0.0, 1.0), "finish")


@part("wall_foot", 60.0, 100000.0)
def _wall_foot(s, close):
    """The concrete beam under a noise wall, 4 m, 1 m high (stretched), its top at z = 0."""
    s.add(*_box(0.0, 4.0, -0.060, 0.060, -1.0, 0.0), "concrete")


@part("wall_concrete", 60.0, 100000.0, 20.0)
def _wall_concrete(s, close):
    """Porous concrete with upright ribs towards the track (+ y), a smooth back."""
    s.add(*_box(0.02, 3.98, -0.060, 0.0, 0.0, 0.5), "concrete")
    n = 40 if close else 14
    for i in range(n):
        x = 0.06 + 3.88 * i / n
        w = 3.88 / n
        s.add(*_fix(_loft([[(x, 0.0, z), (x + 0.66 * w, 0.0, z), (x + 0.52 * w, 0.040, z), (x + 0.14 * w, 0.040, z)] for z in (0.004, 0.496)])), "concrete")


@part("wall_metal", 60.0, 100000.0, 16.0)
def _wall_metal(s, close):
    """A box of thin sheet, folded, with rows of holes towards the track."""
    prof = [(-0.055, 0.0), (0.050, 0.0), (0.055, 0.03), (0.040, 0.06), (0.055, 0.12), (0.055, 0.38), (0.040, 0.44), (0.055, 0.47), (0.050, 0.5), (-0.055, 0.5)]
    s.add(*_fix(_loft([[(x, y, z) for y, z in prof] for x in (0.02, 3.98)])), "finish")
    if close:
        nx, nz = (110, 7) if close > 1 else (40, 5)
        V, F = [], []
        for i in range(nx):
            for j in range(nz):
                x, z = 0.12 + 3.76 * i / (nx - 1) + (0.0 if j % 2 else 0.4 * 3.76 / nx), 0.145 + 0.21 * j / (nz - 1)
                r = 0.011 if close > 1 else 0.018
                a = len(V)
                V += [(x + r * math.cos(t), 0.0556, z + r * math.sin(t)) for t in (0.0, 1.571, 3.142, 4.712)]
                F.append([a + 3, a + 2, a + 1, a])
        s.add(V, F, "black")


@part("wall_wood", 60.0, 100000.0, 16.0)
def _wall_wood(s, close):
    """Four planks of 0.125 with a gap, on a frame."""
    for i in range(4):
        s.add(*_box(0.02, 3.98, 0.010, 0.035, 0.125 * i + 0.004, 0.125 * i + (0.118 if close else 0.125), 0.004 if close > 1 else 0.0), "timber")
    s.add(*_box(0.02, 3.98, -0.045, 0.0, 0.0, 0.5), "timber")
    if close:
        for x in (0.10, 1.35, 2.65, 3.90):
            s.add(*_box(x - 0.03, x + 0.03, 0.034, 0.052, 0.0, 0.5), "timber")
    if close > 1:
        for x in (0.10, 1.35, 2.65, 3.90):
            for i in range(4):
                s.add(*_wire([(x, 0.052, 0.125 * i + 0.06), (x, 0.055, 0.125 * i + 0.06)], 0.006, 8), "steel")


@part("wall_glass", 60.0, 100000.0, 16.0)
def _wall_glass(s, close):
    """Panes in a thin frame, 0.50 high (stretched: one pane as high as the wall)."""
    s.add(*_box(0.03, 3.97, -0.009, 0.009, 0.01, 0.49), "glass")
    for a, b, c, d in ((0.02, 3.98, 0.0, 0.012), (0.02, 3.98, 0.488, 0.5), (0.02, 0.06, 0.012, 0.488), (3.94, 3.98, 0.012, 0.488), (1.985, 2.015, 0.012, 0.488)):
        s.add(*_box(a, b, -0.022, 0.022, c, d), "finish")
    if close:                                                          # thin lines, so that birds see it
        for i in range(1, 20):
            x = 0.06 + 3.88 * i / 20
            s.add(*_box(x - 0.004, x + 0.004, 0.0092, 0.0098, 0.012, 0.488), "white")


@part("wall_stone", 60.0, 100000.0, 16.0)
def _wall_stone(s, close):
    """A basket of 2 x 0.50 x 0.50 m of steel mesh full of broken stone, its middle at y = 0."""
    if not close:
        s.add(*_box(0.0, 2.0, -0.25, 0.25, 0.0, 0.5), "stone")
        return
    s.add(*_box(0.03, 1.97, -0.20, 0.20, 0.03, 0.46), "black")
    rng = np.random.default_rng(66)
    base = np.array([(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)) for b in (-1.0, 0.0, 1.0) for a in np.arange(6) * math.pi / 3 + b])
    side = [[i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i] for i in range(6)] + [[6 + i, 6 + (i + 1) % 6, 12 + (i + 1) % 6, 12 + i] for i in range(6)]
    F = side + [list(range(6))[::-1], list(range(12, 18))]
    step = 0.100
    for face in range(6):                                              # one layer of stones on every side
        w, h = ((2.0, 0.5), (2.0, 0.5), (0.5, 0.5), (0.5, 0.5), (2.0, 0.5), (2.0, 0.5))[face]
        for i in range(int(w / step)):
            for j in range(int(h / step)):
                a, b = (i + 0.5 + 0.5 * (j % 2)) * w / int(w / step) + rng.normal() * 0.020, (j + 0.5) * h / int(h / step) + rng.normal() * 0.018
                c = 0.195 + rng.normal() * 0.016
                p = {0: (a, c, b), 1: (a, -c, b), 2: (0.045, a - 0.25, b), 3: (1.955, a - 0.25, b), 4: (a, b - 0.25, 0.455), 5: (a, b - 0.25, 0.045)}[face]
                if face == 5 and close < 2:
                    continue
                r = rng.uniform(0.060, 0.092)
                V = base * rng.uniform(0.78, 1.12, (18, 1)) * r * rng.uniform(0.75, 1.15, 3)
                q = rng.normal(size=(3, 3))
                q, _r = np.linalg.qr(q)
                s.add(*_fix((V @ q.T + np.clip(p, (0.045, -0.215, 0.04), (1.955, 0.215, 0.46)), F)), "stone")
    k = 5 if close > 1 else 3
    r = 0.0028
    for y in (-0.262, 0.262):
        for i in range(21):
            _rod(s, (0.1 * i, y, 0.0), (0.1 * i, y, 0.5), r, k, "finish")
        for j in range(6):
            _rod(s, (0.0, y, 0.1 * j), (2.0, y, 0.1 * j), r, k, "finish")
    for z in (0.0, 0.5):
        for i in range(21):
            _rod(s, (0.1 * i, -0.262, z), (0.1 * i, 0.262, z), r, k, "finish")
    for x in (0.0, 2.0):
        for j in range(6):
            _rod(s, (x, -0.262, 0.1 * j), (x, 0.262, 0.1 * j), r, k, "finish")


# ---------------------------------------------------------------------------------------------------- on a platform (its floor at z = 0)

@part("plat_lamp", 60.0, 100000.0, 16.0)
def _plat_lamp(s, close):
    """A slim post of 4.80 m with one flat lamp on a short arm towards + y."""
    n = (6, 14, 28)[close]
    _spun(s, [(0.070, 0.0), (0.070, 1.20), (0.052, 1.22), (0.042, 4.80), (0.020, 4.83)], n, "finish", close > 0)
    s.add(*_wire([(0, 0.02, 4.66), (0, 0.45, 4.78), (0, 0.72, 4.79)], 0.026, max(6, n // 2)), "finish", True)
    s.add(*_box(-0.13, 0.13, 0.62, 1.22, 4.76, 4.83, 0.02 if close else 0.0), "finish")
    s.add(*_box(-0.10, 0.10, 0.68, 1.16, 4.752, 4.762), "white")
    if close:
        _spun(s, [(0.13, 0.0), (0.13, 0.014)], n, "finish", False)
        s.add(*_box(-0.045, 0.045, 0.058, 0.074, 0.50, 0.90, 0.0), "finish")
    if close > 1:
        for i in range(4):
            t = math.pi * (0.25 + 0.5 * i)
            _nut(s, (0.105 * math.cos(t), 0.105 * math.sin(t), 0.014), 0.018, 0.030)
        for i in range(9):
            s.add(*_box(-0.115, 0.115, 0.66 + 0.06 * i, 0.664 + 0.06 * i, 4.825, 4.845), "finish")


@part("shelter", 70.0, 100000.0, 18.0)
def _shelter(s, close):
    """A glass shelter 4.80 wide, 1.60 deep, 2.55 high, open to + y, a bench in it."""
    n = (4, 8, 14)[close]
    for x in (-2.35, -0.78, 0.78, 2.35):
        s.add(*_box(x - 0.035, x + 0.035, -0.78, -0.71, 0.0, 2.38), "finish")
    for x in (-2.35, 2.35):
        s.add(*_box(x - 0.035, x + 0.035, 0.42, 0.49, 0.0, 2.42), "finish")
    for x in (-2.35, 2.35):
        s.add(*_box(x - 0.006, x + 0.006, -0.70, 0.41, 0.12, 2.25), "glass")
    for a, b in ((-2.31, -0.82), (-0.74, 0.74), (0.82, 2.31)):
        s.add(*_box(a, b, -0.751, -0.739, 0.12, 2.25), "glass")
        if close:                                                      # the stripes people see the glass by
            for z in (0.95, 1.55):
                for i in range(9):
                    x = a + 0.08 + (b - a - 0.16) * i / 8
                    s.add(*_box(x - 0.045, x + 0.045, -0.7386, -0.7380, z, z + 0.05), "white")
    for z in (0.09, 2.27):
        s.add(*_box(-2.35, 2.35, -0.765, -0.725, z, z + 0.05), "finish")
        for x in (-2.35, 2.35):
            s.add(*_box(x - 0.02, x + 0.02, -0.71, 0.42, z, z + 0.05), "finish")
    s.add(*_fix(_loft([[(x, -0.92, 2.40), (x, 0.86, 2.50), (x, 0.86, 2.58), (x, -0.92, 2.47)] for x in (-2.52, 2.52)])), "finish")
    if close:
        for x in (-2.35, -0.78, 0.78, 2.35):
            _bar(s, (x, -0.75, 2.38), (x, 0.80, 2.47), 0.05, 0.05, "finish")
    for i in range(3):
        s.add(*_box(-1.60, 1.60, -0.62 + 0.13 * i, -0.51 + 0.13 * i, 0.44, 0.475, 0.006 if close > 1 else 0.0), "timber")
    for x in (-1.30, 0.0, 1.30):
        s.add(*_box(x - 0.025, x + 0.025, -0.72, -0.24, 0.40, 0.44), "finish")
        s.add(*_box(x - 0.025, x + 0.025, -0.40, -0.34, 0.0, 0.40), "finish")
    s.add(*_box(1.02, 2.10, -0.735, -0.70, 0.95, 1.85), "alu")          # a case for papers
    s.add(*_box(1.07, 2.05, -0.70, -0.695, 1.00, 1.80), "white")
    if close:
        for i in range(12):
            w = 0.36 + 0.10 * ((i * 7) % 5) / 5
            s.add(*_box(1.13, 1.13 + w, -0.6955, -0.6942, 1.72 - 0.055 * i, 1.735 - 0.055 * i), "black")
            s.add(*_box(1.60, 1.60 + 0.8 * w, -0.6955, -0.6942, 1.72 - 0.055 * i, 1.735 - 0.055 * i), "black")
    if close > 1:
        for x in (-2.35, -0.78, 0.78, 2.35):
            s.add(*_box(x - 0.09, x + 0.09, -0.85, -0.65, 0.0, 0.012), "finish")
            for q in (-0.065, 0.065):
                _nut(s, (x + q, -0.82, 0.012), 0.016, 0.024)
        s.add(*_wire([(-2.46, -0.90, 2.41), (-2.46, -0.84, 2.30), (-2.46, -0.80, 0.10)], 0.028, n), "finish", True)


@part("bench", 50.0, 700.0, 14.0)
def _bench(s, close):
    """A bench 2 m wide with a back, facing + y."""
    b = 0.006 if close > 1 else 0.0
    for y in (-0.19, -0.06, 0.07):
        s.add(*_box(-1.0, 1.0, y, y + 0.115, 0.43, 0.465, b), "timber")
    for z in (0.60, 0.74):
        s.add(*_box(-1.0, 1.0, -0.265, -0.235, z, z + 0.11, b), "timber")
    for x in (-0.75, 0.75):
        s.add(*_wire([(x, 0.16, 0.41), (x, -0.20, 0.41), (x, -0.27, 0.86)], 0.022, (4, 8, 12)[close]), "finish")
        s.add(*_wire([(x, 0.10, 0.41), (x, 0.10, 0.0)], 0.022, (4, 8, 12)[close]), "finish")
        s.add(*_wire([(x, -0.14, 0.41), (x, -0.14, 0.0)], 0.022, (4, 8, 12)[close]), "finish")
    if close:
        for x in (-0.33, 0.33):
            s.add(*_wire([(x, 0.14, 0.47), (x, 0.14, 0.62), (x, -0.20, 0.62)], 0.014, 8), "finish")


@part("bin", 45.0, 500.0, 12.0)
def _bin(s, close):
    """A litter bin, a round drum with a hood."""
    n = (8, 20, 40)[close]
    _spun(s, [(0.18, 0.06), (0.21, 0.09), (0.21, 0.78), (0.19, 0.80)], n, "finish", False)
    _spun(s, [(0.225, 0.98), (0.225, 1.02), (0.12, 1.08), (0.02, 1.09)], n, "finish", close > 1)
    for i in range(3):
        t = 2 * math.pi * i / 3
        _rod(s, (0.195 * math.cos(t), 0.195 * math.sin(t), 0.0), (0.195 * math.cos(t), 0.195 * math.sin(t), 0.99), 0.012, 6, "finish")
    if close:
        _spun(s, [(0.185, 0.795), (0.185, 0.803)], n, "black", False)


@part("track_sign", 60.0, 900.0, 14.0)
def _track_sign(s, close):
    """A blue board with a track's number, 0.46 square, hanging over the platform from a post at x = 0: it faces + x and - x. The post 3.10 high."""
    n = (6, 12, 20)[close]
    _rod(s, (0, 0, 0), (0, 0, 3.10), 0.038, n, "finish")
    _rod(s, (0, 0, 3.02), (0, 0.62, 3.02), 0.024, n, "finish")
    s.add(*_box(-0.030, 0.030, 0.12, 0.58, 2.50, 2.96, 0.0), "print")
    if close:
        for y in (0.20, 0.50):
            _rod(s, (0, y, 2.95), (0, y, 3.02), 0.008, 6, "steel")
        s.add(*_box(-0.09, 0.09, -0.09, 0.09, 0.0, 0.012), "finish")
    if close > 1:
        for x in (-0.065, 0.065):
            for y in (-0.065, 0.065):
                _nut(s, (x, y, 0.012), 0.016, 0.026)


@part("tile_studs", 22.0, 90.0, 9.0)
def _tile_studs(s, close):
    """A tile of 0.60 with round studs, on z = 0; in the colour of its place."""
    s.add(*_box(-0.298, 0.298, -0.298, 0.298, -0.02, 0.0015), "print")
    if close:
        n = 9 if close > 1 else 6
        for i in range(n):
            for j in range(n):
                x, y = (-0.27 + 0.54 * i / (n - 1), -0.27 + 0.54 * j / (n - 1))
                r = 0.017 if close > 1 else 0.022
                _spun(s, [(r, 0.001), (0.8 * r, 0.0065)], 8 if close > 1 else 5, "print", False, at=(x, y, 0.0))


@part("tile_plain", 22.0, 200.0, 9.0)
def _tile_plain(s, close):
    """A smooth tile of 0.60 in the colour of its place: where a guide strip turns or meets something."""
    s.add(*_box(-0.298, 0.298, -0.298, 0.298, -0.02, 0.002, 0.0), "print")


@part("cover", 22.0, 90.0, 9.0)
def _cover(s, close):
    """An iron lid in the paving, 0.62 square, with a pattern."""
    s.add(*_box(-0.31, 0.31, -0.31, 0.31, -0.02, 0.0025), "steel")
    if close:
        n = 11 if close > 1 else 6
        for i in range(n):
            for j in range(n):
                x, y = -0.25 + 0.5 * i / (n - 1), -0.25 + 0.5 * j / (n - 1)
                a = 0.785 if (i + j) % 2 else -0.785
                d = 0.017 * np.array([math.cos(a), math.sin(a), 0.0])
                _bar(s, np.array([x, y, 0.003]) - d, np.array([x, y, 0.003]) + d, 0.007, 0.004, "steel")


@part("lamp_round")
def _round_light(s, close):
    n = (8, 16, 28)[close]
    _spun(s, [(.12, 0), (.12, .15), (.063, .18), (.045, 4.12), (.24, 4.16)], n, "finish", True)
    _spun(s, [(.21, 4.16), (.29, 4.42)], n, "white", True)
    _spun(s, [(.33, 4.42), (.34, 4.47), (.06, 4.56)], n, "finish", True)


@part("lamp_twin")
def _twin_light(s, close):
    _spun(s, [(.12, 0), (.12, .24), (.065, .27), (.045, 5.18)], (6, 12, 20)[close], "finish", True)
    _bar(s, (-.71, 0, 5.14), (.71, 0, 5.14), .085, .09)
    for x in (-.64, .64):
        _bar(s, (0, 0, 4.69), (x, 0, 5.14), .04, .045)
        s.add(*_box(x-.15, x+.15, -.14, .66, 5.18, 5.28, .018 if close else 0), "finish")
        s.add(*_box(x-.13, x+.13, .06, .63, 5.16, 5.19), "white")


@part("gable")
def _gable(s, close):
    _plate(s, [(-1.7, 0), (1.7, 0), (0, .74)], -1.25, 1.25, "concrete")
    for k in (-1, 1):
        _bar(s, (0, 0, .78), (k*1.94, 0, -.06), 2.98, .10, "timber")
        if close:
            for y in np.linspace(-1.46, 1.46, 19):
                _bar(s, (0, y, .84), (k*1.94, y, 0), .024, .024, "iron")
            s.add(*_wire([(k*1.87, -1.43, -.12), (k*1.87, 1.43, -.12)], .055, 8), "alu")
    _bar(s, (0, -1.53, .84), (0, 1.53, .84), .13, .08, "iron")


@part("shed")
def _shed(s, close):
    _bar(s, (0, -1.49, .04), (0, 1.49, .36), 3.92, .08, "alu")
    for k in (-1, 1):
        _bar(s, (k*1.66, -1.26, .03), (k*1.66, 1.26, .16), .10, .32, "finish")
        s.add(*_box(-1.7, 1.7, k*1.23-.05, k*1.23+.05, -.01, .20+k*.09), "finish")


def _cross(s, close, style):
    # The tips have separate retroreflective faces. Two hoods below the cross.
    dark = style == "black"
    base, tip = ("yellow", "black") if dark else ("white", "white" if style == "white" else "red")
    if style == "gold":
        base = "yellow"
    dx, dz = (.32, .64) if style == "upright" else (.67, .32)
    _spun(s, [(.12, -.46), (.12, .08), (.06, .12), (.055, 3.26)], (6, 12, 20)[close], "finish", True)
    for k in (-1, 1):
        y = .095 + .023*k
        _bar(s, (-dx, y, 3-k*dz), (dx, y, 3+k*dz), .038, .145, base)
        for t in (-1, 1):
            _bar(s, (t*dx*.69, y+.024, 3+k*t*dz*.69), (t*dx*.994, y+.024, 3+k*t*dz*.994), .012, .139, tip)
    s.add(*_box(-.43, .43, .046, .136, 1.80, 2.23, .035 if close else 0), "black")
    for x in (-.215, .215):
        _plate(s, _round(.255, .255, .126, 6 if close else 3), .13, .154, "red", (x, 2.01))
        s.add(*_box(x-.14, x+.14, .13, .32, 2.135, 2.156), "iron")
    if close:
        for h in (1.86, 2.17, 3.):
            _nut(s, (0, .16, h), .016, .018, (0, 1, 0))


for _style in ("white", "red", "black", "gold", "upright"):
    part("cross_" + _style)(lambda s, close, style=_style: _cross(s, close, style))


@part("tyre_strip")
def _strip(s, close):
    """One side of a rubber metro. The running face is at rail level."""
    s.add(*_box(0, 1, 1.04, 1.34, -.21, -.018), "concrete")
    s.add(*_box(0, 1, 1.045, 1.335, -.018, 0), "iron")
    s.add(*_box(0, 1, 1.34, 1.405, .32, .50), "steel")
    s.add(*_box(.44, .54, 1.34, 1.42, -.21, .32), "composite")
