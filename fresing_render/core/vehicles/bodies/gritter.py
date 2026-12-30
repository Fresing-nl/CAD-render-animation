"""The gritter (0883i, made again in 0894e): a V hopper of folded plate on two soles, a belt in its foot, chute and spinning disc over the road behind, brine tanks under its
slopes – and the snow plough as a thing on the front. Sizes and links: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)``; the plough's 0 is the middle of the bumper."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Number, Option, Thing
from ._special import SUB, loft
from ._vessel import within, zones
from ._works import math, noise, np, rect, rounded

HALF, RIM, KNEE, FOOT, IN = 1.13, SUB + 1.66, SUB + 1.08, SUB + .16, .30             # half its width, its rim, where the side turns upright, the belt, half the belt


def shape(v):
    g = SimpleNamespace(L=v.length, steel="stainless" if v.finish == "stainless" else "body", c=v.length - 1.02)
    n = max(4, round(g.c / .62))
    g.ribs = [.12 + (g.c - .24) * k / (n - 1) for k in range(n)]
    g.ds, g.zd = g.L + .24, -.50                                                       # the disc
    return g


def inside(z):
    """Half the hopper's width inside at a height."""
    return float(np.interp(z, [FOOT, KNEE, RIM], [IN, HALF - .06, HALF - .06]))


def hopper(b, v, g):
    m, c = g.steel, g.c
    y1 = HALF - .055
    line = [(IN, FOOT - .10), (IN, FOOT), *([(IN + (y1 - IN) * t, FOOT + (KNEE - FOOT) * t) for t in (.96,)]), (y1, KNEE + .03), (y1, RIM - .05), (y1 + .005, RIM - .01)]
    for s in (1, -1):
        G = np.array([[(-d, s * y, z) for y, z in line] for d in (.03, c)])
        b.bent_plate("HOPPER SIDE", G, .005, m, away=(-c / 2, 0, RIM + 1), angle=30)
    b.beam("HOPPER RIM", m, (.0, HALF - .03, RIM), (c + .03, HALF - .03, RIM), .075, .055, .014, both=True)
    for d in (.0, c + .03):
        b.beam("HOPPER RIM", m, (d, -HALF + .06, RIM), (d, HALF - .06, RIM), .06, .055, .014)
    b.beam("KNEE BAR", m, (.03, HALF - .035, KNEE + .02), (c, HALF - .035, KNEE + .02), .035, .05, .006, both=True)
    end = [(-IN, FOOT - .02), (IN, FOOT - .02), (y1, KNEE + .02), (y1, RIM), (-y1, RIM), (-y1, KNEE + .02)]
    b.sheet("HOPPER END", m, end, "front", .028, .034)
    b.sheet("HOPPER END", m, end, "front", c - .004, c + .002)
    for d in g.ribs:                                                                       # folded ribs: a web that stands on the sole, a flange out at the side
        k = [(.40, SUB + .115), (.52, SUB + .115), (HALF - .002, KNEE - .06), (HALF - .002, RIM - .03), (y1, RIM - .03), (y1, KNEE + .03), (IN + .02, FOOT + .06), (IN + .06, SUB + .115)]
        b.sheet("HOPPER RIB", m, k, "front", d - .003, d + .003, both=True)
        if b.near:
            b.quad("RIB FLANGE", m, [(d - .032, HALF, KNEE - .06), (d + .032, HALF, KNEE - .06), (d + .032, HALF, RIM - .03), (d - .032, HALF, RIM - .03)], .005, both=True)
            b.quad("RIB FLANGE", m, [(d - .032, .522, SUB + .115), (d + .032, .522, SUB + .115), (d + .032, HALF, KNEE - .06), (d - .032, HALF, KNEE - .06)], .005, both=True)
    for y in (-.62, 0, .62) if b.near else ():
        lo = float(np.interp(abs(y), [IN, y1], [FOOT, KNEE])) + .05
        for d0, d1 in ((-.012, .028), (c + .002, c + .042)):
            b.box("END RIB", m, (d0, d1), (y - .035, y + .035), (lo, RIM - .03), .006)
    b.beam("SOLE", "body", (.02, .43, SUB + .058), (c + .30, .43, SUB + .058), .12, .115, .012, both=True)
    for d in g.ribs[::2] if b.near else ():
        b.box("SOLE CLAMP", "steel", (d + .10, d + .20), (.47, .53), (SUB - .16, SUB + .06), .006, both=True)
    if v.legs == "yes":                                                                     # it can stand on legs of its own: they lie folded under the brine tanks
        for d0, d1 in ((.14, .5 * c - .06), (.5 * c + .06, c - .10)):
            b.beam("STAND LEG", "galv", (d0, HALF - .02, SUB + .02), (d1, HALF - .02, SUB + .02), .07, .07, .008, both=True)
            for d in (d0 + .06, d1 - .06):
                b.box("LEG POCKET", m, (d - .06, d + .06), (HALF - .075, HALF + .030), (SUB - .035, SUB + .075), .006, both=True)
    # the belt in its foot, driven at the rear
    b.box("SALT BELT", "rubber", (.10, c + .20), (-IN + .01, IN - .01), (FOOT - .085, FOOT - .070), 0)
    b.lathe("BELT ROLLER", "steel", [(0, -IN), (.052, -IN), (.052, IN), (0, IN)], (c + .20, 0, FOOT - .125), "y", 14)
    b.box("BELT TROUGH", m, (.03, c + .28), (-IN - .02, IN + .02), (FOOT - .20, FOOT - .19), 0)


