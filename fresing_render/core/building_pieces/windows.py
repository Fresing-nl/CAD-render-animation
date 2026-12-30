"""Windows (task 1018c): the frame with its profile, casements and sashes, glazing bars, leaded lights, shop windows, louvres and
open bays. Everything lies ``depth`` behind the wall's face; one pane per window stands behind all its bars, so 1018b's glass
draws one room behind it."""

from __future__ import annotations

import math

from .mesh import outline, rise, top_at

FRAME = ("frame", "{frame}")
LEAD = ("frame", "iron black")
SASH = 0.012            # m: how far a casement stands back behind its frame
PANE = 0.045            # m: how far the glass stands back behind it


def between(pts, z: float) -> tuple:
    """(left, right) of a shape at height z."""
    xs = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        if (a[1] - z) * (b[1] - z) < 0 or a[1] == z:
            xs.append(a[0] if a[1] == b[1] else a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]))
    return (min(xs), max(xs)) if len(xs) > 1 else (0.0, 0.0)


def glass_look(op) -> tuple:
    g = op.word("glass", "clear")
    if g in ("frosted", "stained"):
        return "glass", "frosted"
    if g == "mirror":
        return "glass", "office"
    return "glass", "shop" if op.kind == "shop" else "office" if op.use == "work" else op.use


def pane(op, pts, y, look=None) -> None:
    """One sheet of glass behind everything (the body's own, for its number)."""
    op.tag("glass")
    op.body.face([(x, y, z) for x, z in pts], look or glass_look(op), [(x, z) for x, z in pts], pane=list(pts),
                 window=(op.w, op.h, 0.0))


def leads(op, x0, x1, z0, z1, y, shape=None) -> None:
    """Leaded lights: thin strips just before the glass."""
    m = op.shared
    op.tag("frame")
    nx, nz = max(1, round((x1 - x0) / 0.15)), max(1, round((z1 - z0) / 0.19))
    for k in range(1, nx):
        x = x0 + (x1 - x0) * k / nx
        t = min(z1, top_at(shape, x)) if shape else z1
        if t - z0 > 0.03:
            m.face([(x - .004, y, z0), (x + .004, y, z0), (x + .004, y, t), (x - .004, y, t)], LEAD)
    for k in range(1, nz):
        z = z0 + (z1 - z0) * k / nz
        a, b = between(shape, z) if shape else (x0, x1)
        a, b = max(a, x0), min(b, x1)
        if b - a > 0.03:
            m.face([(a, y - .0015, z - .004), (b, y - .0015, z - .004), (b, y - .0015, z + .004), (a, y - .0015, z + .004)], LEAD)


def leaf(op, x0, x1, z0, z1, y, bars=0, across=0, leaded=False, s=0.045) -> None:
    """A casement: its own frame with a bevel, its bars. ``y`` = its face."""
    m = op.shared
    s = min(s, (x1 - x0) * 0.22, (z1 - z0) * 0.22)
    a = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    i = [(x0 + s, z0 + s), (x1 - s, z0 + s), (x1 - s, z1 - s), (x0 + s, z1 - s)]
    m.ring(a, i, y, y + 0.04, FRAME, y_front_in=y + 0.008)
    xa, xb, za, zb = x0 + s, x1 - s, z0 + s, z1 - s
    for k in range(1, bars + 1):
        x = xa + (xb - xa) * k / (bars + 1)
        m.box(x - .011, x + .011, y + .010, y + .04, za, zb, FRAME, skip="bud")
    for k in range(1, across + 1):
        z = za + (zb - za) * k / (across + 1)
        m.box(xa, xb, y + .0112, y + .04, z - .011, z + .011, FRAME, skip="blr")
    if leaded:
        leads(op, xa, xb, za, zb, y + PANE - SASH - 0.004)


def _bar(m, x0, x1, z0, z1, y) -> None:
    m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], FRAME)


