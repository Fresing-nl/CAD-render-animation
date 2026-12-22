"""The detail kit of the crane makers (task 0807a) – cab, ladder, handrail, lamps, mirrors, beacon, hoses, cylinder
ends, winch, tyre and hub, hazard stripes and signs, each a function of a few numbers.

How to use it (the full list with pictures: ``tasks/0807/KIT-API.md``):

* Every function gives a list of ``Part`` (one solid each, mm) in its **own frame**, named in its text; ``add`` puts
  them into a sub-assembly at a place (4 x 4, ``geom.Frame``). The same list added twice is one mesh in the app.
* ``light=True`` gives the same thing with the same outside sizes and few triangles, for far away and the 3D page.
* Part names decide the look: the app sorts parts by name (``core/part_types.py``), and a group whose name ends in the
  part's colour keeps it. The names here are chosen so that paint stays paint, glass is glass and tyres are rubber.
* Everything is invented: no maker's shape, colour, name or sign.
"""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import common as K

BLACK = (0.05, 0.05, 0.055)
WHITE = (0.93, 0.93, 0.92)
YELLOW = (0.96, 0.76, 0.05)
AMBER = (0.95, 0.45, 0.02)
LENS = (0.93, 0.94, 0.90)
SEAT = (0.13, 0.14, 0.16)
HOSE = (0.05, 0.05, 0.05)
I4 = np.eye(4)


def add(asm: Asm, parts, M=None) -> None:
    """The parts of a kit function into ``asm``, their own frame at ``M`` (4 x 4; default: as they are)."""
    for p in parts:
        asm.add(p, I4 if M is None else M)


# ---------------------------------------------------------------------------------------------------------------------
# outlines (closed profiles for ``geom.prism``: points and ("arc", through, end))

def circle(r: float, c=(0.0, 0.0)) -> list:
    x, y = c
    return [(x + r, y), ("arc", (x, y + r), (x - r, y)), ("arc", (x, y - r), (x + r, y))]


def round_rect(w: float, h: float, r: float, c=(0.0, 0.0)) -> list:
    """A rectangle w x h round ``c`` with corners of radius r."""
    x, y, a, b = c[0], c[1], w / 2, h / 2
    r = min(r, 0.499 * w, 0.499 * h)
    k = r * (1 - math.sqrt(0.5))
    return [(x - a + r, y - b), (x + a - r, y - b), ("arc", (x + a - k, y - b + k), (x + a, y - b + r)),
            (x + a, y + b - r), ("arc", (x + a - k, y + b - k), (x + a - r, y + b)),
            (x - a + r, y + b), ("arc", (x - a + k, y + b - k), (x - a, y + b - r)),
            (x - a, y - b + r), ("arc", (x - a + k, y - b + k), (x - a + r, y - b))]


def hull(c0, r0: float, c1, r1: float) -> list:
    """The outline round two circles (a link, a cheek plate): arcs joined by their common tangents."""
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float)
    d = c1 - c0
    L = float(np.linalg.norm(d))
    if L <= abs(r0 - r1) + 1e-6:                       # one circle holds the other
        return circle(max(r0, r1), tuple(c0 if r0 >= r1 else c1))
    u = d / L
    v = np.array([-u[1], u[0]])
    s = (r0 - r1) / L
    k = math.sqrt(1 - s * s)
    n0, n1 = s * u - k * v, s * u + k * v              # the tangent lines' normals, right and left of u
    t = lambda c, r, n: tuple(c + r * n)               # noqa: E731
    return [t(c0, r0, n0), t(c1, r1, n0), ("arc", t(c1, r1, u), t(c1, r1, n1)), t(c0, r0, n1),
            ("arc", t(c0, r0, -u), t(c0, r0, n0))]


def across(profile, y0: float, y1: float, c=(0.0, 0.0, 0.0)):
    """A profile in the (x, z) plane made solid from y0 to y1 (plates square to y), its origin at c."""
    m = np.array([[1.0, 0, 0, c[0]], [0, 0, -1.0, c[1] + y1], [0, 1.0, 0, c[2]], [0, 0, 0, 1.0]])
    return g.prism(profile, y1 - y0, m)


# ---------------------------------------------------------------------------------------------------------------------
# forged shapes: a bar whose section changes along its line

