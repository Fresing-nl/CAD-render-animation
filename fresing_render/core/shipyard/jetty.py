"""Lifts that hang on a jetty (task 0900a): on piles, floating, on one post, davits. Real sizes: ``tasks/0900/REF-yard.md`` part 1."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import detail as D
from . import kit as S
from . import looks
from .spec import Field, Kind, Rest

CLEAR = .9                      # m of water between her sides and the piles, both together
AIR = 1.0                       # m her keel hangs over the water when she is up


def jetty(b, x0, x1, y0, y1, water, long="x", deep=3.0, mat="timber", z=0.0, tall=.62):
    """A planked jetty on piles; ``tall`` = where along it the power post stands (out of the way of a boat that swings over it)."""
    if not b.ground:
        return
    dx, dy = x1 - x0, y1 - y0
    along, across = (dx, dy) if long == "x" else (dy, dx)
    n = max(2, int(along / .148))
    w = along / n
    nails = lambda: [] if S.light() else [S.join([S.disc("SCREW", "steel", (d * w * .28, v, .0195), .006, .003, "z", 6) for d in (1, -1) for v in (-across * .38, 0, across * .38)], "SCREWS")]      # noqa: E731
    plank = b.piece(f"plank {across:.2f} {w:.3f} {mat}", lambda: [S.box("PLANK", mat, (w - .008, across, .038)), *nails()])
    dice = np.random.default_rng(int(along * 100))
    for k in range(n):
        u = (k + .5) * w
        at = (x0 + u, (y0 + y1) / 2, z - .019) if long == "x" else ((x0 + x1) / 2, y0 + u, z - .019)
        b.put(plank, (at[0] + dice.uniform(-.003, .003), at[1], at[2] + dice.uniform(-.002, .002)), (0 if long == "x" else 90) + 180 * int(dice.integers(2)), "ground")
    for f in (.12, .5, .88) if across > 1.6 else (.15, .85):
        q = (x0, x1, y0 + dy * f) if long == "x" else (y0, y1, x0 + dx * f)
        a, e = ((q[0], q[2], z - .14), (q[1], q[2], z - .14)) if long == "x" else ((q[2], q[0], z - .14), (q[2], q[1], z - .14))
        b.add(S.bar("STRINGER", "old_timber", a, e, .09, .20), node="ground")
    m = max(2, int(round(along / 3.2)) + 1)
    pile = b.piece("jetty pile", lambda: S.pile(.13, water - deep, z - .10, "old_timber", ""))
    for u in np.linspace(.35, along - .35, m):
        for v in (.22, across - .22):
            b.put(pile, (x0 + u, y0 + v, 0) if long == "x" else (x0 + v, y0 + u, 0), 0, "ground")
        a, e = ((x0 + u, y0, z - .32), (x0 + u, y1, z - .32)) if long == "x" else ((x0, y0 + u, z - .32), (x1, y0 + u, z - .32))
        b.add(S.bar("CROSS TIMBER", "old_timber", a, e, .12, .18), node="ground")
    cleat = b.piece("cleat", lambda: [S.bar("CLEAT", "galvanised", (-.13, 0, .07), (.13, 0, .07), .028, .026), *(S.box("CLEAT FOOT", "galvanised", (.035, .05, .07), (s * .05, 0, .035)) for s in (1, -1))])
    for u in np.linspace(.8, along - .8, max(2, int(along / 3))):
        b.put(cleat, (x0 + u, y0 + .12, z) if long == "x" else (x0 + .12, y0 + u, z), 0 if long == "x" else 90, "ground")
    if S.light():
        return
    turn = 0 if long == "x" else 90
    on = lambda u, v: (x0 + u, y0 + v, z) if long == "x" else (x1 - v, y0 + u, z)     # noqa: E731
    down = z - water + 1.0
    b.small(f"swim ladder {down:.2f}", lambda: [S.ladder((0, -.05, -down), (0, -.05, 0), .40, "galvanised", (0, 1), cage=False), *(S.tube("LADDER GRIP", "galvanised", [(q * .20, -.05, 0), (q * .20, -.03, .75), (q * .20, .30, .80), (q * .20, .42, .0)], .019, 8, spline=3) for q in (1, -1))], on(along * .30, 0), turn)
    b.small("pedestal", D.pedestal, on(along * tall, across - .22), turn + 90)
    b.small("coil small", lambda: D.coil(.24, .011, 7), on(along * .72, across * .45))
    for u, r in ((along * .44, 7), (along * .86, 5)):
        b.small(f"cleat rope {r}", lambda r=r: S.tube("MOORING", "rope_soft", [(.09 * math.cos(a) * (1 - .3 * math.sin(3 * a)), .035 * math.sin(2 * a), .075 + .006 * a) for a in np.linspace(0, r, 30)], .009, 6), on(u, .12), turn)
    n = max(2, int(along / 2.4))
    for k in range(n):                                                              # bolts through the timbers, a rubbing strip
        b.small("coach bolt", lambda: [S.disc("BOLT WASHER", "galvanised", (0, -.002, 0), .028, .005, "y", 12), *S.hexes("COACH BOLT", [(0, -.005, 0)], (0, -1, 0), .014, .012, "galvanised")], on((k + .5) * along / n, 0)[:2] + (z - .14,), turn)
    a, e = on(.05, -.03), on(along - .05, -.03)
    b.add(S.rod("RUBBING STRIP", "rubber", (*a[:2], z - .06), (*e[:2], z - .06), .032, 8), node="ground")


def cable_drum(r=.075, w=.34):
    """The grooved drum of a pile's winding end, along x; its cable leaves ``r + .006`` from the middle."""
    return [S.disc("CABLE DRUM", "galvanised", (0, 0, 0), r, w, "x", 20, r * .35)] + ([] if S.light() else [S.revolve("ROPE LAYS", "rope_wire", [q for k in range(9) for q in ((r + .001, (k - 4.5) * w * .07), (r + .012, (k - 4) * w * .07))] + [(r + .001, 4.5 * w * .07), (r * .6, 4.5 * w * .07), (r * .6, -4.5 * w * .07)], 20, "x", closed=True), S.box("CABLE WEDGE", "steel", (.03, .02, .03), (w * .40, 0, r + .008))])


