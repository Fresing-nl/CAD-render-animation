"""Lattice sections of a crawler crane's boom and jib (task 0807c) – no Blender.

A boom is a base section (its chords run together at the foot), equal inserts and a head section, pinned to each other
at the four chords. Each section is ONE welded part (chords, lacing, end frames, lugs), made once and placed again and
again: an insert of the boom is one mesh however long the boom is.

A section's own frame: x along the boom (0 .. L, pin to pin), y across, z "up" of the boom. ``ends``: the chords' half
distances (y, z up, z down) at x = 0 and x = L.
"""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from . import details as D

END = 1.6                                                 # a chord ends this many of its radii before its pin
CORNERS = ((1, 1), (-1, 1), (-1, -1), (1, -1))              # (y, z) round the section: up left, up right, down …


def fuse(*shapes):
    """``geom.fuse`` on all cores: a section is some thirty tubes in one go."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    shapes = [s for s in shapes if s is not None]
    if len(shapes) == 1:
        return shapes[0]
    op = BRepAlgoAPI_Fuse()
    op.SetArguments(g._list(shapes[:1]))
    op.SetTools(g._list(shapes[1:]))
    op.SetRunParallel(True)
    op.Build()
    if not op.IsDone():
        raise RuntimeError("fuse failed")
    op.SimplifyResult()
    return op.Shape()


def slim(shape, tol: float = 0.3):
    """The same solid with simpler curves where round tubes meet (within ``tol`` mm): a welded section takes a quarter
    of the room in the STEP file. The shape as it was when OpenCascade finds a fault in the simpler one."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.GeomAbs import GeomAbs_C1
    from OCP.ShapeCustom import ShapeCustom, ShapeCustom_RestrictionParameters
    from OCP.ShapeFix import ShapeFix_Shape
    rp = ShapeCustom_RestrictionParameters()
    rp.GMaxDegree, rp.GMaxSeg = 5, 10
    try:
        fix = ShapeFix_Shape(ShapeCustom.BSplineRestriction_s(shape, tol, tol, 5, 10, GeomAbs_C1, GeomAbs_C1, True, False, rp))
        fix.Perform()
        s = fix.Shape()
        good = (g.solids(s) == g.solids(shape) and BRepCheck_Analyzer(s).IsValid()
                and abs(g.volume(s) / g.volume(shape) - 1.0) < 2e-3)
    except Exception:                                        # an odd shape: keep the exact one
        return shape
    return s if good else shape


