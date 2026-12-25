"""Lifts that hang on a jetty (task 0900a): on piles, floating, on one post, davits. Real sizes: ``tasks/0900/REF-yard.md`` part 1."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import kit as S
from .spec import Field, Kind, Rest

CLEAR = .9                      # m of water between her sides and the piles, both together
AIR = 1.0                       # m her keel hangs over the water when she is up


def jetty(b, x0, x1, y0, y1, water, long="x", deep=3.0, mat="timber", z=0.0):
    """A planked jetty on piles."""
    if not b.ground:
        return
    dx, dy = x1 - x0, y1 - y0
    along, across = (dx, dy) if long == "x" else (dy, dx)
    n = max(2, int(along / .148))
    w = along / n
    plank = b.piece(f"plank {across:.2f} {w:.3f} {mat}", lambda: S.box("PLANK", mat, (w - .008, across, .038)))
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


def hoist_head(r=.075, w=.34):
    """The drive on a pile's top: grooved drum on a shaft in two bearings."""
    return [S.disc("CABLE DRUM", "galvanised", (0, 0, 0), r, w, "x", 20, r * .35), *(S.rbox("BEARING", "galvanised", (.05, .13, .14), (s * (w / 2 + .06), 0, -.01), .02, 1) for s in (1, -1))]


def drive(mat="white"):
    """Motor and worm gearbox with its cover."""
    return [S.rbox("GEAR COVER", mat, (.34, .30, .42), (0, 0, .04), .05, 2), S.revolve("LIFT MOTOR", "grey", [(0, 0), (.085, 0), (.085, .26), (.06, .29), (0, .29)], 20, "x").moved(t=(-.17, 0, .07)),
            S.box("COVER BAND", "galvanised", (.35, .31, .03), (0, 0, -.13))]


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
    for q in (1, -1):
        b.add(S.beam("TOP BEAM", "alu", (-L, q * yp, top + .14), (L, q * yp, top + .14), .20, .14), S.rod("DRIVE SHAFT", "galvanised", (-L + .1, q * (yp - .02), top + .36), (L - .1, q * (yp - .02), top + .36), .026, 12))
        for x in xs_:
            b.add(S.flange_plate("PILE PLATE", "galvanised", (x, q * yp, top + .02), .36, .32, .02))
            b.put(b.piece("hoist head", hoist_head), (x, q * (yp - .02), top + .36))
        b.put(b.piece("drive", drive), (xs_[0] - .40 if n == 2 else 0.62, q * yp, top + .42))
        b.add(S.tube("CABLE", "black", [(xs_[0] - .3, q * (yp + r + .02), z) for z in np.linspace(top + .3, .5, 5)], .011, 6))
    b.put(b.piece("cabinet s", lambda: S.cabinet(.42, .22, .62, "white")), (xs_[0], -yp - r - .16, .7), 90)
    for x in xs_:                                                       # the cradle: cross beams, bunks, guide posts
        b.add(S.beam("CRADLE BEAM", "alu", (x, -half + .06, zc - beam_h / 2), (x, half - .06, zc - beam_h / 2), beam_h, .13 if w < 8 else .18, up=(0, 0, 1)), node="cradle")
        for q in (1, -1):
            y = q * (half - .13)
            b.add(S.box("CABLE LUG", "galvanised", (.10, .08, .16), (x, y, zc + .06)), node="cradle")
            for d in (-.045, .045) if w > 4 else (0,):
                b.rope("lift cable", (x + d, y, top + .29), (x + d, y, zc + .10), "", "cradle", .005)
            if x in (xs_[0], xs_[-1]):
                gy = q * (boat.wide / 2 + .10)
                b.add(S.rod("GUIDE POST", "white", (x, gy, zc), (x, gy, zc + boat.draught + 1.35), .045, 12), node="cradle")
    carried = C.bunks(b, boat, at, zc, xs_[0] - .55, xs_[-1] + .55, "cradle") if not boat.fin else 0
    if not carried or boat.fin:
        a, e = k.x0 + at[0] - .25, k.x1 + at[0] + .25
        a, e = min(a, xs_[0] - .1), max(e, xs_[-1] + .1)
        for d in (-.16, .16):
            b.add(S.bar("KEEL PLANK", "timber", (a, d + k.y, wet + AIR - .055), (e, d + k.y, wet + AIR - .055), .28, .10), node="cradle")
        C.cradle_posts(b, boat, at, xs_, zc, half - .05, "cradle", "alu", .3, .045)
    b.control("cradle", "Cradle", -(boat.draught + AIR + .45), .4, 0.0, "m", .025)
    b.move("cradle", "cradle")
    b.rest = Rest(tuple(at), 0.0, "cradle")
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
    d = max(.42, (boat.weight * .72 / L / 1.0) ** .5)                    # two tanks, half of each under her weight
    wt = d * 1.15
    air = .28                                                           # her keel over the water when up
    ox = -float(boat.cx)
    at = np.array([ox, 0.0, wet + air - boat.bottom])
    y = half + wt / 2
    zt = wet + .16                                                      # the tanks' top when up
    n = 1 if S.light() else 5
    for q in (1, -1):
        out = [S.rbox("AIR TANK", "grey", (L, wt, d), (0, q * y, zt - d / 2), d * .28, 3), S.on("TANK DECK", "alu", -L / 2 + .1, L / 2 - .1, q * y - wt * .40, q * y + wt * .40, zt + .02, zt + .05)]
        out += [S.box("TANK BAND", "galvanised", (.06, wt + .02, d + .02), (x, q * y, zt - d / 2), d * .28) for x in np.linspace(-L * .4, L * .4, n)]
        b.add(out, node="lift")
        b.add([S.rod("GUIDE POST", "white", (x, q * (half + .02), zt), (x, q * (half + .02), zt + boat.draught + .95), .045, 12) for x in (-L * .42, L * .30)], node="lift")
    zc = wet + air - .16
    xs_ = np.linspace(-L * .34, L * .34, 2 if boat.weight < 5 else 3)
    for x in xs_:
        b.add(S.beam("CROSS BEAM", "galvanised", (x, -y, zc - .07), (x, y, zc - .07), .14, .10), [S.bar("BEAM HANGER", "galvanised", (x, q * (half - .02), zc - .14), (x, q * (half - .02), zt + .03), .08, .05, up=(1, 0, 0)) for q in (1, -1)], node="lift")
    if boat.fin or not C.bunks(b, boat, at, zc, xs_[0] - .5, xs_[-1] + .5, "lift", "galvanised"):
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
    b.put(b.piece("blower", lambda: [*S.cabinet(.55, .40, .75, "white"), S.disc("HOSE REEL", "black", (.26, 0, .4), .16, .10, "x", 20)]), (xe + .75, -y, .0), 180)
    for q in (1, -1):
        b.add(S.tube("AIR HOSE", "black", [(xe + .6, -y + .1, .15), (xe + .35, -y + .2, -.02), (xe + .1, q * y * .9, zt - .05), (xe - .25, q * y, zt + .06)], .028, 8, spline=4))
    b.control("lift", "Lift", -(boat.draught + air + .3), 0.0, 0.0, "m", .008)
    b.move("lift", "lift")
    b.rest = Rest(tuple(at), 0.0, "lift")
    if s["jetty"] != "none":
        jetty(b, xe + .15, xe + 2.0, -y - wt / 2 - 1.8, y + wt / 2 + 1.0, wet, "y")
        jetty(b, -L / 2, xe + .15, -y - wt / 2 - 1.8, -y - wt / 2 - .35, wet)
    b.facts.update(capacity=math.ceil(boat.weight * 1.2 * 2) / 2, tanks=2, tank=(L, wt, d), depth=boat.draught + .3 + d + .2)