def hoist_head(r=.075, w=.34):
    """What stands still of a pile's winding end: two bearings and the cover."""
    more = [] if S.light() else [*S.hexes("BEARING BOLT", [(s * (w / 2 + .06), y, .062) for s in (1, -1) for y in (-.045, .045)], r=.010, h=.012),
                                     S.box("HEAD COVER", "white", (w + .24, .30, .008), (0, 0, r + .07), .003), *(S.box("COVER LEG", "white", (.03, .01, r + .14), (d * (w / 2 + .10), y, 0)) for d in (1, -1) for y in (-.145, .145))]
    return more + [*(S.rbox("BEARING", "galvanised", (.05, .13, .14), (s * (w / 2 + .06), 0, -.01), .02, 1) for s in (1, -1))]


def drive(mat="white"):
    """Motor and worm gearbox with its cover."""
    return [S.rbox("GEAR COVER", mat, (.34, .30, .42), (0, 0, .04), .05, 2), S.revolve("LIFT MOTOR", "grey", [(0, 0), (.085, 0), (.085, .26), (.06, .29), (0, .29)], 20, "x").moved(t=(-.17, 0, .07)),
            S.box("COVER BAND", "galvanised", (.35, .31, .03), (0, 0, -.13)),
            *([] if S.light() else [*(S.disc("COOLING RIB", "grey", (-.23 - k * .03, 0, .07), .095, .006, "x", 24) for k in range(6)), S.box("TERMINAL BOX", "grey", (.10, .09, .05), (-.30, 0, .175), .008), S.tube("MOTOR CABLE", "black", [(-.33, 0, .16), (-.40, .05, .10), (-.40, .14, -.05), (-.36, .19, -.18)], .010, 6, spline=4),
                                    S.box("RATING PLATE", "alu", (.09, .002, .05), (.05, -.151, .10)), S.box("WARNING", "yellow", (.07, .002, .07), (-.07, -.151, .10)), *S.hexes("COVER SCREW", [(x, -.156, z) for x in (-.14, .14) for z in (-.13,)], (0, -1, 0), .007, .006)])]


