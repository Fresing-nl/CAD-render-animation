"""What goes along with a printed model (task 0871, points 6 and 7): the gap test strip, and the plate the model stands
on – a name, the scale, a logo, and if wanted a stretch of ground with a trench. NumPy + manifold3d; mm on the print."""

from __future__ import annotations

import math

import numpy as np

from . import print_joints as pj
from .print_joints import TAP_R, disc
from .print_pieces import lay, turn_up
from .print_solid import _mf, box_of, union

GAPS = (0.1, 0.2, 0.3, 0.4, 0.5)
LOGO_CELLS = 220                                      # the logo's longest side, in cells


def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return _mf().Manifold.cube(tuple(np.maximum(hi - lo, 1e-6))).translate(tuple(lo))


# ---- the gap test strip --------------------------------------------------------------------------------------------

_SEG = {"a": (0, 2, 1, 2), "b": (1, 1, 1, 2), "c": (1, 0, 1, 1), "d": (0, 0, 1, 0), "e": (0, 0, 0, 1), "f": (0, 1, 0, 2),
        "g": (0, 1, 1, 1)}
_DIGIT = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd"}


def digit(ch: str, x: float, y: float, h: float, z0: float, z1: float, w: float = 0.7):
    """A number of straight strokes, ``h`` high, its lower left corner at (x, y)."""
    s = h / 2
    if ch == ".":
        return box((x, y - w / 2, z0), (x + w, y + w / 2, z1))
    out = []
    for q in _DIGIT[ch]:
        a, b, c, d = _SEG[q]
        out.append(box((x + a * s - w / 2, y + b * s - w / 2, z0), (x + c * s + w / 2, y + d * s + w / 2, z1)))
    return union(out)


def screw_strip(pin: str = "SCREW") -> list:
    """The holes the joints really have (task 1010: a 6 mm peg says little about a 2 mm screw), upright as they are printed:
    for each gap the hole the pin goes through freely, and at the end the one it holds in – for a screw the hole it cuts its
    own thread in. ``core/print_joints`` drills the same."""
    r = 0.875 if pin == "FILAMENT" else 1.0
    H, step = 4.5, 8.0
    n = len(GAPS)
    bar = box((0, 0, 0), ((n + 1) * step + 2, 13.0, H))
    cut = [disc(r + pj.easy(g), -1, H + 1).translate((1 + step * (i + 0.5), 4.5, 0)) for i, g in enumerate(GAPS)]
    cut.append(disc(r + 0.05 if pin in ("FILAMENT", "ROD") else TAP_R, -1, H + 1).translate((1 + step * (n + 0.5), 4.5, 0)))
    for i, g in enumerate(GAPS):
        for k, ch in enumerate(f"0.{int(round(g * 10))}"):
            cut.append(digit(ch, 1 + step * (i + 0.5) - 2.9 + (0.0, 2.6, 3.9)[k], 8.8, 2.8, H - 0.6, H + 1))
    return [("Screw test" if pin in ("SCREW", "PLACE") else "Pin test", bar - union(cut))]


def slide_test(gap: float, eye: float = 1.4) -> list:
    """A short slide exactly as the model gets it, both sides as they lie on the bed: does it go in from the open end, run,
    and does the screw's head hold it?"""
    P, C = box((0, 0, 0), (34, 3, 13)), box((4, 3 + gap, 0), (18, 13, 13))
    link = pj.Link("Slide test", "SLIDE", (11, 3, 6.5), (1, 0, 0), 0, 1, 0.0, 12.0)
    made, p, c = pj.make(link, P, C, pj.Sizes(gap=gap, eye=eye))
    out, x = [], 0.0
    for name, m in (("Slide test, the side that stays", p), ("Slide test, the side that moves", c)):
        up, _score = lay(m, [made.lie])
        m = pj.moved(m, turn_up(up))
        a, b = box_of(m)
        out.append((name, m.translate((x - a[0], -a[1], -a[2]))))
        x += (b - a)[0] + 14.0
    return out


