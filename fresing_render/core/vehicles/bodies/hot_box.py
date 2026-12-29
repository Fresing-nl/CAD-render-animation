"""Pothole mender (task 0894f, new): an insulated hopper that keeps asphalt hot, a screw along its foot that brings it to a chute at the rear – or an arm that blows the hole
clean, sprays tar and shoots chippings –, a small tar tank with a lance, a vibrating plate on its lift, tools and gas bottles. ``stance`` = how it stands."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._booms import SUB, Rig, hull, math, np, rounded, turn

Y, TOP = 1.16, 1.56
FRONT_ROOM, TAIL = .74, .86                                 # the platform before the hopper, the working place behind it
STANCES = {  # lids open, chute (90 = folded up, 0 = down), chute to the side, plate let down, arm turned, arm lifted (0 = in its rest)
    "road": (0, 90, 0, 0, 0, 0),
    "work": (0, 0, 25, 1, 35, 1),
    "open": (1, 90, 0, 0, 0, 0),
}


def stance(v):
    return SimpleNamespace(**dict(zip(("lids", "chute", "side", "plate", "swing", "arm"), getattr(v, "stand", None) or STANCES.get(v.pose, STANCES["road"]))))


def shape(v):
    L = v.length
    return SimpleNamespace(L=L, a=FRONT_ROOM, e=L - TAIL)


def trough(k=0.0):
    """The hopper from the front: narrow at its foot where the screw lies, steep sides, an upright rim."""
    return [(-.24 - k, SUB + .04 - k), (.24 + k, SUB + .04 - k), (.34 + k, SUB + .10 - k), (Y + k, .86 - k * .5), (Y + k, TOP), (-Y - k, TOP), (-Y - k, .86 - k * .5), (-.34 - k, SUB + .10 - k)]


def hopper(b, v, g, e):
    a, c = g.a, g.e
    b.sheet("HOPPER", "body", trough(), "front", a, c, .020)
    for d in (np.linspace(a + .02, c - .06, max(3, round((c - a) / .75) + 1)) if b.near else ()):      # welded ribs round it
        o, i = trough(.045), trough(-.004)
        for p, q, r, s in zip(o, o[1:], i, i[1:]):
            if p[1] >= TOP and q[1] >= TOP:
                continue
            b.sheet("HOPPER RIB", "body", [r, s, q, p], "front", d, d + .012)
    b.box("HOPPER RIM", "black", (a - .02, c + .02), (-Y - .035, Y + .035), (TOP - .035, TOP + .010), .008)
    m = (a + c) / 2
    for s in (1, -1):                                                     # two lids a side, hinged in the middle
        for k, (d0, d1) in enumerate(((a, m - .01), (m + .01, c))):
            with b.move(f"lid_{k + 1}" + (".L" if s > 0 else ".R"), (m, s * .04, TOP + .03), "x", s * 80.0, s * 80.0 * e.lids):
                b.box("HOPPER LID", "body", (d0, d1), tuple(sorted((s * .05, s * (Y + .03)))), (TOP + .012, TOP + .065), .012)
                for q in (.30, .85) if b.near else ():
                    b.beam("LID RIB", "body", (d0 + .05, s * q, TOP + .075), (d1 - .05, s * q, TOP + .075), .05, .025, .004)
                b.pipe("LID HANDLE", "stainless", [((d0 + d1) / 2 - .12, s * (Y - .05), TOP + .065), ((d0 + d1) / 2 - .12, s * (Y - .05), TOP + .12), ((d0 + d1) / 2 + .12, s * (Y - .05), TOP + .12), ((d0 + d1) / 2 + .12, s * (Y - .05), TOP + .065)], .010, 8, bend=.03)
    b.beam("LID SPINE", "black", (a, 0, TOP + .035), (c, 0, TOP + .035), .09, .06, .006)
    if e.lids > .5:                                                       # what one sees inside
        b.sheet("ASPHALT", "tar", [(a + .04, -Y + .05), (c - .04, -Y + .05), (c - .04, Y - .05), (a + .04, Y - .05)], "top", TOP + .011, TOP + .013)
        if b.near:
            for s in (1, -1):
                b.cylinder((m, s * .30, TOP + .02), (m, s * .20, TOP + .42), .018, .6, stroke=.30, mat="black")
    for s in (1, -1):                                                     # feet on the subframe, a step along the side, a mirrored box under the slope
        for d in np.linspace(a + .25, c - .25, 3):
            b.sheet("HOPPER FOOT", "body", [(s * .36, SUB), (s * .52, SUB), (s * .80, .60), (s * .62, .40)], "front", d - .03, d + .03)
        b.box("SIDE STEP", "alu", (a + .02, c - .02), tuple(sorted((s * .78, s * 1.20))), (SUB + .02, SUB + .045), .004)
        b.chequer((a + .04, c - .04), tuple(sorted((s * .80, s * 1.18))), SUB + .045, pitch=.06)
        for d in np.linspace(a + .15, c - .15, 4) if b.near else ():
            b.beam("STEP BEARER", "chassis", (d, s * .42, SUB - .01), (d, s * 1.18, SUB + .005), .05, .05, .004)
        b.pipe("HAND RAIL", "stainless", [(a + .1, s * (Y + .055), TOP - .12), (c - .1, s * (Y + .055), TOP - .12)], .014, 8)
        for d in np.linspace(a + .15, c - .15, 4) if b.near else ():
            b.pipe("RAIL STAY", "stainless", [(d, s * Y, TOP - .12), (d, s * (Y + .055), TOP - .12)], .009, 6)
    if b.near:
        b.dial((a + .22, Y + .003, 1.18), (0, 1, 0), .055, .72)
        b.dial((a + .22, -Y - .003, 1.18), (0, -1, 0), .055, .72)
        b.warning(c - .2, Y + .001, 1.2, "side")


def bottles(b, v, g):
    """The front platform: burner cabinet with a chimney, two gas bottles, the tar tank with its hand pump."""
    b.box("PLATFORM", "alu", (.02, g.a - .01), (-1.18, 1.18), (SUB, SUB + .02), .004)
    b.chequer((.05, g.a - .04), (-1.14, 1.14), SUB + .02, pitch=.075)
    b.lathe("TAR TANK", "body", [(0, 0), (.20, .0), (.27, .04), (.27, .66), (.20, .72), (0, .74)], (.38, .72, SUB + .16), "z", 30)
    b.lathe("TANK LID", "black", [(0, 0), (.10, 0), (.10, .03), (.03, .05), (0, .05)], (.38, .72, SUB + .895), "z", 18)
    for q in (.52, .92):
        b.beam("TANK FOOT", "chassis", (.38, q, SUB + .02), (.38, q, SUB + .20), .05, .05, .004)
    b.lathe("TAR TANK DRIP", "tar", [(.272, .30), (.2735, .31), (.2735, .62), (.272, .63)], (.38, .72, SUB + .16), "z", 30)
    b.box("BURNER BOX", "grey", (.10, .66), (-.34, .30), (SUB + .02, .78), .020, 2)
    for z in np.arange(.30, .68, .055) if b.near else ():
        b.box("BURNER GRILLE", "black", (.655, .664), (-.26, .22), (z, z + .022), 0)
    b.pipe("CHIMNEY", "worn_steel", [(.30, -.02, .78), (.30, -.02, TOP + .22)], .060, 16)
    b.lathe("CHIMNEY CAP", "worn_steel", [(.095, 0), (.10, .01), (0, .07)], (.30, -.02, TOP + .26), "z", 18)
    for d in (.22, .52):
        for y in (-.62, -.94):
            b.lathe("GAS BOTTLE", "red_hose" if y > -.8 else "grey", [(0, 0), (.13, 0), (.145, .03), (.145, .52), (.10, .62), (.045, .65), (.045, .70), (0, .70)], (d, y, SUB + .02), "z", 22)
            b.pipe("BOTTLE COLLAR", "grey", [(d + .075 * math.cos(q), y + .075 * math.sin(q), SUB + .72) for q in np.linspace(0, 5.4, 9)], .012, 6)
    b.pipe("BOTTLE BAR", "stainless", [(.05, -1.12, .60), (.70, -1.12, .60), (.70, -.44, .60)], .014, 8, bend=.05)
    b.pipe("BOTTLE BAR", "stainless", [(.05, -1.12, .32), (.70, -1.12, .32), (.70, -.44, .32)], .014, 8, bend=.05)


def tail(b, v, g, e):
    """The working place behind the hopper: the step, tools in their holders, cones, the lance on its reel, levers, the vibrating plate on its lift."""
    c, L = g.e, g.L
    b.box("REAR DECK", "chassis", (c + .02, L - .02), (-1.18, 1.18), (SUB - .04, SUB + .010), .006)
    b.chequer((c + .05, L - .05), (-1.14, 1.14), SUB + .010, mat="tar_dry", pitch=.075)
    b.box("REAR WALL", "body", (c, c + .03), (-Y, Y), (SUB + .10, TOP - .04), .008)
    # left: shovels, a rake and a broom upright on hooks
    x = c + .10
    for k, y in enumerate((1.05, .93, .81, .69)):
        z = SUB + .06
        b.pipe("TOOL HANDLE", "plywood", [(x, y, z + .20), (x - .01, y, z + 1.28)], .016, 8)
        if k < 2:
            b.sheet("SHOVEL", "worn_steel", rounded([(y - .11, z), (y + .11, z), (y + .10, z + .26), (y + .02, z + .33), (y - .02, z + .33), (y - .10, z + .26)], .02, 2), "front", x - .004, x + .003)
        elif k == 2:
            b.beam("RAKE", "worn_steel", (x, y - .20, z + .03), (x, y + .20, z + .03), .02, .08, .003)
        else:
            b.box("BROOM", "red_hose", (x - .03, x + .03), (y - .16, y + .16), (z, z + .10), .008)
    for z in (SUB + .52, SUB + 1.06):
        b.beam("TOOL RACK", "galv", (c + .055, .60, z), (c + .055, 1.14, z), .03, .03, .003)
    b.cone(L - .24, .94, SUB + .012, .50, 4)
    # the lance on its reel
    b.reel((c + .22, -.98, 1.18), .42, .16, .14, .022, .8, flange="body", mat="rubber", axis="x")
    b.pipe("TAR LANCE", "worn_steel", [(c + .12, -.62, .30), (c + .12, -.62, 1.38), (c + .18, -.62, 1.42)], .012, 8, bend=.03)
    b.box("TAR LANCE GRIP", "black", (c + .105, c + .135), (-.64, -.60), (1.10, 1.26), .006)
    if b.near:
        with b.set_at((c + .055, .30, .98), None):
            b.box("LEVER BOX", "black", (-.02, .10), (-.21, .21), (-.12, .10), .012)
            for k in range(5):
                b.pipe("LEVER", "steel", [(.09, -.14 + .07 * k, 0), (.16, -.14 + .07 * k, .05)], .006, 8)
                b.lathe("LEVER KNOB", "red_hose" if k == 0 else "black", [(0, .02), (.012, .016), (.014, .004), (.009, -.012), (0, -.012)], (.165, -.14 + .07 * k, .055), "z", 12)
    # the vibrating plate on a lift at the right
    d = L - .20
    b.beam("LIFT MAST", "body", (d - .20, -1.05, SUB), (d - .20, -1.05, 1.10), .07, .07, .006)
    far = -(v.frame_z + SUB + .012)
    with b.move("plate_lift", (0, 0, 0), "slide", (-.34, 0, far), e.plate):
        z = SUB + .012
        b.sheet("PLATE", "worn_steel", rounded([(d - .28, z + .05), (d - .20, z), (d + .13, z), (d + .19, z + .05), (d + .19, z + .065), (d - .28, z + .065)], .01, 2), "side", -1.0, -.56)
        b.box("PLATE ENGINE", "yellow_hose", (d - .16, d + .06), (-.93, -.63), (z + .12, z + .34), .03, 2)
        b.box("PLATE MOTOR", "black", (d - .14, d + .04), (-.90, -.66), (z + .34, z + .42), .02)
        b.pipe("PLATE FRAME", "black", [(d - .22, -.96, z + .07), (d - .22, -.96, z + .48), (d + .10, -.96, z + .48), (d + .10, -.96, z + .07)], .014, 8, bend=.05)
        b.pipe("PLATE FRAME", "black", [(d - .22, -.60, z + .07), (d - .22, -.60, z + .48), (d + .10, -.60, z + .48), (d + .10, -.60, z + .07)], .014, 8, bend=.05)
        b.pipe("PLATE HANDLE", "black", [(d - .18, -.94, z + .30), (d - .30, -.94, z + .92), (d - .30, -.62, z + .92), (d - .18, -.62, z + .30)], .013, 8, bend=.06)
        b.sheet("LIFT FORK", "body", rounded([(d - .24, z + .46), (d + .06, z + .46), (d + .06, z + .53), (d - .24, z + .53)], .02, 2), "side", -1.05, -1.03)


def chute(b, v, g, e):
    """The screw's mouth and the chute under it that turns to both sides and folds up."""
    c = g.e
    z = SUB + .26
    b.pipe("SCREW HOUSING", "body", [(c - .02, 0, z), (c + .24, 0, z)], .165, 26)
    b.lathe("SCREW MOTOR", "black", [(0, 0), (.09, 0), (.09, .14), (.06, .18), (0, .18)], (c + .24, 0, z), (-1, 0, 0), 18)
    b.bolts([(c + .242, .135 * math.cos(q), z + .135 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 8, endpoint=False)], "x", .010)
    p = (c + .30, SUB + .24)
    b.sheet("CHUTE NECK", "tar_dry", [(-.15, z - .05), (.15, z - .05), (.14, SUB + .22), (-.14, SUB + .22)], "front", c + .20, c + .30)
    with b.move("chute_turn", (c + .18, 0, 0), "z", 180.0, e.side):
        with b.move("chute", (p[0], 0, p[1]), "y", 90.0, e.chute):
            n = 1.18
            a = -13.0 if e.chute < 45 else 0.0
            with b.set_at((p[0], 0, p[1]), turn("y", a)):
                for s in (1, -1):
                    b.sheet("CHUTE", "tar_dry", [(-.06, -.02), (n, -.02), (n, .10), (-.06, .14)], "side", *sorted((s * .165, s * .175)))
                b.box("CHUTE", "tar_dry", (-.06, n), (-.175, .175), (-.03, -.02), .003)
                b.box("CHUTE LINING", "tar", (-.05, n + .012), (-.150, .150), (-.02, -.012), .003)
                b.pipe("CHUTE HANDLE", "stainless", [(n - .10, -.175, .06), (n - .10, -.25, .06), (n - .30, -.25, .06), (n - .30, -.175, .06)], .011, 8, bend=.02)