def pile_lift(b, boat, s):
    w, wet = boat.weight, b.water
    n = {"auto": 2 if w <= 7 else 3 if w <= 14 else 4, "4": 2, "6": 3, "8": 4}[s["piles"]]
    clear = s["clear"] or round(boat.wide + CLEAR, 1)
    half = clear / 2
    r = .13 if w < 6 else .16
    k = boat.keel[0]
    xs_ = np.linspace(-1, 1, n) * (.26 if n == 2 else .32) * boat.length
    ox = -float(boat.cx) if not boat.fin else -(k.x0 + k.x1) / 2
    at = np.array([ox, -(boat.y0 + boat.y1) / 2, wet + AIR - boat.bottom])
    deep = boat.draught + AIR + .75
    beam_h = .16 if w < 8 else .22
    zc = wet + AIR - .10 - .05                                          # the top of the cross beams: her keel over it
    side = at[2] + boat.top
    top = max(2.5, side + .55, zc + 2.0)
    mat = s["mat"]
    look = {"timber": ("old_timber", "galvanised"), "steel": ("galvanised", "galvanised"), "concrete": ("precast", "galvanised")}[mat]
    pile = b.piece("pile", lambda: S.pile(r, wet - deep - 1.5, top, look[0], look[1] if mat == "timber" else ""))
    yp = half + r
    for x in xs_:
        for q in (1, -1):
            b.put(pile, (x, q * yp, 0))
    L = abs(xs_[-1]) + .55
    yl, yd = half - .13, half - .13 + .081                              # the lug on the cradle; the drum's shaft, so that the cable leaves it over the lug
    xd = xs_[0] - .40 if n == 2 else 0.62                               # the motor
    for q in (1, -1):
        b.add(S.beam("TOP BEAM", "alu", (-L, q * yp, top + .14), (L, q * yp, top + .14), .20, .14), S.beam("MOTOR SEAT", "alu", (xd - .16, q * (yp + .02), top + .235), (xd + .16, q * (yp + .02), top + .235), .02, .30))
        b.add(S.rod("DRIVE SHAFT", "galvanised", (-L + .1, q * yd, top + .36), (L - .1, q * yd, top + .36), .026, 12), node=f"shaft {q}")
        b.move(f"shaft {q}", "cradle", "turn", (1, 0, 0), (0, q * yd, top + .36), -q * 360 / (2 * math.pi * .081))
        for x in xs_:
            b.add(S.flange_plate("PILE PLATE", "galvanised", (x, q * yp, top + .02), .36, .32, .02))
            b.put(b.piece("hoist head", hoist_head), (x, q * yd, top + .36), flip=q < 0)
            b.put(b.piece("cable drum", cable_drum), (x, q * yd, top + .36), node=f"shaft {q}")
            for d in (-.25, .25):                                       # a seat carries the winding end inboard of the pile
                b.add(S.on("HOIST SEAT", "galvanised", x + d - .06, x + d + .06, *sorted((q * (yp + .07), q * (yd - .16))), top + .24, top + .265),
                      S.sheet("SEAT GUSSET", "galvanised", [(x + d, q * (yp - .07), top + .24), (x + d, q * (yd - .13), top + .24), (x + d, q * (yp - .07), top + .08)], .012))
        b.put(b.piece("drive", drive), (xd, q * yd, top + .42), flip=q < 0)
        b.add(S.tube("CABLE", "black", [(xd - .36, q * (yd + .19), top + .24), (xs_[0] - .24, q * (yp + r + .03), top + .22), *((xs_[0], q * (yp + r + .02), z) for z in np.linspace(top - .1, 1.0, 4))], .011, 6),
              S.rbox("JUNCTION BOX", "grey", (.16, .10, .20), (xs_[0], q * (yp + r + .05), .95), .01, 1))
    b.put(b.piece("cabinet s", lambda: S.cabinet(.42, .22, .62, "white")), (xs_[0], -yp - r - .16, .30), 90)
    for x in xs_:                                                       # the cradle: cross beams, bunks, guide posts
        b.add(S.beam("CRADLE BEAM", "alu", (x, -half + .06, zc - beam_h / 2), (x, half - .06, zc - beam_h / 2), beam_h, .13 if w < 8 else .18, up=(0, 0, 1)), node="cradle")
        for q in (1, -1):
            y = q * yl
            b.add(S.box("CABLE LUG", "galvanised", (.10, .08, .16), (x, y, zc + .06)), node="cradle")
            for d in (-.045, .045) if w > 4 else (0,):
                b.rope("lift cable", (x + d, y, top + .36), (x + d, y, zc + .10), "", "cradle", .005)
            if x in (xs_[0], xs_[-1]):
                gy = q * (boat.wide / 2 + .10)
                b.add(S.rod("GUIDE POST", "white", (x, gy, zc), (x, gy, zc + boat.draught + 1.35), .045, 12), node="cradle")
    carried = C.bunks(b, boat, at, zc, xs_[0] - .55, xs_[-1] + .55, "cradle", beams=xs_) if not boat.fin else 0
    if not carried or boat.fin:
        a, e = k.x0 + at[0] - .25, k.x1 + at[0] + .25
        a, e = min(a, xs_[0] - .1), max(e, xs_[-1] + .1)
        for d in (-.16, .16):
            b.add(S.bar("KEEL PLANK", "timber", (a, d + k.y, wet + AIR - .055), (e, d + k.y, wet + AIR - .055), .28, .10), node="cradle")
        C.cradle_posts(b, boat, at, xs_, zc, half - .05, "cradle", "alu", .3, .045)
    b.control("cradle", "Cradle", -(boat.draught + AIR + .45), .4, 0.0, "m", .025)
    b.move("cradle", "cradle")
    b.rest = Rest(tuple(at), 0.0, "cradle")
    if not S.light():
        for q in (1, -1):                                                           # ends of the cables clamped, wear strips on the piles, the load on the beam
            for x in xs_:
                b.small("rope clips", lambda: [q_ for z in (.02, .08, .14) for q_ in (S.box("ROPE CLIP", "galvanised", (.022, .030, .018), (0, 0, z)), *S.hexes("CLIP NUT", [(0, d * .012, z + .009) for d in (1, -1)], r=.006, h=.008))], (x + (.045 if w > 4 else 0), q * (half - .13), zc + .16), node="cradle")
                b.small("pile band", lambda: [S.revolve("PILE BAND", "galvanised", [(r, 0), (r + .008, 0), (r + .008, .06), (r, .06)], 24, "z", closed=True)], (x, q * yp, top - .35))
                b.small("pile strip", lambda: [S.box("WEAR STRIP", "carpet", (.12, .03, 1.7), (0, 0, 0), .01)], (x, q * (half - .012), zc + .1))
        b.small("load sign", lambda: D.sign([f"MAX {math.ceil(w * 1.25 * 2) / 2:g} t", "KEEP CLEAR"], .55, .28), (0, -yp + .0, top + .14), 90)
        b.small("remote", lambda: [S.rbox("REMOTE", "yellow", (.07, .05, .16), (0, 0, 0), .012, 1), *(S.disc("BUTTON", m, (0, -.027, z), .012, .01, "y", 10) for m, z in (("green", .045), ("black", .012), ("red", -.03))), S.tube("REMOTE CABLE", "black", [(0, 0, .08), (-.03, .02, .20), (-.12, .03, .10), (-.29, .06, -.05), (-.33, .14, -.03)], .006, 6, spline=4)], (xs_[0] + .35, -yp - r - .20, 1.05))
        if s["jetty"] != "none":
            b.person("OPERATOR", (xs_[0] + .3, -yp - r - .75, 0), 90, outfit="OFFICE", look=1)
    x1 = xs_[-1] + 1.6 if s["jetty"] != "none" else 0
    jl = max(boat.length * .5 + 1.0, abs(xs_[0]) + 1.5)
    if s["jetty"] in ("both", "one"):
        jetty(b, -jl, x1 + 1.8, -yp - r - 1.75, -yp - r - .05, wet)
        if s["jetty"] == "both":
            jetty(b, -jl, x1 + 1.8, yp + r + .05, yp + r + 1.75, wet)
    b.facts.update(capacity=math.ceil(w * 1.25 * 2) / 2, piles=2 * n, clear=clear, depth=boat.draught + .45 + .35)