def section(h: float, b_in: float, b_out: float, n: int = 12) -> np.ndarray:
    """A forged section: (u, v) points; u from -h/2 (the inner side, b_in wide) to +h/2 (the outer, b_out wide)."""
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        u = -c * h / 2
        b = b_in + (b_out - b_in) * (u / h + 0.5)
        out.append((u, 0.5 * b * math.copysign(abs(s) ** 0.8, s)))
    return np.asarray(out)


def forge(stations, n: int = 12, plane: str = "xz"):
    """A forged bar as one smooth solid: ``stations`` = (x, z, heading degrees, h, b_in, b_out) along its line in the
    plane; ``heading`` = the way the line runs there (0 = +x, 90 = +z); the inner side is on its left. ``plane``
    "yz": x stands for y."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.gp import gp_Pnt
    from OCP.collections import HArray1_gp_Pnt
    ts = BRepOffsetAPI_ThruSections(True, False, 1e-3)
    for x, z, head, h, bi, bo in stations:
        a = math.radians(head)
        left = np.array([-math.sin(a), math.cos(a)])
        pts = HArray1_gp_Pnt(1, n)
        for k, (u, v) in enumerate(section(h, bi, bo, n)):
            q = np.array([x, z]) - u * left
            pts.SetValue(k + 1, gp_Pnt(float(q[0]), float(v), float(q[1])) if plane == "xz"
                         else gp_Pnt(float(-v), float(q[0]), float(q[1])))
        ip = GeomAPI_Interpolate(pts, True, 1e-6)
        ip.Perform()
        ts.AddWire(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(ip.Curve()).Edge()).Wire())
    ts.CheckCompatibility(False)
    ts.Build()
    s = ts.Shape()
    if g.volume(s) < 0:
        s = s.Reversed()
    return s


# ---------------------------------------------------------------------------------------------------------------------
# bolts, stripes, signs

def hex_profile(af: float) -> list:
    """A hexagon, ``af`` across its flats."""
    r = af / math.sqrt(3.0)
    return [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]


def bolt_head(d: float, light: bool = False):
    """A hexagon head on its washer, standing on z = 0 (outside only: no shank)."""
    washer = g.cyl(1.05 * d, 0.16 * d)
    if light:
        return g.cyl(0.95 * d, 0.75 * d)
    # the head's top corners turned off, as every real one
    head = g.common(g.prism(hex_profile(1.55 * d), 0.72 * d, g.T(0, 0, 0.15 * d)),
                    g.cone(1.12 * d, 0.76 * d, 0.36 * d + 0.36 * d, (0, 0, 0.15 * d)))
    return g.fuse(washer, head)


def stripes(outline, box, pitch: float, t: float, holes=(), edge: float = 0.0, lean: float = 1.0):
    """Hazard stripes on a plate: the black part, one solid of thickness t (in the x-y plane, z 0 .. t) to lay on a
    yellow face. ``outline``: the plate's profile; ``box`` = (x0, y0, x1, y1) round it; bands ``pitch`` apart, leaning
    45 degrees (``lean`` -1: the other way), held together by a border ``edge`` wide; ``holes``: profiles kept free."""
    x0, y0, x1, y1 = box
    edge = edge or 0.22 * pitch
    full = g.prism(outline, t)
    w, h = x1 - x0, y1 - y0
    # the border: the outline less itself made smaller about its middle
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    sx, sy = 1 - 2 * edge / w, 1 - 2 * edge / h
    small = [("arc",) + tuple(tuple(c + (np.asarray(q) - c) * [sx, sy]) for q in p[1:]) if p[0] == "arc"
             else tuple(c + (np.asarray(p) - c) * [sx, sy]) for p in outline] if abs(sx - sy) < 1e-9 else None
    bands = []
    n = int(math.ceil((w + h) / pitch)) + 1
    for k in range(-1, n):
        a = x0 - h + k * pitch
        b = a + pitch / 2
        q = [(a, y0), (b, y0), (b + h, y1), (a + h, y1)]
        if lean < 0:
            q = [(x0 + x1 - x, y) for x, y in q][::-1]
        bands.append(g.polygon_prism(q, t))
    inner = g.prism(small, t + 2, g.T(0, 0, -1)) if small else g.xform(full, _scaled(c, sx, sy, t))
    ring = g.cut(full, inner)
    s = g.common(g.fuse(ring, *bands), full)
    if holes:
        s = g.cut(s, *[g.prism(p, t + 2, g.T(0, 0, -1)) for p in holes])
    return K.largest(s)


def _scaled(c, sx, sy, t):
    raise ValueError("stripes: give a border that is the same share of both sides (use ``stripe_box``)")


def stripe_box(w: float, h: float, t: float, pitch: float = 0.0, edge: float = 0.0, lean: float = 1.0):
    """Hazard stripes on a rectangle w x h (its corner at 0, 0): the black part, one solid, z 0 .. t."""
    pitch = pitch or 1.1 * min(w, h)
    edge = edge or 0.08 * min(w, h)
    full = g.box(0, 0, 0, w, h, t)
    bands = []
    for k in range(-1, int(math.ceil((w + h) / pitch)) + 1):
        a = -h + k * pitch
        q = [(a, 0), (a + pitch / 2, 0), (a + pitch / 2 + h, h), (a + h, h)]
        if lean < 0:
            q = [(w - x, y) for x, y in q][::-1]
        bands.append(g.polygon_prism(q, t))
    ring = g.cut(full, g.box(edge, edge, -1, w - 2 * edge, h - 2 * edge, t + 2))
    return K.largest(g.common(g.fuse(ring, *bands), full))


def _mir(p, w=6.0):
    return [(w - x, y) for x, y in p][::-1]


# a stencil alphabet on a grid of 6 x 10 (every shape is a hole in the plate; the bridges keep the middles in place)
_L0 = [(0, 1), (1, 0), (2.5, 0), (2.5, 2), (2, 2), (2, 8), (2.5, 8), (2.5, 10), (1, 10), (0, 9)]
_L8 = [(0, 1), (1, 0), (2.5, 0), (2.5, 2), (2, 2), (2, 4), (2.5, 4), (2.5, 6), (2, 6), (2, 8), (2.5, 8), (2.5, 10),
       (1, 10), (0, 9), (0, 5.8), (0.7, 5), (0, 4.2)]
_6A = [(0, 1), (1, 0), (2.5, 0), (2.5, 2), (2, 2), (2, 4.2), (2.5, 4.2), (2.5, 6.2), (2, 6.2), (2, 8), (5.6, 8), (5.6, 10),
       (1, 10), (0, 9)]
_6B = [(3.5, 0), (5, 0), (6, 1), (6, 5.2), (5, 6.2), (3.5, 6.2), (3.5, 4.2), (4, 4.2), (4, 2), (3.5, 2)]
_5 = [(0, 1), (1, 0), (5, 0), (6, 1), (6, 5), (5, 6), (2, 6), (2, 8), (5.6, 8), (5.6, 10), (0, 10), (0, 4), (4, 4), (4, 2),
      (2, 2), (2, 2.8), (0, 2.8)]
GLYPHS = {
    "0": [_L0, _mir(_L0)], "1": [[(2, 0), (4, 0), (4, 10), (2.7, 10), (0.9, 8.4), (0.9, 6.8), (2, 7.6)]],
    "2": [[(0, 0), (6, 0), (6, 2), (2.9, 2), (6, 5.6), (6, 9), (5, 10), (1, 10), (0, 9), (0, 7), (2, 7), (2, 8), (4, 8),
           (4, 6.4), (0, 2)]],
    "3": [[(0, 1), (1, 0), (5, 0), (6, 1), (6, 4.2), (5.3, 5), (6, 5.8), (6, 9), (5, 10), (1, 10), (0, 9), (0, 7.2),
           (2, 7.2), (2, 8), (4, 8), (4, 6), (2.2, 6), (2.2, 4), (4, 4), (4, 2), (2, 2), (2, 2.8), (0, 2.8)]],
    "4": [[(3.7, 0), (5.6, 0), (5.6, 10), (3.7, 10)], [(0, 2.2), (3.1, 2.2), (3.1, 4.2), (2.1, 4.2), (3.1, 10), (1.4, 10),
                                                      (0, 4)]],
    "5": [_5], "6": [_6A, _6B], "7": [[(1, 0), (3.2, 0), (6, 8), (6, 10), (0, 10), (0, 8), (3.8, 8)]],
    "8": [_L8, _mir(_L8)], "9": [[(6 - x, 10 - y) for x, y in _6A], [(6 - x, 10 - y) for x, y in _6B]],
    "t": [[(1.5, 0.8), (2.3, 0), (4.6, 0), (4.6, 1.8), (3.5, 1.8), (3.5, 5), (4.8, 5), (4.8, 6.8), (3.5, 6.8), (3.5, 9),
           (1.5, 9), (1.5, 6.8), (0.4, 6.8), (0.4, 5), (1.5, 5)]],
    "S": [_5], "L": [[(0, 0), (5.5, 0), (5.5, 2), (2, 2), (2, 10), (0, 10)]],
    "W": [[(0, 10), (0.9, 0), (2.6, 0), (3, 4.5), (3.4, 0), (5.1, 0), (6, 10), (4.5, 10), (4.05, 4), (3.5, 8), (2.5, 8),
           (1.95, 4), (1.5, 10)]],
    ".": [[(2, 0), (4, 0), (4, 2), (2, 2)]], "!": [[(2, 0), (4, 0), (4, 2), (2, 2)], [(2.2, 3), (3.8, 3), (4.2, 10), (1.8, 10)]],
    "-": [[(1, 4.1), (5, 4.1), (5, 5.9), (1, 5.9)]], " ": [],
}
_ADVANCE = {".": 3.4, " ": 4.0, "1": 6.4}


def text_width(text: str, height: float) -> float:
    return (sum(_ADVANCE.get(ch, 7.6) for ch in text) - 1.6) * height / 10.0


def stencil(text: str, w: float, h: float, t: float, margin: float = 0.16):
    """A plate w x h (centred on 0, 0; z 0 .. t) with ``text`` cut out of it, as large as fits: digits, "t", "SWL",
    ".", "!", "-". Lay it on a plate of another colour: that shows through the letters."""
    size = min(h * (1 - 2 * margin), 10.0 * (w * (1 - 0.7 * margin) - 0.7 * margin * h) / (10.0 * text_width(text, 1.0)))
    k = size / 10.0
    x = -text_width(text, size) / 2
    tools = []
    for ch in text:
        off = -0.9 * k if ch == "1" else -1.0 * k if ch == "." else 0.0
        for poly in GLYPHS[ch]:
            tools.append(g.polygon_prism([(x + off + px * k, py * k - size / 2) for px, py in poly], t + 2, g.T(0, 0, -1)))
        x += _ADVANCE.get(ch, 7.6) * k
    return g.cut(g.prism(round_rect(w, h, 0.08 * h), t), *tools)


def load_plate(text: str, w: float, h: float, t: float = 2.0, light: bool = False, name: str = "LOAD") -> list:
    """A plate with the rated load: black behind, white in front with the letters cut out. Centred on the origin in
    the x-y plane, standing on z = 0, read from +z."""
    back = g.prism(round_rect(w, h, 0.08 * h), t)
    if light:
        return [Part(f"{name} NAMEPLATE", back, WHITE)]
    front = g.xform(stencil(text, 0.95 * w, h - 0.05 * w, 0.5 * t), g.T(0, 0, t))
    return [Part(f"{name} NAMEPLATE", back, BLACK), Part(f"{name} NAMEPLATE TEXT", front, WHITE)]


def warning_sign(size: float, t: float = 2.0) -> list:
    """A warning triangle with "!" from shapes, ``size`` high, standing on z = 0 round the origin, read from +z."""
    s = size
    tri = lambda k: [(-0.577 * s * k, -0.333 * s * k), (0.577 * s * k, -0.333 * s * k), (0.0, 0.667 * s * k)]  # noqa: E731
    k = 0.047 * s
    marks = [g.polygon_prism([((x - 3) * k, (y - 5.4) * k) for x, y in p], t, g.T(0, 0, t * 0.5)) for p in GLYPHS["!"]]
    black = g.cut(g.polygon_prism(tri(1.0), t), g.polygon_prism(tri(0.80), t, g.T(0, 0, t * 0.5)))
    yellow = g.cut(g.polygon_prism(tri(0.79), 0.45 * t, g.T(0, 0, t * 0.5)), *marks)
    return [Part("WARNING LABEL", g.fuse(black, *marks), BLACK), Part("WARNING LABEL FACE", yellow, YELLOW)]