def patch_arm(b, v, g, e):
    """The arm that mends without a hand on the road: a column on the rear deck, two boom pieces, the thick chippings hose and the spray head."""
    c, z0 = g.L - .38, SUB + .01
    up = e.arm
    b.lathe("ARM FOOT", "second", [(0, 0), (.20, 0), (.20, .03), (.13, .05), (.13, .10), (0, .10)], (c, 0, z0), "z", 26)
    with b.move("arm_turn", (c, 0, z0), "z", 100.0, e.swing if up else 0.0):
        b.beam("ARM COLUMN", "second", (c, 0, z0 + .08), (c, 0, 1.72), .17, .17, .010)
        p = (c, 1.72)
        t1, t2 = (12.0, -62.0) if up else (172.0, 8.0)                      # from its rest over the hopper to the road behind
        n1, n2 = 1.45, 1.35
        R1 = lambda q, r=0.0, t=math.radians(t1): (p[0] + q * math.cos(t) - r * math.sin(t), p[1] + q * math.sin(t) + r * math.cos(t))                     # noqa: E731
        if not up:
            t2 = -4.0
        k = R1(n1)
        T2 = math.radians(t2 if up else 0.0)
        R2 = lambda q: (k[0] + q * math.cos(T2), k[1] + q * math.sin(T2) + (0 if up else .16))                                                 # noqa: E731
        for s in (1, -1):
            b.sheet("ARM CHEEK", "second", hull([p], .09, [(c - .085, 1.40), (c + .085, 1.40)]), "side", *sorted((s * .090, s * .104)))
        b.beam("ARM", "second", (p[0], 0, p[1]), (k[0], 0, k[1]), .15, .16, .010)
        j = R2(n2)
        if not up:
            b.beam("ARM LINK", "second", (k[0], 0, k[1]), (k[0], 0, k[1] + .16), .10, .12, .008)
        b.beam("ARM", "second", (*(k[0], 0), k[1] + (0 if up else .16)), (j[0], 0, j[1]), .11, .12, .008)
        for q in (p, k):
            b.pipe("ARM PIN", "steel", [(q[0], -.12, q[1]), (q[0], .12, q[1])], .032, 14)
        m = R1(.70, -.08)
        b.cylinder((c + (.12 if up else -.12), 0, 1.10), (m[0], 0, m[1]), .035, .6, stroke=.60, mat="black")
        tip = (j[0] + (.06 if up else .05), j[1] - (.04 if up else .02))
        foot = max(-v.frame_z + .45, tip[1] - .75) if up else tip[1] - .02
        if up:
            b.pipe("SPRAY HEAD", "tar_dry", [(tip[0], 0, tip[1]), (tip[0] + .02, 0, foot)], .075, 20)
            b.lathe("SPRAY RING", "steel", [(.075, 0), (.115, 0), (.115, .05), (.075, .05)], (tip[0] + .02, 0, foot + .06), "z", 22)
            for q in np.linspace(0, 2 * math.pi, 6, endpoint=False) if b.near else ():
                b.pipe("SPRAY NOZZLE", "steel", [(tip[0] + .02 + .10 * math.cos(q), .10 * math.sin(q), foot + .06), (tip[0] + .02 + .085 * math.cos(q), .085 * math.sin(q), foot)], .010, 6)
            line = [(g.e - .02, .26, .55), (c - .05, .22, 1.0), (p[0] - .05, .16, p[1] + .20), (*(R1(.8, .17)[0], .10), R1(.8, .17)[1]), (k[0] + .10, .06, k[1] + .20), (*(R2(.8)[0] + .16, 0), R2(.8)[1] + .10), (tip[0], 0, tip[1] - .05)]
        else:
            b.pipe("SPRAY HEAD", "tar_dry", [(tip[0], 0, tip[1]), (tip[0] + .55, 0, tip[1] - .01)], .070, 20)
            line = [(g.e - .02, .26, .55), (c - .02, .24, 1.1), (c + .02, .20, 1.86), (*(R1(.8, -.2)[0], .19), R1(.8, .0)[1] + .02), (k[0] - .12, .14, k[1] + .08), (*(R2(.6)[0], .13), R2(.6)[1]), (tip[0] - .04, .05, tip[1])]
        b.hose(line, .058)
        b.hose([(q[0], q[1] - .12, q[2] - .01) for q in line], .014)


