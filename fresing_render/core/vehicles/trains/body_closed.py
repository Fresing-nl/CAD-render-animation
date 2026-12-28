"""Covered wagons (task 0905c2): with sliding walls – two large leaves a side under a sloping roof edge, end walls with posts, yellow handles – and the older box of boards with a bowed roof and one
sliding door a side. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, revolve, tube
from ..train_frame import Body, Field, Option
from ..trains_plain.wagons import FULL, OVER, ROOF, W, dense
from . import _wagon as G
from ._kit import sized
from ._look import LIMITS, Look, drawn

C = "body"


@drawn
def closed(v):
    s = Look(v, LIMITS["body"], 0, drop=("BOLT",))
    L, z, h, w = v.length / 2, v.floor, v.high, v.wide / 2
    top = z - .05
    free = v.low / 2
    mid = (v.front_x + v.rear_x) / 2
    Y = w - .24
    deep = min(.62, top - .42)
    low = [(-L, top - .24), (L, top - .24)]
    if free > 1.6:
        low[1:1] = [(mid - free - .10, top - .24), (mid - free + .35, top - deep), (mid + free - .35, top - deep), (mid + free + .10, top - .24)]
    G.frame(s, v, Y, top, .24, sill=.30, low=low, hang=.12)
    s.boxes.append(((2 * L, 2 * w, h - z), (0, 0, (h + z) / 2)))
    (walls if v.door == "walls" else boarded)(s, v, L, z, h, w, Y, top)
    return s.ready()


def roof_line(v, w, z, h):
    """Half of the roof's section, from the eaves to the middle: [(y, z)]."""
    n = v.pick(9, 6, 3)
    if v.roof == "round":
        e = h - .62
        return [(w - .02, e)] + [((w - .02) * np.cos(t) ** .72, e + (h - e) * np.sin(t)) for t in np.linspace(0, np.pi / 2, n)[1:]]
    e = h - .40                                                         # an edge that leans in, then nearly flat
    return [(w - .02, e), (w - .42, h - .10), (w - .62, h - .045), (0.0, h)]


def lid(s, v, L, w, z, h, over=0.0):
    P = roof_line(v, w, z, h)
    s.put(M.slab("ROOF", C, [*P, *((-y, q) for y, q in P[::-1][1:]), (-(w - .02), P[0][1] - .05), (w - .02, P[0][1] - .05)], FRONT, -L - over, L + over, 0))
    if v.near:
        out = [(y * 1.004, q + .010) for y, q in P]
        for x in np.linspace(-L + .02, L - .02, max(4, round(2 * L / 1.5))):
            s.put(M.slab("ROOF JOINT", C, [*out, *((-y, q) for y, q in out[::-1][1:]), *((-y, q - .02) for y, q in out[:-1]), *((y, q - .02) for y, q in out[::-1])], FRONT, x - .025, x + .025, 0))
    return P


