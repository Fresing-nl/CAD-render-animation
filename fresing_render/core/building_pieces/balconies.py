"""Balconies, galleries and their railings (task 1018c)."""

from __future__ import annotations

import math

from . import find, single

RAIL = ("rail", "{rail}")
CONCRETE = ("plinth", "concrete grey")
STONE = ("sill", "{sill}")


def railing(m, word, path, z0, z1, level, said=None) -> None:
    """A railing along the corners ``path`` [(x, y)] seen from outside from left to right, from z0 up to z1."""
    fn = find("rail", word, said)
    if fn:
        on = False                                                       # the post at a corner stands there once
        for p, q in zip(path, path[1:]):
            if math.dist(p, q) > .05:
                fn(m, p, q, z0, z1, level, on)
                on = True


def _bars(m, p, q, z0, z1, level, on=False, fancy=False) -> None:
    n = math.dist(p, q)
    m.plank(p, q, -.022, .022, z1 - .035, z1, RAIL)
    m.plank(p, q, -.012, .012, z0 + .06, z0 + .085, RAIL)
    d = ((q[0] - p[0]) / n, (q[1] - p[1]) / n)
    step = .11 if level > 1 else .22
    k = max(1, round(n / step))
    r = .008 if level > 1 else .012
    for i in range(1 if on else 0, k + 1):
        t = n * i / k
        thick = i in (0, k)
        w = .016 if thick else r
        a = (p[0] + d[0] * (t - w), p[1] + d[1] * (t - w))
        b = (p[0] + d[0] * (t + w), p[1] + d[1] * (t + w))
        m.plank(a, b, -w, w, z0 if thick else z0 + .085, z1 - .035, RAIL, skip="u" if thick else "ud" if level > 1 else "udlr")
    if fancy and level > 1:
        for i in range(k):                                               # a ring under the rail, a curl in every second gap below
            t = n * (i + .5) / k
            c = (p[0] + d[0] * t, p[1] + d[1] * t)
            rr = n / k * .5 - .012
            _ring(m, c, d, z1 - .035 - rr - .006, rr)
            if i % 2 == 0:
                _ring(m, c, d, z0 + .085 + rr + .006, rr)
        m.plank(p, q, -.007, .007, z1 - .035 - n / k + .004, z1 - .035 - n / k + .016, RAIL)


def sheet(m, p, q, z0, z1, level, on=False) -> None:
    """Bars from across the street: a rail over a sheet with the bars drawn on it (the look ``panel bars``)."""
    n = math.dist(p, q)
    m.plank(p, q, -.022, .022, z1 - .035, z1, RAIL, skip="lrd")
    for a, b in ((p, q), (q, p)):
        m.face([(*a, z0 + .06), (*b, z0 + .06), (*b, z1 - .035), (*a, z1 - .035)], ("panel", "bars {rail}"), [(0, 0), (n, 0), (n, 1), (0, 1)])


def _ring(m, c, d, z, r) -> None:
    path = [(c[0] + d[0] * r * math.cos(w), c[1] + d[1] * r * math.cos(w), z + r * math.sin(w))
            for w in (2 * math.pi * k / 8 for k in range(9))]
    m.tube(path, .005, RAIL, n=3, smooth=False)


def bars(m, p, q, z0, z1, level, on=False) -> None:
    _bars(m, p, q, z0, z1, level, on)


def ornate(m, p, q, z0, z1, level, on=False) -> None:
    _bars(m, p, q, z0, z1, level, on, True)


def glass(m, p, q, z0, z1, level, on=False) -> None:
    n = math.dist(p, q)
    d = ((q[0] - p[0]) / n, (q[1] - p[1]) / n)
    if level < 2:
        m.plank(p, q, -.02, .02, z1 - .03, z1, RAIL, skip="lrd")
        for a, b in ((p, q), (q, p)):
            m.face([(*a, z0 + .05), (*b, z0 + .05), (*b, z1 - .03), (*a, z1 - .03)], ("panel", "glass"))
        return
    k = max(1, round(n / 1.1))
    m.plank(p, q, -.02, .02, z1 - .03, z1, RAIL)
    for i in range(k):
        a, b = n * i / k + .02, n * (i + 1) / k - .02
        m.plank((p[0] + d[0] * a, p[1] + d[1] * a), (p[0] + d[0] * b, p[1] + d[1] * b), -.005, .005, z0 + .05, z1 - .035, ("panel", "glass"))
    for i in range(1 if on else 0, k + 1):
        t = min(max(n * i / k, .018), n - .018)
        m.plank((p[0] + d[0] * (t - .018), p[1] + d[1] * (t - .018)), (p[0] + d[0] * (t + .018), p[1] + d[1] * (t + .018)), -.018, .018, z0, z1 - .03, RAIL, skip="ud")


def parapet(m, p, q, z0, z1, level, on=False) -> None:
    m.plank(p, q, -.05, .05, z0, z1 - .05, ("trim", "{trim}"), skip="u")
    m.plank(p, q, -.075, .075, z1 - .05, z1, STONE)


def _plate(op) -> tuple:
    b = op.words.get("balcony") or {}
    e = float(b.get("over", .4))
    x0, x1 = -min(e, max(.0, op.left - .04)), op.w + min(e, max(.0, op.right - .04))
    return x0, x1, float(b.get("d", 1.2)), b.get("rail", "bars")