def make(v):
    b, g, e = Rig(v), shape(v), stance(v)
    b.keep = ("HOPPER", "HOPPER LID", "HOPPER RIM", "LID SPINE", "CHUTE", "CHUTE LINING", "SCREW HOUSING", "GAS BOTTLE", "TAR TANK", "CHIMNEY", "BURNER BOX", "ARM", "ARM COLUMN", "SPRAY HEAD", "HOSE", "PLATE", "PLATE ENGINE", "SIDE STEP", "REAR WALL", "REAR DECK", "TOOL HANDLE", "SHOVEL") if v.near else ()
    b.subframe()
    hopper(b, v, g, e)
    bottles(b, v, g)
    tail(b, v, g, e)
    (chute if v.kind == "chute" else patch_arm)(b, v, g, e)
    if v.stripes == "yes":
        for s in (1, -1):
            b.board(g.e + .035, s * .36, 1.32, .36, .30, look=-1, lean=s)
    b.side_markers(1.19, SUB - .02, .3, g.L - .3)
    b.tape(g.a, g.e, Y + .0015, 1.02, .035)
    b.tape_rear(g.L - .017, .70, 1.16, SUB - .016, .04)
    b.end_lamps(g.e + .03, 1.06, TOP - .12)
    b.pipe("BEACON POST", "stainless", [(g.e + .10, -1.12, SUB), (g.e + .10, -1.12, TOP + .16)], .018, 8)
    b.beacon(g.e + .10, -1.12, TOP + .16, "body_beacon")
    b.work_lamp(g.e + .07, .55, TOP - .10, "deck_work", (-1, 0, -.6), both=True)
    b.boxes = [((g.e - g.a, 2 * Y, .72), (-(g.a + g.e) / 2, 0, 1.22)), ((g.e - g.a, 1.2, .6), (-(g.a + g.e) / 2, 0, .5)), ((g.a, 2.2, .7), (-g.a / 2, 0, .5)), ((TAIL, 2.2, .06), (-(g.e + g.L) / 2, 0, SUB))]
    b.logo = [(s, -(g.a + g.e) / 2, 1.24, .6 * (g.e - g.a), .36, Y + .002) for s in (1, -1)]
    if v.level == "light":
        names = ("HOPPER", "HOPPER LID", "HOPPER RIM", "REAR WALL", "REAR DECK", "PLATFORM", "BURNER BOX", "GAS BOTTLE", "TAR TANK", "CHIMNEY", "SIDE STEP", "CHUTE", "SCREW HOUSING", "ARM", "ARM COLUMN", "SPRAY HEAD", "ASPHALT", "PLATE ENGINE", "WARNING BOARD")
        b.out = [p for p in b.out if p.lamp or p.name in names]
    m = b.done(1)
    for p in m.parts:
        if p.mat == "second":
            p.zone, p.mat = 5, "body"
        elif p.mat == "body":
            p.zone = 4
    return m