def sound(shape):
    """The shape, repaired where OpenCascade finds a fault in it (an edge a hair off its face)."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.ShapeFix import ShapeFix_Shape
    if BRepCheck_Analyzer(shape).IsValid():
        return shape
    fix = ShapeFix_Shape(shape)
    fix.Perform()
    s = fix.Shape()
    ok = g.solids(s) == g.solids(shape) and abs(g.volume(s) / g.volume(shape) - 1.0) < 1e-3
    return s if ok else shape


def corner(end, k: int) -> np.ndarray:
    """(y, z) of chord k at an end (half across, up, down)."""
    sy, sz = CORNERS[k]
    return np.array([sy * end[0], end[1] if sz > 0 else -end[2]])


def eye(x: float, z: float, r: float, back: float) -> list:
    """The outline (x, z) of a lug round a pin at (x, z), its straight neck running ``back`` along x (either way). As
    high as the eye all along: where it meets a round chord there are only straight lines and arcs (a small file)."""
    s = math.copysign(1.0, back)
    return [(x + back, z - r), (x, z - r), ("arc", (x - s * r, z), (x, z + r)), (x + back, z + r)]


def coupling(r: float, light: bool = False):
    """Where two sections are pinned at one chord, as one part: a fork on the chord behind, the eye of the chord in
    front in its gap, the pin through both. The pin at the origin along y; it reaches ``END`` x r along x both ways,
    where the round chords (radius r) begin."""
    e = END * r
    if light:
        return g.box(-e, -0.7 * r, -r, 2 * e, 1.4 * r, 2 * r)
    back = D.across(eye(0.0, 0.0, 1.12 * r, -e), -0.78 * r, 0.78 * r)
    fork = g.cut(back, g.box(-1.35 * r, -0.40 * r - 0.01 * r - 0.5, -2 * r, 4 * r, 0.82 * r + 1.0, 4 * r))
    front = D.across(eye(0.0, 0.0, 1.05 * r, e), -0.40 * r, 0.40 * r)
    pin = g.cyl(0.46 * r, 2.08 * r, (0, -1.04 * r, 0), (0, 1, 0))
    s = g.fuse(fork, front, pin)
    if g.solids(s) != 1:
        raise ValueError("a coupling of several solids")
    return s


def bar(p, q, r: float, light: bool):
    """A round tube (light: a square one) from p to q."""
    return g.beam(tuple(p), tuple(q), 1.75 * r, 1.75 * r) if light else g.rod(tuple(p), tuple(q), r)


def section(L: float, e0, e1, rc: float, rl: float, light: bool = False, extra=(), holes=(), x0: float | None = None,
            x1: float | None = None):
    """One welded section. ``e0`` / ``e1``: the chords at both ends; ``extra`` / ``holes``: what is welded on or bored
    (a foot); ``x0`` / ``x1``: where the chords begin and end (None: short of the pins, for ``coupling``)."""
    p = lambda k, x: np.array([x, *(corner(e0, k) + (corner(e1, k) - corner(e0, k)) * x / L)])         # noqa: E731
    a = END * rc if x0 is None else x0
    b = L - END * rc if x1 is None else x1
    lean = max(abs(corner(e1, k) - corner(e0, k)).max() for k in range(4)) / L
    over = 1.5 * rc * lean + (5.0 if lean > 1e-6 else 0.0)   # leaning chords: longer, then cut square to the boom
    tubes = [bar(p(k, a - over), p(k, b + over), rc, light) for k in range(4)]
    # the lacing: a zigzag on each face, no two bars at one place of a chord
    lo, hi = a + 1.6 * rl, b - 1.6 * rl
    wide = 0.5 * (e0[0] + e1[0]) + 0.25 * (e0[1] + e0[2] + e1[1] + e1[2])
    n = 2 * max(1, int(round((hi - lo) / (1.9 * wide))))
    step = (hi - lo) / n
    gap = min(1.5 * rl, 0.12 * step)
    for f in range(4):
        c0, c1 = f, (f + 1) % 4                              # (a chord's two faces meet it at every other place)
        for i in range(n):
            s, e = (c0, c1) if i % 2 == 0 else (c1, c0)
            xs, xe = lo + i * step + (gap if i else 2.4 * rl), lo + (i + 1) * step - (gap if i < n - 1 else 2.4 * rl)
            tubes.append(bar(p(s, xs), p(e, xe), rl, light))
        for x in (lo, hi):                                   # the end frames
            tubes.append(bar(p(c0, x), p(c1, x), rl, light))
    s = fuse(*tubes, *extra)
    if over:
        big = 4.0 * max(*e0, *e1)
        square = [g.box(b, -big, -big, big, 2 * big, 2 * big)] + ([g.box(a - big, -big, -big, big, 2 * big, 2 * big)] if x0 is None else [])
        s = g.cut(s, *square)
    if holes:
        s = g.cut(s, *holes)
    if g.solids(s) != 1:
        raise ValueError(f"a lattice section of {g.solids(s)} solids")
    return s if light else slim(s)


def split(length: float, W: float, least: float = 4000.0, most: int = 14) -> tuple:
    """(base, insert, how many inserts, head) lengths of a boom ``length`` long between its foot and its head piece."""
    base, head = min(2.6 * W, 0.35 * length), min(2.3 * W, 0.30 * length)
    rest = length - base - head
    n = min(most, max(1, int(round(rest / max(least, min(4.2 * W, 12000.0))))))
    return base, rest / n, n, head


def turned(shape, u, n):
    """A section's shape as it lies in the crane (u along, n up): placed after that by moving only."""
    return g.xform(shape, g.Frame((0, 0, 0), u, n))