def test_set(st: dict, made: list) -> list:
    """All of the test print, laid out: the strip and its peg, the holes for the pins, and a slide when the model has one."""
    rows = [gap_strip()]
    if any(m.style not in ("THREAD", "SLIDE") for m in made) or not made:
        rows.append(screw_strip(st["pin"]))
    if any(m.style == "SLIDE" for m in made):
        try:
            rows.append(slide_test(st["gap"]))
        except pj.TooSmall:
            pass
    out, y = [], 0.0
    for row in rows:
        out += [(n, m.translate((0, y - min(box_of(q)[0][1] for _n, q in row), 0))) for n, m in row]
        y = max(box_of(m)[1][1] for _n, m in out) + 14.0
    return out


def gap_strip(pin: float = 6.0) -> list:
    """[(name, solid)]: a bar with, for each gap, a disc printed in place and a hole for the loose peg.

    The disc is held by its shape (narrow in the middle), so it can turn but not fall out; a slot across it takes a
    screwdriver. The peg is the same everywhere, only the holes differ."""
    mf = _mf()
    H, step = 3.4, 13.0
    n = len(GAPS)
    bar = box((0, 0, 0), (n * step + 2, 27.0, H))
    discs, cut, marks = [], [], []

    def spool(r, g, z0=0.0, z1=H):
        """Wide at both ends, 1 mm less in the middle (45 degrees)."""
        m = (z0 + z1) / 2
        low = mf.Manifold.cylinder(m - z0, r + g, r + g - 1.0, 48).translate((0, 0, z0))
        top = mf.Manifold.cylinder(z1 - m, r + g - 1.0, r + g, 48).translate((0, 0, m))
        return low + top
    for i, g in enumerate(GAPS):
        x = 1 + step * (i + 0.5)
        far = g * math.sqrt(2.0)                              # g square to the slanted wall
        cut.append(spool(4.2, far).translate((x, 6.5, 0)))
        slot = box((-2.8, -0.45, H - 1.6), (2.8, 0.45, H + 1))
        discs.append((spool(4.2, 0.0) - slot).translate((x, 6.5, 0)))
        cut.append(disc(pin / 2 + g, -1, H + 1, 48).translate((x, 17.0, 0)))
        for k, ch in enumerate(f"0.{int(round(g * 10))}"):
            marks.append(digit(ch, x - 3.2 + (0.0, 2.9, 4.3)[k], 22.6, 3.0, H - 0.6, H + 1))
    strip = bar - union(cut) - union(marks)
    peg = disc(pin / 2, 0, 9.0, 48) + disc(pin / 2 + 2.2, 0, 2.0, 6)
    return [("Gap test strip", strip + union(discs)), ("Gap test peg", peg.translate((n * step + 10, 8, 0)))]


# ---- names and logos -----------------------------------------------------------------------------------------------

def flat_from_triangles(V, T):
    """Triangles in the plane (a text's face) as one outline."""
    mf = _mf()
    P = np.asarray(V, float)[:, :2][np.asarray(T, int)]
    a = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0])
    P = np.where(a[:, None, None] < 0, P[:, ::-1], P)[np.abs(a) > 1e-12]
    if not len(P):
        return mf.CrossSection()
    c = mf.CrossSection([p for p in P], mf.FillRule.NonZero)
    return c.offset(0.01, mf.JoinType.Miter, 2.0)


def flat_from_mask(mask, width: float, height: float):
    """A picture (rows top first, True = there) as an outline that fits width x height, its corner at (0, 0)."""
    mf = _mf()
    m = np.asarray(mask, bool)
    ys, xs = np.nonzero(m)
    if not len(ys):
        return mf.CrossSection(), (0.0, 0.0)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = max(1, math.ceil(max(m.shape) / LOGO_CELLS))
    if k > 1:
        h, w = (m.shape[0] // k) * k, (m.shape[1] // k) * k
        m = m[:h, :w].reshape(h // k, k, w // k, k).mean((1, 3)) >= 0.5
    s = min(width / m.shape[1], height / m.shape[0])
    rows = []
    e = 0.02
    for i, row in enumerate(m):
        d = np.diff(np.concatenate([[0], row.astype(int), [0]]))
        for a, b in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]):
            y1 = m.shape[0] - i
            rows.append(np.array([[a - e, y1 - 1 - e], [b + e, y1 - 1 - e], [b + e, y1 + e], [a - e, y1 + e]]) * s)
    c = mf.CrossSection(rows, mf.FillRule.NonZero)
    r = 0.6 * s                                               # the steps of the picture's cells made smooth
    c = c.offset(r, mf.JoinType.Round).offset(-2 * r, mf.JoinType.Round).offset(r, mf.JoinType.Round).simplify(0.05 * s)
    return c, (m.shape[1] * s, m.shape[0] * s)


