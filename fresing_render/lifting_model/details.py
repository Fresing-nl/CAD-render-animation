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


def upright(rows: list) -> list:
    """Rows (Part, 4 x 4) with every turn drawn into the shape, so a row only moves its part; equal turns of one part
    share one shape. The web 3D model keeps a part's turn in 16 bits (about 0.00005 rad): with a boom far out, two
    neighbours drawn at different turns end up to millimetres apart on the page – parts drawn as they hang keep together."""
    made, out = {}, []
    for part, m in rows:
        m = np.asarray(m, float)
        turn = np.round(m[:3, :3], 9)
        if np.allclose(turn, np.eye(3), atol=1e-9):
            out.append((part, m))
            continue
        key = (id(part), (turn + 0.0).tobytes())
        if key not in made:
            r = np.eye(4)
            r[:3, :3] = m[:3, :3]
            made[key] = Part(part.name, g.xform(part.shape, r), part.color)
        out.append((made[key], g.T(*m[:3, 3])))
    return out


def add(asm: Asm, parts, M=None) -> None:
    """The parts of a kit function into ``asm``, their own frame at ``M`` (4 x 4; default: as they are)."""
    for p in parts:
        asm.add(p, I4 if M is None else M)


# ---------------------------------------------------------------------------------------------------------------------
# outlines (closed profiles for ``geom.prism``: points and ("arc", through, end))

def circle(r: float, c=(0.0, 0.0)) -> list:
    x, y = c
    return [(x + r, y), ("arc", (x, y + r), (x - r, y)), ("arc", (x, y - r), (x + r, y))]


def ring(r: float, c=(0.0, 0.0), n: int = 24) -> list:
    """Points round a circle (for ``convex``)."""
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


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


def rounded(points, r) -> list:
    """A polygon (corners in order) with its corners rounded: ``r`` one radius or one per corner."""
    pts = [np.asarray(p, float) for p in points]
    n = len(pts)
    rs = [float(r)] * n if np.isscalar(r) else [float(x) for x in r]
    out = []
    for i, p in enumerate(pts):
        u, v = K.unit(pts[i - 1] - p), K.unit(pts[(i + 1) % n] - p)
        half = 0.5 * math.acos(max(-1.0, min(1.0, float(u @ v))))
        most = 0.45 * min(np.linalg.norm(pts[i - 1] - p), np.linalg.norm(pts[(i + 1) % n] - p))
        d = min(rs[i] / math.tan(half), most) if math.sin(half) < 0.9999 else 0.0
        if d < 0.05:
            out.append(tuple(p))
            continue
        q = d * math.tan(half)
        c = p + K.unit(u + v) * q / math.sin(half)
        out.append(tuple(p + u * d))
        out.append(("arc", tuple(c - K.unit(u + v) * q), tuple(p + v * d)))
    return out


def convex(points) -> list:
    """The convex outline round points, corners in order (the other way round the clock)."""
    pts = sorted({(round(float(x), 6), round(float(y), 6)) for x, y in points})

    def half(ps):
        out = []
        for q in ps:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (q[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0])) <= 1e-9:
                out.pop()
            out.append(q)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def inset(points, d) -> list:
    """A convex polygon made smaller: every side moved in by ``d`` (one number, or one per side; side k runs from corner
    k to the next)."""
    pts = [np.asarray(p, float) for p in points]
    n = len(pts)
    ds = [float(d)] * n if np.isscalar(d) else [float(x) for x in d]
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sg = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        u = K.unit(pts[(i + 1) % n] - pts[i])
        lines.append((pts[i] + sg * np.array([-u[1], u[0]]) * ds[i], u))
    out = []
    for i in range(n):
        (p, u), (q, v) = lines[i - 1], lines[i]
        out.append(tuple(p + u * float(np.linalg.solve(np.array([u, -v]).T, q - p)[0])))
    return out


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


def forge(stations, n: int = 12, plane: str = "xz", light: bool = False):
    """A forged bar as one smooth solid: ``stations`` = (x, z, heading degrees, h, b_in, b_out) along its line in the
    plane; ``heading`` = the way the line runs there (0 = +x, 90 = +z); the inner side is on its left. ``plane``
    "yz": x stands for y. ``light``: flat facets from station to station instead of a smooth skin."""
    if light:
        rings = []
        for x, z, head, h, bi, bo in stations:
            a = math.radians(head)
            left = np.array([-math.sin(a), math.cos(a)])
            ring = []
            for u, v in section(h, bi, bo, n):
                q = np.array([x, z]) - u * left
                ring.append((q[0], v, q[1]) if plane == "xz" else (-v, q[0], q[1]))
            rings.append(ring)
        s = g.loft(rings, True)
        return s if g.volume(s) > 0 else s.Reversed()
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
_6 = [(2.6, 0), (2.6, 2), (2, 2), (2, 4.2), (4, 4.2), (4, 2), (3.4, 2), (3.4, 0), (5, 0), (6, 1), (6, 5.2), (5, 6.2), (2, 6.2),
      (2, 8), (5.6, 8), (5.6, 10), (1, 10), (0, 9), (0, 1), (1, 0)]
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
    "5": [_5], "6": [_6], "7": [[(1, 0), (3.2, 0), (6, 8), (6, 10), (0, 10), (0, 8), (3.8, 8)]],
    "8": [_L8, _mir(_L8)], "9": [[(6 - x, 10 - y) for x, y in _6]],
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


# ---------------------------------------------------------------------------------------------------------------------
# the operator's cab