def salt(b, v, g):
    """A heap as a loader leaves it: two or three tops, hollows, lumps; the grid stands out of its lower half."""
    if v.carries == "salt":
        n, k = b.v.pick(70, 18, 6), b.v.pick(34, 9, 4)
        x, y = np.linspace(.04, g.c - .01, n), np.linspace(-1, 1, k)
        u, w = np.meshgrid(x, y, indexing="ij")
        tops = np.linspace(.75, g.c - .75, max(2, round(g.c / 1.5)))
        h = np.max([.40 * np.exp(-((u - t) / .62) ** 2 - (w / .72) ** 2) for t in tops], axis=0)
        z = RIM - .42 + h * (.62 if v.top == "cover" else 1) + (noise(u * 3, w * 3, 4) - .5) * .07 + (noise(u * 14, w * 14, 8, 2) - .5) * (.03 if b.close else 0)
        half = HALF - .062
        P = np.stack([-u, w * half, z], 2)
        low = P.copy()
        low[..., 2] = RIM - .55
        b.add(loft("SALT", "salt", np.concatenate([P, low[:, ::-1]], 1), True, 50))
    else:                                                                                   # what stuck to the slopes
        for s in (1, -1):
            zs = np.linspace(KNEE, FOOT + .02, 7)
            G = np.array([[(-d, s * inside(z), z) for d in np.linspace(.06, g.c - .06, 15)] for z in zs])
            b.crust(G, np.full(G.shape, [0, -s * .7, .7], float), .45, .02, 3 + s, .09, lambda p, q: .3 + .7 * p, "salt", name="SALT CRUST", near=True)
    if v.top == "grid":                                                                     # welded panels like a flat roof, they lift out one by one
        n = max(2, round(g.c / 1.15))
        w, up = (g.c - .10) / n, .13
        for q in range(n):
            a, e = .05 + q * w + .008, .05 + (q + 1) * w - .008
            for s in (1, -1):
                p, r = (s * (HALF - .09), RIM + .022), (0, RIM + up)
                for d in np.arange(a + .02, e, (e - a - .04) / round((e - a) / .115)) if b.near else ():
                    b.quad("GRID BAR", "galv", [(d - .003, p[0], p[1]), (d + .003, p[0], p[1]), (d + .003, r[0], r[1]), (d - .003, r[0], r[1])], .032)
                for t in (0, .34, .67, 1):
                    y, zz = p[0] + (r[0] - p[0]) * t, p[1] + (r[1] - p[1]) * t
                    b.box("GRID FRAME", "galv", (a, e), (y - .006, y + .006), (zz - .030, zz + .006), 0)
        b.beam("RIDGE BAR", g.steel, (.03, 0, RIM + up - .055), (g.c, 0, RIM + up - .055), .04, .05, .006)
    else:
        cover(b, v, g)