def post_lift(b, boat, s):
    """One post, a sleeve that climbs on it, two arms out over the water; the sleeve swings the boat in over the jetty."""
    wet = b.water
    arm = boat.wide / 2 + .55
    at = np.array([-float(boat.cx), 0.0, wet + AIR - boat.bottom])
    yp = -arm - .1
    r = .15 if boat.weight < 2 else .19
    up = 1.9
    top = max(3.0, wet + AIR + up + 1.2)
    b.add(S.pile(r, wet - 4.5, top, "galvanised", "grey"), S.beam("RACK", "steel", (0, yp - r - .02, wet - 2.6), (0, yp - r - .02, top - .15), .04, .07, up=(0, 1, 0)))
    zc = wet + AIR - .20
    p = np.array([0, yp, zc + .1])
    b.add(S.revolve("SLEEVE", "white", [(r + .012, -.55), (r + .075, -.55), (r + .075, .55), (r + .012, .55)], 32, "z", closed=True).moved(t=p),
          [S.revolve("SLEEVE RING", "galvanised", [(r + .07, z - .04), (r + .105, z - .04), (r + .105, z + .04), (r + .07, z + .04)], 32, "z", closed=True).moved(t=p) for z in (-.5, .5)],
          [q.moved(t=(0, yp - r - .28, zc + .35)) for q in drive()], node="arms")
    dx = min(.62, boat.length * .13)
    for q in (1, -1):
        a = np.array([q * .16, yp + r, zc - .02])
        e = np.array([q * dx, yp + .55, zc])
        f = np.array([q * dx, boat.beam * .34, zc])
        b.add(S.bar("ARM", "white", a, e, .12, .20), S.bar("ARM", "white", e - (0, .04, 0), f, .12, .18), S.bar("ARM STRUT", "white", (q * .16, yp + r, zc - .40), e + (0, .35, -.09), .07, .09), node="arms")
    b.add(S.bar("ARM TIE", "white", (-dx, yp + .62, zc), (dx, yp + .62, zc), .08, .10), node="arms")
    if boat.fin or not C.bunks(b, boat, at, zc + .09, -dx - .75, dx + .75, "arms", "white"):
        C.keel_blocks(b, boat, at, zc + .09, .6, .25, .25, "arms", ("galvanised", "timber"))
    b.control("arms", "Height", -(boat.draught + AIR + .35), up, 0.0, "m", .03)
    b.control("swing", "Swing", -180, 0, 0.0, "°", 6)
    b.move("arms", "arms")
    b.move("arms", "swing", "turn", (0, 0, 1), (0, yp, 0))
    b.rest = Rest(tuple(at), 0.0, "arms")
    b.put(b.piece("cabinet s", lambda: S.cabinet(.42, .22, 1.1, "white")), (-1.2, yp - .65, 0), 90)
    b.notes.append("Lift her over the jetty before you swing her in.")
    if s["jetty"] != "none":
        jetty(b, -boat.length * .75, boat.length * .75, yp - r - .06 - boat.beam - 1.6, yp - r - .06, wet)
    b.facts.update(capacity=math.ceil(boat.weight * 1.25 * 2) / 2, post=2 * r, depth=boat.draught + .35 + .4)