def cab(length: float, width: float, height: float, color=None, door: float = 1.0, light: bool = False,
        name: str = "CRANE CAB") -> list:
    """An operator's cab: a shell with rounded corners, glass all round and in the roof, a door with its handle on one
    side (``door`` +1: the +y side, -1: the other), a seat with two joystick consoles, a wiper on the windscreen.
    Frame: the floor's rear edge in the middle; +x forward, +z up; the box is length x width x height. (Not "OPERATOR
    CAB": the app's part library takes an operator for a person and gives the part the dummy's look.)"""
    color = color or K.CAB_WHITE
    L, W, H = float(length), float(width), float(height)
    t = 0.032 * min(L, W)                                     # wall
    # the side view: the windscreen leans, its foot goes back to the floor
    side = [(0.0, 0.0), (0.80 * L, 0.0), (L, 0.36 * H), (0.88 * L, H), (0.06 * L, H), (0.0, 0.93 * H)]
    soft = 0.05 * min(L, H)
    body = across(rounded(side, soft), -W / 2, W / 2)
    # the panes: (corners in the side view, across from, across to)
    m = 0.055 * min(L, H)
    split = 0.52 * L                                          # the pillar behind the door
    front_x = lambda z: L - 0.12 * L * (z - 0.36 * H) / (0.64 * H)                           # noqa: E731
    lo, up = 0.40 * H, 0.94 * H
    panes_side = [[(1.6 * m, lo), (split - 0.6 * m, lo), (split - 0.6 * m, up), (1.6 * m, up)],
                  [(split + 0.6 * m, 0.10 * H), (0.78 * L, 0.10 * H), (front_x(lo) - 1.3 * m, 0.38 * H),
                   (front_x(up) - 1.3 * m, up), (split + 0.6 * m, up)]]
    edges = [(side[2], side[3]), (side[1], side[2]), (side[3], side[4]), (side[5], side[0])]     # screen, foot, roof, rear
    cuts, glass = [], []
    g_t = max(4.0, 0.20 * t)
    for pts in panes_side:
        for sg in (-1.0, 1.0):
            y0 = sg * W / 2
            o = rounded(pts, 0.6 * soft)
            cuts.append(across(o, min(y0 - sg * 1.6 * t, y0 + sg * t), max(y0 - sg * 1.6 * t, y0 + sg * t)))
            q = rounded(inset(pts, 0.6), 0.6 * soft)
            ya, yb = (y0 - sg * 0.55 * t, y0 - sg * (0.55 * t - g_t)) if not light else (y0, y0 + sg * g_t)
            glass.append(across(q, min(ya, yb), max(ya, yb)))
    for k, (p0, p1) in enumerate(edges):
        p0, p1 = np.asarray(p0), np.asarray(p1)
        ln = float(np.linalg.norm(p1 - p0))
        u = K.unit(p1 - p0)
        out = np.array([u[1], -u[0]])                         # the outline runs anticlockwise: outwards on its right
        a, b = 1.1 * m, ln - 1.1 * m
        if k == 3:                                            # the rear pane sits in the upper half only
            a, b = 1.1 * m, 0.55 * ln
        half = W / 2 - 1.5 * m
        F = np.eye(4)                                         # x along the edge, y across the cab, z outwards
        F[:3, 0], F[:3, 1], F[:3, 2] = (u[0], 0, u[1]), (0, 1, 0), (out[0], 0, out[1])
        if np.linalg.det(F[:3, :3]) < 0:
            F[:3, 1] *= -1.0
        F[:3, 3] = (p0[0], 0, p0[1])
        rect = [(a, -half), (b, -half), (b, half), (a, half)]
        cuts.append(g.prism(rounded(rect, 0.6 * soft), 2.6 * t, F @ g.T(0, 0, -1.6 * t)))
        z = 0.0 if light else -0.55 * t
        glass.append(g.prism(rounded(inset(rect, 0.6), 0.6 * soft), g_t, F @ g.T(0, 0, z)))
        if k == 0:
            screen, s_a, s_b, s_half, s_z = F, a, b, half, z + g_t
    if light:
        return [Part(name, body, color), *[Part("CAB GLASS", s, K.GLASS) for s in glass]]
    hollow = across(rounded(inset(side, t), max(1.0, soft - t)), -W / 2 + t, W / 2 - t)
    # the door's seam: a groove round it on the outside
    y0 = door * W / 2
    dp = [(split - 0.1 * m, 0.045 * H), (0.80 * L, 0.045 * H), (front_x(lo) - 0.45 * m, 0.38 * H),
          (front_x(0.97 * H) - 0.45 * m, 0.97 * H), (split - 0.1 * m, 0.97 * H)]
    gap = max(3.0, 0.10 * t)
    d0, d1 = sorted((y0 - door * 0.35 * t, y0 + door * t))
    seam = g.cut(across(rounded(dp, 0.7 * soft), d0, d1), across(rounded(inset(dp, gap), 0.7 * soft), d0 - 1, d1 + 1))
    shell = g.cut(body, hollow, *cuts, seam)
    parts = [Part(name, K.largest(shell), color)]
    parts += [Part("CAB GLASS", s, K.GLASS) for s in glass]
    # the handle: a bow grip on the door, beside the pillar
    hx, hz = split + 0.2 * m, 0.30 * H
    r = 0.011 * H / 2
    grip = _rod_chain([(hx, y0, hz), (hx, y0 + door * 4.5 * r, hz), (hx, y0 + door * 4.5 * r, hz + 0.11 * H),
                       (hx, y0, hz + 0.11 * H)], r)
    parts.append(Part("CAB DOOR HANDLE", grip, BLACK))
    # the seat and the two consoles with their joysticks, on the floor
    sx, z0 = 0.34 * L, t
    sw, sd, sh = min(0.42 * W, 520.0), min(0.32 * L, 520.0), min(0.27 * H, 460.0)
    k = 0.12 * sd
    seat = g.fuse(g.cyl(0.16 * sd, sh - 0.55 * k, (sx, 0, z0)), g.cyl(min(0.36 * sd, 0.48 * sw), 0.22 * k, (sx, 0, z0)),
                  across(rounded([(sx - 0.5 * sd, z0 + sh - k), (sx + 0.5 * sd, z0 + sh - 0.8 * k), (sx + 0.5 * sd, z0 + sh + 0.4 * k),
                                  (sx - 0.5 * sd, z0 + sh + 0.2 * k)], 0.4 * k), -sw / 2, sw / 2),
                  across(rounded([(sx - 0.55 * sd, z0 + sh - 0.6 * k), (sx - 0.30 * sd, z0 + sh - 0.6 * k),
                                  (sx - 0.50 * sd, z0 + sh + 1.25 * sd), (sx - 0.72 * sd, z0 + sh + 1.25 * sd)], 0.6 * k),
                         -0.46 * sw, 0.46 * sw),
                  across(rounded([(sx - 0.72 * sd, z0 + sh + 1.2 * sd), (sx - 0.53 * sd, z0 + sh + 1.2 * sd),
                                  (sx - 0.58 * sd, z0 + sh + 1.52 * sd), (sx - 0.74 * sd, z0 + sh + 1.52 * sd)], 0.5 * k),
                         -0.26 * sw, 0.26 * sw))
    parts.append(Part("CAB SEAT", seat, SEAT))
    cw = min(0.13 * W, 150.0)
    for sg in (-1.0, 1.0):
        yc = sg * (sw / 2 + 0.7 * cw)
        x1, zt = sx + 0.55 * sd, z0 + sh + 0.35 * sd
        box = across(rounded([(sx - 0.4 * sd, z0), (sx + 0.35 * sd, z0), (x1, zt), (sx - 0.4 * sd, zt)], 0.4 * k),
                     yc - cw / 2, yc + cw / 2)
        stick = g.fuse(box, g.cyl(0.06 * cw, 0.8 * cw, (x1 - 0.2 * sd, yc, zt - 2)),
                       g.sphere(0.17 * cw, (x1 - 0.2 * sd, yc, zt + 0.85 * cw)))
        parts.append(Part("CAB CONSOLE", stick, BLACK))
    # the wiper lies on the windscreen: a pivot at its foot, an arm and a blade
    q = 0.010 * W
    arm = 0.62 * (s_b - s_a)
    piv = (s_a + 0.06 * (s_b - s_a), 0.25 * s_half)
    wip = g.fuse(g.cyl(1.4 * q, 2.6 * q, (*piv, 0.0)),
                 g.xform(g.box(0, -0.45 * q, 1.2 * q, arm, 0.9 * q, 0.8 * q), g.T(*piv) @ g.Rot((0, 0, 1), -10.0)),
                 g.xform(g.box(0.30 * arm, -0.35 * q, 0.0, 0.85 * arm, 0.7 * q, 1.4 * q), g.T(*piv) @ g.Rot((0, 0, 1), -10.0)))
    parts.append(Part("WIPER", g.xform(wip, screen @ g.T(0, 0, s_z)), BLACK))
    return parts


