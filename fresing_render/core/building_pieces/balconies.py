"""Balconies, galleries and their railings (task 1018c)."""

from __future__ import annotations

import math

from . import CLOSE, find, single

RAIL = ("rail", "{rail}")
CONCRETE = ("plinth", "concrete grey")
STONE = ("sill", "{sill}")


def railing(m, word, path, z0, z1, level, said=None) -> None:
    """A railing along the corners ``path`` [(x, y)] seen from outside from left to right, from z0 up to z1."""
    if level >= CLOSE and word in ("bars", "ornate", "glass") and sum(map(math.dist, path, path[1:])) < 14:
        _fixed(m, word, path, z0, z1)
        return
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
    if n > .02:
        m.plank(p, q, -.004, .004, z0 + .06, z1 - .035, ("panel", "bars {rail}"), skip="lrud")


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
        m.plank(p, q, -.004, .004, z0 + .05, z1 - .03, ("panel", "glass"), skip="lrud")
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


FASTENER = ("frame", "steel grey")
OXIDE = ("sill", "stone #904b2b")
FOLD = ("gutter", "zinc grey")


def _deck(op, a, b, d, bottom, look):
    """Cast throat underneath, fall on top. Water leaves over a folded
    flashing into an open channel, with a projecting spout through its lip.
    """
    from .around import section

    m = op.shared
    age, seed = op.words.get("_masonry", (1, 0))

    def top(y):
        return -.004 + .012 * y

    y = -d
    profile = [(0, bottom), (y + .036, bottom), (y + .036, bottom + .008), (y + .026, bottom + .008),
               (y + .026, bottom), (y + .005, bottom), (y, bottom + .005), (y, top(y) - .023),
               (y + .005, top(y) - .018), (0, top(0) - .018)]
    section(m, a, b, profile, look, skip=(9,))
    nx, ny = max(1, round((b - a) / .30)), max(1, round(d / .30))
    tiles = (("sill", "stone #aa694e"), ("sill", "stone #ad7156"), ("sill", "stone #9b6047")) if look == STONE else (
        ("sill", "stone #99968d"), ("sill", "stone #918d83"), ("sill", "stone #a4a19a"))
    for j in range(ny):
        front, back = y + d * j / ny + .0025, y + d * (j + 1) / ny - .0025
        for k in range(nx):
            x0, x1 = a + k * (b - a) / nx + .0025, a + (k + 1) * (b - a) / nx - .0025
            colour = tiles[(k * 7 + j * 13 + seed + j * k) % len(tiles)]
            if age > 1 and j == 0 and k == seed % nx:
                colour = ("sill", "stone #ba9478") if look == STONE else tiles[2]
            section(m, x0, x1, [(back, top(back) - .018), (front, top(front) - .018),
                    (front, top(front) - .002), (front + .002, top(front)), (back, top(back))], colour, skip=(0,))
    # Two short falls to one outlet. No closed box across the mouth.
    c = a + (b - a) * (.30 if seed % 2 else .70)
    z = top(y)
    m.box(a, b, y - .004, y, z - .061, z, FOLD, skip="b")
    for x, u in ((a, c - .035), (c + .035, b)):
        def bed(t):
            return z - .05 + min(.013, .008 * abs(t - c))
        m.face([(x, y - .052, bed(x)), (u, y - .052, bed(u)), (u, y - .004, bed(u)), (x, y - .004, bed(x))], FOLD)
        m.box(x, u, y - .055, y - .052, z - .054, z - .006, FOLD)
        m.box(x, u, y - .058, y - .051, z - .006, z - .002, FOLD)
    for x in (a, b - .004):
        m.box(x, x + .004, y - .052, y - .004, z - .054, z - .006, FOLD)
    m.box(a, b, y - .052, y - .004, z - .054, z - .05, FOLD)
    section(m, c - .035, c + .035, [(y - .052, z - .054), (y - .134, z - .07), (y - .134, z - .066),
            (y - .052, z - .05)], FOLD)
    for x in (c - .035, c + .031):
        section(m, x, x + .004, [(y - .052, z - .05), (y - .134, z - .066), (y - .134, z - .04),
                (y - .052, z - .02)], FOLD)


def _shoe(m, x, y, z, rust):
    m.box(x - .041, x + .041, y - .041, y + .041, z, z + .009, RAIL)
    m.box(x - .022, x + .022, y - .022, y + .022, z + .009, z + .029, RAIL, skip="d")
    for dx in (-.029, .029):
        for dy in (-.029, .029):
            at = x + dx, y + dy
            m.lathe([(.009, z + .009), (.009, z + .012)], OXIDE if rust else FASTENER, at, n=10)
            m.lathe([(.0065, z + .012), (.0065, z + .018), (.0055, z + .019)], FASTENER, at, n=6, smooth=False)
    if rust:
        for dx, length in ((-.028, .007), (.013, .009)):
            m.face([(x + dx, y - .04, z), (x + dx + .003, y - .04 - length, z),
                    (x + dx + .011, y - .04, z)], OXIDE)