def end_wall(s, v, k, L, z, h, w, P, r, n, posts=(-.42, .42)):
    """Sheet with posts and ribs, the roof's outline over it."""
    x = k * (L - .11)
    o = [(w - .03, z - .04), *((min(y, w - .03), q - .02) for y, q in P)]
    s.put(M.slab("END WALL", C, [*o, *((-y, q) for y, q in o[::-1][1 if o[-1][0] == 0 else 0:])], FRONT, *sorted((x, x - k * .012)), 0))
    if not v.near:
        return
    eave = P[0][1]
    up = lambda y: float(np.interp(-abs(y), [-q[0] for q in P], [q[1] for q in P]))                                   # noqa: E731
    e = x + k * .10
    for y in posts:
        s.put(M.slab("END POST", C, rect(min(x, e), y - .055, max(x, e), y + .055, 0), TOP, z - .06, up(y) - .03, r, seg=1, both=False))
    for sgn in (1, -1):
        s.put(M.slab("CORNER POST", C, rect(min(x - k * .02, e), min(sgn * (w - .10), sgn * (w - .005)), max(x - k * .02, e), max(sgn * (w - .10), sgn * (w - .005)), 0), TOP, z - .06, eave - .01, r, seg=1, both=False))
        s.put(tube("END STAY", C, [(x + k * .05, sgn * (w - .08), eave - .55), (x + k * .05, sgn * (w - .50), up(w - .5) - .05)], .018, n))
    ys = [-(w - .10), *posts, w - .10]
    for q, deep, t in ((z + (eave - z) * .24, .035, .028), (z + (eave - z) * .45, .035, .028), (z + (eave - z) * .64, .035, .028), (eave - .30, .10, .060)):
        for a, b in zip(ys[:-1], ys[1:]):
            s.put(M.slab("END RIB", C, [(x, q - t), (x + k * deep, q - t), (x + k * deep, q + t), (x, q + t)], SIDE, a + .055 * (a != ys[0]), b - .055 * (b != ys[-1]), r, seg=1))
    # a hood over the middle of the roof's end, as wide as the posts
    q = [(y, z_) for y, z_ in P if y < .55] or [(0.0, h)]
    s.put(M.slab("ROOF END", C, [(-.56, up(.56) - .20), (.56, up(.56) - .20), (.56, up(.56) + .012), *([(0, q[-1][1] + .014)]), (-.56, up(.56) + .012)], FRONT, *sorted((x + k * .09, x + k * .128)), r, seg=1))
    # handles, a warning, a lamp's holder
    y = -k * .70
    s.put(tube("END HANDLE", "tap_yellow", [(e - k * .08, y, z + .30), (e + k * .02, y, z + .32), (e + k * .02, y, z + 1.0), (e + k * .02, y + k * .22, z + 1.06), (e - k * .08, y + k * .22, z + 1.06)], .014, n), tube("END HANDLE", "tap_yellow", [(e - k * .08, -k * (w - .2), z + .12), (e + k * .03, -k * (w - .2), z + .14), (e + k * .03, -k * (w - .2), z + 1.30), (e - k * .08, -k * (w - .2), z + 1.32)], .014, n))
    if v.close:
        f = np.stack([np.array([0, k * 1.0, 0.]), np.array([0, 0, 1.]), np.array([k * 1.0, 0, 0.])], 1)
        s.put(M.slab("END SIGN", "tap_yellow", [(-.085, 0), (.085, 0), (0, .150)], np.eye(3), .001, .002, 0).moved(f, (x + k * .001, 0, z + .95)), M.slab("END SIGN", "tap_red", [(.075 * np.cos(t), .075 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 21)[:-1]], np.eye(3), .001, .002, 0).moved(f, (x + k * .001, 0, z + .83)),
              M.slab("END SIGN", "tap_yellow", [(.055 * np.cos(t), .055 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 21)[:-1]], np.eye(3), .002, .003, 0).moved(f, (x + k * .001, 0, z + .83)))