def glazing(op, x0=0.0, x1=None, z0=0.0, z1=None, y=None, frame=True) -> None:
    """The window itself in a right-angled hole: frame, mullions, the upper lights' rail, casements, bars, glass."""
    m, f = op.shared, op.f
    x1, z1, y = op.w if x1 is None else x1, op.h if z1 is None else z1, op.depth if y is None else y
    f = min(f, (x1 - x0) * 0.2, (z1 - z0) * 0.2)
    n = max(1, int(op.word("leaves", 1)))
    n = min(n, max(1, int((x1 - x0 - f) / 0.22)))
    top = float(op.word("top", 0.0))
    bars, across = int(op.word("bars", 0)), int(op.word("bars_across", 0))
    sash = op.word("opens", "casement") == "sash"
    leaded = op.word("glass", "clear") in ("leaded", "stained")
    op.tag("frame")
    out, inn = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [(x0 + f, z0 + f), (x1 - f, z0 + f), (x1 - f, z1 - f), (x0 + f, z1 - f)]
    mull = f * 0.75
    cols = [x0 + f + (x1 - x0 - 2 * f + mull) * k / n for k in range(n + 1)]              # each leaf from cols[k] to cols[k+1] - mull
    zt = z0 + f + (z1 - z0 - 2 * f) * (1 - top) if top > 0.05 else None
    if not op.full:                                                # what shows from the street: the frame's face, the thick bars
        if frame:
            m.ring(out, inn, y, y, FRAME)
        for k in range(1, n):
            _bar(m, cols[k] - mull, cols[k], inn[0][1], inn[2][1], y - .002)
        if zt or sash:
            zz = zt or (z0 + z1) / 2
            _bar(m, inn[0][0], inn[1][0], zz - mull / 2, zz + mull / 2, y - .004)
        pane(op, inn, y)
        return
    if frame:
        m.ring(out, inn, y, y + 0.05, FRAME)
    for k in range(1, n):
        m.box(cols[k] - mull, cols[k], y + .001, y + .05, inn[0][1], inn[2][1], FRAME, skip="bud")
    if zt:
        m.box(inn[0][0], inn[1][0], y - .012, y + .05, zt - mull / 2, zt + mull / 2, FRAME, skip="b")
    for k in range(n):
        a, b = cols[k], cols[k + 1] - mull
        lo, hi = inn[0][1], (zt - mull / 2) if zt else inn[2][1]
        if sash:
            half = (lo + hi) / 2
            leaf(op, a, b, half - .02, hi, y + SASH - .004, bars, across, leaded and not zt)
            leaf(op, a, b, lo, half + .02, y + SASH + .003, bars, across, leaded and not zt)
        else:
            leaf(op, a, b, lo, hi, y + SASH, bars, across, leaded and not zt)
        if zt:
            leaf(op, a, b, zt + mull / 2, inn[2][1], y + SASH, bars, 0, leaded, s=0.035)
        if op.word("opens") in ("casement", "tilt") and hi - lo > 0.7:           # its handle
            op.tag("handle")
            x = b - .022 if k % 2 == 0 and n > 1 else a + .022
            z = lo + min(0.45 * (hi - lo), 0.55)
            m.box(x - .008, x + .008, y + SASH - .022, y + SASH - .001, z - .05, z + .05, ("frame", "steel grey"), skip="b")
            op.tag("frame")
    pane(op, [(x0 + f / 2, z0 + f / 2), (x1 - f / 2, z0 + f / 2), (x1 - f / 2, z1 - f / 2), (x0 + f / 2, z1 - f / 2)], y + PANE)


def arched(op, z0=0.0, y=None) -> None:
    """A window with a round, pointed or segment head: one frame that follows the arch, mullions and bars up to it."""
    m, f = op.shared, min(op.f, op.w * 0.16)
    y = op.depth if y is None else y
    n = max(1, min(int(op.word("leaves", 1)), int(op.w / 0.3) or 1))
    out, inn = op.shape(0.0, z0), op.shape(f, z0 + f)
    op.tag("frame")
    yb = y + (0.05 if op.full else 0.0)
    m.ring(out, inn, y, yb, FRAME)
    deep = y + .045 if op.full else y
    face = y + .004 if op.full else y - .012
    foot = z0 + f
    for k in range(1, n):
        x = op.w * k / n
        m.box(x - f * .4, x + f * .4, face, deep, foot, top_at(inn, x) + .01, FRAME, skip="bud")
    spring = op.spring if rise(op.w, op.h, op.head) > 0.25 else None
    if spring and spring - foot > 0.4:
        a, b = between(inn, spring - 1e-3)
        m.box(a - .01, b + .01, face - .004, deep, spring - f * .4, spring + f * .4, FRAME, skip="blr")
    if op.full:
        across = int(op.word("bars_across", 0))
        top = spring or max(p[1] for p in inn)
        for k in range(1, across + 1):
            z = foot + (top - foot) * k / (across + 1)
            a, b = between(inn, z)
            m.box(a - .01, b + .01, y + .02, deep, z - .012, z + .012, FRAME, skip="blr")
        for k in range(1, (int(op.word("bars", 0)) + 1) * n):
            if k % (int(op.word("bars", 0)) + 1):
                x = op.w * k / ((int(op.word("bars", 0)) + 1) * n)
                m.box(x - .011, x + .011, y + .021, deep, foot, top_at(inn, x) + .01, FRAME, skip="bud")
        if op.word("glass", "clear") in ("leaded", "stained"):
            leads(op, inn[0][0], inn[1][0], foot, max(p[1] for p in inn), y + PANE - .004, inn)
    pane(op, inn if not op.full else op.shape(f / 2, z0 + f / 2), y + (PANE if op.full else 0.0))


