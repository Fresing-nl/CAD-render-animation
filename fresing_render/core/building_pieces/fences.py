"""What stands along the street before a house (task 1018c): the fence of its plot, the way in, the path to the door."""

from __future__ import annotations

import math

from .. import building_shape as S
from . import STEP, WHAT, find
from .life import _leaves
from .mesh import Mesh

STONE = ("sill", "stone grey")
WALL = ("wall", "{wall}")


def front(house) -> Mesh | None:
    """The strip between the main front and the street, in the building's frame."""
    b = house.b
    deep = float(b.plot.get("front", 0.0) or 0.0)
    word = b.plot.get("fence", "none")
    p = b.parts[0] if b.parts else None
    if not p or deep < .8 or house.level < 1:
        return None
    m = Mesh(house.slot("plot") * STEP + WHAT["path"])
    x0, y0, x1, _y1 = S.bbox(p.outline)
    y = y0 - deep + .06
    doors = []
    for i, w in enumerate(p.walls):
        if w.role != "front" or i >= len(p.outline):
            continue
        d, o = S.direction(S.edges(p.outline)[i]), S.outward(S.edges(p.outline)[i])
        if o[1] > -.95:
            continue
        for q in house.openings(p, i):
            if q.kind in ("door", "gate") and q.storey == 0:
                a = p.outline[i]
                doors.append((a[0] + d[0] * q.u0, a[0] + d[0] * q.u1, a[1], q.kind))
    gaps = []
    for a, c, wall, kind in doors:
        e = .12 if kind == "door" else .25
        a, c = max(x0 + .1, min(a, c) - e), min(x1 - .1, max(a, c) + e)
        gaps.append((a, c))
        foot = wall - (.45 if kind == "door" else .05)
        n = max(1, round((foot - (y - .06)) / .5)) if house.full and len(doors) < 4 else 1
        for k in range(n):
            ya, yb = y - .06 + (foot - y + .06) * k / n, y - .06 + (foot - y + .06) * (k + 1) / n
            g = .008 if house.full else 0.0
            m.box(a, c, ya + g, yb - g, -.06, .035, STONE, skip="d")
    if word in ("none", ""):
        return m if m.N else None
    fn = find("fence", word, house.said)
    if fn is None:
        return m
    at = x0
    m.tag = house.slot("plot") * STEP + WHAT["fence"]
    for a, c in sorted(gaps) + [(x1, x1)]:
        if a - at > .3:
            fn(m, house, at + (.02 if at > x0 else 0.0), a - (.02 if a < x1 else 0.0), y, at > x0, a < x1)
        at = max(at, c)
    return m


def low_wall(m, h, a, b, y, *_ends) -> None:
    m.box(a, b, y, y + .22, -.2, .55, WALL, skip="d")
    m.box(a - .02, b + .02, y - .03, y + .25, .55, .62, STONE)


def wall(m, h, a, b, y, *_ends) -> None:
    m.box(a, b, y, y + .24, -.2, 1.75, WALL, skip="d")
    m.box(a - .02, b + .02, y - .04, y + .28, 1.75, 1.84, STONE)


def kerb(m, h, a, b, y, *_ends) -> None:
    m.box(a, b, y, y + .1, -.15, .1, STONE, skip="d")


