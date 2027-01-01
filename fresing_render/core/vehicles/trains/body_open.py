"""The open wagon with high walls (task 0905c2): scrap, coal, sand. Pressed walls between posts, two double doors on each side, a box beam round the top, a wooden floor, a load that lies
loose in it. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, revolve, tube
from ..train_frame import Body, Field, Option
from ..trains_plain.wagons import FULL, OVER, W, dense
from . import _wagon as G
from ._kit import sized
from ._look import LIMITS, Look, drawn

C = "body"


def rows(L, doors):
    """Where the posts stand on the front half and where the door is: ([x …], (from, to) or None), from the middle to the end."""
    if doors == "none" or L < 4.2:
        n = max(3, round(L / 1.1))
        return [L * k / n for k in range(0, n)], None
    e = min(2.15, .31 * L)                                            # beside the end
    a, b = L - e - 1.84, L - e
    n, m = max(1, round(a / 1.12)), max(1, round(e / 1.08))
    return [a * k / n for k in range(0, n + 1)] + [b + e * k / m for k in range(0, m)], (a, b)


@drawn
def opened(v):
    s = Look(v, LIMITS["body"], 0, drop=("BOLT", "HEAP LUMPS", "SCRAP"))
    L, z, h, w = v.length / 2, v.floor, v.high, v.wide / 2
    wall = w - .078                                                 # the sheets' outer face; the posts stand out from it to the edge
    Y = w - .030
    posts, door = rows(L, v.doors)
    dent = v.pick(.017, .017, 0) if v.used == "dents" else 0
    G.frame(s, v, Y, z - .055, .27, cross=[x * k for x in posts for k in (1, -1)][1 if posts[0] == 0 else 0:])
    top = h - .105
    s.boxes.append(((2 * L, 2 * w, h - z), (0, 0, (h + z) / 2)))
    s.put(M.slab("WOOD FLOOR", "wood", rect(-L + .10, -wall + .02, L - .10, wall - .02, 0), TOP, z - .050, z - .001, 0))
    if not v.near:
        s.both(M.slab("SIDE WALL", C, rect(-L, z - .05, L, h, 0), SIDE, wall - .02, wall + .03, 0))
        for k in (1, -1):
            s.put(M.slab("END WALL", C, rect(-wall, z - .05, wall, h, 0), FRONT, min(k * L, k * L - k * .05), max(k * L, k * L - k * .05), 0))
        for x in sorted({k * x for x in posts[::2] for k in (1, -1)}):
            s.both(M.slab("WALL POST", C, rect(x - .05, z - .05, x + .05, top, 0), SIDE, wall + .03, w, 0))
        load(s, v, L, wall, z, h)
        return s.ready()
    walls(s, v, L, wall, w, z, h, top, posts, door, dent)
    ends(s, v, L, wall, w, z, h, top, dent)
    load(s, v, L, wall, z, h)
    letter(s, v, L, w, z, wall, posts, door)
    return s.ready()


def walls(s, v, L, wall, w, z, h, top, posts, door, dent):
    r = v.pick(.004, 0, 0)
    n = v.pick(9, 5, 4)
    step = v.pick(.13, .34, 1)
    xs = sorted({round(k * x, 4) for x in (*posts, L) for k in (1, -1)})
    flat = [q[:2] for q in cells(L, posts, door)]                       # what carries writing is straight
    for sgn in (1, -1):
        for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
            if door and door[0] - .01 < min(abs(a), abs(b)) and max(abs(a), abs(b)) < door[1] + .01:
                continue
            p, q = (b, a) if sgn > 0 else (a, b)
            s.put(G.patch("SIDE WALL", C, (p, sgn * wall, z - .05), (q, sgn * wall, z - .05), (q, sgn * wall, top), (p, sgn * wall, top), 0 if any(sgn * k == (1 if a + b > 0 else -1) and abs(min(abs(a), abs(b)) - f) < .01 for k, (f, _t) in zip((1, -1), flat)) else dent, seed=i + 40 * sgn + 50, step=step))
        # a strip bent over at the foot of the sheets, a rubbing strip half way up
        s.put(M.slab("FOOT STRIP", C, [(sgn * wall, z - .055), (sgn * (wall + .022), z - .055), (sgn * (wall + .022), z + .075), (sgn * wall, z + .105)], FRONT, -L, L, 0))
        for x in posts:
            for k in (1, -1) if x else (1,):
                X = k * x
                # a pressed post: wide foot on the sheet, narrow face; over the sole bar it runs out in a point, under the top beam it widens
                s.put(M.slab("WALL POST", C, [(X - .062, sgn * wall), (X - .040, sgn * (w - .004)), (X + .040, sgn * (w - .004)), (X + .062, sgn * wall)], TOP, z - .16, top + .01, r, seg=1, both=False),
                      M.slab("POST FOOT", C, [(sgn * (w - .034), z - .30), (sgn * (w - .004), z - .16), (sgn * (w - .034), z - .16)], FRONT, X - .040, X + .040, 0))
                s.close(M.slab("POST HEAD", C, [(X - .040, top - .22), (X + .040, top - .22), (X + .105, top + .005), (X - .105, top + .005)], SIDE, *sorted((sgn * (w - .012), sgn * (w - .002))), .002, seg=1))
        # the beam round the top
        s.put(M.slab("TOP BEAM", C, [(sgn * (wall - .030), h - .10), (sgn * (w - .004), h - .10), (sgn * w, h - .094), (sgn * w, h - .022), (sgn * (w - .030), h), (sgn * (wall - .030), h)], FRONT, -L + .10, L - .10, r, seg=1))
        if door:
            for k in (1, -1):
                doors(s, v, k * (door[0] + door[1]) / 2, door[1] - door[0] - .10, sgn, wall, w, z, top, r, n, dent)


def doors(s, v, x, wide, sgn, wall, w, z, top, r, n, dent):
    """Two leaves with a raised frame, three hinges each, the bar between them with its handles, a step under them."""
    z0, z1 = z + .035, top - .035
    face = lambda d: sorted((sgn * (wall + d[0]), sgn * (wall + d[1])))                                               # noqa: E731
    s.put(M.slab("DOOR BACK", C, rect(x - wide / 2 - .01, z0 - .03, x + wide / 2 + .01, z1 + .03, 0), SIDE, *face((-.030, -.024)), 0))
    s.put(M.slab("DOOR SILL", C, rect(x - wide / 2 - .02, z - .05, x + wide / 2 + .02, z0 - .012, 0), SIDE, *face((-.02, .030)), r, seg=1), M.slab("DOOR LINTEL", C, rect(x - wide / 2 - .02, z1 + .012, x + wide / 2 + .02, top + .01, 0), SIDE, *face((-.02, .012)), r, seg=1))
    for k in (1, -1):
        a, b = sorted((x + k * .012, x + k * wide / 2))
        p, q = (b, a) if sgn > 0 else (a, b)
        y = sgn * (wall + .002)
        s.put(G.patch("DOOR LEAF", C, (p, y, z0), (q, y, z0), (q, y, z1), (p, y, z1), dent * .55, seed=int(90 + 10 * k + 7 * x + sgn), step=v.pick(.13, .34, 1)))
        e = .085
        for o in (rect(a, z0, a + e, z1, 0), rect(b - e, z0, b, z1, 0), rect(a + e, z0, b - e, z0 + e, 0), rect(a + e, z1 - e, b - e, z1, 0)):
            s.put(M.slab("DOOR FRAME", C, o, SIDE, *face((.0, .026)), r, seg=1))
        for t in (.09, .36, .64, .91):                                # hinges on the outer post
            hz, hx = z0 + (z1 - z0) * t, x + k * (wide / 2 + .008)
            s.put(revolve("DOOR HINGE", "castiron", [(0, -.055), (.017, -.055), (.017, .055), (0, .055)], n, "z").moved(t=(hx, sgn * (wall + .042), hz)), M.slab("DOOR HINGE", C, rect(min(hx, hx - k * .15), hz - .030, max(hx, hx - k * .15), hz + .030, 0), SIDE, *face((.026, .036)), 0))
    y = sgn * (wall + .048)
    s.put(tube("DOOR BAR", "castiron", [(x + .035, y, z0 - .09), (x + .035, y, z1 + .04)], .017, n), tube("DOOR BAR", "castiron", [(x - .035, y, z0 - .09), (x - .035, y, z1 + .04)], .012, n))
    for t in (.04, .37, .62, .96):
        s.put(M.slab("BAR GUIDE", "castiron", rect(x - .065, z0 + (z1 - z0) * t - .035, x + .065, z0 + (z1 - z0) * t + .035, .008, 1), SIDE, *face((.026, .044)), 0))
    s.put(tube("DOOR LEVER", "tap_yellow", [(x + .035, sgn * (wall + .055), z0 + .10), (x + .06, sgn * (wall + .075), z0 + .09), (x + .30, sgn * (wall + .072), z0 + .03)], .012, n), M.slab("LEVER CATCH", C, rect(x + .27, z0 - .01, x + .33, z0 + .055, .006, 1), SIDE, *face((.026, .060)), 0))
    for k in (1, -1):                                                 # a grip in each leaf
        s.close(tube("DOOR GRIP", "castiron", [(x + k * .40, sgn * (wall + .004), z1 - .42), (x + k * .40, sgn * (wall + .036), z1 - .40), (x + k * .52, sgn * (wall + .036), z1 - .40), (x + k * .52, sgn * (wall + .004), z1 - .42)], .007, 6))
    o = sgn * (w - .050)
    s.put(tube("DOOR STEP", C, [(x - .26, o, z - .30), (x - .26, o, z - .70), (x + .26, o, z - .70), (x + .26, o, z - .30)], .017, n), tube("DOOR STEP", C, [(x - .26, o, z - .52), (x + .26, o, z - .52)], .013, n))


def ends(s, v, L, wall, w, z, h, top, dent):
    r, n = v.pick(.004, 0, 0), v.pick(9, 5, 4)
    for k in (1, -1):
        e = k * (L - .080)
        a, b = (-wall, wall) if k > 0 else (wall, -wall)
        lines = sorted((a, -.46 * k, .46 * k, b), reverse=k < 0)
        for i, (p, q) in enumerate(zip(lines[:-1], lines[1:])):
            s.put(G.patch("END WALL", C, (e, p, z - .05), (e, q, z - .05), (e, q, top), (e, p, top), dent, seed=200 + 10 * k + i, step=v.pick(.13, .34, 1)))
        x = lambda d: sorted((e, e + k * d))                                                                          # noqa: E731
        for y in (-.46, .46):                                         # two posts down to the headstock, three ribs across between them and the corners
            s.put(M.slab("END POST", C, [(e, y - .085), (e + k * .076, y - .060), (e + k * .076, y + .060), (e, y + .085)], TOP, z - .055, top + .01, r, seg=1, both=False))
        for t in (.30, .66):
            q = z + (top - z) * t
            for y0, y1 in ((-wall + .07, -.54), (-.38, .38), (.54, wall - .07)):
                s.put(M.slab("END RIB", C, [(e, q - .085), (e + k * .055, q - .030), (e + k * .055, q + .030), (e, q + .085)], SIDE, y0, y1, r, seg=1))
        for sgn in (1, -1):                                           # corner posts
            s.put(M.slab("CORNER POST", C, [(e - k * .06, sgn * wall), (e - k * .03, sgn * (w - .006)), (e + k * .076, sgn * (w - .006)), (e + k * .076, sgn * (wall - .07)), (e, sgn * (wall - .10)), (e, sgn * wall)], TOP, z - .055, top + .01, r, seg=1, both=False))
        s.put(M.slab("TOP BEAM", C, [(k * (L + .020), h - .094), (k * (L + .020), h - .022), (k * (L - .010), h), (k * (L - .115), h), (k * (L - .115), h - .10), (k * (L + .014), h - .10)], SIDE, -w, w, r, seg=1))
        G.corner_handles(s, v, e + k * .076, -k * (w - .004), z + .22, z + 1.16, k, -k)


def load(s, v, L, wall, z, h):
    if v.fill <= 0:
        return
    _name, mat, _t = G.GOODS[v.goods]
    s.put(G.heap(v, -L + .12, L - .12, wall - .035, z, z + (h - .10 - z) * min(1.0, .12 + .80 * v.fill), mat, peaks=max(2, round(2 * L / 5)), over=.16))


def cells(L, posts, door):
    """Between which posts the number stands (from, to: on the left as one looks at a side) and the owner's mark (right of the middle)."""
    end = [x for x in posts if door is None or x > door[1] - .01] + [L]
    mid = [x for x in posts if door is None or x < door[0] + .01]
    n = max(zip(end[:-1], end[1:]), key=lambda q: round(q[1] - q[0], 3))
    return n, (mid[0], mid[1]) if len(mid) > 1 else (0.0, posts[0] if posts else L)