def _rail_round(op, x0, x1, d, rail) -> None:
    op.tag("rail")
    i = .05
    railing(op.shared, rail, [(x0 + i, -.02), (x0 + i, -d + i), (x1 - i, -d + i), (x1 - i, -.02)], 0.0, 1.02, op.level, op.said)


def slab(op) -> None:
    x0, x1, d, rail = _plate(op)
    op.tag("balcony")
    op.shared.box(x0, x1, -d, 0, -.17, -.01, CONCRETE, skip="b")
    _rail_round(op, x0, x1, d, rail)


def brackets(op) -> None:
    """A stone plate with a moulded edge on curled brackets."""
    x0, x1, d, rail = _plate(op)
    op.tag("balcony")
    m = op.shared
    m.box(x0, x1, -d, 0, -.08, -.01, STONE, skip="b")
    if op.full:
        m.box(x0 + .03, x1 - .03, -d + .03, 0, -.12, -.08, STONE, skip="bu")
    n = 2 if x1 - x0 < 2.2 else 3
    lo = -.12 if op.full else -.08
    for k in range(n):
        c = x0 + .22 + (x1 - x0 - .44) * k / (n - 1)
        a, b, r, h = c - .07, c + .07, d * .82, .34
        if op.full:                                                      # an S-curve from the wall to the edge
            pts = [(0.0, lo), (0.0, lo - h), (-.07, lo - h + .015), (-.10, lo - h + .07), (-.11, lo - h * .55), (-.2, lo - h * .36),
                   (-r * .62, lo - h * .30), (-r * .86, lo - h * .30), (-r, lo - h * .16), (-r, lo)]
        else:
            pts = [(0.0, lo), (0.0, lo - h), (-r, lo - .06), (-r, lo)]
        m.face([(a, y, z) for y, z in pts], STONE)
        m.face([(b, y, z) for y, z in reversed(pts)], STONE)
        for (y0, z0), (y1, z1) in zip(pts[1:], pts[2:]):
            m.face([(a, y0, z0), (a, y1, z1), (b, y1, z1), (b, y0, z0)][::-1], STONE)
    _rail_round(op, x0, x1, d, rail)


def posts(op) -> None:
    """On two posts down to the ground (or to the balcony below)."""
    x0, x1, d, rail = _plate(op)
    op.tag("balcony")
    m = op.shared
    m.box(x0, x1, -d, 0, -.17, -.01, CONCRETE, skip="b")
    down = float(op.words.get("down", 0.0))
    if down > .3:
        for x in (x0 + .06, x1 - .16):
            m.box(x, x + .10, -d + .05, -d + .15, -down, -.17, RAIL, skip="ud")
    _rail_round(op, x0, x1, d, rail)


def gallery_run(op, long, d, rail, h, posts_=False) -> None:
    """An open gallery along a whole front: the plate, its edge, the railing; x = 0 … long."""
    op.tag("balcony")
    m = op.shared
    m.box(0, long, -d, 0, -.2, -.01, CONCRETE, skip="b")
    op.tag("rail")
    railing(m, rail, [(.05, -.02), (.05, -d + .05), (long - .05, -d + .05), (long - .05, -.02)], 0.0, 1.05, op.level, op.said)


def loggia(op) -> None:
    """A balcony inside the wall: the hole is as wide as the balcony, the door stands ``d`` further back in a wall of its own."""
    from .doors import FRAME  # noqa: F401  (the family's frame look)
    from .windows import glazing
    b = op.words.get("balcony") or {}
    d = float(b.get("d", 1.2))
    x0, x1 = op.words.get("leaf_x", (0.0, op.w))
    h = op.words.get("leaf_h", op.h) or op.h
    m = op.body
    op.tag("niche")
    y = op.depth
    for a, c, look in (((0, 0), (op.w, 0), CONCRETE), ((op.w, 0), (op.w, op.h), ("wall", "{wall}")), ((op.w, op.h), (0, op.h), CONCRETE),
                       ((0, op.h), (0, 0), ("wall", "{wall}"))):
        s = math.dist(a, c)
        if d > y:
            m.face([(a[0], y, a[1]), (c[0], y, c[1]), (c[0], d, c[1]), (a[0], d, a[1])], look, [(0, 0), (s, 0), (s, d - y), (0, d - y)])
    for a, c, za, zc in ((0, x0, 0, op.h), (x1, op.w, 0, op.h), (x0, x1, h, op.h)):
        if c - a > .005 and zc - za > .005:
            m.face([(a, d, za), (c, d, za), (c, d, zc), (a, d, zc)], ("wall", "{wall}"), [(a, za), (c, za), (c, zc), (a, zc)], top=0.0)
    glazing(op, x0, x1, 0.0, h, d)
    op.tag("rail")
    railing(op.shared, b.get("rail", "bars"), [(.02, .06), (op.w - .02, .06)], 0.0, 1.02, op.level, op.said)


PIECES = {"rail/bars": bars, "rail/sheet": sheet, "rail/ornate": ornate, "rail/glass": glass, "rail/parapet": parapet, "balcony/slab": slab, "balcony/brackets": brackets,
          "balcony/posts": posts, "balcony/gallery": slab, "gallery": gallery_run}

__all__ = ("PIECES", "railing", "loggia", "single")