def walls(s, v, L, z, h, w, Y, top):
    """Sliding walls: two leaves a side in one plane, thin posts at their edges, a rail above and below, the locks' levers at the ends."""
    r, n = v.pick(.003, 0, 0), v.pick(9, 5, 4)
    P = lid(s, v, L, w, z, h)
    eave = P[0][1]
    for k in (1, -1):
        end_wall(s, v, k, L, z, h, w, P, r, n)
    a = L - .115
    s.put(M.slab("FLOOR", "chassis", rect(-a, -w + .1, a, w - .1, 0), TOP, z - .06, z - .02, 0))
    for sgn in (1, -1):
        for j, (p, q) in enumerate(((-a, -.045), (.045, a))):
            c, d = (q, p) if sgn > 0 else (p, q)
            s.put(G.patch("SLIDING WALL", C, (c, sgn * (w - .012), z + .01), (d, sgn * (w - .012), z + .01), (d, sgn * (w - .012), eave - .03), (c, sgn * (w - .012), eave - .03), 0, seed=500 + j + 2 * sgn, step=v.pick(.22, .6, 9)))
            if not v.near:
                continue
            f = lambda o0, o1: sorted((sgn * (w + o0), sgn * (w + o1)))                                                  # noqa: E731
            m = max(3, round((q - p) / 1.35))                           # the panels' joints: narrow strips with rivets
            for x in np.linspace(p, q, m + 1)[1:-1]:
                s.put(M.slab("WALL JOINT", C, rect(x - .022, z + .04, x + .022, eave - .06, 0), SIDE, *f(-.012, -.004), 0))
                s.close(M.slab("WALL BOLT", C, rect(x - .006, z + .3 + 0, x + .006, z + .312, 0), SIDE, *f(-.004, 0), 0))
            for x in (p + .035, q - .035):
                s.put(M.slab("WALL EDGE", C, rect(x - .035, z - .005, x + .035, eave - .015, 0), SIDE, *f(-.03, .014), r, seg=1))
            for q_ in (z + .02, eave - .05):
                s.put(M.slab("WALL EDGE", C, rect(p, q_ - .035, q, q_ + .035, 0), SIDE, *f(-.03, .008), r, seg=1))
            for x in (p + .9, q - .9):                                   # arms that lift the wall off its seal, rollers on the rail
                s.put(M.slab("WALL ROLLER", "castiron", rect(x - .10, z - .085, x + .10, z - .015, .01, 1), SIDE, *f(-.06, .004), r, seg=1))
        if v.near:
            s.put(M.slab("WALL RAIL", C, rect(-L + .06, z - .125, L - .06, z - .085, 0), SIDE, *sorted((sgn * (w - .11), sgn * (w + .004))), r, seg=1), M.slab("EAVES", C, rect(-L + .02, eave - .012, L - .02, eave + .030, 0), SIDE, *sorted((sgn * (w - .05), sgn * (w + .012))), r, seg=1))
            for x in np.linspace(-L + .6, L - .6, max(4, round(2 * L / 1.9))):
                s.put(M.slab("RAIL BRACKET", C, [(sgn * Y, top - .22), (sgn * (Y + .03), top - .22), (sgn * (w - .02), z - .125), (sgn * Y, z - .125)], FRONT, x - .005, x + .005, 0))
            for k in (1, -1):                                           # the lever that opens a leaf, its grips
                x = k * (a - .10)
                y = sgn * (w + .016)
                s.put(tube("WALL HANDLE", "tap_yellow", [(x, y - sgn * .01, z + .12), (x, y + sgn * .05, z + .14), (x, y + sgn * .05, z + .46), (x, y - sgn * .01, z + .48)], .011, n), tube("WALL HANDLE", "tap_yellow", [(x, y - sgn * .01, eave - 1.05), (x, y + sgn * .05, eave - 1.03), (x, y + sgn * .05, eave - .83), (x, y - sgn * .01, eave - .81)], .011, n))
    if v.near:
        letter(s, v, L, w, z, eave, w, (a + .045) / 2, a, Y, top, sheets=True)