def cover(b, v, g):
    """A tarpaulin over three to five bows, rolled up from the right side by a crank; its folds hang between the bows."""
    n, k = b.v.pick(80, 26, 5), b.v.pick(25, 11, 5)
    bows = np.linspace(.03, g.c, max(3, round(g.c / .85)) + 1)
    x, t = np.linspace(-.02, g.c + .05, n), np.linspace(-1, 1, k)
    dip = np.min([np.abs(x - q) for q in bows], axis=0) / ((bows[1] - bows[0]) / 2)
    y = np.sign(t) * np.where(np.abs(t) < .82, np.abs(t) / .82 * (HALF + .012), HALF + .012)
    z = np.where(np.abs(t) < .82, RIM + .035 + .20 * (1 - (np.abs(t) / .82) ** 2.2), RIM + .035 - (np.abs(t) - .82) / .18 * .20)
    sag = .030 * np.sin(np.clip(dip, 0, 1) * np.pi / 2)[:, None] * np.clip(1.15 - np.abs(t) / .82, 0, 1)[None]
    P = np.stack([np.repeat(-x[:, None], k, 1), np.repeat(y[None], n, 0), z[None] - sag], 2)
    hem = np.abs(t) > .95
    P[:, hem, 1] += np.sign(t[hem]) * .010 * np.sin(x[:, None] * 9)
    b.bent_plate("HOPPER COVER", P, .003, "tarp", away=(-g.c / 2, 0, RIM - 1), angle=50)
    arch = [(q, RIM + .032 + .20 * (1 - (abs(q) / (HALF + .012)) ** 2.2)) for q in np.linspace(-HALF + .03, HALF - .03, b.v.pick(21, 9, 5))]
    for d in (.032, g.c - .002):
        b.sheet("COVER END", g.steel, [(-HALF + .03, RIM + .02), (HALF - .03, RIM + .02), *arch[::-1]], "front", d, d + .004)
    b.pipe("COVER ROLL", "galv", [(-.06, -HALF - .040, RIM - .16), (g.c + .10, -HALF - .040, RIM - .16)], .022, 12)
    b.pipe("COVER CRANK", "steel", [(g.c + .10, -HALF - .040, RIM - .16), (g.c + .14, -HALF - .040, RIM - .16), (g.c + .14, -HALF - .040, RIM - .42), (g.c + .24, -HALF - .040, RIM - .42)], .012, 8, bend=.02)
    for d in np.arange(.35, g.c, .70) if b.near else ():
        b.box("COVER STRAP", "black", (d - .020, d + .020), (HALF + .022, HALF + .026), (RIM - .34, RIM - .10), 0)
        b.box("STRAP HOOK", "steel", (d - .022, d + .022), (HALF + .002, HALF + .024), (RIM - .36, RIM - .33), .002)


def brine(b, v, g):
    """Plastic tanks blown to fit under the slope, two a side, straps round them, one pipe that joins them all."""
    mat = {"bright": "yellow_hose", "grey": "grey"}[v.style]
    o = [(.56, SUB + .125), (HALF + .035, SUB + .125), (HALF + .035, KNEE - .06), (HALF - .055, KNEE - .06)]
    n = 2 if g.L > 3.6 else 1
    w = (g.c - .20) / n
    for s in (1, -1):
        for q in range(n):
            a, e = .10 + q * w + .015, .10 + (q + 1) * w - .015
            r = .07
            k = b.v.pick(5, 2, 1)
            rows = []
            for d, i in [(a, r), *[(a + r * (1 - math.cos(t)), r * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, k + 1)[1:]], *[(e - r * (1 - math.cos(t)), r * (1 - math.sin(t))) for t in np.linspace(math.pi / 2, 0, k + 1)[:-1]], (e, r)]:
                c = np.mean(o, 0)
                p = np.array(o) + (c - o) / np.abs(np.array(o) - c).max(1)[:, None] * i
                rows.append([(-d, s * y, z) for y, z in rounded([tuple(x) for x in p], .06, b.v.pick(5, 2, 1))])
            G = np.array(rows)
            b.add(loft("BRINE TANK", mat, G, True, 45))
            for d in (a + .24 * (e - a), a + .76 * (e - a)) if b.near else ():
                b.sheet("TANK STRAP", "stainless", [(s * .70, SUB + .121), (s * (HALF + .039), SUB + .121), (s * (HALF + .039), KNEE - .10), (s * (HALF + .034), KNEE - .10), (s * (HALF + .034), SUB + .126), (s * .70, SUB + .126)], "front", d - .025, d + .025)
            for t in (.5,) if b.near else ():
                d = a + t * (e - a)
                b.lathe("TANK CAP", "black", [(0, .035), (.055, .035), (.062, .025), (.062, 0), (0, 0)], (d, s * (HALF - .015), KNEE - .062), "z", 14)
                b.box("LEVEL MARKS", "black", (d + .30, d + .303), (s * (HALF + .035) - .0015, s * (HALF + .035) + .0015), (SUB + .25, KNEE - .20), 0)
                for zz in np.arange(SUB + .30, KNEE - .20, .10) if b.close else ():
                    b.box("LEVEL MARKS", "black", (d + .30, d + .34), (s * (HALF + .035) - .0015, s * (HALF + .035) + .0015), (zz, zz + .004), 0)
        if b.near:
            y = s * (HALF - .10)
            b.pipe("BRINE PIPE", "black", [(.3, y, SUB + .10), (g.c + .12, y, SUB + .10), (g.c + .30, s * .52, SUB + .10)], .024, 8, bend=.08)