# ---------------------------------------------------------------------------------------------------------------------
# ladders, steps, rails

def _rod_chain(points, r: float):
    """Round bars through the points with a ball at every bend: one solid."""
    pts = [np.asarray(p, float) for p in points]
    return g.fuse(*[g.rod(tuple(a), tuple(b), r) for a, b in zip(pts, pts[1:])],
                  *[g.sphere(r, tuple(p)) for p in pts[1:-1]])


def ladder(height: float, width: float = 400.0, rung: float = 280.0, color=None, light: bool = False) -> list:
    """A straight ladder: two flat side bars, round rungs at most ``rung`` apart, feet brackets back to the wall.
    Frame: the foot in the middle; +z up, +y across, the climber stands on the +x side, the wall is at x = -150."""
    color = color or BLACK
    n = max(2, int(math.ceil(height / rung)))
    step = height / n
    bar = 0.12 * width
    out = [g.box(-bar / 2, sg * width / 2 - (0.12 * bar if sg > 0 else 0.0), 0, bar, 0.12 * bar, height) for sg in (-1, 1)]
    if light:
        out += [g.box(-0.3 * bar, -width / 2 + 1, (k + 0.5) * step, 0.6 * bar, width - 2, 0.5 * bar) for k in range(n)]
    else:
        out += [g.cyl(0.32 * bar, width - 0.12 * bar, (0, -width / 2 + 0.06 * bar, (k + 0.5) * step), (0, 1, 0)) for k in range(n)]
        for z in (0.12 * height, 0.88 * height):
            for sg in (-1, 1):
                y = sg * width / 2 - (0.12 * bar if sg > 0 else 0.0)
                out.append(g.box(-150.0, y, z - bar / 2, 150.0, 0.12 * bar, bar))
    return [Part("LADDER", g.fuse(*out), color)]