def boarded(s, v, L, z, h, w, Y, top):
    """The older box: upright steel posts with planks between them, a sliding door on a rail in the middle of each side, air shutters, a bowed roof."""
    r, n = v.pick(.003, 0, 0), v.pick(9, 5, 4)
    P = lid(s, v, L, w, z, h, .04)
    eave = P[0][1]
    a = L - .11
    door = 1.25 if v.door == "one" else 0.0
    m = max(2, round((a - door) / 1.15))
    posts = [door + (a - door) * i / m for i in range(m + 1)]
    for k in (1, -1):
        end_wall(s, v, k, L, z, h, w, P, r, n, posts=(-.75, 0.0, .75) if w > 1.2 else (-.42, .42))
    s.put(M.slab("FLOOR", "chassis", rect(-a, -w + .1, a, w - .1, 0), TOP, z - .06, z - .02, 0))
    face = w - .070
    for sgn in (1, -1):
        f = lambda o0, o1: sorted((sgn * (face + o0), sgn * (face + o1)))                                              # noqa: E731
        s.put(M.slab("SIDE WALL", C, rect(-a, z - .04, a, eave, 0), SIDE, *f(-.03, .0), 0))
        if v.near:
            b = v.pick(.135, .27, 1)
            rows = np.arange(z + .02, eave - .02, b)
            for q in rows:                                             # planks: only their gaps are cut in, as steps
                for k in (1, -1):
                    s.put(M.slab("WALL PLANK", C, rect(min(k * door, k * a), q + .003, max(k * door, k * a), min(q + b - .003, eave - .02), 0), SIDE, *f(0, .012), 0))
            for x in posts:
                for k in (1, -1) if x else (1,):
                    s.put(M.slab("WALL POST", C, [(k * x - .045, sgn * face), (k * x - .030, sgn * (face + .045)), (k * x + .030, sgn * (face + .045)), (k * x + .045, sgn * face)], TOP, z - .08, eave - .01, r, seg=1, both=False))
            s.put(M.slab("SIDE SILL", C, rect(-L + .05, z - .10, L - .05, z + .02, 0), SIDE, *f(-.02, .040), r, seg=1), M.slab("EAVES", C, rect(-L - .02, eave - .02, L + .02, eave + .03, 0), SIDE, *f(-.05, .062), r, seg=1))
            i = len(posts) - 2
            for k in (1, -1):                                          # an air shutter beside the end, high up
                c, half = k * (posts[i] + posts[i + 1]) / 2, min(.36, (posts[i + 1] - posts[i]) / 2 - .08)
                q = eave - .42
                s.put(M.slab("SHUTTER", C, rect(c - half, q - .22, c + half, q + .22, .01, 1), SIDE, *f(.012, .026), r, seg=1), *[M.slab("SHUTTER BLADE", C, [(sgn * (face + .026), t), (sgn * (face + .046), t - .012), (sgn * (face + .046), t - .006), (sgn * (face + .026), t + .040)], FRONT, c - half + .03, c + half - .03, 0) for t in np.arange(q - .18, q + .16, .062)])
        if not door:
            continue
        # ---- the door: a frame with ribs, hung from a rail that reaches as far as the door slides
        g0, g1 = .048, .080
        zt = min(eave - .10, z + 2.32)
        s.put(M.slab("WAGON DOOR", C, rect(-door - .06, z - .01, door + .06, zt, .01, 1), SIDE, *f(g0, g1), r, seg=1))
        way = 1
        s.put(M.slab("DOOR RAIL", C, rect(-door - .15, zt + .005, door + 2 * door + .10 if a > 3 * door + .1 else a, zt + .075, 0), SIDE, *f(.02, .125), r, seg=1))
        if v.near:
            for q in np.linspace(z + .02, zt - .06, 5):
                s.put(M.slab("DOOR RIB", C, [(sgn * (face + g1), q), (sgn * (face + g1 + .028), q + .015), (sgn * (face + g1 + .028), q + .045), (sgn * (face + g1), q + .06)], FRONT, -door + .01, door - .01, 0))
            for x in (-door + .02, 0.0, door - .02):
                s.put(M.slab("DOOR EDGE", C, rect(x - .04, z, x + .04, zt - .01, 0), SIDE, *f(g1, g1 + .034), r, seg=1))
            for x in (-door + .35, door - .35):
                s.put(revolve("DOOR ROLLER", "castiron", [(0, -.018), (.048, -.018), (.048, .018), (0, .018)], v.pick(18, 9, 6), "y").moved(t=(x, sgn * (face + .10), zt + .0)))
            x = -door * way + .10
            y = sgn * (face + g1 + .034)
            s.put(tube("DOOR HANDLE", "tap_yellow", [(x, y - sgn * .01, z + .55), (x, y + sgn * .05, z + .57), (x, y + sgn * .05, z + .95), (x, y - sgn * .01, z + .97)], .012, n), M.slab("DOOR LATCH", "castiron", rect(x - .20, z + 1.05, x + .05, z + 1.13, .01, 1), SIDE, *sorted((y, y + sgn * .03)), r, seg=1))
            o = sgn * (w - .08)
            s.put(tube("DOOR STEP", C, [(-.30, o, z - .12), (-.30, o, z - .62), (.30, o, z - .62), (.30, o, z - .12)], .016, n), tube("DOOR STEP", C, [(-.30, o, z - .38), (.30, o, z - .38)], .013, n))
    if v.near:
        i = max(0, len(posts) - 3)
        c = (posts[i] + posts[i + 1]) / 2 if len(posts) > 2 else (door + a) / 2
        letter(s, v, L, w, z, eave, face + .030, c, a, Y, top, sheets=False, bay=min(1.62, posts[1] - posts[0] - .12), door=door)