def spreader(b, v, g):
    c, ds, zd = g.c, g.ds, g.zd
    st = "stainless"
    # the head: the belt throws the salt off its end into the chute; motor and gearbox at its side
    b.sheet("SPREADER HEAD", st, [(c + .03, SUB + .01), (c + .46, SUB + .01), (c + .46, FOOT + .16), (c + .34, FOOT + .30), (c + .03, FOOT + .36)], "side", -IN - .05, IN + .05, .006)
    b.box("HEAD FLAP", "rubber", (c + .455, c + .463), (-IN, IN), (SUB - .02, SUB + .12), 0)
    b.box("GEARBOX", "castiron", (c + .12, c + .29), (IN + .05, IN + .17), (FOOT - .20, FOOT - .02), .015)
    b.lathe("BELT MOTOR", "black", [(0, 0), (.062, 0), (.062, .15), (.045, .17), (0, .17)], (c + .20, IN + .17, FOOT - .11), "y", 14)
    if b.near:
        for y in (.045, -.045):
            b.hose([(c + .20, IN + .30, FOOT - .10), (c + .10, .60, FOOT - .04 + y), (c - .05, .52, SUB + .02)], .012, "rubber", 6)
        b.box("CONTROL BOX", "yellow_hose", (c + .06, c + .30), (-IN - .24, -IN - .06), (FOOT - .12, FOOT + .28), .015)
        b.push_buttons(c + .18, -IN - .245, FOOT + .10, "-y", 2, 2, "panel_grey") if b.close else None
    up = v.disc == "up"
    b.box("BELT TUNNEL", st, (c + .44, g.L + .03), (-IN - .03, IN + .03), (FOOT - .13, FOOT + .07), .008, 2)              # the belt runs on over the frame's end
    for d in (c + .52, g.L - .16) if b.near else ():
        b.beam("TUNNEL STAY", "chassis", (d, IN + .01, FOOT - .12), (d, .43, SUB - .02), .05, .05, .005, both=True)
    with b.move("spreader", (g.L + .05, 0, FOOT + .08), "y", 178.0, 176.0 if up else 0.0):
        w0, w1 = .20, .13
        p = [(g.L + .035, FOOT + .06), (g.L + .36, FOOT + .06), (ds + .13, zd + .17), (ds - .11, zd + .17)]
        b.quad("SPREADER CHUTE", st, [(p[0][0], w0, p[0][1]), (p[3][0], w1, p[3][1]), (p[2][0], w1, p[2][1]), (p[1][0], w0, p[1][1])], .004, both=True)
        b.quad("SPREADER CHUTE", st, [(p[1][0], w0, p[1][1]), (p[2][0], w1, p[2][1]), (p[2][0], -w1, p[2][1]), (p[1][0], -w0, p[1][1])], .004)
        b.quad("SPREADER CHUTE", st, [(p[0][0], -w0, p[0][1]), (p[3][0], -w1, p[3][1]), (p[3][0], w1, p[3][1]), (p[0][0], w0, p[0][1])], .004)
        if b.near:
            for t in (.02, .5, .97):
                a = [np.array(p[0]) + (np.array(p[3]) - p[0]) * t, np.array(p[1]) + (np.array(p[2]) - p[1]) * t]
                w = w0 + (w1 - w0) * t + .012
                b.sheet("CHUTE FRAME", st, rect(a[0][0] - .012, -w, a[1][0] + .012, w, 0), "top", a[0][1] - .015, a[0][1] + .015, holes=[rect(a[0][0] + .004, -w + .014, a[1][0] - .004, w - .014, 0)])
        b.sheet("DISC HOOD", st, rounded([(ds - .24, -.24), (ds + .30, -.24), (ds + .30, .24), (ds - .24, .24)], .10, 5), "top", zd + .155, zd + .160)
        a = np.linspace(-2.2, 2.2, 15 if b.close else 7)
        b.bent_plate("SPLASH SKIRT", np.array([[(-(ds - .35 * math.cos(t)), .35 * math.sin(t), z) for t in a] for z in (zd + .16, zd - .02)]), .006, "rubber", away=(-ds, 0, zd), angle=60)
        with b.move("disc", (ds, 0, zd), "z", 360.0, 0.0):
            b.lathe("SPREADER DISC", st, [(0, 0), (.285, .02), (.29, .026), (.285, .032), (.06, .014), (.05, .06), (0, .065)], (ds, 0, zd), "z", 26)
            for k in range(6) if b.near else ():
                t0 = 2 * math.pi * k / 6
                L = [(ds + r * math.cos(t0 + r * 1.6), r * math.sin(t0 + r * 1.6)) for r in (.055, .13, .21, .285)]
                for (d0, y0), (d1, y1) in zip(L, L[1:]):
                    b.quad("DISC VANE", st, [(d0, y0, zd + .014), (d1, y1, zd + .030), (d1, y1, zd + .085), (d0, y0, zd + .075)], .003)
        b.lathe("DISC MOTOR", "black", [(0, 0), (.05, 0), (.05, -.11), (0, -.12)], (ds, 0, zd - .005), "z", 12)
        if b.near:
            b.hose([(g.L + .10, .22, FOOT + .02), (ds + .16, .22, SUB - .20), (ds + .12, .19, zd + .22), (ds + .04, .10, zd + .13)], .012, "mark_blue", 6)
            b.hose([(g.L + .10, -.22, FOOT + .02), (ds + .17, -.22, SUB - .20), (ds + .16, -.16, zd + .10), (ds + .02, -.02, zd - .10)], .011, "rubber", 6)