def steps(count: int, width: float, rise: float = 250.0, run: float = 200.0, color=None, light: bool = False) -> list:
    """Steps with two side plates and open, grooved treads. Frame: the foot in the middle; you climb towards -x, +z up;
    the top tread lies ``count`` rises up."""
    color = color or BLACK
    depth, th = 1.15 * run, 30.0
    out = []
    p = [(0.0, 0.0), (depth * 0.6, 0.0), (depth * 0.6 - (count - 1) * run, count * rise), (-(count - 1) * run - 0.6 * depth, count * rise),
         (-(count - 1) * run - 0.6 * depth, count * rise - 0.7 * rise)]
    for sg in (-1, 1):
        out.append(across(p[::1], sg * width / 2 - (8.0 if sg > 0 else 0.0), sg * width / 2 + (0.0 if sg > 0 else 8.0)))
    for k in range(count):
        x, z = -k * run, (k + 1) * rise - th
        tread = g.box(x - depth / 2, -width / 2 + 4, z, depth, width - 8, th)
        if not light:
            m = max(3, int(depth // 45))
            w = depth / m
            tread = g.cut(tread, *[g.box(x - depth / 2 + (j + 0.25) * w, -width / 2 + 40, z - 1, 0.5 * w, width - 80, th + 2)
                                   for j in range(m)])
        out.append(tread)
    return [Part("LADDER STEPS", g.fuse(*out), color)]


def handrail(points, height: float = 1100.0, d: float = 42.0, every: float = 1500.0, color=None, light: bool = False) -> list:
    """A handrail along ``points`` (x, y, z: the floor's edge, at least two): posts at the ends, at each corner and at
    most ``every`` apart, a top rail and a knee rail, a toe board. In the points' own frame."""
    color = color or YELLOW
    pts = [np.asarray(p, float) for p in points]
    up = np.array([0.0, 0.0, 1.0])
    r = d / 2
    out, posts = [], []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / every)))
        posts += [a + (b - a) * k / n for k in range(n)]
    posts.append(pts[-1])
    rails = [(height - r, r), (0.52 * height, 0.75 * r)]
    if light:
        out = [g.beam(tuple(p), tuple(p + up * height), d, d) for p in posts]
        out += [g.beam(tuple(a + up * z), tuple(b + up * z), 1.8 * q, 1.8 * q) for z, q in rails for a, b in zip(pts, pts[1:])]
        return [Part("HANDRAIL", g.fuse(*out), color)]
    for p in posts:
        out += [g.rod(tuple(p), tuple(p + up * (height - r)), r), g.cyl(1.9 * r, 10.0, tuple(p))]
    for z, q in rails:
        out.append(_rod_chain([p + up * z for p in pts], q))
    out += [g.sphere(r, tuple(p + up * (height - r))) for p in (pts[0], pts[-1])]
    for a, b in zip(pts, pts[1:]):
        out.append(g.beam(tuple(a + up * 60.0), tuple(b + up * 60.0), 6.0, 100.0))
    return [Part("HANDRAIL", g.fuse(*out), color)]


# ---------------------------------------------------------------------------------------------------------------------
# lamps, beacon, mirror

def work_lamp(size: float = 120.0, light: bool = False) -> list:
    """A work lamp ``size`` wide on its bracket. Frame: the bracket stands on z = 0 at the origin; it shines along +x."""
    s = float(size)
    zc = 0.72 * s
    body = g.prism(round_rect(s, 0.8 * s, 0.14 * s), 0.30 * s, _face((-0.12 * s, 0, zc)))
    lens = g.prism(round_rect(0.88 * s, 0.68 * s, 0.10 * s), 0.03 * s, _face((0.18 * s, 0, zc)))
    if light:
        return [Part("WORK LAMP", g.fuse(body, g.box(-0.1 * s, -0.05 * s, 0, 0.2 * s, 0.1 * s, 0.4 * s)), BLACK),
                Part("WORK LAMP LENS", lens, LENS)]
    fins = [g.box(-0.24 * s, (k - 2) * 0.16 * s - 0.03 * s, zc - 0.30 * s, 0.13 * s, 0.06 * s, 0.60 * s) for k in range(5)]
    w, e = 0.54 * s, 0.05 * s
    bow = [g.box(-0.09 * s, -w - e, 0, 0.18 * s, 2 * (w + e), e)]
    for sg in (-1, 1):
        y0 = sg * w if sg > 0 else -w - e
        bow.append(across(hull((0, 0), 0.09 * s, (0, zc), 0.09 * s), y0, y0 + e))
        bow.append(g.cyl(0.05 * s, 0.10 * s, (0, sg * (0.48 * s) - (0.0 if sg > 0 else 0.10 * s), zc), (0, 1, 0)))
    trim = g.cut(g.prism(round_rect(s, 0.8 * s, 0.14 * s), 0.05 * s, _face((0.18 * s, 0, zc))),
                 g.prism(round_rect(0.881 * s, 0.681 * s, 0.10 * s), 0.07 * s, _face((0.17 * s, 0, zc))))
    base = g.common(bow[1], g.box(-s, -s, 0, 2 * s, 2 * s, 2 * s))
    other = g.common(bow[3], g.box(-s, -s, 0, 2 * s, 2 * s, 2 * s))
    return [Part("WORK LAMP", g.fuse(body, trim, *fins, bow[0], base, bow[2], other, bow[4]), BLACK),
            Part("WORK LAMP LENS", lens, LENS)]


def _face(origin) -> np.ndarray:
    """A frame looking along +x: its x goes along y, its y up."""
    return g.Frame(origin, (0, 1, 0), (1, 0, 0))