def floating_lift(b, boat, s):
    wet = b.water
    L = boat.length * .74
    half = boat.wide / 2 + .32
    cap = math.ceil(boat.weight * 1.2 * 2) / 2                           # t it is sold for
    free = .16                                                          # the tanks' tops over the water when she is up
    d = .46
    while _bears(L, d * 1.15, d, d - free) < cap + _own(L, d * 1.15, d, half):      # they carry what it is sold for and the lift itself, at that height
        d += .01
    wt = d * 1.15
    air = .28                                                           # her keel over the water when up
    ox = -float(boat.cx)
    at = np.array([ox, 0.0, wet + air - boat.bottom])
    y = half + wt / 2
    zt = wet + free                                                     # the tanks' top when up
    n = 1 if S.light() else 5
    for q in (1, -1):
        out = [S.rbox("AIR TANK", "grey", (L, wt, d), (0, q * y, zt - d / 2), d * .28, 3), S.on("TANK DECK", "alu", -L / 2 + .1, L / 2 - .1, q * y - wt * .40, q * y + wt * .40, zt + .02, zt + .05)]
        out += [S.box("TANK BAND", "galvanised", (.06, wt + .02, d + .02), (x, q * y, zt - d / 2), d * .28) for x in np.linspace(-L * .4, L * .4, n)]
        b.add(out, node="lift")
        b.add([S.rod("GUIDE POST", "white", (x, q * (half + .02), zt), (x, q * (half + .02), zt + boat.draught + .95), .045, 12) for x in (-L * .42, L * .30)], node="lift")
    zc = wet + air - .16
    if not S.light():                                                       # timber rails along her sides keep her in the middle as she comes in
        for q in (1, -1):
            zg = zt + max(.45, boat.draught * .5 + .30)
            b.add(S.bar("GUIDE RAIL", "carpet", (-L * .42, q * (half - .03), zg), (L * .30, q * (half - .03), zg), .05, .14), [S.bar("RAIL KNEE", "galvanised", (x + .35, q * (half + .05), zt + .05), (x, q * (half + .05), zg - .18), .05, .05) for x in (-L * .42, L * .30 - .35)], node="lift")
    xs_ = np.linspace(-L * .34, L * .34, 2 if boat.weight < 5 else 3)
    for x in xs_:
        b.add(S.beam("CROSS BEAM", "galvanised", (x, -y, zc - .07), (x, y, zc - .07), .14, .10), [S.bar("BEAM HANGER", "galvanised", (x, q * (half - .02), zc - .14), (x, q * (half - .02), zt + .03), .08, .05, up=(1, 0, 0)) for q in (1, -1)], node="lift")
    if boat.fin or not C.bunks(b, boat, at, zc, xs_[0] - .5, xs_[-1] + .5, "lift", "galvanised", beams=xs_):
        C.keel_blocks(b, boat, at, zc, .8, .3, .3, "lift", ("galvanised", "timber"))
        C.cradle_posts(b, boat, at, xs_, zc, half, "lift", "galvanised", .28, .04)
    xe = L / 2 + .1
    b.add(S.on("WALK BEAM", "galvanised", xe - .1, xe + .02, -y - wt / 2, y + wt / 2, zt - .12, zt + .02), node="lift")
    post = b.piece("guide pile", lambda: S.pile(.11, wet - 4.2, 2.2, "galvanised", "black"))
    ring = lambda q, x: [S.revolve("PILE RING", "galvanised", [(.13, -.03), (.16, -.03), (.16, .03), (.13, .03)], 24, "z", closed=True).moved(t=(x, q * (y + wt / 2 + .17), zt)), S.box("RING ARM", "galvanised", (.10, .08, .05), (x, q * (y + wt / 2 + .03), zt))]      # noqa: E731
    for q in (1, -1):
        for x in (-L * .36, L * .36):
            b.put(post, (x, q * (y + wt / 2 + .17), 0))
            b.add(ring(q, x), node="lift")
    xj = max(xe + .15, at[0] + boat.x1 + .40)                           # the jetty ahead of her: clear of her bow
    b.put(b.piece("blower", lambda: [*S.cabinet(.55, .40, .75, "white"), S.disc("HOSE REEL", "black", (.26, 0, .4), .16, .10, "x", 20)]), (xj + .75, -y, .0), 180)
    dive = boat.draught + air + .3
    for q in (1, -1):                                                   # each tank its own hose, long enough for the lowest place
        a, e = np.array([xj - .10, -y + q * .10, .05]), np.array([xe - .12, q * y, zt + .10])
        b.add(S.tube("AIR PIPE", "galvanised", [(xj + .52, a[1], .32), (xj + .38, a[1], .30), (xj + .33, a[1], .05), (xj + .2, a[1], .035), tuple(a)], .026, 10, spline=3), S.box("PIPE CLAMP", "galvanised", (.03, .10, .07), (xj + .12, a[1], .035)))
        b.add(S.rod("HOSE TAIL", "galvanised", e + (.16, 0, 0), e - (.10, 0, 0), .032, 10), S.rod("HOSE TAIL", "galvanised", e - (.08, 0, 0), e - (.08, 0, .10), .030, 10), node="lift")
        b.rope("air hose", a, e + (.16, 0, 0), "", "lift", .028, "black", long=math.dist(a, e - (0, 0, dive)) + .35)
    b.control("lift", "Lift", -(boat.draught + air + .3), 0.0, 0.0, "m", .008)
    b.move("lift", "lift")
    b.rest = Rest(tuple(at), 0.0, "lift")
    if s["jetty"] != "none":
        jetty(b, xj, xj + 1.85, -y - wt / 2 - 1.8, y + wt / 2 + 1.0, wet, "y", tall=.93)
        jetty(b, -L / 2, xj, -y - wt / 2 - 1.8, -y - wt / 2 - .35, wet)
    if not S.light():
        b.small("tank ends", lambda: [o for q in (1, -1) for x in (1, -1) for o in (S.disc("TANK FLANGE", "galvanised", (x * L / 2, q * y, -d * .45), d * .16, .03, "x", 20), *S.hexes("FLANGE BOLT", [(x * (L / 2 + .015), q * y + d * .125 * math.cos(a), -d * .45 + d * .125 * math.sin(a)) for a in np.arange(6) * math.pi / 3], (x, 0, 0), .010, .012, "galvanised"))], (0, 0, zt), node="lift")
        for q in (1, -1):
            for x in np.arange(-L / 2 + .5, L / 2 - .3, .9):
                b.small("deck strip", lambda: S.box("GRIP STRIP", "black", (.05, wt * .74, .004), (0, 0, 0)), (x, q * y, zt + .052), node="lift")
            for x in xs_:
                b.small("beam plate", lambda: [S.box("BEAM PLATE", "galvanised", (.22, .20, .012), (0, 0, 0)), *S.hexes("PLATE BOLT", [(a, e, .006) for a in (-.08, .08) for e in (-.07, .07)], r=.011, h=.013, mat="galvanised")], (x, q * (half + .06), zt + .056), node="lift")
        b.small("lift sign", lambda: D.sign([f"MAX {cap:g} t"], .5, .2, "white"), (xe + .03, 0, zt + .20), 180, "lift")
        if s["jetty"] != "none":
            b.person("OPERATOR", (xj + 1.35, -y + .15, 0), 180, outfit="OFFICE", look=2)
    b.facts.update(capacity=cap, tanks=2, tank=(L, wt, d), own_weight=round(_own(L, wt, d, half), 1), depth=boat.draught + .3 + d + .2)