def rear(b, v, g):
    L = g.L
    b.box("REAR BEAM", "body", (L - .10, L - .02), (-1.20, 1.20), (SUB - .11, SUB + .01), .012, 2)
    b.beam("REAR BEAM ARM", "chassis", (g.c - .1, .43, SUB - .06), (L - .09, .43, SUB - .06), .08, .10, .005, both=True)
    for s in (1, -1):
        b.box("BOARD POST", "body", (L - .075, L - .035), (s * 1.0 - .02, s * 1.0 + .02), (SUB, SUB + .62), .004)
        b.board(L - .035, s * 1.0, SUB + .42, .34, .34, lean=-s)
    b.tape_rear(L - .019, .40, 1.12, SUB - .05, .05)
    b.tail_lights(L - .03, SUB - .30, .84, (.84, SUB - .48), SUB - .10)
    # a ladder up to the rim at the left with a tread to stand on, lamps on two posts over the rim
    b.ladder(g.c + .075, .80, SUB + .02, RIM - .02, .36, off=-.02)
    if b.near:
        b.box("STEP", "galv", (g.c + .10, g.c + .30), (.62, .98), (SUB + .015, SUB + .035), .004)
        for y in (.62, .98):
            b.pipe("RIM GRIP", "galv", [(g.c + .075, y, RIM - .05), (g.c + .075, y, RIM + .30), (g.c - .15, y, RIM + .30), (g.c - .15, y, RIM)], .015, 8, bend=.07) if v.top == "grid" else None
        b.pipe("RIM LAMP CABLE", "black", [(g.c + .05, -.60, RIM - .16), (g.c + .05, -.60, FOOT + .3)], .007, 5)
    b.work_lamp(g.c + .10, -.60, RIM - .16, "spread_work", (-1, 0, -1.2))
    b.beam("BEACON POST", "body", (g.c + .06, HALF - .12, RIM - .10), (g.c + .06, HALF - .12, RIM + .10), .04, .04, .004, both=True)
    b.beacon(g.c + .06, HALF - .12, RIM + .10, "body_beacon", both=True)
    y = HALF + .036
    b.box("MARKER RAIL", "body", (.03, g.c), (HALF - .02, HALF + .034), (SUB + .062, SUB + .118), .006, both=True)
    b.side_markers(y, SUB + .09, .35, g.c - .25)


@within
def make(b, v):
    g = shape(v)
    b.keep = ("HOPPER SIDE", "HOPPER RIB", "SALT", "SPREADER CHUTE", "HOPPER COVER", "BRINE TANK", "SPREADER DISC") if b.near else ()
    b.subframe(.05, g.L - .10)
    hopper(b, v, g)
    salt(b, v, g)
    if v.brine == "yes":
        brine(b, v, g)
    spreader(b, v, g)
    rear(b, v, g)
    if v.used != "new":
        salted(b, v, g)
    b.boxes = [((g.c, 2 * HALF, .6), (-g.c / 2, 0, RIM - .3)), ((g.c, 1.3, 1.0), (-g.c / 2, 0, SUB + .55))]
    b.logo = [(s, -g.c / 2, (KNEE + RIM) / 2, .5 * g.c, .30, HALF + .004) for s in (1, -1)]
    return zones(b.done(1), [("HOPPER", 4), ("RIB FLANGE", 4), ("KNEE BAR", 4), ("END RIB", 4), ("COVER END", 4), ("LEG POCKET", 4), ("", 6)])