def davits(b, boat, s):
    wet, swing = b.water, s["way"] == "swing"
    xs_ = np.array([-1, 1]) * boat.length * .29
    if boat.fin:
        xs_ = np.array([-1, 1]) * boat.length * .24
    at = np.array([-float(boat.cx), 0.0, wet + AIR - boat.bottom])
    out = boat.wide / 2 + .75
    yp = -out
    high = max(2.3, at[2] + boat.top + 1.15)
    r = .075 if boat.weight < 2 else .11
    hook = high - .42
    for i, x in enumerate(xs_):
        node = f"davit {i + 1}"
        if s["arm"] == "bow":
            path = [(x, yp, z) for z in (.55, high * .45, high * .62)] + [(x, yp + out * (1 - math.cos(a)) * .5, high * .62 + (high * .38) * math.sin(a)) for a in np.linspace(.2, math.pi / 2, 6)] + [(x, yp + out * .75, high), (x, 0, high - .06)]
            b.add(S.tube("DAVIT", "white", path, r, 18, spline=3), node=node)
        else:
            b.add(S.revolve("DAVIT POST", "white", [(0, .4), (r, .4), (r, high), (0, high)], 24, "z").moved(t=(x, yp, 0)), S.bar("DAVIT ARM", "white", (x, yp - .1, high), (x, .12, high), r * 1.4, r * 2.0),
                  S.bar("DAVIT STRUT", "white", (x, yp + r, high * .60), (x, yp + out * .5, high - r), r, r * 1.2), node=node)
        b.add(S.revolve("DAVIT SOCKET", "galvanised", [(r + .01, 0), (r + .05, 0), (r + .05, .55), (r + .01, .55)], 28, "z", closed=True).moved(t=(x, yp, 0)), S.flange_plate("SOCKET FOOT", "galvanised", (x, yp, 0), .42, .42, .02))
        b.add([q.moved(t=(x, .0, high - r - .10)) for q in S.sheave(.085, .04, "steel")], [q.moved(S.rotation((0, 0, 1), 90), (x, yp - r - .10, 1.15)) for q in S.drum(.07, .16, .008, "galvanised")],
              S.rbox("HAND WINCH", "white", (.10, .20, .22), (x + .15, yp - r - .10, 1.15), .03, 2), S.rod("WINCH HANDLE", "steel", (x + .20, yp - r - .10, 1.15), (x + .28, yp - r - .30, 1.15), .011, 6), node=node)
        b.rope("davit rope", (x, .03, high - r - .10), (x, .03, hook - .25), node, "hooks", .006)
        b.rope("davit rope", (x, yp - r - .10, 1.2), (x, yp + r * 1.0, high - .02), node, node, .006)
        b.add(S.tube("HOOK", "yellow", [(x, .03, hook - .25), (x, .03, hook - .32), (x, .07, hook - .37), (x, .03, hook - .42), (x, -.01, hook - .38)], .013, 8, spline=3), node="hooks")
        C.slings(b, boat, at, [x], hook - .40, .03, "hooks", .10)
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
    if s["jetty"] != "none":
        jetty(b, -boat.length * .8, boat.length * .8, yp - .45 - (boat.beam + 1.4 if swing else 1.3), yp + .35, wet)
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