def letter(s, v, L, w, z, eave, y, c, a, Y, top, sheets, bay=1.62, door=0.0):
    """Bottom left of a side: number, tables, volume; the owner's mark high in the right half (or on the door)."""
    for k in (1, -1):
        if sheets:
            left, size, face = k * (a - .22), 1.55, w - .001
            s.put(M.slab("TEXT PLATE", C, rect(min(left + k * .07, left - k * (size + .07)), z + .10, max(left + k * .07, left - k * (size + .07)), z + 1.10, .02, 2), SIDE, *sorted((k * (w - .02), k * (w - .002))), 0))
            q = [z + .78, z + .34, z + .12]
            G.number(s, k, left - k * size / 2, q[0], face, high=.115, wide=size)
            G.owner(s, k, left - k * size / 2, z + .98, face, wide=size)
            G.write(s, k, left, q[0] - .21, face, (0, 0, "HABBIINS" if v.length > 18 else "HBBINS", .070), (.66, .010, f"{v.length + 1.24:.2f} M", .050), (1.14, .010, f"{v.length * .9 * 2.9 * 2.7:.0f} M3", .050))
            G.load_table(s, k, left, q[1] - .10, face, (36, 45, 54, 62) if v.length > 18 else (16, 20, 25, 27))
            G.inspection(s, k, left - k * .95, q[1] - .08, face)
            s.logo.append((k, -k * a * .48, z + (eave - z) * .60, min(3.0, a * .55), .95, None))
        else:
            s.put(M.slab("NUMBER PLATE", C, rect(k * c - bay / 2, z + .52, k * c + bay / 2, z + 1.60, .01, 1), SIDE, *sorted((k * (y - .02), k * y)), 0))
            left, face = k * (c + bay / 2 - .05), y + .001
            size = bay - .10
            G.number(s, k, k * c, z + 1.30, face, high=min(.105, size / 8.6), wide=size)
            G.owner(s, k, k * c, z + 1.48, face, high=min(.085, size / 9), wide=size)
            G.write(s, k, left, z + 1.10, face, (0, 0, "GBS", .070), (.42, .010, f"{v.length + 1.24:.2f} M", .046))
            if size > .74:
                G.load_table(s, k, left, z + .74, face, (16, 20, 25, 27))
            G.write(s, k, left, z + .60, face, (0, 0, "14.5 T", .050))
            if door:
                s.put(M.slab("MARK PLATE", C, rect(-door + .30, z + 1.18, door - .30, z + 1.92, .01, 1), SIDE, *sorted((k * (y + .048), k * (y + .088))), 0))
                s.logo.append((k, 0.0, z + 1.55, 1.5, .60, y + .090))
            else:
                s.logo.append((k, 0.0, z + (eave - z) * .6, 1.5, .62, y + .004))
    _ = (Y, top)


MODULES = (
    Body("closed", "Closed", closed, version=2, says=("number", "name", "mark"), zone=0, weight=4, length=(7.0, 25.0, .01, 23.9), over=2.6, belly=lambda v: v.bed - .8, holds=dense(.35), mass=lambda v: .8 * v.length,
         usual={**W, "body_across": 2.9, "body_bed": 1.2, "body_top": 4.25}, **OVER,
         **{**sized(FULL[:-1], fields=(Field("door", "Doors", (Option("walls", "Sliding walls"), Option("one", "One door a side"), Option("none", "None"))), ROOF, G.USED)), "close": True}),
)