def _fixed(m, word, path, z0, z1, deck=False, age=0, seed=0):
    """One post at a turn, then panels fitted between posts. Glass sits in pairs of U clips."""
    from .mesh import Mesh

    posts = []
    for p, q in zip(path, path[1:]):
        length = math.dist(p, q)
        if length < .1:
            continue
        count = max(1, math.ceil(length / 1.24))
        for j in range(count):
            posts.append(tuple(a + (b - a) * j / count for a, b in zip(p, q)))
    if not posts:
        return
    posts.append(path[-1])
    radius = .021
    m.tube([(*p, z1 - radius) for p in posts], radius, RAIL, 12, caps=(True, True))
    for j, (x, y) in enumerate(posts):
        foot = -.004 + .012 * y if deck else z0
        if deck:
            if y == min(v for u, v in path):
                m.box(x - .021, x + .021, y - .024, y + .021, z1 - .115, z1 - .08, RAIL)
            _shoe(m, x, y, foot, age >= 2 and (j + seed) % 3 != 1)
        elif y < 0 and len(path) == 2:  # French rail fixed back into the jambs
            for z in (z0 + .07, z1 - .085):
                m.box(x - .019, x + .019, y, .015, z - .025, z + .025, RAIL)
        m.box(x - .016, x + .016, y - .016, y + .016, foot + (.026 if deck else 0), z1 - .035, RAIL)
    for p, q in zip(posts, posts[1:]):
        n = math.dist(p, q)
        if n < .085:
            continue
        panel = Mesh(m.tag)
        lower, upper = z0 + .075, z1 - .04
        if word == "glass":
            panel.box(.027, n - .027, -.005, .005, lower, upper - .012, ("panel", "glass"))
            for right in (False, True):
                for z in (lower + .09, upper - .11):
                    x = n - .027 if right else .016
                    panel.box(x, x + .011, -.012, .012, z - .022, z + .022, RAIL)
                    x = n - .064 if right else .027
                    for y in (-.012, .005):
                        panel.box(x, x + .037, y, y + .007, z - .022, z + .022, RAIL)
                    panel.tube([(x + .018, -.012, z), (x + .018, -.016, z)], .005, FASTENER, 6, caps=(False, True))
        else:
            panel.box(.016, n - .016, -.012, .012, lower - .022, lower, RAIL)
            k = max(1, math.ceil((n - .018) / .109))
            pitch = (n - .018) / k
            for j in range(1, k):
                x = .009 + j * pitch
                panel.box(x - .007, x + .007, -.007, .007, lower, upper, RAIL, skip="du")
                if word == "ornate":
                    for z in (lower, upper - .019):
                        panel.box(x - .011, x + .011, -.011, .011, z, z + .019, RAIL)
            if word == "ornate":
                r = pitch / 2 - .012
                for j in range(k):
                    x = .009 + (j + .5) * pitch
                    _ring(panel, (x, 0), (1, 0), upper - r - .004, r)
                    if j % 2 == 0:
                        _ring(panel, (x, 0), (1, 0), lower + r + .004, r)
        m.add(panel, (*p, 0), ((q[0] - p[0]) / n, (q[1] - p[1]) / n))


def _plate(op) -> tuple:
    b = op.words.get("balcony") or {}
    e = float(b.get("over", .4))
    x0, x1 = -min(e, max(.0, op.left - .04)), op.w + min(e, max(.0, op.right - .04))
    return x0, x1, float(b.get("d", 1.2)), b.get("rail", "bars")


def _rail_round(op, x0, x1, d, rail) -> None:
    op.tag("rail")
    if op.close and d > .24 and x1 - x0 > .3 and rail in ("bars", "ornate", "glass", "parapet"):
        age, seed = op.words.get("_masonry", (1, 0))
        # Washing brackets and dishes in building_draw meet the post centre
        # line 50 mm in from the slab edge. The 82 mm shoe fits inside it.
        i = .05
        path = [(x0 + i, -.055), (x0 + i, -d + i), (x1 - i, -d + i), (x1 - i, -.055)]
        if rail == "parapet":
            for a, b in zip(path, path[1:]):
                parapet(op.shared, a, b, -.006 + .012 * min(a[1], b[1]), 1.02, op.level)
                op.shared.plank(a, b, -.062, .062, .948, .966, STONE)
        else:
            _fixed(op.shared, rail, path, 0, 1.02, True, age, seed)
        return
    i = .05
    railing(op.shared, rail, [(x0 + i, -.02), (x0 + i, -d + i), (x1 - i, -d + i), (x1 - i, -.02)], 0.0, 1.02, op.level, op.said)


def slab(op) -> None:
    x0, x1, d, rail = _plate(op)
    op.tag("balcony")
    if op.close:
        _deck(op, x0, x1, d, -.17, CONCRETE)
    else:
        op.shared.box(x0, x1, -d, 0, -.17, -.01, CONCRETE, skip="b")
    _rail_round(op, x0, x1, d, rail)


def brackets(op) -> None:
    """A stone plate with a moulded edge on curled brackets."""
    x0, x1, d, rail = _plate(op)
    op.tag("balcony")
    m = op.shared
    if op.close:
        _deck(op, x0, x1, d, -.08, STONE)
    else:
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
    if op.close:
        _deck(op, x0, x1, d, -.17, CONCRETE)
    else:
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
    if op.close and long < 10:
        _deck(op, 0, long, d, -.2, CONCRETE)
        _rail_round(op, 0, long, d, rail)
        return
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