def around(op, flat_foot: bool = False) -> None:
    """Reveal, lintel, surround, ledge – what the wall has round an opening."""
    from .around import reveal
    if not op.word("box", None):
        reveal(op)
    op.draw("lintel", op.word("lintel"))
    op.draw("surround", op.word("surround"))
    if not flat_foot:
        op.draw("ledge", op.word("ledge"))


def window(op) -> None:
    if op.word("box", None):
        op.draw("box", op.words["box"].get("form", "square"))
        return
    around(op)
    if op.head == "flat":
        glazing(op)
    else:
        arched(op)
    if op.word("over") not in ("none", "fanlight"):
        op.draw("over", op.word("over"))
    if op.word("rail") != "none" and not op.word("balcony", None):
        from .balconies import railing
        op.tag("rail")
        zt = min(1.0, op.h * 0.6)
        railing(op.shared, op.word("rail"), [(0.02, -0.02), (op.w - 0.02, -0.02)], 0.05, zt, op.level, op.said)


def shop(op) -> None:
    """A shop window: a low solid foot, large panes, a rail for the upper lights; one that starts at the floor has doors in it."""
    if op.word("opens") == "leaf" or op.word("head", "flat") != "flat" and op.floor < 0.35:
        from .doors import door
        door(op)
        return
    around(op, flat_foot=op.floor < 0.35)
    foot = max(0.0, 0.45 - op.floor) if op.full or op.floor < 0.3 else 0.0
    foot = min(foot, op.h * 0.2)
    if foot > 0.05:
        op.tag("frame")
        op.shared.box(0, op.w, op.depth - .03, op.depth + .05, 0, foot, FRAME, skip="blrd")
        if op.full:
            n = max(1, int(op.word("leaves", 1)))
            for k in range(n):
                a, b = op.w * k / n + .08, op.w * (k + 1) / n - .08
                if b - a > .1 and foot > .25:
                    op.shared.box(a, b, op.depth - .042, op.depth - .03, .08, foot - .08, FRAME, skip="b")
    if op.head == "flat":
        glazing(op, z0=foot)
    else:
        arched(op, z0=foot)
    if op.word("over") not in ("none", "fanlight"):
        op.draw("over", op.word("over"))


def louvre(op) -> None:
    """Slats in a frame: a belfry, a plant room."""
    around(op)
    m, f = op.shared, op.f
    op.tag("louvre")
    out, inn = op.shape(0.0, 0.0), op.shape(f, f)
    y = min(op.depth, 0.25)
    m.ring(out, inn, y, y + (.09 if op.full else 0.0), FRAME)
    top = max(p[1] for p in inn)
    step = 0.12 if op.full else 0.3
    n = max(2, int((top - f) / step))
    for k in range(n):
        z = f + (top - f) * (k + 0.15) / n
        dz = (top - f) / n * 0.75
        a, b = between(inn, min(z + dz, top - .01))
        a0, b0 = between(inn, z)
        a, b = max(a, a0), min(b, b0)
        if b - a > .05:                                                # a board that leans out at its foot
            m.face([(a, y + .012, z), (b, y + .012, z), (b, y + .08, z + dz), (a, y + .08, z + dz)], FRAME)
    op.body.tag = op.shared.tag
    back = inn if not op.full else op.shape(f * .5, f * .5)
    op.body.face([(x, y + (.085 if op.full else 0.0), z) for x, z in back], ("dark", ""), [(x, z) for x, z in back])


def blind(op) -> None:
    """A walled-up window: the wall's own look, set back."""
    around(op)
    op.tag("blind")
    pts = op.shape()
    y = min(op.depth, 0.12)
    op.body.face([(x, y, z) for x, z in pts], ("wall", "{wall}"), [(x, z) for x, z in pts], top=op.h)


def opening(op) -> None:
    """A bay without a window (a car park, a loggia): one sees in as far as the first shadows."""
    op.tag("niche")
    d = max(op.depth + .05, min(1.1, float(op.words.get("deep", 1.1))))
    m = op.body
    pts = op.shape()
    n = len(pts)
    look = ("plinth", "concrete grey")
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        s = math.dist(a, b)
        if d - op.depth > .01:
            m.face([(a[0], op.depth, a[1]), (b[0], op.depth, b[1]), (b[0], d, b[1]), (a[0], d, a[1])], look, [(0, 0), (s, 0), (s, d - op.depth), (0, d - op.depth)])
    m.face([(x, d, z) for x, z in pts], ("dark", ""), [(x, z) for x, z in pts])
    if op.word("rail") != "none":
        from .balconies import railing
        op.tag("rail")
        railing(op.shared, op.word("rail"), [(0.0, 0.08), (op.w, 0.08)], 0.0, min(1.0, op.h * .6), op.level, op.said)
    around(op, flat_foot=True)


PIECES = {"kind/window": window, "kind/shop": shop, "kind/louvre": louvre, "kind/blind": blind, "kind/open": opening}

__all__ = ("PIECES", "glazing", "arched", "between", "pane", "leaf", "leads", "outline")