def beacon(d: float = 140.0, color=AMBER, light: bool = False) -> list:
    """A flashing beacon: a black foot, an amber dome ``d`` across. Frame: it stands on z = 0, z its axis."""
    r = d / 2
    if light:
        return [Part("BEACON BASE", g.cyl(r, 0.35 * d), BLACK), Part("BEACON", g.cone(0.92 * r, 0.7 * r, 0.75 * d, (0, 0, 0.35 * d)), color)]
    foot = g.revolve([(0, 0), (1.05 * r, 0), (1.05 * r, 0.12 * d), (0.80 * r, 0.16 * d), (0.80 * r, 0.26 * d), (r, 0.30 * d), (r, 0.36 * d),
                      (0, 0.36 * d)])
    ribs = []
    z = 0.36 * d
    prof = [(0, z), (0.93 * r, z)]
    n = 6
    for k in range(n):                                        # the lens rings
        a, b = z + k * 0.55 * d / n, z + (k + 1) * 0.55 * d / n
        q0, q1 = r * (0.93 - 0.03 * k), r * (0.93 - 0.03 * (k + 1))
        ribs += [("arc", (0.5 * (q0 + q1) + 0.035 * r, 0.5 * (a + b)), (q1, b))]
    top = z + 0.55 * d
    q = r * (0.93 - 0.03 * n)
    dome = g.revolve(prof + ribs + [("arc", (0.72 * q, top + 0.17 * d), (0, top + 0.24 * d))])
    return [Part("BEACON BASE", foot, BLACK), Part("BEACON", dome, color)]


def mirror(width: float = 200.0, height: float = 380.0, reach: float = 450.0, light: bool = False) -> list:
    """A mirror on a bent arm. Frame: the arm's foot at the origin on a wall square to y; the arm goes out along +y and
    up; the glass looks along -x (backwards)."""
    r = 0.045 * width
    y1 = reach - width / 2
    zc = 0.35 * height
    head = g.fuse(g.prism(round_rect(width, height, 0.18 * width), 0.16 * width, _face((0.02 * width, reach, zc))))
    glass = g.prism(round_rect(0.9 * width, 0.94 * height, 0.15 * width), 0.02 * width, _face((0.0, reach, zc)))
    x = 0.10 * width
    if light:
        arm = g.beam((x, 0, 0), (x, y1 + 5, zc), 2 * r, 2 * r)
    else:
        lo, hi = zc - 0.28 * height, zc + 0.28 * height
        arm = g.fuse(_rod_chain([(x, 0, lo), (x, 0.5 * y1, lo), (x, y1 + 5, zc - 0.1 * height)], r),
                     _rod_chain([(x, 0, hi), (x, 0.5 * y1, hi), (x, y1 + 5, zc + 0.1 * height)], r),
                     g.xform(g.prism(round_rect(4 * r, 0.56 * height + 5 * r, 1.5 * r), 0.8 * r), g.Frame((x, 0.8 * r, zc), (1, 0, 0), (0, -1, 0))))
    return [Part("MIRROR", g.fuse(head, arm), BLACK), Part("MIRROR FACE", glass, (0.75, 0.80, 0.85))]


# ---------------------------------------------------------------------------------------------------------------------
# hydraulics

def hose_fitting(d: float):
    """The crimped fitting at the end of a hose ``d`` thick, a **shape**: from the origin along +z, 2.6 d long."""
    r = d / 2
    return g.fuse(g.revolve([(0, 0), (0.62 * r, 0), (0.62 * r, 0.9 * d), (1.25 * r, 0.9 * d), (1.32 * r, d), (1.32 * r, 1.4 * d),
                             (1.22 * r, 1.45 * d), (1.32 * r, 1.5 * d), (1.32 * r, 1.9 * d), (1.22 * r, 1.95 * d), (1.32 * r, 2.0 * d),
                             (1.32 * r, 2.5 * d), (1.2 * r, 2.6 * d), (0, 2.6 * d)]),
                  g.prism(hex_profile(1.45 * d), 0.6 * d, g.T(0, 0, 0.2 * d)))