def _bears(L, wt, d, deep):
    """t of sea water two tanks with rounded edges push away when they lie ``deep`` in it."""
    e = d * .28
    return 2 * 1.025 * (L * wt * deep - (4 - math.pi) / 2 * e * e * (L + wt))       # both lower edges are rounded, at the sides and at the ends


def _own(L, wt, d, half):
    """t the lift weighs: tanks of 8 mm plastic with decks and bands, galvanised beams across."""
    return 2 * (2 * (L * wt + L * d + wt * d) * .008 * .96 + L * wt * .012) + .012 * 3 * 2 * (half + wt) + .02 * L


def post_lift(b, boat, s):
    """One post, a sleeve that climbs on it, two arms out over the water; the sleeve swings the boat in over the jetty."""
    wet = b.water
    arm = boat.wide / 2 + .55
    at = np.array([-float(boat.cx), 0.0, wet + AIR - boat.bottom])
    yp = -arm - .1
    r = .15 if boat.weight < 2 else .19
    up = 1.9
    top = max(3.0, wet + AIR + up + 1.2)
    foot = wet - boat.draught - 2.2
    b.add([q.moved(t=(0, yp, 0)) for q in S.pile(r, min(wet - 4.5, foot - .6), top, "galvanised", "grey")], S.box("RACK", "steel", (.07, .045, top - .15 - foot), (0, yp - r - .0215, (top - .15 + foot) / 2)),
          *([] if S.light() else [S.join([S.box("RACK TOOTH", "steel", (.066, .014, .016), (0, yp - r - .049, z)) for z in np.arange(foot + .02, top - .17, .032)], "RACK TEETH")]))
    zc = wet + AIR - .20
    p = np.array([0, yp, zc - .1])
    open_ = (-118, -62)                                                 # the bands are split where the rack passes
    for z in (-.425, .425):                                             # the carriage climbs and does not turn: two bands with pads round the post
        b.add([q.moved(t=p) for q in (S.ring_part("CARRIAGE BAND", "white", r + .020, r + .062, z - .09, z + .09, open_), *(S.ring_part("GUIDE PAD", "black", r + .001, r + .021, z - .07, z + .07, (a, a + 300)) for a in (0, 120, 240)))],
              [S.box("BAND EAR", "white", (.022, .11, .18), p + (d * (r + .05) * .52, -(r + .05) * .93, z)) for d in (1, -1)],
              [S.box("RACK KEEPER", "white", (.20 * (r + .05) / .24 + .06, .022, .18), p + (0, -(r + .115), z))], node="carriage")
    b.add([q.moved(t=p + (0, -(r + .27), .80)) for q in drive()], S.box("DRIVE SEAT", "white", (.56, .30, .025), p + (-.16, -(r + .20), .60)), S.box("DRIVE LEG", "white", (.10, .022, .20), p + (0, -(r + .115), .50)),
          S.disc("PINION", "steel", p + (0, -(r + .092), .80), .040, .06, "x", 18), S.rod("PINION SHAFT", "steel", p + (-.12, -(r + .092), .80), p + (.12, -(r + .092), .80), .016, 10), node="carriage")
    # round it, between the two bands, turns the saddle with the arms
    b.add([q.moved(t=p) for q in (S.ring_part("SADDLE", "white", r + .085, r + .125, -.30, .30, (-90, -89)), *(S.ring_part("SADDLE BEARING", "bronze" if "bronze" in looks.PLAIN else "steel", r + .062, r + .122, z - .012, z + .012, open_) for z in (-.318, .318)))], node="arms")
    dx = min(.62, boat.length * .13)
    for q in (1, -1):
        a = np.array([q * .12, yp + r + .10, zc - .02])
        e = np.array([q * dx, yp + .55, zc])
        f = np.array([q * dx, boat.beam * .34, zc])
        b.add(S.bar("ARM", "white", a, e, .12, .20), S.bar("ARM", "white", e - (0, .04, 0), f, .12, .18), S.bar("ARM STRUT", "white", (q * .12, yp + r + .10, zc - .34), e + (0, .35, -.09), .07, .09), node="arms")
    b.add(S.bar("ARM TIE", "white", (-dx, yp + .62, zc), (dx, yp + .62, zc), .08, .10), node="arms")
    if boat.fin or not C.bunks(b, boat, at, zc + .09, -dx - .75, dx + .75, "arms", "white", beams=(-dx, dx)):
        C.keel_blocks(b, boat, at, zc + .09, .6, .25, .25, "arms", ("galvanised", "timber"))
    b.control("arms", "Height", -(boat.draught + AIR + .35), up, 0.0, "m", .03)
    b.control("swing", "Swing", -180, 0, 0.0, "°", 6)
    b.move("carriage", "arms")
    b.move("arms", "arms")
    b.move("arms", "swing", "turn", (0, 0, 1), (0, yp, 0))
    b.rest = Rest(tuple(at), 0.0, "arms")
    b.put(b.piece("cabinet s", lambda: S.cabinet(.42, .22, 1.1, "white")), (-1.2, yp - .65, 0), 90)
    b.notes.append("Lift her over the jetty before you swing her in.")
    if not S.light():
        b.small("band bolts", lambda: [S.join([o for z in (-.485, -.425, -.365, .365, .425, .485) for d in (1, -1) for o in S.hexes("BAND BOLT", [(d * ((r + .05) * .52 + .011), -(r + .075), z)], (d, 0, 0), .012, .014, "galvanised")], "BAND BOLTS")], p, node="carriage")
        b.small("arm bolts", lambda: [S.join(S.hexes("ARM BOLT", [(q * dx + a, yp + .55 + e, zc + .10) for q in (1, -1) for a in (-.035, .035) for e in (-.05, .05)], r=.012, h=.014, mat="galvanised"), "ARM BOLTS")], node="arms")
        b.small("swing lever", lambda: [S.rod("SWING LEVER", "white", (0, 0, 0), (.0, -.75, .05), .02, 10), S.rod("LEVER GRIP", "black", (0, -.62, .043), (0, -.78, .052), .026, 10)], (0, yp - r - .10, zc - .05), 25, "arms")
        b.small("post sign", lambda: D.sign([f"MAX {math.ceil(boat.weight * 1.25 * 2) / 2:g} t"], .34, .16), (0, yp - r - .43, zc + .66), 90, "carriage")
        lo = boat.draught + AIR + .35
        a, e = np.array([-1.05, yp - .65, 1.0]), p + (-.20, -(r + .30), .72)
        b.add(S.tube("CABINET LEAD", "black", [(-1.2, yp - .65, 1.08), (-1.12, yp - .65, 1.14), a], .013, 8, spline=3))
        b.rope("power cable", a, e, "", "carriage", .012, "black", long=max(math.dist(a, e + (0, 0, up)), math.dist(a, e - (0, 0, lo))) + .25)
        if s["jetty"] != "none":
            b.person("PANEL", (-max(abs(boat.x0 - boat.mid), abs(boat.x1 - boat.mid)) - 1.0, yp - 1.25, 0), 0, outfit="OFFICE", look=3)      # with a hand set, clear of where she swings
    if s["jetty"] != "none":
        jetty(b, -max(boat.length * .75, boat.length * .5 + 2.0), boat.length * .75, yp - r - .06 - boat.beam - 1.6, yp - r - .06, wet, tall=.97)
    b.facts.update(capacity=math.ceil(boat.weight * 1.25 * 2) / 2, post=2 * r, depth=boat.draught + .35 + .4)


