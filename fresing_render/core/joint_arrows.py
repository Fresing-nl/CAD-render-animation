"""The shown joint's arrow as plain shapes (task 0502, owner's picks 4 Dec 2026). No Blender: tests call this.

``shapes(...)`` turns one joint – its frame (origin + the frame's three axes in world space), its kind, its value now,
its limits or None – and the user's style into plain lists in world units, which ``blender/joint_show.py`` draws:

* ``lines`` (the arrow's strokes, 3 px), ``thick`` (a travel bar's filled part, 7 px), ``thin`` (a range wedge's
  edges, 1.5 px) – each a flat list of points, two per piece;
* ``light`` / ``dark`` – the triangles of a solid arrow (and the new styles' cone heads) in its two tones (three points each, wound so their front faces
  the outside: back faces are culled), ``fill`` – the see-through range wedge;
* ``dots`` – the points that mark where the joint is now;
* ``label_at`` – where the label goes (near the arrow's tip), ``centre`` – the middle of the drawing (the label is put
  on the side away from it, so it never covers the arrow).

The slide styles: ``LIMITS`` (★ both ways + limits) · ``LINE`` (the arrow of 0290) · ``SOLID`` · ``BAR``.
The rotate styles: ``LIMITS`` (★ curved + limits) · ``CURVED`` · ``RING`` (the axis arrow + ring of 0290) · ``SOLID``.

Angles: a rotate joint turns the right-hand way about the frame's z axis; the turning plane is the frame's x / y
(stable – the frame ``joints.create(frame_world=…)`` keeps). ``ref`` = the direction in that plane of the moved parts
at the CAD position (radians from x), so the line "now" lies along the boom; 0 when there is none.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

SLIDE_STYLES = ("LIMITS", "LINE", "SOLID", "BAR")
ROTATE_STYLES = ("LIMITS", "CURVED", "RING", "SOLID")
SIZES = {"AUTO": 1.0, "SMALL": 0.6, "LARGE": 1.6}
ARC = math.radians(270.0)                   # the curved arrow: three quarters of a turn
ARC_STEPS = 36
WEDGE_STEPS = 48
SIDES = 8                                   # a solid shaft's sides
LIGHT_DIR = (0.30, 0.45, 0.84)              # the two tones of a solid: faces towards this are light


@dataclass
class Style:
    slide: str = "LIMITS"
    rotate: str = "LIMITS"
    size: str = "AUTO"


@dataclass
class Shapes:
    lines: list = field(default_factory=list)
    thick: list = field(default_factory=list)
    thin: list = field(default_factory=list)
    light: list = field(default_factory=list)
    dark: list = field(default_factory=list)
    fill: list = field(default_factory=list)
    dots: list = field(default_factory=list)
    label_at: tuple = (0.0, 0.0, 0.0)
    centre: tuple = (0.0, 0.0, 0.0)
    numbers: list = field(default_factory=list)     # task 0551h: [(point, text)] – the limits' values at the wedge's /
    #                                                 the bars' ends (the text comes from the caller: its unit)
    heads: tuple = (False, False)                   # a turn arrow's heads: (at its start, at its end) – task 0551h

    def points(self) -> int:
        return sum(len(x) for x in (self.lines, self.thick, self.thin, self.light, self.dark, self.fill, self.dots))


# ---------------------------------------------------------------------------
# small vector helpers (tuples)
# ---------------------------------------------------------------------------

def _add(*vs):
    return tuple(sum(c) for c in zip(*vs))


def _mul(v, s):
    return (v[0] * s, v[1] * s, v[2] * s)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(v):
    n = math.sqrt(_dot(v, v))
    return _mul(v, 1.0 / n) if n > 1e-12 else (0.0, 0.0, 1.0)


def plane_axes(x, y, z) -> tuple:
    """(u, v, w): the frame's axes made exactly square, w = the joint's axis, u from the frame's x (never a direction
    made up from w alone, which turns with tiny changes of a vertical axis)."""
    w = _unit(z)
    u = _sub(x, _mul(w, _dot(x, w)))
    if _dot(u, u) < 1e-18:                  # x along the axis (a broken frame): take y
        u = _sub(y, _mul(w, _dot(y, w)))
    if _dot(u, u) < 1e-18:
        u = (1.0, 0.0, 0.0) if abs(w[0]) < 0.9 else (0.0, 1.0, 0.0)
        u = _sub(u, _mul(w, _dot(u, w)))
    u = _unit(u)
    return u, _cross(w, u), w


def ref_angle(local_point) -> float:
    """The angle in the turning plane (radians from the frame's x) of a point in the joint's own coordinates – the
    moved parts' centre –; 0 when it lies on the axis."""
    x, y = float(local_point[0]), float(local_point[1])
    return math.atan2(y, x) if x * x + y * y > 1e-12 else 0.0


def clamp_range(lo: float, hi: float) -> tuple:
    """A rotate joint's range drawn at most one whole turn (a wider range: centred on its middle)."""
    lo, hi = min(lo, hi), max(lo, hi)
    if hi - lo > 2 * math.pi:
        mid = 0.5 * (lo + hi)
        lo, hi = mid - math.pi, mid + math.pi
    return lo, hi


# ---------------------------------------------------------------------------
# pieces
# ---------------------------------------------------------------------------

def _head(out: list, tip, d, u, v, h) -> None:
    """Four strokes back from ``tip`` against ``d``."""
    for s in (u, _mul(u, -1), v, _mul(v, -1)):
        out += [tip, _add(tip, _mul(d, -h), _mul(s, h * 0.45))]


def _cross_at(out: list, p, u, v, h) -> None:
    for s in (u, v):
        out += [_add(p, _mul(s, -h)), _add(p, _mul(s, h))]


def _circle(o, u, v, r, t):
    return _add(o, _mul(u, r * math.cos(t)), _mul(v, r * math.sin(t)))


def _tangent(u, v, t):
    return _add(_mul(u, -math.sin(t)), _mul(v, math.cos(t)))


def _tri(sh: Shapes, a, b, c) -> None:
    """One triangle of a solid, in the tone its face normal gives."""
    n = _cross(_sub(b, a), _sub(c, a))
    (sh.light if _dot(n, LIGHT_DIR) >= 0.0 else sh.dark).extend((a, b, c))


def _quad(sh: Shapes, a, b, c, d) -> None:
    _tri(sh, a, b, c)
    _tri(sh, a, c, d)


def _tube(sh: Shapes, a, b, u, v, r) -> None:
    """A shaft of ``SIDES`` sides from ``a`` to ``b`` (u, v square to it), with its end caps."""
    ring = [(_mul(u, r * math.cos(2 * math.pi * k / SIDES)), _mul(v, r * math.sin(2 * math.pi * k / SIDES)))
            for k in range(SIDES)]
    pa = [_add(a, x, y) for x, y in ring]
    pb = [_add(b, x, y) for x, y in ring]
    for k in range(SIDES):
        n = (k + 1) % SIDES
        _quad(sh, pa[k], pa[n], pb[n], pb[k])
    for k in range(1, SIDES - 1):
        _tri(sh, pa[0], pa[k + 1], pa[k])
        _tri(sh, pb[0], pb[k], pb[k + 1])


def _cone(sh: Shapes, base, tip, u, v, r) -> None:
    ring = [_add(base, _mul(u, r * math.cos(2 * math.pi * k / SIDES)), _mul(v, r * math.sin(2 * math.pi * k / SIDES)))
            for k in range(SIDES)]
    for k in range(SIDES):
        n = (k + 1) % SIDES
        _tri(sh, ring[k], ring[n], tip)
        _tri(sh, base, ring[n], ring[k])


# ---------------------------------------------------------------------------
# slide joints
# ---------------------------------------------------------------------------

def _tip(sh: Shapes, tip, d, u, v, h) -> None:
    """A small solid cone as an arrow's head (the new styles; the 0290 looks keep their four strokes)."""
    _cone(sh, _add(tip, _mul(d, -h)), tip, u, v, h * 0.34)


def _two_way(sh: Shapes, a, b, d, u, v, h) -> None:
    sh.lines += [_add(a, _mul(d, h * 0.9)), _add(b, _mul(d, -h * 0.9))]
    _tip(sh, b, d, u, v, h)
    _tip(sh, a, _mul(d, -1), u, v, h)


def _slide(sh: Shapes, o, u, v, d, size, value, limits, style, end_texts=None) -> None:
    now = _add(o, _mul(d, value))
    h = size * 0.15
    if style == "LINE":                     # the arrow of task 0290, unchanged
        a, b = _add(o, _mul(d, -size * 0.6)), _add(o, _mul(d, size))
        sh.lines += [a, b]
        _head(sh.lines, b, d, u, v, h)
        sh.label_at, sh.centre = b, o
        return
    if style == "SOLID":
        tip = _add(now, _mul(d, size))
        base = _add(now, _mul(d, size * 0.74))
        _tube(sh, now, base, u, v, size * 0.025)
        _cone(sh, base, tip, u, v, size * 0.075)
        sh.label_at, sh.centre = tip, now
        return
    if limits is None:                      # both ways, centred on now (LIMITS and BAR alike)
        a, b = _add(now, _mul(d, -size * 0.8)), _add(now, _mul(d, size * 0.8))
        _two_way(sh, a, b, d, u, v, h)
        sh.dots.append(now)
        sh.label_at, sh.centre = b, now
        return
    lo, hi = min(limits), max(limits)
    plo, phi = _add(o, _mul(d, lo)), _add(o, _mul(d, hi))
    bar = size * 0.12
    if style == "BAR":
        sh.lines += [plo, phi]                                  # the rail
        cl = min(max(value, lo), hi)
        if cl > lo:
            sh.thick += [plo, _add(o, _mul(d, cl))]             # filled up to now
        _cross_at(sh.lines, plo, u, v, bar * 0.6)
        _cross_at(sh.lines, phi, u, v, bar * 0.6)
        _cross_at(sh.lines, now, u, v, bar * 1.2)               # the marker at now
        plus = _add(phi, _mul(d, bar * 1.6))                    # "+" beyond the positive end
        _cross_at(sh.lines, plus, u, _mul(d, 1.0), bar * 0.5)
        _numbers(sh, end_texts, _add(plo, _mul(u, bar * 0.9)), _add(phi, _mul(u, bar * 0.9)))
        sh.dots.append(now)
        sh.label_at, sh.centre = plus, _mul(_add(plo, phi), 0.5)
        return
    # LIMITS (★): both ways, a cross-bar at each limit, a dot at now; the heads stick out past the bars
    ext = h * 0.8
    a, b = _add(plo, _mul(d, -ext)), _add(phi, _mul(d, ext))
    _two_way(sh, a, b, d, u, v, h)
    _cross_at(sh.lines, plo, u, v, bar)
    _cross_at(sh.lines, phi, u, v, bar)
    _numbers(sh, end_texts, _add(plo, _mul(u, bar * 1.2)), _add(phi, _mul(u, bar * 1.2)))
    sh.dots.append(now)
    sh.label_at, sh.centre = b, _mul(_add(plo, phi), 0.5)


# ---------------------------------------------------------------------------
# rotate joints
# ---------------------------------------------------------------------------

def heads_for(value: float, limits) -> tuple:
    """(head at the arrow's start, head at its end) for a turn arrow (task 0551h): a head on each way the joint can
    still go from its value now – both when it has no limits or room on both sides, one when it stands at a limit (the
    positive way only at the lower limit, the negative way only at the upper). A joint whose range is one point keeps
    the positive head."""
    if limits is None:
        return (True, True)
    lo, hi = min(limits), max(limits)
    tol = 1e-6
    neg, pos = value > lo + tol, value < hi - tol
    return (neg, pos) if (neg or pos) else (False, True)


def _curved(sh: Shapes, o, u, v, w, r, start, h, heads=(False, True)) -> tuple:
    """The ¾ arrow from angle ``start`` the positive way, with a head at its end and, with ``heads[0]``, at its start
    too; returns its tip (the positive end)."""
    pts = [_circle(o, u, v, r, start + ARC * k / ARC_STEPS) for k in range(ARC_STEPS + 1)]
    for p, q in zip(pts, pts[1:]):
        sh.lines += [p, q]
    end = start + ARC
    tip = pts[-1]
    t = _tangent(u, v, end)
    radial = _unit(_sub(tip, o))
    if heads[1]:
        _cone(sh, _add(tip, _mul(t, -h)), _add(tip, _mul(t, h * 0.25)), radial, w, h * 0.34)
    if heads[0]:
        t0 = _tangent(u, v, start)
        p0 = pts[0]
        _cone(sh, _add(p0, _mul(t0, h)), _add(p0, _mul(t0, -h * 0.25)), _unit(_sub(p0, o)), w, h * 0.34)
    sh.heads = tuple(bool(x) for x in heads)
    return tip


def _numbers(sh: Shapes, end_texts, lo_at, hi_at) -> None:
    """The limits' two numbers at their ends (task 0551h); nothing when the caller gave none."""
    if end_texts and len(end_texts) == 2:
        sh.numbers += [(lo_at, str(end_texts[0])), (hi_at, str(end_texts[1]))]


def _pivot(sh: Shapes, o, u, v, w, size) -> None:
    """A small cross at the pivot: a stroke along the axis and two in the turning plane."""
    sh.lines += [_add(o, _mul(w, -size * 0.12)), _add(o, _mul(w, size * 0.12))]
    _cross_at(sh.lines, o, u, v, size * 0.06)


def _rotate(sh: Shapes, o, u, v, w, size, value, limits, style, ref, end_texts=None) -> None:
    h = size * 0.15
    if style == "RING":                     # the axis arrow + ring of task 0290, unchanged
        a, b = _add(o, _mul(w, -size * 0.6)), _add(o, _mul(w, size))
        sh.lines += [a, b]
        _head(sh.lines, b, w, u, v, h)
        r = size * 0.3
        pts = [_circle(o, u, v, r, 2 * math.pi * k / 32) for k in range(33)]
        for p, q in zip(pts, pts[1:]):
            sh.lines += [p, q]
        sh.label_at, sh.centre = b, o
        return
    now = ref + value
    r = size * 0.3
    start = now - ARC / 2                   # centred on where the joint is now: it turns with it
    if style == "SOLID":
        _band(sh, o, u, v, w, r, start, size)
        sh.label_at, sh.centre = _circle(o, u, v, r * 1.25, start + ARC), o
        return
    tip = _curved(sh, o, u, v, w, r, start, h * 0.8, heads_for(value, limits))
    _pivot(sh, o, u, v, w, size)
    sh.label_at, sh.centre = _add(tip, _mul(_unit(_sub(tip, o)), size * 0.08)), o
    if style != "LIMITS" or limits is None:
        return
    lo, hi = clamp_range(*limits)
    R = size * 0.45
    pts = [_circle(o, u, v, R, ref + lo + (hi - lo) * k / WEDGE_STEPS) for k in range(WEDGE_STEPS + 1)]
    for p, q in zip(pts, pts[1:]):
        sh.fill += [o, p, q]
    sh.thin += [o, pts[0], o, pts[-1]]
    _numbers(sh, end_texts, _circle(o, u, v, R * 1.16, ref + lo), _circle(o, u, v, R * 1.16, ref + hi))
    for p, q in zip(pts, pts[1:]):
        sh.thin += [p, q]
    end = _circle(o, u, v, R * 1.08, now)
    sh.lines += [o, end]                    # the line at the angle now
    sh.dots.append(_circle(o, u, v, R, now))
    sh.label_at, sh.centre = end, o


def _band(sh: Shapes, o, u, v, w, r, start, size) -> None:
    """A solid curved arrow: a band of square section along the ¾ arc and a four-sided head."""
    half_w, half_t = size * 0.03, size * 0.015
    n = ARC_STEPS

    def corners(t, rr=r):
        c = _circle(o, u, v, rr, t)
        rad = _unit(_sub(c, o))
        return [_add(c, _mul(rad, half_t), _mul(w, half_w)), _add(c, _mul(rad, -half_t), _mul(w, half_w)),
                _add(c, _mul(rad, -half_t), _mul(w, -half_w)), _add(c, _mul(rad, half_t), _mul(w, -half_w))]

    body_end = start + ARC * 0.9
    rings = [corners(start + (body_end - start) * k / n) for k in range(n + 1)]
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            m = (k + 1) % 4
            _quad(sh, a[k], b[k], b[m], a[m])
    first = rings[0]
    _quad(sh, first[0], first[1], first[2], first[3])     # the start's cap faces back along the arc
    # the head: a pyramid from the band's end, twice as wide, to a tip along the arc
    tip = _circle(o, u, v, r, start + ARC)
    c = _circle(o, u, v, r, body_end)
    rad = _unit(_sub(c, o))
    hw, ht = half_w * 2.4, half_t * 2.4 + size * 0.03
    base = [_add(c, _mul(rad, ht), _mul(w, hw)), _add(c, _mul(rad, -ht), _mul(w, hw)),
            _add(c, _mul(rad, -ht), _mul(w, -hw)), _add(c, _mul(rad, ht), _mul(w, -hw))]
    for k in range(4):
        m = (k + 1) % 4
        _tri(sh, base[k], tip, base[m])
    _quad(sh, base[0], base[1], base[2], base[3])


# ---------------------------------------------------------------------------
# the one call
# ---------------------------------------------------------------------------

def shapes(origin, axes, size: float, kind: str, value: float, limits=None, style: Style | None = None,
           ref: float = 0.0, end_texts=None) -> Shapes:
    """The arrow of one joint. ``axes`` = the frame's (x, y, z) in world space (z = the joint's axis); ``size`` = the
    auto size (35 % of the moved parts); ``value`` in m or radians from the CAD position; ``limits`` = (lo, hi) or
    None; ``ref`` (rotate) = the moved parts' direction in the turning plane. ``end_texts`` (task 0551h) = the two
    numbers ("−10°", "60°") put at the limits' ends – the lower end's, then the upper's – in the user's unit; the
    shapes only place them (``Shapes.numbers``)."""
    style = style or Style()
    size = float(size) * SIZES.get(style.size, 1.0)
    u, v, w = plane_axes(*axes)
    o = tuple(float(c) for c in origin)
    sh = Shapes()
    if kind == "ROTATE":
        _rotate(sh, o, u, v, w, size, float(value), limits, style.rotate if style.rotate in ROTATE_STYLES else "LIMITS",
                float(ref), end_texts)
    else:
        _slide(sh, o, u, v, w, size, float(value), limits, style.slide if style.slide in SLIDE_STYLES else "LIMITS",
               end_texts)
    return sh


def outline(tris: list) -> list:
    """Every edge of the triangles as line pieces: drawn wide and dark under a solid, only its rim stays seen."""
    out = []
    for k in range(0, len(tris) - 2, 3):
        a, b, c = tris[k], tris[k + 1], tris[k + 2]
        out += [a, b, b, c, c, a]
    return out


def label_text(name: str, value_text: str) -> str:
    """'Boom · 35.0°' – the joint's name and its value as the joint's panel shows it."""
    return f"{name} · {value_text}" if name else value_text


def label_box(anchor, centre, text_w: float, text_h: float, pad: float, gap: float, region_w: float,
              region_h: float) -> tuple:
    """(x, y) of the label's text in the view (pixels): beside ``anchor`` on the side away from ``centre`` (the arrow's
    middle as seen), ``gap`` px off, kept inside the view."""
    ax, ay = anchor
    dx, dy = ax - centre[0], ay - centre[1]
    n = math.hypot(dx, dy)
    dx, dy = (dx / n, dy / n) if n > 1e-6 else (1.0, 0.0)
    x = ax + dx * gap + (0.0 if dx >= 0 else -text_w) - (text_w * 0.5 if abs(dx) < 0.4 else 0.0)
    y = ay + dy * gap + (0.0 if dy >= 0 else -text_h) - (text_h * 0.5 if abs(dy) < 0.4 else 0.0)
    x = min(max(x, pad), max(pad, region_w - text_w - pad))
    y = min(max(y, pad), max(pad, region_h - text_h - pad))
    return x, y