def hydraulic_hose(points, d: float = 32.0, light: bool = False) -> list:
    """A hydraulic hose as a smooth line through ``points`` (x, y, z; at least two), with a crimped steel fitting at
    both ends. In the points' own frame; the fittings lie inside the first and last bit of the line."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.collections import HArray1_gp_Pnt
    from OCP.gp import gp_Ax2, gp_Circ, gp_Vec
    pts = [np.asarray(p, float) for p in points]
    if len(pts) == 2:
        pts.insert(1, 0.5 * (pts[0] + pts[1]))
    r = d / 2
    if light:
        return [Part("HYDRAULIC HOSE", g.fuse(*[g.rod(tuple(a), tuple(b), r) for a, b in zip(pts, pts[1:])],
                                              *[g.sphere(r, tuple(p)) for p in pts[1:-1]]), HOSE)]
    u0, u1 = K.unit(pts[1] - pts[0]), K.unit(pts[-1] - pts[-2])
    ln = 2.6 * d                                              # a fitting's length
    a, b = pts[0] + u0 * ln, pts[-1] - u1 * ln
    mid = [p for p in pts[1:-1] if (p - a) @ u0 > d and (b - p) @ u1 > d]
    line = [a, *mid, b]
    h = HArray1_gp_Pnt(1, len(line))
    for k, p in enumerate(line):
        h.SetValue(k + 1, g.P(p))
    ip = GeomAPI_Interpolate(h, False, 1e-6)
    ip.Load(gp_Vec(*[float(x) for x in u0]), gp_Vec(*[float(x) for x in u1]), False)
    ip.Perform()
    wire = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(ip.Curve()).Edge()).Wire()
    ps = BRepOffsetAPI_MakePipeShell(wire)
    ps.SetMode(False)                                         # square to the line all the way, no twist
    ps.Add(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(g.P(a), g.D(u0)), float(r))).Edge()).Wire())
    ps.Build()
    ps.MakeSolid()
    hose = ps.Shape()
    out = [Part("HYDRAULIC HOSE", hose, HOSE)]
    fit = hose_fitting(d)
    for p, u in ((pts[0], u0), (pts[-1], -u1)):
        out.append(Part("HOSE FITTING", g.xform(fit, g.on_axis(p, u)), K.STEEL))
    return out


def cylinder_eye(pin_d: float, width: float, neck_d: float, neck_l: float, light: bool = False):
    """The eye at the end of a cylinder's rod or barrel, a **shape** to fuse onto it (one solid with the rod). Frame: the
    pin's axis is y through the origin; the neck goes along +x and ends ``neck_l`` from the pin, ``neck_d`` across."""
    ro = 0.98 * pin_d
    long = 2 * max(width, neck_d)                             # the pin's hole goes right through
    if light:
        return g.cut(g.fuse(g.cyl(ro, width, (0, -width / 2, 0), (0, 1, 0)), g.cyl(neck_d / 2, neck_l, (0, 0, 0), (1, 0, 0))),
                     g.cyl(pin_d / 2, long, (0, -long / 2, 0), (0, 1, 0)))
    c = 0.05 * pin_d
    ring = g.revolve([(pin_d / 2, -width / 2 + c), (pin_d / 2 + c, -width / 2), (ro - c, -width / 2), (ro, -width / 2 + c),
                      (ro, width / 2 - c), (ro - c, width / 2), (pin_d / 2 + c, width / 2), (pin_d / 2, width / 2 - c)], (0, 0, 0), (0, 1, 0))
    r1 = neck_d / 2
    # the neck: from the eye's width and height to the round end
    x0, x1 = 0.55 * pin_d, neck_l
    side = [(x0, -0.80 * ro), (x0, 0.80 * ro), (0.62 * x1 + 0.38 * x0, r1), (x1, r1), (x1, -r1), (0.62 * x1 + 0.38 * x0, -r1)]
    block = across(side, -max(width / 2 - c, 0.1 * pin_d), max(width / 2 - c, 0.1 * pin_d))
    big = math.hypot(0.80 * ro, width / 2)
    neck = g.common(block, g.fuse(g.cone(1.02 * big, 0.999 * r1, 0.80 * (x1 - x0), (x0, 0, 0), (1, 0, 0)),
                                  g.cyl(0.999 * r1, x1 - x0, (x0, 0, 0), (1, 0, 0)))) if big > r1 else \
        g.cyl(r1, x1 - x0, (x0, 0, 0), (1, 0, 0))
    nip = g.fuse(g.cyl(0.10 * pin_d, 0.22 * pin_d, (0, 0, ro - 0.05 * pin_d)), g.sphere(0.10 * pin_d, (0, 0, ro + 0.17 * pin_d)))
    return g.fuse(ring, g.cut(neck, g.cyl(ro - c, width, (0, -width / 2, 0), (0, 1, 0))), nip)


def cylinder_gland(barrel_d: float, rod_d: float, length: float = 0.0, light: bool = False):
    """The head of a barrel the rod comes out of, a **shape** to fuse onto the barrel: a collar with a ring of bolts and
    the wiper's lip. Frame: it starts at the origin on the barrel's end and goes ``length`` along +x round the rod."""
    n = length or 0.45 * barrel_d
    ri, ro = rod_d / 2 + 0.01 * rod_d + 0.5, 0.58 * barrel_d
    if light:
        return g.tube(ro, ri, n, (0, 0, 0), (1, 0, 0))
    c = 0.06 * n
    ring = g.revolve([(ri, 0), (ro, 0), (ro, 0.62 * n), (ro - c, 0.68 * n), (0.5 * (ri + ro), 0.68 * n), (0.5 * (ri + ro) - c, n),
                      (ri, n)], (0, 0, 0), (1, 0, 0))
    rb = 0.77 * ro
    b = min(0.10 * barrel_d, 0.8 * (ro - rb), 0.9 * (rb - 0.5 * (ri + ro)) + 0.02 * barrel_d)
    heads = [g.xform(g.prism(hex_profile(1.5 * b), 0.6 * b + 1), g.Rot((1, 0, 0), 45.0 * k) @ g.on_axis((0.68 * n - 1, 0, rb), (1, 0, 0)))
             for k in range(8)]
    return g.fuse(ring, *heads)


def pin(d: float, length: float, light: bool = False) -> list:
    """A pin with a collar and its keeper plate at one end. Frame: its axis is y, centred on the origin."""
    if light:
        return [Part("PIN", g.cyl(d / 2, length, (0, -length / 2, 0), (0, 1, 0)), K.STEEL)]
    c = 0.05 * d
    h = length / 2
    s = g.revolve([(0, -h), (d / 2 - c, -h), (d / 2, -h + c), (d / 2, h - 0.12 * d), (0.62 * d, h - 0.12 * d), (0.62 * d, h - 0.03 * d),
                   (0.59 * d, h), (0, h)], (0, 0, 0), (0, 1, 0))
    plate = across(round_rect(0.9 * d, 0.24 * d, 0.05 * d, (0, 0.52 * d)), h, h + 0.08 * d)
    heads = [g.xform(bolt_head(0.09 * d), g.Frame((sg * 0.3 * d, h + 0.08 * d, 0.52 * d), (1, 0, 0), (0, 1, 0))) for sg in (-1, 1)]
    return [Part("PIN", s, K.STEEL), Part("KEEPER PLATE", g.fuse(plate, *heads), K.STEEL)]