def salted(b, v, g):
    """Salt on rim and beams, rust that runs from the ribs' edges."""
    much = .30 if v.used == "worked" else .62
    rng = np.random.default_rng(2)
    for s in (1, -1):
        for k in range(round(g.c / .7)):                                                 # in lengths, so that the grains stay small
            G = np.array([[(-d, s * y, RIM + .0285) for y in np.linspace(HALF - .062, HALF + .002, 4)] for d in np.linspace(.03 + k * .7, min(g.c, .73 + k * .7), 5)])
            b.crust(G, np.full(G.shape, [0, 0, 1.0]), much * .8, .008, 60 + 9 * k + s, .045, lambda u, w: np.sin(math.pi * u) ** .3 * (1 - .5 * np.abs(2 * w - 1)), "salt", name="SALT CRUST")
    G = np.array([[(-d, y, SUB + .011) for y in np.linspace(-1.18, 1.18, 25)] for d in np.linspace(g.L - .095, g.L - .025, 3)])
    b.crust(G, np.full(G.shape, [0, 0, 1.0]), much, .010, 12, .06, None, "salt", name="SALT CRUST")
    G = np.array([[(-d, y, SUB + .118) for y in np.linspace(.375, .485, 3)] for d in np.linspace(g.c - .4, g.c + .28, 9)])
    for s in (1, -1):
        H = G * [1, s, 1]
        b.crust(H, np.full(G.shape, [0, 0, 1.0]), much + .15, .014, 14 + s, .06, None, "salt", name="SALT CRUST")
    if g.steel == "body" and b.close:
        for q, d in enumerate(g.ribs):
            for s in (1, -1):
                h = rng.uniform(.18, .46)
                G = np.array([[(-(d + w), s * (HALF + .0006), z) for w in (-.031, -.010, .012, .031)] for z in np.linspace(KNEE - .05, KNEE - .05 + h, 7)])
                b.runs(G[::-1], np.full(G.shape, [0, s, 0], float), much, 40 + q + 9 * s, None, "rust", name="RUST RUN", width=.014)


def letters(v):
    g = shape(v)
    return [["side", -(g.c - .10), -.10, KNEE + .10, RIM - .10, .006]]