def hedge(m, h, a, b, y, *_ends) -> None:
    """A clipped hedge: a body with an uneven skin, close by leaves on it."""
    top, d = 1.05, .5
    step = .16 if h.full else .8
    n, k = max(1, round((b - a) / step)), (7 if h.full else 1)

    def bump(x, z, s):
        return .035 * math.sin(x * 9.1 + z * 5.3 + s) + .025 * math.sin(x * 21.7 - z * 17.0 + 2 * s)

    def grid(f, g, nx, nz, flip=False):
        P = [[f(i / nx, j / nz) for i in range(nx + 1)] for j in range(nz + 1)]
        for j in range(nz):
            for i in range(nx):
                q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
                m.face(q[::-1] if flip else q, ("plant", "hedge"), smooth=True)
    L = b - a
    s = h.number("hedge") * 9
    grid(lambda u, v: (a + L * u, y + bump(a + L * u, v, s), top * v - .02), None, n, k)
    grid(lambda u, v: (a + L * u, y + d + bump(a + L * u, v, s + 4), top * v - .02), None, n, k, True)
    grid(lambda u, v: (a + L * u, y + bump(a + L * u, 1, s) * (1 - v) + (d + bump(a + L * u, 1, s + 4)) * v, top - .02 + (.05 * math.sin(v * math.pi) if h.full else 0)), None, n, 2 if h.full else 1)
    for x, flip in ((a, True), (b, False)):
        grid(lambda u, v, x=x: (x, y + bump(x, v, s) * (1 - u) + (d + bump(x, v, s + 4)) * u, top * v - .02), None, 2 if h.full else 1, k, flip)
    if h.full:
        _leaves(m, a, b, y - .05, y + .03, .02, top + .02, min(4500, int(L * 420)), 5, .03, ("plant", "hedge"))
        _leaves(m, a, b, y, y + d, top - .04, top + .06, min(1800, int(L * 180)), 8, .03, ("plant", "hedge"))


def iron(m, h, a, b, y, *_ends) -> None:
    """Bars with points on a low stone kerb."""
    look = ("frame", "iron black")
    m.box(a, b, y, y + .18, -.15, .28, STONE, skip="d")
    for z in (.42, 1.1):
        m.box(a, b, y + .075, y + .105, z, z + .035, look)
    if not h.full:
        for y1, p, q in ((y + .08, a, b), (y + .1, b, a)):
            m.face([(p, y1, .28), (q, y1, .28), (q, y1, 1.26), (p, y1, 1.26)], ("panel", "bars iron black"), [(0, 0), (b - a, 0), (b - a, 1), (0, 1)])
        return
    step = .13
    n = max(1, round((b - a - .06) / step))
    for k in range(n + 1):
        x = a + .03 + (b - a - .06) * k / n
        m.box(x - .009, x + .009, y + .081, y + .099, .28, 1.2, look, skip="ud")
        m.lathe([(.02, 1.2), (0.0, 1.3)], look, (x, y + .09), 4, smooth=False)


def timber(m, h, a, b, y, *_ends) -> None:
    look = ("frame", "timber white") if h.number("fence") < .6 else ("beam", "timber oak")
    n = max(1, round((b - a) / 1.8))
    for k in range(n + 1):
        x = a + .05 + (b - a - .1) * k / n
        m.box(x - .045, x + .045, y + .04, y + .13, -.2, 1.05, look, skip="d")
    for z in (.3, .75):
        m.box(a, b, y + .02, y + .04, z, z + .08, look)
    k = max(1, round((b - a) / (.13 if h.full else .3)))
    w = .04 if h.full else .09
    for j in range(k):
        x = a + (b - a) * (j + .5) / k
        m.slab([(x - w, .06), (x + w, .06), (x + w, .95), (x, 1.0), (x - w, .95)], y, y + .02, look, back=True)


def mesh_fence(m, h, a, b, y, *_ends) -> None:
    look = ("frame", "steel green")
    n = max(1, round((b - a) / 2.5))
    for k in range(n + 1):
        x = a + .03 + (b - a - .06) * k / n
        m.box(x - .025, x + .025, y + .03, y + .08, -.2, 1.55, look, skip="d")
    k = max(1, round((b - a) / (.05 if h.full and b - a < 14 else .25)))
    for j in range(k):
        x = a + (b - a) * (j + .5) / k
        m.face([(x - .003, y + .05, .05), (x + .003, y + .05, .05), (x + .003, y + .05, 1.5), (x - .003, y + .05, 1.5)], look)
    for z in (.05, .5, 1.0, 1.48):
        m.box(a, b, y + .047, y + .057, z, z + .012, look)


PIECES = {"fence/low wall": low_wall, "fence/wall": wall, "fence/kerb": kerb, "fence/hedge": hedge, "fence/iron": iron, "fence/timber": timber, "fence/mesh": mesh_fence}