# ---------------------------------------------------------------------------------------------------------------------
# the winch

def winch(drum_r: float, width: float, rope_d: float, layers: int = 1, color=None, light: bool = False,
          name: str = "HOIST WINCH") -> list:
    """A winch: a drum with rope grooves and flanges between two stands, a gearbox and motor on the +y side.
    ``drum_r``: to the middle of the rope in its groove; ``width``: between the flanges; ``layers`` of rope the flanges hold.
    Frame: the drum's axis is y through the origin; the stands' feet stand ``winch_foot(...)`` below it."""
    color = color or K.BOOM_YELLOW
    rf = drum_r + (layers + 1.6) * rope_d                    # the flanges
    ft = max(0.05 * rf, 0.8 * rope_d)
    core = drum_r - 0.5 * rope_d
    foot = winch_foot(drum_r, rope_d, layers)
    if light:
        drum = g.fuse(g.cyl(core, width + 2, (0, -width / 2 - 1, 0), (0, 1, 0)),
                      *[g.cyl(rf, ft, (0, y, 0), (0, 1, 0)) for y in (-width / 2 - ft, width / 2)])
    else:
        pitch = 1.06 * rope_d
        n = int(width // pitch)
        z = -n * pitch / 2
        land, bot = drum_r - 0.22 * rope_d, core
        prof = [(0, -width / 2 - ft), (0.94 * rf, -width / 2 - ft), (rf, -width / 2 - 0.6 * ft), (rf, -width / 2 - 0.3 * ft),
                (0.97 * rf, -width / 2), (land, -width / 2), (land, z)]
        for k in range(n):                                    # level grooves, one beside the other
            prof += [("arc", (bot, z + (k + 0.5) * pitch), (land, z + (k + 0.94) * pitch)), (land, z + (k + 1) * pitch)]
        prof += [(land, width / 2), (0.97 * rf, width / 2), (rf, width / 2 + 0.3 * ft), (rf, width / 2 + 0.6 * ft),
                 (0.94 * rf, width / 2 + ft), (0, width / 2 + ft)]
        drum = g.revolve(_clean(prof), (0, 0, 0), (0, 1, 0))
    st = max(0.10 * rf, 12.0)
    y0 = width / 2 + ft + 0.25 * st                          # the stands' inner faces
    parts = [Part(f"{name} DRUM", drum, K.STEEL)]
    for sg in (-1, 1):
        a = sg * y0 if sg > 0 else -y0 - st
        if light:
            s = across([(-0.8 * rf, -foot), (0.8 * rf, -foot), (0.4 * rf, 0.4 * rf), (-0.4 * rf, 0.4 * rf)], a, a + st)
        else:
            web = [(-0.95 * rf, -foot), (0.95 * rf, -foot), (0.95 * rf, -foot + 0.18 * rf), (0.42 * rf, 0.30 * rf),
                   ("arc", (0.0, 0.52 * rf), (-0.42 * rf, 0.30 * rf)), (-0.95 * rf, -foot + 0.18 * rf)]
            fy = a
            s = g.fuse(across(web, a, a + st), g.box(-0.95 * rf, fy - (0.9 * st if sg < 0 else 0), -foot, 1.9 * rf, 1.9 * st, 0.6 * st),
                       g.cyl(0.36 * rf, 0.5 * st + st, (0, a - (0.5 * st if sg < 0 else 0), 0), (0, 1, 0)),
                       *[g.xform(bolt_head(0.28 * st), g.T(x * rf, (a - 0.45 * st) if sg < 0 else (a + 1.45 * st), -foot + 0.6 * st - 0.1))
                         for x in (-0.75, 0.0, 0.75)])
        parts.append(Part(f"{name} STAND", s, color))
    y1 = y0 + 1.5 * st if not light else y0 + st
    gr = 0.62 * rf
    if light:
        drive = g.fuse(g.cyl(gr, 0.5 * rf, (0, y1, 0), (0, 1, 0)), g.cyl(0.4 * gr, rf, (0, y1, 0), (0, 1, 0)))
    else:
        case = g.revolve([(0, 0), (gr, 0), (gr, 0.16 * rf), (0.86 * gr, 0.20 * rf), (0.80 * gr, 0.46 * rf), (0.5 * gr, 0.52 * rf), (0, 0.52 * rf)],
                         (0, y1, 0), (0, 1, 0))
        heads = [g.xform(bolt_head(0.05 * rf), g.Rot((0, 1, 0), 30.0 * k) @ g.Frame((0, y1 + 0.165 * rf, 0.925 * gr), (1, 0, 0), (0, 1, 0)))
                 for k in range(12)]
        motor = g.fuse(g.cyl(0.34 * gr, 0.42 * rf, (0, y1 + 0.5 * rf, 0), (0, 1, 0)),
                       g.xform(g.prism(round_rect(0.9 * gr, 0.6 * gr, 0.08 * gr), 0.30 * rf), g.Frame((0, y1 + 0.90 * rf, 0), (1, 0, 0), (0, 1, 0))),
                       *[g.cyl(0.10 * gr, 0.18 * gr, (sg * 0.24 * gr, y1 + 1.05 * rf, 0.28 * gr)) for sg in (-1, 1)])
        drive = g.fuse(case, *heads, motor)
    parts.append(Part(f"{name} DRIVE", drive, K.COUNTERWEIGHT))
    return parts


def winch_foot(drum_r: float, rope_d: float, layers: int = 1) -> float:
    """How far a winch's feet stand below its drum's axis."""
    return 1.12 * (drum_r + (layers + 1.6) * rope_d)


def _clean(prof) -> list:
    """A profile without points that repeat the one before."""
    out = []
    for p in prof:
        end = p[2] if p[0] == "arc" else p
        if out:
            q = out[-1][2] if out[-1][0] == "arc" else out[-1]
            if math.hypot(end[0] - q[0], end[1] - q[1]) < 1e-3 and p[0] != "arc":
                continue
        out.append(p)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# wheels

def tyre(r: float, w: float, rim_r: float = 0.0, light: bool = False) -> list:
    """A heavy vehicle's tyre with its tread. Frame: the axle is y, centred on the origin; outside radius ``r``, width
    ``w``, on a rim of radius ``rim_r`` (0: 0.58 r)."""
    ri = rim_r or 0.58 * r
    h, b = r - ri, w / 2
    if light:
        k = 0.16 * w
        return [Part("TYRE", g.revolve([(ri, -0.82 * b), (r - k, -b), (r, -b + k), (r, b - k), (r - k, b), (ri, 0.82 * b)], (0, 0, 0), (0, 1, 0)), K.RUBBER)]
    dp = min(0.11 * h, 0.030 * r)                             # the tread's depth
    gw = 0.045 * w                                            # a groove's half width
    def side(sg):                                             # bead, flank, shoulder
        return [(ri, sg * 0.80 * b), ("arc", (ri + 0.45 * h, sg * b), (r - 2.2 * dp, sg * 0.965 * b)), (r - 0.25 * dp, sg * 0.90 * b)]
    prof = side(-1.0)
    for c in (-0.42 * b, 0.0, 0.42 * b):
        prof += [(r, c - gw), (r - dp, c - 0.6 * gw), (r - dp, c + 0.6 * gw), (r, c + gw)]
    up = side(1.0)
    prof += [up[2], up[1][2], ("arc", up[1][1], up[0])]
    body = g.revolve(prof, (0, 0, 0), (0, 1, 0))
    n = 30                                                    # cross grooves in the shoulders, each side half a step on
    tools = []
    for sg in (-1, 1):
        for k in range(n):
            a = 360.0 / n * (k + (0.25 if sg > 0 else 0.0))
            cut = g.box(-0.018 * r, 0.42 * b + gw if sg > 0 else -1.1 * b, r - 0.8 * dp, 0.036 * r, 1.1 * b - 0.42 * b - gw, 2 * dp)
            tools.append(g.xform(cut, g.Rot((0, 1, 0), a) @ g.Rot((0, 0, 1), 14.0 * sg, (0, sg * 0.7 * b, 0))))
    return [Part("TYRE", K.largest(g.cut(body, *tools)), K.RUBBER)]


def wheel_rim(r: float, w: float, nuts: int = 10, color=None, light: bool = False) -> list:
    """The rim with its dish, holes, hub and nuts that fits ``tyre(…, rim_r=r)`` of width ``w``. Frame: as the tyre's;
    the outside is +y."""
    color = color or K.STEEL
    b = 0.80 * w / 2
    if light:
        return [Part("WHEEL RIM", g.fuse(g.tube(r - 0.5, 0.86 * r, 2 * b, (0, -b, 0), (0, 1, 0)), g.cyl(0.88 * r, 0.1 * w, (0, 0.05 * w, 0), (0, 1, 0)),
                                         g.cyl(0.32 * r, 0.75 * b, (0, 0.05 * w, 0), (0, 1, 0))), color)]
    q = r - 0.5
    ring = [(q, -b), (q, b - 0.02 * w), (0.97 * r, b), (0.90 * r, b - 0.02 * w), (0.88 * r, 0.35 * b)]
    dish = [("arc", (0.74 * r, 0.10 * b), (0.62 * r, 0.30 * b)), (0.56 * r, 0.42 * b), (0.30 * r, 0.42 * b), (0.30 * r, 0.80 * b),
            (0.27 * r, 0.90 * b), (0, 0.90 * b), (0, 0.18 * b), (0.58 * r, 0.18 * b), (0.72 * r, -0.06 * b), (0.90 * r, 0.10 * b),
            (0.93 * r, -0.4 * b), (0.90 * r, -b)]
    s = g.revolve(ring + dish, (0, 0, 0), (0, 1, 0))
    holes = [g.xform(g.cyl(0.065 * r, 2 * b, (0.76 * r, -b, 0), (0, 1, 0)), g.Rot((0, 1, 0), 360.0 / 8 * (k + 0.5))) for k in range(8)]
    m = 0.045 * r
    ends = [g.xform(g.fuse(g.prism(hex_profile(1.6 * m), 1.0 * m), g.cyl(0.55 * m, 1.7 * m)),
                    g.Rot((0, 1, 0), 360.0 / nuts * k) @ g.Frame((0.44 * r, 0.42 * b - 0.5, 0), (1, 0, 0), (0, 1, 0))) for k in range(nuts)]
    return [Part("WHEEL RIM", g.fuse(g.cut(s, *holes), *ends), color)]