# --------------------------------------------------------------------------------------------- the plough
def coil(b, name, p, q, r, wire, turns):
    """A spring as one sees it: a wire wound round its axis; from further off a bar."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    if not b.close:
        b.pipe(name, "black", [p, q], r * .9, 7)
        return
    u = (q - p) / np.linalg.norm(q - p)
    e = np.cross(u, [0, 1.0, 0])
    e /= np.linalg.norm(e)
    w = np.cross(u, e)
    t = np.linspace(0, 2 * math.pi * turns, turns * 9 + 1)
    b.pipe(name, "black", p + (q - p) * (t / t[-1])[:, None] + r * (np.cos(t)[:, None] * e + np.sin(t)[:, None] * w), wire, 0)


@within
def plough(b, v):
    """The plate on the truck, a lifting frame, the blade across at an angle: rolled plate on ribs, its edge in pieces that tip back over a stone."""
    g = -.78                                                                                # the road under the bumper's middle
    down, W, H = v.pose == "down", v.width or 3.0, 1.02
    up = 0.0 if down else .34
    cl = "orange_plate"
    b.sheet("PLOUGH PLATE", "chassis", rounded([(-.44, -.31), (.44, -.31), (.44, .16), (-.44, .16)], .05, 4), "front", -.075, -.045, .004, holes=[rounded(rect(-.22, -.22, .22, .06, 0), .05, 4)])
    b.bolts([(-.076, y, z) for y in (-.38, .38) for z in (-.24, -.08, .09)], "x", .016) if b.close else None
    for s in (1, -1):
        for q in (.27, .37):
            b.sheet("PLOUGH LUG", "chassis", rounded([(-.06, -.30), (-.06, -.08), (-.18, -.12), (-.21, -.22), (-.18, -.30)], .03, 3), "side", s * q - .008, s * q + .008)
        b.pipe("PLOUGH PIN", "steel", [(-.15, s * .25, -.21), (-.15, s * .39, -.21)], .022, 10)
        b.beam("PLOUGH ARM", cl, (-.15, s * .32, -.21), (-.62, s * .26, g + .36 + up), .08, .10, .010)
    b.sheet("RAM LUG", "chassis", rounded([(-.06, .0), (-.06, .13), (-.15, .12), (-.17, .04)], .02, 3), "side", -.05, .05)
    b.ram((-.13, 0, .08), (-.60, 0, g + .42 + up), .040, .42, "black")
    b.beam("PLOUGH BEAM", cl, (-.66, -.52, g + .36 + up), (-.66, .52, g + .36 + up), .11, .11, .012)
    b.lathe("TURN PIN", "steel", [(0, -.12), (.06, -.12), (.06, .12), (0, .12)], (-.72, 0, g + .36 + up), "z", 14)
    ang = {"left": 26.0, "right": -26.0, "straight": 0.0}[v.side]
    n, m = v.pick(31, 13, 5), v.pick(17, 9, 4)
    with b.move("blade", (-.72, 0, g + .4 + up), "z", 32.0, ang):
        tt = np.linspace(-52, 74, m)
        R = .60
        # the rolled plate, taller to the side it throws to: x forward from the blade's back
        prof = [(.86 + R - R * math.cos(math.radians(t)), .47 + R * math.sin(math.radians(t))) for t in tt]
        x0 = min(p[0] for p in prof)
        side = 1 if v.side != "left" else -1
        tall = lambda y: 1 + (.20 * (y * -side / W + .5) if v.side != "straight" else .0)                # noqa: E731
        P = np.array([[(x, y, g + up + .10 + (z - prof[0][1]) * tall(y)) for x, z in prof] for y in np.linspace(-W / 2, W / 2, n)])
        b.bent_plate("PLOUGH BLADE", P, .006, cl, away=(-2, 0, g + .5), angle=50)
        f = lambda y, k: P[0, k] * [1, 0, 0] + [0, y, g + up + .10 + (prof[k][1] - prof[0][1]) * tall(y)]          # noqa: E731
        for y in np.linspace(-W / 2 + .012, W / 2 - .012, 8 if b.near else 4):
            o = [(-(f(y, k)[0] - .006), f(y, k)[2]) for k in range(m)]
            back = [(-(f(y, k)[0] - .10), f(y, k)[2]) for k in range(m)]
            b.sheet("PLOUGH RIB", cl, o + back[::-1], "side", y - .005, y + .005)
        top = lambda y: f(y, m - 1)                                                              # noqa: E731
        b.pipe("PLOUGH LIP", cl, [(-top(y)[0] - .008, y, top(y)[2]) for y in np.linspace(-W / 2, W / 2, 9 if b.close else 2)], .022, 8)
        for zz, w in ((.36, .10), (.72, .07)):
            b.beam("BLADE BEAM", cl, (-x0 + .115, -W / 2 + .03, g + zz + up), (-x0 + .115, W / 2 - .03, g + zz + up), w, w, .010)
        b.sheet("BLADE LUG", cl, rounded([(-.70, g + .28 + up), (-x0 + .08, g + .28 + up), (-x0 + .08, g + .44 + up), (-.70, g + .44 + up)], .03, 3), "side", .055, .080, both=True)
        b.ram((-.66, .42, g + .36 + up), (-x0 + .10, .80, g + .40 + up), .030, .45, "black", both=True)
        k = 4
        w = W / k
        for q in range(k):                                                                         # the edge: steel or rubber, held by two springs a piece
            y0, y1 = -W / 2 + q * w + .006, -W / 2 + (q + 1) * w - .006
            e = prof[0][0]
            b.quad("PLOUGH EDGE", "steel", [(-e - .004, y1, g + up + .16), (-e - .004, y0, g + up + .16), (-e - .050, y0, g + up + .008), (-e - .050, y1, g + up + .008)], .018)
            if b.near:
                for y in (y0 + .16, y1 - .16):
                    b.box("EDGE LUG", cl, (-e + .01, -e + .10), (y - .035, y + .035), (g + up + .10, g + up + .17), .006)
                    coil(b, "EDGE SPRING", (-e + .13, y, g + up + .17), (-x0 + .10, y, g + up + .31), .032, .007, 6)
                b.bolts([(-e - .012, y, g + up + .13) for y in np.linspace(y0 + .08, y1 - .08, 4)], "x", .013)
        b.quad("SPLASH FLAP", "rubber", [(-top(0)[0] + .01, -W / 2 + .05, top(-W / 2)[2] - .01), (-top(0)[0] + .01, W / 2 - .05, top(W / 2)[2] - .01), (-top(0)[0] - .17, W / 2 - .05, top(W / 2)[2] - .05), (-top(0)[0] - .17, -W / 2 + .05, top(-W / 2)[2] - .05)], .010)
        for s in (1, -1):                                                                          # what shows its ends to the driver and the others
            y = s * (W / 2 - .03)
            z1 = top(y)[2]
            b.pipe("PLOUGH WAND", "galv", [(-x0 + .06, y, z1 - .30), (-x0 + .06, y, z1 + .42)], .011, 6)
            b.box("PLOUGH FLAG", "lens_red", (-x0 + .058, -x0 + .062), tuple(sorted((y, y - s * .26))), (z1 + .20, z1 + .42), 0)
            b.lamp("PLOUGH LAMP", "plough" + (".L" if s > 0 else ".R"), "front_position", (.03, .08, .08), (x0 - .04, y, z1 + .09), (1, 0, 0), .01, "lens_white")
        if b.near:
            G = P[:, :max(4, m // 2)][:, ::-1].transpose(1, 0, 2)
            b.crust(G, np.full(G.shape, [1.0, 0, .1]), .34, .0012, 4, .07, lambda u, c: u ** 2, "steel", name="SCRAPED EDGE", run=.6)
    if b.near:
        for y in (-.05, .06):
            b.hose([(-.05, y, .02), (-.26, y + .05, -.02), (-.42, y + .10, g + .55 + up), (-.62, .30 + y, g + .46 + up)], .011, "rubber", 6)
    b.boxes = [((.35, W * .92, H), (1.0, 0, g + H / 2 + up))]
    return b.done()


def _ready(key, label, cab, hop, works, finish="paint", style="bright", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": hop, "vessel": hop, "works": works, **more}, {"finish": finish, "style": style})


READY = (
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 2011", "paint", "grey", frame="RAL 7021"),
    _ready("orange_steel", "Orange, stainless hopper", "RAL 2011", "RAL 2011", "RAL 2011", "stainless", "bright", frame="RAL 7021"),
    _ready("yellow", "All yellow", "RAL 1023", "RAL 1023", "RAL 1023", "paint", "grey", frame="RAL 7043"),
    _ready("white_orange", "White cab, orange hopper", "RAL 9016", "RAL 2011", "RAL 2011", "paint", "bright", frame="RAL 7021"),
    _ready("green_steel", "Green, stainless hopper", "RAL 6018", "RAL 6018", "RAL 7016", "stainless", "grey", frame="RAL 7016"),
    _ready("yellow_blue", "Yellow, blue frames", "RAL 1021", "RAL 1021", "RAL 5010", "paint", "bright", frame="RAL 5010"),
)
O = Option
PL = (O("left", "Throws to the left", 1), O("right", "Throws to the right", 6), O("straight", "Straight", 2))
MODULES = (
    Body("gritter", "Gritter", make, weight=1, version=2, hangs=.62, length=(3.4, 5.6, .05, 4.4), high=lambda v: RIM + .30, width=lambda v: 2.45, usual={"front": ("plough",)}, gives=("closed", "winter", "low_tail"), least=lambda v: 5.0, reach=lambda v: .55,
         letters=letters, ready=READY, painted={"vessel": "Hopper", "works": "Frames and rear"},
         fields=(Field("carries", "Salt", (O("salt", "Full", 6), O("empty", "Empty", 3))), Field("top", "On top", (O("grid", "Grid", 6), O("cover", "Cover", 4))),
                 Field("finish", "Hopper", (O("paint", "Painted", 6), O("stainless", "Stainless steel", 5))),
                 Field("brine", "Brine tanks", (O("yes", "Yes", 7), O("no", "No", 3))), Field("style", "Tank colour", (O("bright", "Yellow", 5), O("grey", "Grey", 4))),
                 Field("legs", "Legs of its own, folded", (O("yes", "Yes", 5), O("no", "No", 5))),
                 Field("disc", "Spinning disc", (O("down", "Down", 9), O("up", "Folded up", 0))),
                 Field("used", "Salt and rust", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
         mass=lambda v: 1.0 + .32 * v.bed, asks=("bed",)),
    Thing("plough", "Snow plough", plough, weight=0, where="front", mount="bumper", room=lambda v: 1.95 if v.side != "straight" else 1.40, area=lambda v: ((-.44, .44, -.31, .16),), mass=.75,
          needs=(("winter", "A snow plough comes with a gritter"),),
          fields=(Field("pose", "Stands", (O("up", "Lifted", 9), O("down", "Down, at work", 0))), Field("side", "Blade", PL[1:] + PL[:1]), Number("width", "Width", 2.6, 3.4, .1))),
)