def letter(s, v, L, w, z, wall, posts, door):
    """Number, load table and the rest on the sheets beside the doors; the owner's mark in the middle."""
    y = wall + .001
    (a, b), (c, d) = cells(L, posts, door)
    size = min(b - a - .24, 1.7)
    for k in (1, -1):                                                  # each side, as one looks at it
        x = k * ((a + b) / 2 - .02)                                    # a little away from the corner post, which hides it from the front
        left = x + k * size / 2
        G.number(s, k, x, z + 1.02, y, high=min(.105, size / 8.6), wide=size)
        G.owner(s, k, x, z + 1.20, y, high=min(.09, size / 9), wide=size)
        G.write(s, k, left, z + .80, y, (0, .055, "EAOS" if v.length < 13.3 else "EANOS", .070), (0, -.045, f"{v.length + 1.24:.2f} M", .046), (size - .38, -.045, "22.0 T", .046))
        if size > .74:
            G.load_table(s, k, left, z + .42, y, (44, 52, 60, 68))
        s.logo.append((k, -k * (c + d) / 2, z + 1.24, min(.95, d - c - .22), .62, y + .002))
        G.inspection(s, k, -k * (c + d) / 2 + k * .18, z + .20, y)
        # the frame a paper is put in, behind wire mesh
        q = -k * (a + b) / 2
        f = lambda t0, t1: sorted((k * (wall + t0), k * (wall + t1)))                                                 # noqa: E731
        s.put(M.slab("PAPER BOX", "castiron", rect(q - .15, z + .52, q + .15, z + .80, .008, 1), SIDE, *f(-.001, .034), v.pick(.003, 0, 0), seg=1), M.slab("PAPER", "plate_white", rect(q - .12, z + .55, q + .12, z + .77, 0), SIDE, *f(.034, .036), 0))
        if v.close:
            s.put([M.slab("PAPER MESH", "castiron", rect(q - .13 + .037 * i, z + .54, q - .127 + .037 * i, z + .78, 0), SIDE, *f(.038, .041), 0) for i in range(1, 7)],
                  [M.slab("PAPER MESH", "castiron", rect(q - .13, z + .54 + .040 * i, q + .13, z + .543 + .040 * i, 0), SIDE, *f(.038, .041), 0) for i in range(1, 6)])


MODULES = (
    Body("open", "Open box", opened, version=2, says=("number", "name", "mark"), zone=0, weight=5, length=(6.0, 20.0, .01, 14.04), over=2.52, belly=lambda v: v.bed - .8, holds=dense(.8), mass=lambda v: .85 * v.length,
         usual={**W, "body_across": 3.0, "body_bed": 1.235, "body_top": 3.25}, **OVER,
         **{**sized(FULL, fields=(Field("doors", "Doors", (Option("two", "Two double doors a side"), Option("none", "None"))), G.goods_field("scrap"), G.USED)), "close": True}),
)
