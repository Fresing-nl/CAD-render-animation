"""Pothole mender (task 0894f, new): an insulated hopper that keeps asphalt hot, a screw along its foot that brings it to a chute at the rear – or an arm that blows the hole
clean, sprays tar and shoots chippings –, a small tar tank with a lance, a vibrating plate on its lift, tools and gas bottles. ``stance`` = how it stands."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._booms import SUB, Rig, hull, math, np, rounded, turn
from ._works import noise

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


FILL = 1.20                                                 # where the hollow of the box begins, under the asphalt


def trough(k=0.0, top=TOP):
    """The box from the front: narrow at its foot where the screw lies, then as steep as asphalt needs to slide, upright insulated walls above."""
    return [(-.24 - k, SUB + .04 - k), (.24 + k, SUB + .04 - k), (.36 + k, SUB + .10 - k), (Y + k, .80 - k * .5), (Y + k, top), (-Y - k, top), (-Y - k, .80 - k * .5), (-.36 - k, SUB + .10 - k)]


def hopper(b, v, g, e):
    """An insulated box in a clad skin: panels with seams and screws, corner angles; under its slopes a cabinet on each side; two thick lids a side."""
    a, c = g.a, g.e
    wall = .085
    b.sheet("HOPPER", "body", trough(0, FILL), "front", a, c, .004)
    for s in (1, -1):                                                     # the upper walls, hollow
        b.box("HOPPER WALL", "body", (a, c), tuple(sorted((s * (Y - wall), s * Y))), (FILL - .002, TOP), .003)
    for d in (a, c - wall):
        b.box("HOPPER WALL", "body", (d, d + wall), (-Y + wall, Y - wall), (FILL - .002, TOP), .003)
    n = max(3, round((c - a) / .85))
    P = np.linspace(a + .045, c - .045, n + 1)
    for s in (1, -1) if b.near else ():
        for d0, d1 in zip(P, P[1:]):                                      # panels of its skin
            b.box("SKIN PANEL", "body", (d0 + .004, d1 - .004), tuple(sorted((s * Y, s * (Y + .006)))), (.84, TOP - .055), .002)
            for x in (d0 + .025, d1 - .025) if b.close and s > 0 else ():
                b.bolts([(x, Y + .006, q) for q in np.linspace(.88, TOP - .10, 5)], "y", .006, "steel", both=True)
        b.box("DRIP RAIL", "galv", (a + .01, c - .01), tuple(sorted((s * Y, s * (Y + .022)))), (.812, .832), .004)
        for d in (a, c):
            q = d + (.02 if d == a else -.02)
            b.box("CORNER ANGLE", "galv", (min(d, q) - .003, max(d, q) + .003), tuple(sorted((s * (Y - .02), s * (Y + .009)))), (.80, TOP - .04), .004)
    b.sheet("HOPPER RIM", "tar_dry", [(-Y - .03, TOP - .035), (Y + .03, TOP - .035), (Y + .03, TOP + .010), (-Y - .03, TOP + .010)], "front", a - .02, a + wall)
    b.sheet("HOPPER RIM", "tar_dry", [(-Y - .03, TOP - .035), (Y + .03, TOP - .035), (Y + .03, TOP + .010), (-Y - .03, TOP + .010)], "front", c - wall, c + .02)
    for s in (1, -1):
        b.box("HOPPER RIM", "tar_dry", (a + wall, c - wall), tuple(sorted((s * (Y - wall), s * (Y + .03)))), (TOP - .035, TOP + .010), .004)
    m = (a + c) / 2
    for s in (1, -1):                                                     # two lids a side, hinged in the middle
        for k, (d0, d1) in enumerate(((a, m - .01), (m + .01, c))):
            far, up = s * 80.0, s * 80.0 * e.lids
            q, h = (d0 + d1) / 2 + .10, (s * .04, TOP + .03)
            if b.near and e.lids > .05:                                   # the ram that holds it: from the spine's post to the lid's underside
                t = math.radians(80.0 * e.lids)
                r = (.46, -.03)
                p = (h[0] + s * (r[0] * math.cos(t) - r[1] * math.sin(t)), h[1] + r[0] * math.sin(t) + r[1] * math.cos(t))
                b.cylinder((q, s * .52, TOP - .10), (q, *p), .016, .55, stroke=.34, mat="black")
                b.beam("LID BAR", "tar_dry", (q, s * .30, TOP - .125), (q, s * (Y - wall), TOP - .125), .04, .04, .003)
            with b.move(f"lid_{k + 1}" + (".L" if s > 0 else ".R"), (m, *h), "x", far, up):
                b.box("HOPPER LID", "body", (d0, d1), tuple(sorted((s * .05, s * (Y + .03)))), (TOP + .012, TOP + .092), .012)
                b.box("LID LINING", "tar_dry", (d0 + .05, d1 - .05), tuple(sorted((s * .09, s * (Y - .05)))), (TOP - .004, TOP + .014), .004)
                for x in (.34, .80) if b.near else ():
                    b.beam("LID RIB", "body", (d0 + .05, s * x, TOP + .100), (d1 - .05, s * x, TOP + .100), .05, .022, .004)
                x = (d0 + d1) / 2
                b.pipe("LID HANDLE", "stainless", [(x - .12, s * (Y - .05), TOP + .09), (x - .12, s * (Y - .05), TOP + .145), (x + .12, s * (Y - .05), TOP + .145), (x + .12, s * (Y - .05), TOP + .09)], .010, 8, bend=.03)
                b.dirt("tar_dry", (d0 + .03, d1 - .03), (s * (Y - .26), s * (Y + .02)) if s > 0 else (-Y - .02, -Y + .26), TOP + .0925, .42, .09, seed=3 + k)
    b.beam("LID SPINE", "tar_dry", (a, 0, TOP + .045), (c, 0, TOP + .045), .09, .08, .006)
    if e.lids > .5:                                                       # hot asphalt, heaped as it fell in
        rows, cols = (56, 40) if b.close else (10, 8) if b.near else (3, 3)
        u, w = np.meshgrid(np.linspace(0, 1, rows), np.linspace(-1, 1, cols), indexing="ij")
        heap = TOP - .34 + .20 * (1 - np.abs(w) ** 1.7) * (.72 + .28 * np.cos((u - .42) * 7.0)) + (.050 * (noise(u * 30, w * 11, 4) - .5) + .022 * (noise(u * 90, w * 33, 9) - .5) if b.near else 0)
        heap[0] = heap[-1] = TOP - .36
        G = np.stack([-(a + wall + u * (c - a - 2 * wall)), w * (Y - wall), heap], -1)
        b.bent_plate("ASPHALT", G, .004, "tar_dry", away=(-(a + c) / 2, 0, 0), angle=50)
    for s in (1, -1):                                                     # feet on the subframe, a cabinet under the slope, a step along the side
        for d in np.linspace(a + .25, c - .25, 3):
            b.sheet("HOPPER FOOT", "body", [(s * .38, SUB), (s * .52, SUB), (s * .80, .56), (s * .62, .38)], "front", d - .03, d + .03)
        k0, k1 = m - .62, m + .62
        b.box("SIDE CABINET", "body", (k0, k1), tuple(sorted((s * .66, s * 1.10))), (SUB + .045, .745), .014)
        for d0, d1 in ((k0 + .02, m - .008), (m + .008, k1 - .02)) if b.near else ():
            b.box("CABINET DOOR", "body", (d0, d1), tuple(sorted((s * 1.10, s * 1.112))), (SUB + .08, .72), .006)
            b.box("CABINET LATCH", "black", ((d0 + d1) / 2 - .05, (d0 + d1) / 2 + .05), tuple(sorted((s * 1.112, s * 1.122))), (.62, .66), .004)
            for q in np.arange(.22, .42, .04) if b.close else ():
                b.box("CABINET VENT", "black", (d0 + .10, d1 - .10), tuple(sorted((s * 1.111, s * 1.1145))), (q, q + .014), 0)
        b.stickers(k0 + .10, s * 1.1125, .53, "y", s, "wpb")
        b.box("SIDE STEP", "alu", (a + .02, c - .02), tuple(sorted((s * .78, s * 1.20))), (SUB + .02, SUB + .045), .004)
        b.chequer((a + .04, c - .04), tuple(sorted((s * .80, s * 1.18))), SUB + .045, pitch=.06)
        for d in np.linspace(a + .15, c - .15, 4) if b.near else ():
            b.beam("STEP BEARER", "chassis", (d, s * .42, SUB - .01), (d, s * 1.18, SUB + .005), .05, .05, .004)
        b.pipe("HAND RAIL", "stainless", [(a + .1, s * (Y + .062), TOP - .12), (c - .1, s * (Y + .062), TOP - .12)], .014, 8)
        for d in np.linspace(a + .15, c - .15, 4) if b.near else ():
            b.pipe("RAIL STAY", "stainless", [(d, s * Y, TOP - .12), (d, s * (Y + .062), TOP - .12)], .009, 6)
        b.dirt("tar", (a + .1, c - .1), s * (Y + .0065), (.86, TOP - .05), .30, .055, 7, lambda u, w: 1.0 - 1.6 * u, .0022, s, 11 + s)
    if b.near:
        b.dial((a + .22, Y + .009, 1.18), (0, 1, 0), .055, .72)
        b.dial((a + .22, -Y - .009, 1.18), (0, -1, 0), .055, .72)
        b.warning(c - .2, Y + .0065, 1.2, "side")
        b.warning(c - .2, -Y - .0065, 1.2, "side", out=-1)


def bottles(b, v, g):
    """The front platform: burner cabinet with a chimney, two gas bottles, the tar tank with its hand pump."""
    b.box("PLATFORM", "alu", (.02, g.a - .01), (-1.18, 1.18), (SUB, SUB + .02), .004)
    b.chequer((.05, g.a - .04), (-1.14, 1.14), SUB + .02, pitch=.075)
    b.lathe("TAR TANK", "body", [(0, 0), (.20, .0), (.27, .04), (.27, .66), (.20, .72), (0, .74)], (.38, -.72, SUB + .16), "z", 30)
    b.lathe("TANK LID", "black", [(0, 0), (.10, 0), (.10, .03), (.03, .05), (0, .05)], (.38, -.72, SUB + .895), "z", 18)
    for q in (-.52, -.92):
        b.beam("TANK FOOT", "chassis", (.38, q, SUB + .02), (.38, q, SUB + .20), .05, .05, .004)
    b.lathe("TAR TANK DRIP", "tar", [(.272, .30), (.2735, .31), (.2735, .62), (.272, .63)], (.38, -.72, SUB + .16), "z", 30)
    b.box("BURNER BOX", "grey", (.10, .66), (-.34, .30), (SUB + .02, .78), .020, 2)
    for z in np.arange(.30, .68, .055) if b.near else ():
        b.box("BURNER GRILLE", "black", (.655, .664), (-.26, .22), (z, z + .022), 0)
    b.pipe("CHIMNEY", "worn_steel", [(.30, -.02, .78), (.30, -.02, TOP + .22)], .060, 16)
    b.lathe("CHIMNEY CAP", "worn_steel", [(.095, 0), (.10, .01), (0, .07)], (.30, -.02, TOP + .26), "z", 18)
    for q in (0, 2.1, 4.2) if b.near else ():
        b.pipe("CAP STAY", "worn_steel", [(.30 + .058 * math.cos(q), -.02 + .058 * math.sin(q), TOP + .19), (.30 + .082 * math.cos(q), -.02 + .082 * math.sin(q), TOP + .27)], .006, 5)
    b.bundle([(.62, -.72, SUB + .30), (.70, -.72, SUB + .22), (.72, -.66, SUB + .06), (.70, -.50, SUB + .05), (g.a + .02, -.42, SUB + .05)], 1, .016)      # tar to the lance
    for d in (.22, .52):
        for y in (.62, .94):
            b.lathe("GAS BOTTLE", "red_hose" if y > .8 else "grey", [(0, 0), (.13, 0), (.145, .03), (.145, .52), (.10, .62), (.045, .65), (.045, .70), (0, .70)], (d, y, SUB + .02), "z", 22)
            b.pipe("BOTTLE COLLAR", "grey", [(d + .075 * math.cos(q), y + .075 * math.sin(q), SUB + .72) for q in np.linspace(0, 5.4, 9)], .012, 6)
    b.pipe("BOTTLE BAR", "stainless", [(.05, 1.12, .60), (.70, 1.12, .60), (.70, .44, .60)], .014, 8, bend=.05)
    b.pipe("BOTTLE BAR", "stainless", [(.05, 1.12, .32), (.70, 1.12, .32), (.70, .44, .32)], .014, 8, bend=.05)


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
    # the vibrating plate hangs on a small davit that swings out behind the truck and lets it down on a rope
    px, py, reach = L - .10, -1.08, .56
    sx, sy = px - reach * math.cos(math.pi / 4), py + reach * math.sin(math.pi / 4)                # where it stands on the deck
    z, head = SUB + .012, 1.62
    far = -(v.frame_z + SUB + .012)
    b.box("DAVIT FOOT", "body", (px - .09, px + .07), (py - .08, py + .08), (SUB, SUB + .016), .004)
    b.pipe("DAVIT SOCKET", "body", [(px, py, SUB), (px, py, .46)], .046, 16)
    with b.move("davit", (px, py, 0), "z", 122.0, 122.0 * min(1.0, e.plate * 2.5)):
        b.pipe("DAVIT", "body", [(px, py, .40), (px, py, head), (sx, sy, head)], .034, 14, bend=.16)
        b.pipe("DAVIT STRUT", "body", [(px, py, head - .42), (px + (sx - px) * .62, py + (sy - py) * .62, head)], .018, 8)
        b.box("ROPE WINCH", "black", (px - .06, px + .06), (py - .05, py + .15), (.86, 1.02), .014)
        b.pipe("WINCH CRANK", "steel", [(px + .06, py + .05, .94), (px + .10, py + .05, .94), (px + .10, py + .05, 1.10), (px + .16, py + .05, 1.10)], .009, 7)
        drop = max(0.0, (e.plate - .4) / .6)
        b.sheave((sx + .02, sy, head - .045), .05, .03)
        b.rope([(sx + .02, sy, head - .08), (sx + .02, sy, z + .66 + far * drop)], .005)
        b.hook((sx + .02, sy, z + .64 + far * drop), .45)
        with b.move("plate_lift", (0, 0, 0), "slide", (0, 0, far), drop):
            d, y = sx, sy
            b.sheet("PLATE", "worn_steel", rounded([(d - .24, z + .05), (d - .16, z), (d + .17, z), (d + .23, z + .05), (d + .23, z + .065), (d - .24, z + .065)], .01, 2), "side", y - .22, y + .22)
            b.box("PLATE ENGINE", "yellow_hose", (d - .12, d + .10), (y - .15, y + .15), (z + .12, z + .32), .03, 2)
            b.box("PLATE MOTOR", "black", (d - .10, d + .08), (y - .12, y + .12), (z + .32, z + .39), .02)
            b.lathe("PLATE BELT", "black", [(0, 0), (.07, 0), (.07, .03), (0, .03)], (d - .02, y + .15, z + .20), "y", 18)
            for q in (y - .18, y + .18):
                b.pipe("PLATE FRAME", "black", [(d - .18, q, z + .07), (d - .18, q, z + .45), (d + .16, q, z + .45), (d + .16, q, z + .07)], .013, 8, bend=.05)
            b.pipe("PLATE FRAME", "black", [(d + .02, y - .18, z + .45), (d + .02, y - .18, z + .52), (d + .02, y + .18, z + .52), (d + .02, y + .18, z + .45)], .013, 8, bend=.04)
            b.pipe("PLATE HANDLE", "black", [(d - .14, y - .16, z + .30), (d - .30, y - .16, z + .68), (d - .30, y + .16, z + .68), (d - .14, y + .16, z + .30)], .012, 8, bend=.05)
    # tar on everything one works with
    b.dirt("tar", c + .0305, (-1.05, 1.05), (SUB + .12, .95), .62, .11, 4, lambda u, w: .15 + 1.0 * u, .003, -1, 5)
    b.dirt("tar", (c + .04, L - .04), (-1.1, 1.1), SUB + .0115, .46, .16, 1.4, None, .004, 1, 6)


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
                b.dirt("tar", (.0, n - .02), (-.145, .145), -.0115, .75, .08, 2.0, None, .010, 1, 8)
                for s in (1, -1):
                    b.dirt("tar", (.0, n - .02), s * .1755, (-.02, .09), .35, .06, 2.0, None, .003, s, 9)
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
            b.pipe("HEAD PIPE", "steel", [(tip[0] - .06, .10, tip[1] + .06), (tip[0] + .10, .10, tip[1] - .10), (tip[0] + .10, .10, foot + .10)], .014, 8, bend=.05)
            b.pipe("HEAD PIPE", "tar", [(tip[0] - .06, -.10, tip[1] + .06), (tip[0] + .10, -.10, tip[1] - .10), (tip[0] + .10, -.10, foot + .10)], .014, 8, bend=.05)
            b.pipe("HEAD HANDLE", "black", [(tip[0] + .08, -.16, foot + .50), (tip[0] + .22, -.16, foot + .50), (tip[0] + .22, .16, foot + .50), (tip[0] + .08, .16, foot + .50)], .013, 8, bend=.04)
            b.box("HEAD BOX", "yellow_hose", (tip[0] + .20, tip[0] + .26), (-.07, .07), (foot + .44, foot + .56), .010)
            line = [(c - .16, .30, .62), (c - .10, .32, 1.05), (p[0] - .10, .24, p[1] + .10), (p[0] + .16, .13, p[1] + .27), (*(R1(.8, .19)[0], .06), R1(.8, .19)[1]), (*(R1(1.3, .22)[0], .02), R1(1.3, .22)[1]),
                    (k[0] + .20, .0, k[1] + .10), (*(R2(.45)[0] + .20, 0), R2(.45)[1] + .10), (*(R2(1.0)[0] + .15, 0), R2(1.0)[1] + .07), (tip[0] + .015, 0, tip[1] - .02)]
            f, h = R1(1.02, .10), R2(.42)                                 # the ram of the outer arm
            for s in (1, -1):
                b.sheet("ARM LUG", "second", hull([f], .045, [R1(.90, .07), R1(1.14, .07)]), "side", *sorted((s * .035, s * .050)))
            b.cylinder((f[0], -.10, f[1]), (h[0] + .03, -.10, h[1] + .02), .030, .55, stroke=.40, mat="black")
        else:
            b.pipe("SPRAY HEAD", "tar_dry", [(tip[0], 0, tip[1]), (tip[0] + .55, 0, tip[1] - .01)], .070, 20)
            line = [(c - .16, .30, .62), (c - .12, .32, 1.05), (c - .10, .30, 1.70), (c - .24, .24, p[1] + .22), (*(R1(.8)[0], .17), R1(.8)[1] + .14), (*(R1(1.25)[0], .16), R1(1.25)[1] + .10), (k[0] - .20, .15, k[1] + .12),
                    (k[0] - .02, .14, k[1] + .26), (*(R2(.4)[0], .13), R2(.4)[1] + .10), (*(R2(1.0)[0], .10), R2(1.0)[1] + .06), (tip[0], .03, tip[1])]
        b.thick_hose(line, .048, clamps=9)
        if b.near:                                                        # air and tar go along it
            b.pipe("HOSE", "red_hose", [(q[0], q[1] - .075, q[2] - .012) for q in line], .010, 7, spline=5)
            b.pipe("HOSE", "rubber", [(q[0], q[1] - .10, q[2] - .012) for q in line], .012, 7, spline=5)
    b.box("BLOWER", "second", (g.e + .05, c - .22), (.12, .50), (SUB + .02, .52), .020)
    b.pipe("BLOWER OUTLET", "steel", [(c - .30, .30, .46), (c - .22, .30, .50), (c - .165, .30, .63)], .050, 14, bend=.05)
    b.stickers(g.e + .10, .5005, .30, "y", 1, "pw")


def make(v):
    b, g, e = Rig(v), shape(v), stance(v)
    b.keep = ("HOPPER", "HOPPER LID", "HOPPER RIM", "LID SPINE", "CHUTE", "CHUTE LINING", "SCREW HOUSING", "GAS BOTTLE", "TAR TANK", "CHIMNEY", "BURNER BOX", "ARM", "ARM COLUMN", "SPRAY HEAD", "HOSE", "PLATE", "PLATE ENGINE", "SIDE STEP", "REAR WALL", "REAR DECK", "TOOL HANDLE", "SHOVEL", "HOPPER WALL", "SIDE CABINET", "THICK HOSE", "DAVIT", "ASPHALT", "SKIN PANEL") if v.near else ()
    b.subframe()
    hopper(b, v, g, e)
    bottles(b, v, g)
    tail(b, v, g, e)
    (chute if v.kind == "chute" else patch_arm)(b, v, g, e)
    if v.stripes == "yes":
        for s in (1, -1):
            b.board(g.e + .035, s * .36, 1.32, .36, .30, look=-1, lean=s)
    b.side_markers(1.19, SUB - .02, .3, g.L - .3)
    b.tape(g.a, g.e, Y + .0075, .90, .035)
    b.tape_rear(g.L - .017, .70, 1.16, SUB - .016, .04)
    b.end_lamps(g.e + .03, 1.06, TOP - .12)
    b.pipe("BEACON POST", "stainless", [(g.e + .10, -1.12, SUB), (g.e + .10, -1.12, TOP + .16)], .018, 8)
    b.beacon(g.e + .10, -1.12, TOP + .16, "body_beacon")
    b.work_lamp(g.e + .07, .55, TOP - .10, "deck_work", (-1, 0, -.6), both=True)
    b.boxes = [((g.e - g.a, 2 * Y, .72), (-(g.a + g.e) / 2, 0, 1.22)), ((g.e - g.a, 1.2, .6), (-(g.a + g.e) / 2, 0, .5)), ((g.a, 2.2, .7), (-g.a / 2, 0, .5)), ((TAIL, 2.2, .06), (-(g.e + g.L) / 2, 0, SUB))]
    b.logo = [(s, -(g.a + g.e) / 2, 1.24, .6 * (g.e - g.a), .36, Y + .0065) for s in (1, -1)]
    if v.level == "light":
        names = ("HOPPER", "HOPPER WALL", "SIDE CABINET", "HOPPER LID", "HOPPER RIM", "REAR WALL", "REAR DECK", "PLATFORM", "BURNER BOX", "GAS BOTTLE", "TAR TANK", "CHIMNEY", "SIDE STEP", "CHUTE", "SCREW HOUSING", "ARM", "ARM COLUMN", "SPRAY HEAD", "ASPHALT", "PLATE ENGINE", "WARNING BOARD")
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