def base_plate(lo, hi, opts: dict, texts: list, logo, wall: float, lanes: list, trench, notes: list) -> list:
    """The plate under a model whose footprint is ``lo`` … ``hi`` (x, y) and which stands on z = 0.

    ``texts`` = [(V, T)] – one line each, drawn 1 high; ``lanes`` = [(centre (x, y), half length, half width, direction,
    slope)] the ramps under loose track sets; ``trench`` = (lo, hi, depth) or None. → [(name, solid, colour key)]."""
    mf = _mf()
    thick = max(2.4, 3 * wall)
    sunk = min(0.8, thick / 3)
    raised = opts.get("letters", "RAISED") == "RAISED"
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    edge = 8.0
    if trench is not None:
        lo, hi = np.minimum(lo, trench[0][:2]), np.maximum(hi, trench[1][:2])
    a, b = lo - edge, hi + edge
    lines = []
    h = float(opts.get("letter", 7.0))
    for n, (V, T) in enumerate(texts):
        c = flat_from_triangles(V, T)
        if c.is_empty():
            continue
        x0, y0, x1, y1 = c.bounds()
        s = (h if n == 0 else 0.62 * h)
        room = (b - a)[0] - 12 - (0 if logo is None else 3.2 * h)
        s = min(s, room / max(x1 - x0, 1e-6))
        if s < 2.0:
            notes.append(("thin", "Base plate", f"no room for line {n + 1} of the text: use a shorter name or a bigger model"))
            continue
        lines.append((c.scale((s, s)), s, (x0 * s, y0 * s, x1 * s, y1 * s)))
        if s * 0.12 < wall * 0.5:
            notes.append(("thin", "Base plate", f"the letters of line {n + 1} are only {s:.1f} mm high: too thin to print "
                                                "cleanly, use a shorter name"))
    strip = sum(1.45 * s for _c, s, _b in lines) + (4.0 if lines or logo is not None else 0.0)
    if logo is not None:
        strip = max(strip, 2.4 * h + 3)
    a[1] -= strip
    down = trench[2] if trench is not None else 0.0
    drop = max([down] + [n[1] * math.tan(abs(n[4])) for n in lanes])
    under = drop + max(1.6, 2 * wall) if drop > 0 else 0.0
    z0 = -max(thick, under)
    plate = box((*a, z0), (*b, 0.0))
    marks = []
    y = a[1] + strip - 2.0
    for c, s, (x0, y0, x1, y1) in lines:
        y -= 1.45 * s
        marks.append(c.translate((a[0] + 6 - x0, y + 0.35 * s)))
    if logo is not None:
        c, (w, hh) = flat_from_mask(logo, 3.0 * h, strip - 4)
        if not c.is_empty():
            marks.append(c.translate((b[0] - 5 - w, a[1] + 2 + (strip - 4 - hh) / 2)))
    for (cx, cy), half, wide, d, slope in lanes:              # the ramp: up at one end, down at the other
        d = np.asarray(d, float)
        t = np.array([-d[1], d[0]])
        rise = half * math.tan(slope)
        c0 = np.array([cx, cy])
        q = [c0 - d * half - t * wide, c0 + d * half - t * wide, c0 + d * half + t * wide, c0 - d * half + t * wide]
        plate = plate - _hull([(*p, z) for p in q for z in (z0 + 0.8, 1.0)])
        top = [-rise, rise, rise, -rise]
        plate = plate + _hull([(*p, z) for p, u in zip(q, top) for z in (z0, u)])
    if trench is not None:
        plate = plate - box((*trench[0][:2], -down), (*trench[1][:2], 50.0))
    if marks:
        flat = marks[0]
        for m in marks[1:]:
            flat = flat + m
        if raised:
            plate = plate + flat.extrude(sunk + 0.8).translate((0, 0, -sunk))
        else:
            plate = plate - flat.extrude(sunk + 1).translate((0, 0, -sunk))
    return [("Base plate", plate)]


def _hull(P):
    return _mf().Manifold.hull_points(np.asarray(P, float))


__all__ = ["GAPS", "gap_strip", "screw_strip", "slide_test", "test_set", "base_plate", "flat_from_mask", "flat_from_triangles", "box", "box_of"]