def high(v):
    return max(TOP + .42, 2.30 if v.kind == "arm" else 0)


def _ready(key, label, cab, body, arm, frame="RAL 7021", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, "vessel": body, "second": arm, "frame": frame}, more)


READY = (
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 7021"),
    _ready("yellow", "All yellow", "RAL 1003", "RAL 1003", "RAL 7021"),
    _ready("white_orange", "White, orange hopper", "RAL 9016", "RAL 2011", "RAL 7021"),
    _ready("orange_grey", "Orange, grey hopper", "RAL 2011", "RAL 7038", "RAL 2011"),
    _ready("white_yellow", "White, yellow hopper", "RAL 9016", "RAL 1003", "RAL 7016"),
    _ready("blue", "Blue, white hopper", "RAL 5017", "RAL 9016", "RAL 5017"),
    _ready("green", "Green, grey hopper", "RAL 6018", "RAL 7035", "RAL 6018"),
    _ready("red", "Red, black arm", "RAL 3020", "RAL 3020", "RAL 9005"),
)
O = Option
MODULE = Body("hot_box", "Pothole mender, hot asphalt", make, weight=0, version=1, hangs=.40, length=(3.8, 5.8, .05, 4.6), high=high, width=lambda v: 2.50, usual={"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}, gives=("open", "works"), least=lambda v: 2.5,
              fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("work", "At work", 0), O("open", "Lids open", 0))),
                      Field("kind", "Mends with", (O("chute", "A chute, by hand", 6), O("arm", "An arm that sprays tar and chippings", 4))),
                      Field("stripes", "Red and white boards", (O("yes", "Yes", 8), O("no", "No", 2)))),
              mass=lambda v: 1.5 + .35 * v.bed, asks=("bed", "frame_z"), ready=READY, painted={"vessel": "Hopper", "second": "Arm"})
