"""The feed truck (0894e): a long bare box in three to seven chambers whose floor slopes in to one screw, a lid over every chamber, an auger at the rear that swings out and up to a silo –
or a blower with a hose. Sizes: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._open import GUARDED
from ._special import SUB
from ._vessel import within, zones
from ._works import math, np, rect, rounded, turn

W, KNEE, TOP, LOW = 1.245, SUB + .98, 2.42, SUB + .20                                  # half its width; where the side begins to slope in; its roof; the screw's trough
N_OF = {"three": 3, "four": 4, "five": 5, "six": 6}


def shape(v):
    g = SimpleNamespace(L=v.length, auger=v.unload == "auger", work=v.pose == "work", a=.10)
    g.c = g.L - (.78 if g.auger else .52)
    n = N_OF[v.chambers]
    g.walls = np.linspace(g.a, g.c, n + 1)
    g.side = [(W, KNEE), (W, TOP - .13), (W - .035, TOP - .045), (W - .13, TOP)]
    g.o = [(-.17, LOW), (.17, LOW), *g.side, *[(-y, z) for y, z in g.side[::-1]]]
    g.arm = min(5.4, g.L - .70)
    g.post = (g.c + .34, -.88)                                                            # where the auger stands: (d, y)
    return g


def shell(b, v, g):
    a, c = g.a, g.c
    skin = "alu" if v.finish == "bare" else "body"
    for s in (1, -1):
        lo = [(.17, LOW), (W - .012, KNEE)]
        G = np.array([[(-d, s * y, z) for y, z in lo] for d in (a, c)])
        b.bent_plate("HOPPER FLOOR", G, .005, skin, away=(-(a + c) / 2, 0, TOP), angle=30)
        shoulder = [(W, TOP - .16), (W, TOP - .13), (W - .012, TOP - .08), (W - .045, TOP - .032), (W - .10, TOP - .005), (W - .14, TOP)] if b.close else [(W, TOP - .16), *g.side[1:]]
        G = np.array([[(-d, s * y, z) for y, z in shoulder] for d in (a, c)])
        b.bent_plate("ROOF RAIL", G, .005, skin, away=(-(a + c) / 2, 0, KNEE), angle=50)
    # the flanks: hollow planks, one on another, each with its own shallow groove
    z0, z1 = KNEE - .01, TOP - .155
    n = round((z1 - z0) / .175) if b.near else 1
    h = (z1 - z0) / n
    for k in range(n):
        b.box("SIDE PLANK", skin, (a, c), (W - .028, W), (z0 + k * h, z0 + (k + 1) * h - (.004 if b.near else 0)), .006 if b.close else 0, 1, both=True)
    b.box("SIDE BACK", skin, (a, c), (W - .034, W - .026), (z0, z1), 0, both=True) if b.near else None
    b.box("ROOF", skin, (a, c), (-W + .14, W - .14), (TOP - .006, TOP), 0)
    for d in (a, c - .006):
        b.sheet("BOX END", skin, g.o, "front", d, d + .006)
    for d, w in [(q, .030) for q in g.walls[1:-1]] + [(a + .035, .035), (c - .035, .035)]:                    # posts at every wall between the chambers
        b.box("CHAMBER POST", skin, (d - w, d + w), (W - .012, W + .010), (z0 - .02, z1 + .03), .004, both=True)
        if b.near:
            b.quad("SLOPE RIB", skin, [(d - .020, .20, LOW + .02), (d + .020, .20, LOW + .02), (d + .020, W - .03, KNEE - .005), (d - .020, W - .03, KNEE - .005)], .030, both=True)
    b.box("KNEE RAIL", skin, (a, c), (W - .06, W + .004), (KNEE - .075, KNEE - .005), .008, 2, both=True)
    if b.near:                                                                             # sight glasses: how full each chamber is
        for p, q in zip(g.walls, g.walls[1:]):
            m = q - .16
            for z in (KNEE + .28, KNEE + .72):
                for s in (1, -1):
                    b.lathe("SIGHT GLASS", "steel", [(.052, 0), (.066, 0), (.066, .010), (.052, .010)], (m, s * (W - .001), z), (0, s, 0), 16)
                    b.lathe("SIGHT GLASS", "bran" if v.carries == "feed" and z < KNEE + .5 else "dark", [(0, .001), (.053, .001), (.053, .004), (0, .004)], (m, s * (W - .001), z), (0, s, 0), 14)
    # legs down to the frame
    for d in g.walls:
        d = float(np.clip(d, a + .06, c - .06))
        b.sheet("BOX LEG", "chassis", [(.36, SUB + .01), (.50, SUB + .01), (.62, LOW + .30), (.44, LOW + .16)], "front", d - .035, d + .035, both=True)
        b.box("LEG FOOT", "chassis", (d - .09, d + .09), (.35, .52), (SUB, SUB + .014), 0, both=True)
        b.beam("SLOPE STAY", "chassis", (d, .47, SUB + .04), (d, W - .10, KNEE - .10), .05, .05, .004, both=True)
    b.box("SCREW TROUGH", skin, (a - .02, c + (.16 if g.auger else .02)), (-.17, .17), (LOW - .13, LOW + .01), .05, 3)
    b.lathe("SCREW MOTOR", "black", [(0, 0), (.09, 0), (.09, -.16), (.06, -.20), (0, -.20)], (a - .02, 0, LOW - .05), "x", 16) if b.near else None


def roof(b, v, g):
    """A lid over every chamber on two arms, lifted by air; walkway and rail beside them, a ladder at the front."""
    y0, y1 = -.62, .40
    up = v.lids == "open"
    for k, (a, e) in enumerate(zip(g.walls, g.walls[1:])):
        a, e = a + .10, e - .10
        b.box("LID FRAME", "alu", (a - .025, e + .025), (y0 - .025, y1 + .025), (TOP - .002, TOP + .035), .006) if not up else b.sheet("LID FRAME", "alu", rect(a - .025, y0 - .025, e + .025, y1 + .025, 0), "top", TOP - .002, TOP + .045, holes=[rect(a, y0, e, y1, 0)])
        if up:                                                                                # one looks in: feed or a dark box
            b.box("LID DARK", "bran" if v.carries == "feed" else "dark", (a, e), (y0, y1), (TOP + .001, TOP + .004), 0)
        with b.move(f"feed_lid_{k + 1}", ((a + e) / 2, y0 - .04, TOP + .05), "x", 100.0, 78.0 if up else 0.0):
            o = [(y0 - .035, TOP + .036), (y1 + .035, TOP + .036), (y1 + .035, TOP + .050), (y1 - .02, TOP + .085), (y0 + .02, TOP + .085), (y0 - .035, TOP + .050)]
            b.sheet("FEED LID", "alu", o, "front", a - .035, e + .035, .006)
            for d in (a + .12, e - .12) if b.near else ():
                b.box("LID ARM", "galv", (d - .02, d + .02), (y0 - .10, y1 - .10), (TOP + .084, TOP + .110), .004)
            b.pipe("LID HINGE", "steel", [(a, y0 - .04, TOP + .05), (e, y0 - .04, TOP + .05)], .012, 8)
    b.gangway((g.a + .08, g.c - .06), (.52, .93), TOP + .055, "alu")
    b.folding_rail(g.a + .16, g.c - .14, .955, TOP + .06, v.rail == "up", 1.0, "alu", 84.0)
    b.ladder(g.c + .045, .74, SUB - .02, TOP + .06, .36)
    if b.near:
        for q in (.55, .93):
            b.pipe("LADDER LOOP", "alu", [(g.c + .045, q, TOP + .05), (g.c + .045, q, TOP + .36), (g.c - .22, q, TOP + .36), (g.c - .22, q, TOP + .06)], .015, 8, bend=.07) if v.rail == "up" else None
        b.pipe("AIR PIPE", "mark_blue", [(g.a + .05, y0 - .12, TOP + .02), (g.c - .1, y0 - .12, TOP + .02)], .010, 6)


def auger(b, v, g):
    """An upright screw in a tube, a joint at its head, the long one that lies along the roof; at work it swings out to the side and lifts."""
    d, y = g.post
    zh = TOP + .13
    r, q = .115, .105
    b.lathe("AUGER FOOT", "alu", [(0, LOW - .20), (.19, LOW - .20), (.19, LOW + .16), (r, LOW + .30), (0, LOW + .30)], (d, y, 0), "z", 24)
    b.box("AUGER BASE", "chassis", (d - .21, d + .21), (y - .21, y + .21), (.045, .060), .003)       # a foot plate on an arm out from the frame
    b.beam("AUGER BASE", "chassis", (d, -.34, .035), (d, y - .10, .035), .14, .020, .002)
    b.pipe("AUGER LEG", "galv", [(d, y, LOW - .19), (d, y, .055)], .10, 20)
    for yl in (-.45, -.62) if b.near else ():
        b.beam("INTAKE LEG", "galv", (d + .06, yl, LOW - .14), (d + .06, yl, .045), .04, .04, .004)
    b.sheet("AUGER INTAKE", "alu", rounded([(.12, LOW - .15), (.12, LOW + .10), (y, LOW + .10), (y, LOW - .15)], .03, 2)[::-1], "front", d - .12, d + .12, .008)
    b.pipe("AUGER TUBE", "alu", [(d, y, LOW + .2), (d, y, zh - .16)], r, 24)
    for z in (LOW + .34, 1.25, zh - .30) if b.near else ():
        b.lathe("TUBE FLANGE", "alu", [(r, -.012), (r + .035, -.012), (r + .035, .012), (r, .012)], (d, y, z), "z", 24)
    for z in (LOW + .5, 1.55):
        b.beam("AUGER STAY", "galv", (g.c, y + .02, z), (d - r + .01, y, z), .10, .05, .005)
    b.lathe("TURN RING", "steel", [(r, -.05), (r + .06, -.05), (r + .06, .03), (r, .03)], (d, y, zh - .16), "z", 26)
    # on the road it points forward along the roof's right edge; at work out to the right and up
    slew, up = (118.0, 34.0) if g.work else (0.0, 0.0)
    with b.move("auger_turn", (d, y, zh - .13), "z", 290.0, slew):
        b.lathe("AUGER HEAD", "alu", [(0, -.14), (.15, -.14), (.17, -.10), (.17, .08), (.13, .12), (0, .12)], (d, y, zh), "z", 24)
        for s in (1, -1):
            b.sheet("HEAD CHEEK", "body", rounded([(d + .20, zh - .10), (d + .20, zh + .10), (d - .20, zh + .10), (d - .24, zh - .10)], .04, 3), "side", y + s * .172 - .006, y + s * .172 + .006)
        with b.move("auger_lift", (d, y, zh), "y", -70.0, -up):
            e = d - g.arm
            b.pipe("AUGER ARM", "alu", [(d - .12, y, zh), (e, y, zh)], q, 24)
            for t in (.02, .34, .67, .985) if b.near else ():
                b.lathe("TUBE FLANGE", "alu", [(q, -.012), (q + .032, -.012), (q + .032, .012), (q, .012)], (d - .12 - (g.arm - .12) * t, y, zh), "x", 24)
            b.lathe("AUGER MOTOR", "black", [(0, 0), (.085, 0), (.085, .16), (.06, .19), (0, .19)], (e, y, zh), (1, 0, 0), 18)
            b.lathe("AUGER SPOUT", "alu", [(.095, .0), (.10, .0), (.10, -.16), (.095, -.16)], (e + .16, y, zh - .07), "z", 20)
            n = 7 if b.close else 2
            prof = [(.105 + (.010 if k % 2 else 0), -.13 - (.62 if g.work else .10) * k / n) for k in range(n + 1)]
            with b.set_at((e + .16, y, zh - .07), turn("y", up)):
                b.lathe("SPOUT SLEEVE", "tarp", [*prof, *[(r0 - .006, z) for r0, z in prof[::-1]]], (0, 0, 0), "z", 18, angle=60)
            b.sheet("LIFT LUG", "body", rounded([(d - .82, zh - .10), (d - 1.10, zh - .10), (d - 1.02, zh - .16), (d - .92, zh - .16)], .02, 2), "side", y - .03, y + .03)
        P = turn("y", -up) @ np.array([.97, 0, -.13]) + [-d, 0, zh]
        b.ram((d - .16, y, zh - .21), (-float(P[0]), y, float(P[2])), .034, .5 if g.work else .15, "black")
    if not g.work:
        z = zh - q
        b.sheet("AUGER REST", "galv", [(y - .14, TOP), (y + .14, TOP), (y + .14, z + .06), (y + .09, z + .01), (y - .09, z + .01), (y - .14, z + .06)], "front", g.a + .45, g.a + .50)
    if b.near:
        for k in (.0, .05):
            b.hose([(d + .10, y + .16, 1.2), (d + .16 + k, y + .14, zh - .4), (d + .10, y + .20, zh - .18)], .012, "rubber", 6)


def blower(b, v, g):
    """Air instead of a screw: a blower on the frame, a lock wheel below the trough, one coupling at the rear for the hose."""
    c, z = g.c, LOW - .05
    b.lathe("LOCK WHEEL", "castiron", [(0, -.24), (.19, -.24), (.21, -.21), (.21, .21), (.19, .24), (0, .24)], (c + .22, 0, z), "y", 26)
    b.box("LOCK NECK", "castiron", (c - .02, c + .20), (-.17, .17), (LOW - .12, LOW + .12), .02)
    b.lathe("LOCK MOTOR", "black", [(0, 0), (.08, 0), (.08, .20), (.05, .24), (0, .24)], (c + .22, .24, z), "y", 16)
    zp = .125                                                                               # the air blows through the wheel's foot from the left, the feed leaves it on the right
    b.box("LOCK FOOT", "castiron", (c + .10, c + .34), (-.25, .25), (.030, z - .10), .02, 2)
    b.pipe_run("FEED PIPE", "stainless", [(c + .22, -.24, zp), (c + .22, -.70, zp), (g.L + .02, -.70, zp)], .050, .12, (.3, .9), 18)
    b.pipe_run("AIR LINE", "stainless", [(.98, .56, zp), (c - .16, .56, zp), (c - .16, .30, zp), (c + .22, .30, zp), (c + .22, .23, zp)], .036, .09, (.2, .5), 14)
    b.camlock((g.L + .02, -.70, zp), (-1, 0, 0), .052, None if g.work else "alu")
    b.box("HOSE BOX", "alu", (c + .02, g.L - .10), (-W + .02, -.50), (LOW + .06, LOW + .36), .02)       # on two feet, clear of the ladder
    b.box("HOSE BOX LID", "alu", (c + .01, g.L - .09), (-W + .01, -.49), (LOW + .355, LOW + .385), .008)
    for y in (-W + .08, -.56):
        b.beam("BOX FOOT", "chassis", (c + .10, y, LOW + .07), (c + .10, y, -.06), .04, .04, .004)
        b.beam("BOX FOOT", "chassis", (g.L - .16, y, LOW + .07), (g.L - .16, y, .0), .04, .04, .004) if b.near else None
    if g.work:
        zr = -v.frame_z + .054
        b.ribbed("FEED HOSE", [(g.L + .06, -.70, zp), (g.L + .26, -.70, zp - .04), (g.L + .60, -.74, zr + .34), (g.L + .95, -.86, zr), (g.L + 1.7, -1.25, zr), (g.L + 2.4, -1.9, zr), (g.L + 2.9, -2.7, zr)], .050, pitch=.032, n=12)
    else:                                                                                  # hoses lie under the slope of the hopper, both sides
        for s in (1, -1):
            for k, zz in enumerate((SUB + .32, SUB + .47)):
                b.hose_length(g.a + .3, c - .2, s * (.96 + .14 * k), zz, .058)
            for d in np.linspace(g.a + .6, c - .5, 4) if b.near else ():
                b.pipe("HOSE HOOK", "galv", [(d, s * .72, SUB + .23), (d, s * 1.14, SUB + .23), (d, s * 1.20, SUB + .40), (d, s * 1.19, SUB + .56)], .011, 6, bend=.06)
    for s in (1,):                                                                          # the blower, in its hood on the left
        b.box("BLOWER HOOD", "body", (.16, .98), (.50, W - .02), (-.42, SUB + .20), .05, 3)
        for zz in np.arange(-.34, SUB + .10, .055) if b.near else ():
            b.quad("LOUVRE", "black", [(.26, W - .019, zz), (.88, W - .019, zz), (.88, W - .019, zz + .028), (.26, W - .019, zz + .028)], .002)
        b.lathe("BLOWER SILENCER", "body", [(0, -.34), (.10, -.34), (.12, -.31), (.12, .31), (.10, .34), (0, .34)], (.57, .80, SUB + .34), "x", 22)


def rear(b, v, g):
    L = g.L
    b.box("REAR BEAM", "body", (L - .07, L - .01), (-W, W), (-.12, .02), .010, 2)
    b.beam("REAR ARM", "chassis", (g.c - .10, .43, -.05), (L - .06, .43, -.05), .08, .11, .005, both=True)
    for s in (1, -1):
        b.stripes("front", tuple(sorted((s * .72, s * (W - .02)))), (-.11, .01), L - .0098, lean=s, out=-1)
    b.gangway((g.c + .02, L - .07), (-.40, W - .04), .070, "alu") if b.near else None
    if b.near:                                                                              # the scale's screen and the valves for every chamber
        b.box("CONTROL BOX", "stainless", (g.c + .01, g.c + .16), (-.36, .16), (1.05, 1.62), .015)
        b.screen((g.c + .162, -.10, 1.47), "x", .30, .20, "black")
        n = len(g.walls) - 1
        for k in range(n):
            y = .08 - .36 * k / max(1, n - 1)
            b.pipe("CHAMBER LEVER", "steel", [(g.c + .16, y, 1.15), (g.c + .24, y, 1.20)], .007, 6)
            b.lathe("LEVER KNOB", "red_hose", [(0, -.016), (.016, 0), (0, .016)], (g.c + .245, y, 1.203), "z", 8)
        b.pipe("BROOM", "wood", [(g.c + .06, .34, .05), (g.c + .06, .34, 1.38)], .013, 8)
        for zz in (.62, 1.22):                                                              # held by two clips
            b.box("BROOM CLIP", "black", (g.c + .004, g.c + .080), (.315, .365), (zz - .014, zz + .014), .005)
        b.box("BROOM HEAD", "wood", (g.c + .03, g.c + .09), (.20, .48), (.03, .07), .006)
    b.work_lamp(g.c + .02, .30, TOP - .16, "rear_work", (-1, 0, -.8))
    b.beacon(g.c - .05, W - .10, TOP + .005, "body_beacon")


@within
def make(b, v):
    g = shape(v)
    b.keep = ("SIDE PLANK", "HOPPER FLOOR", "ROOF RAIL", "AUGER ARM", "AUGER TUBE", "FEED LID", "BOX END") if b.near else ()
    b.subframe(.05, g.L - .05)
    shell(b, v, g)
    roof(b, v, g)
    auger(b, v, g) if g.auger else blower(b, v, g)
    rear(b, v, g)
    if v.livery != "plain":
        z0, z1 = {"band": (KNEE + .06, KNEE + .30), "top": (TOP - .44, TOP - .16)}[v.livery]
        for s in (1, -1):
            for a, e in zip(g.walls, g.walls[1:]):
                y0, y1 = sorted((s * W, s * (W + .0022)))
                b.box("SECOND BAND", "body", (a + .075, e - .075), (y0, y1), (z0, z1), 0)
    b.tape(g.a + .06, g.c - .06, W + .0045, KNEE - .04, .045)
    b.side_markers(W + .005, KNEE - .040, .55, g.c - .3)
    if v.used != "new":
        dusty(b, v, g)
    b.boxes = [((g.c, 2 * W, TOP - KNEE), (-g.c / 2, 0, (TOP + KNEE) / 2)), ((g.c, 1.2, .9), (-g.c / 2, 0, SUB + .5))]
    b.logo = [(s, -g.c / 2, (TOP + KNEE) / 2, .6 * g.c, .5, W + .011) for s in (1, -1)]
    return zones(b.done(1), [("SECOND BAND", 5), ("REAR BEAM", 6), ("BLOWER", 6), ("HEAD CHEEK", 6), ("LIFT LUG", 6), ("", 4)])


def dusty(b, v, g):
    """Meal: pale on the roof round the lids, on the ledge over the slope, under the outlet."""
    much = .34 if v.used == "worked" else .62
    G = np.array([[(-d, y, TOP + .0565) for d in np.linspace(g.a + .1, g.c - .1, 61)] for y in np.linspace(.53, .92, 7)])
    b.crust(G, np.full(G.shape, [0, 0, 1.0]), much * .55, .0025, 3, .05, None, "bran", name="MEAL")          # little heaps on the walkway
    for s in (1, -1):
        G = np.array([[(-d, s * (W + .0008), z) for d in np.linspace(g.a + .08, g.c - .08, 71)] for z in np.linspace(TOP - .17, TOP - .60, 9)])
        b.crust(G, np.full(G.shape, [0, s, 0], float), much * .75, .0012, 7 + s, .06, lambda u, w: (1 - u) ** 1.6, "bran", name="MEAL", run=3.0)
    G = np.array([[(-d, y, .0135) for d in np.linspace(g.c + .04, g.L - .09, 9)] for y in np.linspace(-.38, 1.15, 25)])
    b.crust(G, np.full(G.shape, [0, 0, 1.0]), much + .1, .012, 11, .12, None, "bran", name="MEAL")


def high(v):
    return TOP + (.27 if v.unload == "auger" else .20)


def letters(v):
    g = shape(v)
    lo, hi = {"plain": (KNEE + .22, TOP - .30), "band": (KNEE + .40, TOP - .26), "top": (KNEE + .16, TOP - .52)}[v.livery]
    k = (len(g.walls) - 1) // 2
    return [["side", -(g.walls[k + 1] - .10), -(g.walls[k] + .10), lo, hi, .003]]


def _ready(key, label, cab, box, second, works, livery, finish="bare", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": box, "vessel": box, "second": second, "works": works, **more}, {"livery": livery, "finish": finish})


READY = (
    _ready("bare_green", "Bare box, green cab and band", "RAL 6002", "RAL 9006", "RAL 6002", "RAL 6002", "band", frame="RAL 7021"),
    _ready("bare_white", "Bare box, white cab, blue at the top", "RAL 9016", "RAL 9006", "RAL 5010", "RAL 5010", "top", frame="RAL 7021"),
    _ready("white", "All white", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 9016", "plain", "paint", frame="RAL 7021"),
    _ready("yellow", "Yellow cab, white box, yellow band", "RAL 1021", "RAL 9010", "RAL 1021", "RAL 1021", "band", "paint", frame="RAL 7016"),
    _ready("bare_red", "Bare box, red cab", "RAL 3020", "RAL 9006", "RAL 3020", "RAL 3020", "plain", frame="RAL 3020"),
    _ready("blue", "Blue, white at the top", "RAL 5005", "RAL 5005", "RAL 9016", "RAL 5005", "top", "paint", frame="RAL 7021"),
)
O = Option
MODULE = Body("feed", "Feed in chambers", make, weight=1, length=(5.0, 8.6, .05, 7.2), high=high, width=lambda v: 2.55, usual=GUARDED, gives=("closed",), least=lambda v: 6.0, standing=lambda v: v.pose != "road",
              letters=letters, ready=READY, painted={"vessel": "Box", "second": "Second colour", "works": "Rear beam and auger"},
              fields=(Field("unload", "Unloads with", (O("auger", "An auger that swings out", 6), O("blower", "A blower and a hose", 5))),
                      Field("chambers", "Chambers", (O("five", "Five", 6), O("three", "Three", 3), O("four", "Four", 4), O("six", "Six", 3))),
                      Field("finish", "Box", (O("bare", "Bare aluminium", 7), O("paint", "Painted", 4))),
                      Field("livery", "Paint", (O("plain", "One colour", 5), O("band", "A band low on the sides", 4), O("top", "A band under the roof", 3))),
                      Field("pose", "Stands", (O("road", "On the road", 9), O("work", "Unloading", 0))), Field("lids", "Lids", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("rail", "Hand rail on top", (O("down", "Folded down", 9), O("up", "Up", 0))), Field("carries", "In the chambers", (O("feed", "Feed", 7), O("empty", "Nothing", 2))),
                      Field("used", "Dust of meal", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
              mass=lambda v: 1.6 + .42 * v.bed, asks=("bed", "frame_z"))