def davits(b, boat, s):
    wet, swing = b.water, s["way"] == "swing"
    xs_ = np.array([-1, 1]) * boat.length * .29
    if boat.fin:
        xs_ = np.array([-1, 1]) * boat.length * .24
    at = np.array([-float(boat.cx), 0.0, wet + AIR - boat.bottom])
    out = boat.wide / 2 + .75
    yp = -out
    high = max(2.6, at[2] + boat.top + 1.72)
    r = .075 if boat.weight < 2 else .11
    hook = high - .80
    zs = at[2] + boat.top + .30                                         # the spreader over her deck
    half = boat.beam / 2 + .06
    for i, x in enumerate(xs_):
        node = f"davit {i + 1}"
        if s["arm"] == "bow":
            path = [(x, yp, z) for z in (.45, high * .45, high * .62)] + [(x, yp + out * (1 - math.cos(a)) * .5, high * .62 + (high * .38) * math.sin(a)) for a in np.linspace(.2, math.pi / 2, 6)] + [(x, yp + out * .75, high), (x, -.20, high - .03)]
            b.add(S.tube("DAVIT", "white", path, r, 18, spline=3), node=node)
            end, bend = high - .03 + r + .04, [2, 4, 6, 8]
        else:
            path = [(x, yp, .45), (x, yp, high - .02), (x, yp + r, high), (x, -.20, high)]
            b.add(S.revolve("DAVIT POST", "white", [(0, .4), (r, .4), (r, high), (0, high)], 24, "z").moved(t=(x, yp, 0)), S.bar("DAVIT ARM", "white", (x, yp - r * .5, high), (x, -.20, high), r * 1.4, r * 2.0),
                  S.bar("DAVIT STRUT", "white", (x, yp + r, high * .60), (x, yp + out * .5, high - r), r, r * 1.2), node=node)
            end, bend = high + r + .04, []
        # the line: off the drum, along the arm over its guides, round the nose, down
        P = np.array(path)[:, 1:]
        d = np.gradient(P, axis=0)
        line = P + np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True) * (r + .04)
        if bend:
            way = [line[1], line[2], *line[3:-1], (-.091, end)]
            guides = [(line[k] - (line[k] - P[k]) * .036 / (r + .04)) for k in bend]
        else:
            heel = np.array([yp - r + .010, high + r - .010])
            way = [(yp - r - .04, high * .5), (yp - r - .04, heel[1]), *(heel + (-.05 * math.cos(a), .05 * math.sin(a)) for a in (.4, .8, 1.2)), (heel[0], end), (-.091, end)]
            guides = [heel]
        yd = yp - r - .116
        b.add(S.tube("DAVIT LINE", "rope_wire", [(x, yd + .076, 1.15), *((x, *q) for q in way), *((x, -.091 + .091 * math.sin(a), end - .091 + .091 * math.cos(a)) for a in (.5, 1.0, math.pi / 2))], .006, 6), node=node)
        for g in guides:
            R = .030 if bend else .044
            b.add(S.disc("GUIDE ROLLER", "steel", (x, *g), R, .030, "x", 16), [S.disc("ROLLER CHEEK", "galvanised", (x + q * .022, *g), R + .018, .008, "x", 16) for q in (1, -1)], node=node)
        c = np.array([x, -.091, end - .091])
        b.add(S.disc("END SHEAVE", "steel", c, .085, .036, "x", 28), S.rod("SHEAVE PIN", "steel", c - (.055, 0, 0), c + (.055, 0, 0), .014, 10),
              [S.sheet("NOSE CHEEK", "white", [(x + q * .030, y, z) for y, z in ((-.36, c[2] - .075), (-.03, c[2] - .075), (.012, c[2] - .03), (.012, c[2] + .03), (-.05, c[2] + .075), (-.36, c[2] + .06))], .012) for q in (1, -1)], node=node)
        b.add(S.revolve("DAVIT SOCKET", "galvanised", [(r + .01, 0), (r + .05, 0), (r + .05, .55), (r + .01, .55)], 28, "z", closed=True).moved(t=(x, yp, 0)), S.flange_plate("SOCKET FOOT", "galvanised", (x, yp, 0), .42, .42, .02))
        b.add([q.moved(S.rotation((0, 0, 1), 90), (x, yd, 1.15)) for q in S.drum(.07, .16, .008, "galvanised")], S.box("WINCH PLATE", "galvanised", (.30, .012, .26), (x, yp - r - .010, 1.15)),
              [S.box("WINCH CHEEK", "galvanised", (.010, .17, .20), (x + q * .105, yd + .02, 1.15)) for q in (1, -1)],
              S.rbox("HAND WINCH", "white", (.09, .17, .20), (x + .155, yd + .01, 1.15), .03, 2), S.rod("CRANK", "steel", (x + .19, yd, 1.15), (x + .24, yd, 1.15), .012, 8), S.bar("CRANK ARM", "steel", (x + .24, yd, 1.15), (x + .24, yd - .22, 1.15), .012, .03), S.rod("WINCH HANDLE", "black", (x + .24, yd - .21, 1.15), (x + .36, yd - .21, 1.15), .014, 8), node=node)
        b.rope("davit rope", (x, 0, end - .091), (x, 0, hook - .16), node, "hooks", .006)
        b.add(S.rod("HOOK SWIVEL", "steel", (x, 0, hook - .17), (x, 0, hook - .25), .018, 10), S.tube("HOOK", "yellow", [(x, 0, hook - .24), (x, 0, hook - .30), (x, .045, hook - .35), (x, 0, hook - .41), (x, -.045, hook - .36)], .013, 8, spline=3),
              S.tube("SPREADER RING", "steel", [(x, .045 * math.cos(a), hook - .43 + .045 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], .009, 6, closed=True), S.rod("SPREADER BAR", "yellow", (x, -half - .05, zs), (x, half + .05, zs), .024, 12),
              [S.rod("SPREADER CHAIN", "galvanised", (x, 0, hook - .47), (x, q * half * .8, zs + .02), .007, 6) for q in (1, -1)], [S.revolve("SLING STOP", "galvanised", [(.024, -.008), (.045, -.008), (.045, .008), (.024, .008)], 16, "y", closed=True).moved(t=(x, q * half + e, zs)) for q in (1, -1) for e in (-.062, .062)], node="hooks")
        C.slings(b, boat, at, [x], zs, half, "hooks", .10)
    b.control("hooks", "Hooks", -(boat.draught + AIR + .4), .5, 0.0, "m", .05)
    b.move("hooks", "hooks")
    b.rest = Rest(tuple(at), 0.0, "hooks")
    if swing:
        b.control("swing", "Swing in", 0, 1, 0.0, "", .05)
        for i, x in enumerate(xs_):                                      # both arms turn the same way: the boat goes along the jetty and in
            b.move(f"davit {i + 1}", "swing", "turn", (0, 0, 1), (x, yp, 0), -180.0)
        n, tab = 25, []
        for v in np.linspace(0, 1, n):
            a = math.radians(-180 * v)
            tab.append((v, -math.sin(a) * out, yp + math.cos(a) * out))
        b.move("hooks", "swing", "slide", (1, 0, 0), table=[(v, x) for v, x, _y in tab])
        b.move("hooks", "swing", "slide", (0, 1, 0), table=[(v, y) for v, _x, y in tab])
        b.notes.append("Lift her over the jetty before you swing her in.")
    if not S.light():
        for i, x in enumerate(xs_):
            n = f"davit {i + 1}"
            b.small("davit bits", lambda: [*S.hexes("CLAMP BOLT", [(0, -r - .055, z) for z in (.12, .30, .46)], (0, -1, 0), .014, .018, "galvanised"), *(S.revolve("BOLT BOSS", "galvanised", [(0, 0), (.03, 0), (.03, .02), (0, .02)], 12).moved(t=(0, -r - .06, z)) for z in (.12, .30, .46)), S.rod("GRIP", "black", (.28, -r - .30, 1.15), (.40, -r - .30, 1.15), .017, 8),
                                           S.box("LOAD PLATE", "alu", (.09, .003, .06), (0, -r - .004, 1.62)), S.disc("RATCHET", "steel", (.212, -r - .116, 1.15), .075, .012, "x", 18)], (x, yp, 0), node=n)
        if s["jetty"] != "none":
            b.person("OPERATOR", (xs_[0] + .35, yp - r - .72, 0), 90, outfit="OFFICE", look=1)
    if s["jetty"] != "none":
        jetty(b, -boat.length * .8, boat.length * .8, yp - .45 - (boat.beam + 1.4 if swing else 1.3), yp + .35, wet, tall=.97 if swing else .62)
    b.facts.update(capacity=math.ceil(boat.weight * 1.25 * 2) / 2, depth=boat.draught + .4)


JETTY = Field("jetty", "Jetty", (("one", "On one side"), ("none", "None")))
KINDS = (
    Kind("pile_lift", "Lift on piles", "small", pile_lift,
         (Field("piles", "Piles", (("auto", "By her weight"), ("4", "4"), ("6", "6"), ("8", "8"))), Field("mat", "Piles of", (("timber", "Timber"), ("steel", "Steel"), ("concrete", "Concrete"))),
          Field("clear", "Room between the piles", lo=2, hi=12, step=.1, unit="m"), Field("jetty", "Jetty", (("one", "On one side"), ("both", "On both sides"), ("none", "None")))),
         25, 18, "A cradle on cables between piles; a motor on each side winds them up."),
    Kind("floating_lift", "Floating lift", "small", floating_lift, (JETTY,), 14, 15, "Two tanks: let the air out and it sinks, blow it in and she stands dry.", .5),
    Kind("post_lift", "Lift on one post", "small", post_lift, (JETTY,), 4.5, 9, "Two arms on a sleeve that climbs one post, and swings her in over the jetty."),
    Kind("davits", "Davits", "small", davits, (Field("way", "They", (("fixed", "Stand still"), ("swing", "Swing in"))), Field("arm", "Arms", (("bow", "Bent tube"), ("straight", "Straight")),), JETTY), 5, 10,
         "Two small arms with a hand winch each; she hangs in two slings."),
)
