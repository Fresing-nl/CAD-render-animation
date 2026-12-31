"""The suction excavator (0894e): fans and filters in a house behind the cab, a box that tips sideways into a skip, and behind it the thick trunk on an arm that turns, lifts and
hangs its steel mouth into the hole; four legs stand on the road while it digs. Sizes and links: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._special import BARE, SUB
from ._vessel import within, zones
from ._works import math, np, onto, rect, rounded, turn
from .vacuum import gear

W, F, FLOOR, TOP, LOW = 1.215, 1.50, .92, 2.36, .02                                # half its width, the house's length, the box's floor and top, the lockers' foot
YP, ARM, ZA, R = .86, 1.66, 2.10, .130                                             # the arm's post, its first link, that link's height, the trunk's radius
TILT = 45.0


def shape(v):
    g = SimpleNamespace(L=v.length, a=F + .03, c=v.length - .86, dig=v.pose == "dig", tip=v.pose == "tip")
    g.dp = g.c + .42
    n = max(4, round((g.c - g.a) / .44))
    g.ribs = [g.a + .05 + (g.c - g.a - .10) * k / n for k in range(n + 1)]
    g.pin = (0.0, -W + .02, FLOOR + .02)
    return g


def house(b, v, g):
    """The fan house: a frame, big doors with louvres, on its roof the silencer the clean air leaves by."""
    d0, d1, zt = .04, F - .02, TOP + .12
    b.box("HOUSE", "body", (d0, d1), (-W + .004, W - .004), (LOW + .02, zt), .035, 3)
    for s in (1, -1):
        n0, had = len(b.out), dict(b.doors)
        m = .5 * (d0 + d1)
        for q, (a, e) in enumerate(((d0 + .05, m - .008), (m + .008, d1 - .05))):
            for k, (lo, hi) in enumerate(((LOW + .07, .96), (.98, zt - .09))):
                b.sheet("HOUSE DOOR", "body", rounded(rect(a, lo, e, hi, 0), .025, 3 if b.close else 1), "side", W - .006, W + .012, .003)
                b.latch(e - .09 if q == 0 else a + .09, W + .012, hi - .10 if k == 0 else lo + .12)
                if k == 1 and b.near:                                               # the air goes in here
                    b.box("LOUVRE BACK", "black", (a + .07, e - .07), (W + .011, W + .0135), (1.42, zt - .18), 0)
                    for z in np.arange(1.43, zt - .21, .052 if b.close else .104):
                        b.quad("LOUVRE", "body", [(a + .06, W + .030, z), (e - .06, W + .030, z), (e - .06, W + .012, z + .036), (a + .06, W + .012, z + .036)], .003)
                for z in (lo + .12, hi - .12) if b.near else ():
                    t = a - .002 if q == 0 else e + .002
                    b.pipe("DOOR HINGE", "steel", [(t, W + .010, z - .035), (t, W + .010, z + .035)], .010, 6)
        b.warning(d1 - .16, W + .013, 1.22) if b.close and s > 0 else None
        if s < 0:
            b.flip(n0, had)
    b.box("SILENCER", "body", (.22, 1.10), (-.62, .62), (zt - .01, zt + .20), .04, 3)
    if b.near:
        b.box("SILENCER MOUTH", "black", (.30, 1.02), (-.54, .54), (zt + .196, zt + .2015), 0)
        for d in np.arange(.33, 1.02, .085):
            b.box("SILENCER BAFFLE", "galv", (d - .004, d + .004), (-.54, .54), (zt + .14, zt + .206), 0)
        b.pipe("LIFT EYE", "steel", [(1.30, .8, zt), (1.30, .8, zt + .06), (1.38, .8, zt + .06), (1.38, .8, zt)], .012, 8, bend=.03, both=True)
    b.pipe("AIR DUCT", "body", [(F - .10, 0, 2.02), (F + .06, 0, 2.02)], .22, 18)


def box_(b, v, g):
    """The box for the soil: its right side is a flap that hangs from the top and swings open as it tips."""
    a, c = g.a, g.c
    now = TILT if g.tip else 0.0
    ribs = v.sides == "ribs"
    # tips to the right: its left edge goes up
    with b.move("box", g.pin, "x", TILT, now):
        b.box("BOX FLOOR", "body", (a, c), (-W + .03, W - .03), (FLOOR, FLOOR + .05), .006)
        for d in np.linspace(a + .15, c - .15, 5) if b.near else ():
            b.box("FLOOR BEAM", "body", (d - .04, d + .04), (-W + .10, W - .10), (FLOOR - .07, FLOOR), .004)
        for d0, d1 in ((a, a + .006), (c - .006, c)):
            b.box("BOX END", "body", (d0, d1), (-W + .03, W - .03), (FLOOR, TOP), 0)
        if b.near:                                                                 # the rear wall's frame and its inspection door
            b.frame_loop("BOX END FRAME", "body", [(-W + .03, FLOOR), (W - .03, FLOOR), (W - .03, TOP), (-W + .03, TOP)], "front", c, c + .045, .075)
            b.sheet("INSPECTION DOOR", "body", rounded(rect(-.75, 1.05, -.10, 1.60, 0), .05, 3), "front", c, c + .016, .004)
            for y in (-.60, -.25):
                b.box("DOOR CLAMP", "steel", (c + .014, c + .04), (y - .015, y + .015), (1.57, 1.66), .004)
        wall(b, g, a, c, ribs)
        with b.move("side_flap", (0, -W + .01, TOP - .03), "x", -95.0, -58.0 if g.tip else 0.0):
            n0 = len(b.out)
            wall(b, g, a + .01, c - .01, ribs)
            b.out[n0:] = [p.mirrored(node="body", name=p.name) for p in b.out[n0:]]
            if b.near:
                for d in np.linspace(a + .3, c - .3, 4):
                    b.box("FLAP CLAW", "steel", (d - .03, d + .03), (-W - .012, -W + .02), (FLOOR - .03, FLOOR + .08), .006)
        # the roof: a flat lid with stiffeners, the filter's caps, the walk on it
        b.box("BOX ROOF", "body", (a, c + .02), (-W + .004, W - .004), (TOP - .012, TOP + .024), .010)
        for d in g.ribs[1:-1:2] if b.near else ():
            b.box("ROOF RIB", "body", (d - .035, d + .035), (-W + .06, W - .06), (TOP + .022, TOP + .058), .006)
        for k, d in enumerate(np.linspace(a + .55, c - .75, 3)) if b.near else ():
            b.lathe("FILTER CAP", "body", [(0, .085), (.17, .080), (.19, .065), (.19, .015), (0, .015)], (d, -.45, TOP + .02), "z", 22)
        for d in np.linspace(a + .12, c - .12, 3) if b.near else ():
            b.lathe("TIP HINGE", "steel", [(0, -.07), (.038, -.07), (.038, .07), (0, .07)], (d, g.pin[1], g.pin[2] - .035), "x", 14)
        if g.tip:                                                                  # what is left slides on the floor
            G = np.array([[(-d, y, FLOOR + .052) for d in np.linspace(a + .1, c - .1, 21)] for y in np.linspace(.9, -W + .06, 15)])
            b.crust(G, np.full(G.shape, [0, 0, 1.0]), .85, .16, 3, .35, lambda u, w: .4 + .6 * u, "soil", node="body", name="SOIL", near=True)
    q = turn("x", now)
    pin = np.array([0, g.pin[1], g.pin[2]])
    for d in (a + .5, c - .5):                                                     # two cylinders lift the left edge
        e = q @ (np.array([0, .62, FLOOR - .02]) - pin) + pin
        b.ram((d, .30, SUB - .06), (d, float(e[1]), float(e[2])), .055, .5 if g.tip else .12, "black")
    b.beam("BOX FRAME", "chassis", (a, .43, SUB + .06), (c, .43, SUB + .06), .09, .11, .006, both=True)
    for d in np.linspace(a + .12, c - .12, 3):
        b.beam("PIN POST", "chassis", (d, g.pin[1] + .05, SUB), (d, g.pin[1] + .05, FLOOR - .075), .10, .09, .006)
        b.beam("PIN ARM", "chassis", (d, -.40, SUB + .02), (d, g.pin[1] + .05, SUB + .02), .09, .09, .006)
        b.beam("BOX REST", "chassis", (d, .46, SUB + .02), (d, W - .10, SUB + .02), .09, .09, .006)
        b.beam("BOX REST", "chassis", (d, W - .12, SUB), (d, W - .12, FLOOR - .07), .10, .09, .006)


def wall(b, g, a, c, ribs):
    """One long side: the plate, a frame of box section round it, folded ribs up and one along – or a smooth skin over all that."""
    y = W
    b.box("BOX SIDE", "body", (a, c), (y - .060, y - .052), (FLOOR, TOP), 0)
    if not ribs:
        n = max(2, round((c - a) / 1.25))
        w = (c - a) / n
        for k in range(n):
            b.sheet("SIDE SKIN", "body", rounded(rect(a + k * w + .003, FLOOR + .005, a + (k + 1) * w - .003, TOP - .016, 0), .012, 2), "side", y - .052, y, .004)
        return
    for z0, z1 in ((FLOOR, FLOOR + .10), (TOP - .11, TOP - .012)):
        b.box("BOX FRAME BAR", "body", (a, c), (y - .056, y), (z0, z1), .010, 2)
    for d0, d1 in ((a, a + .09), (c - .09, c)):
        b.box("BOX FRAME BAR", "body", (d0, d1), (y - .056, y - .001), (FLOOR + .09, TOP - .10), .010, 2)
    zm = .5 * (FLOOR + TOP)
    b.box("BOX RIB", "body", (a + .08, c - .08), (y - .056, y - .014), (zm - .030, zm + .030), .012, 2)
    for d in g.ribs[1:-1]:                                                         # hat sections: narrow face, wide foot
        if not b.near:
            b.box("BOX RIB", "body", (d - .04, d + .04), (y - .056, y - .004), (FLOOR + .09, TOP - .10), 0)
            continue
        o = [(d - .058, y - .054), (d + .058, y - .054), (d + .032, y - .006), (d - .032, y - .006)]
        b.sheet("BOX RIB", "body", o, "top", FLOOR + .098, TOP - .108, .003)


def lockers(b, v, g):
    """Under the box: tools and air hoses."""
    op = v.doors == "open"
    n = max(2, round((g.c - g.a) / 1.15))
    for s in (1, -1):
        b.lockers("SIDE LOCKER", "body", g.a, g.c, LOW, FLOOR - .10, W, .42, n, s, op, "locker", inside=gear)
    b.side_markers(W + .001, LOW + .018, .5, g.c - .4)


def legs(b, v, g):
    """Four legs on the outside: a square tube that slides down in its box, a foot plate that gives."""
    far = v.frame_z - .10
    now = 1.0 if g.dig or g.tip else 0.0
    for k, d in enumerate((F + .005, g.c + .13)):
        for s in (1, -1):
            y0, y1 = sorted((s * (W - .085), s * (W + .035)))
            w = .055 if k == 0 else .075
            b.box("LEG BOX", "body", (d - w, d + w), (y0, y1), (LOW - .02, 1.05), .010, 2)
            with b.move(f"leg_{k + 1}" + (".L" if s > 0 else ".R"), (d, s * W, 0), "slide", (0, 0, -far), now):
                b.box("LEG", "galv", (d - w + .015, d + w - .015), (y0 + .015, y1 - .015), (-.03, 1.0), .006)
                b.lathe("FOOT PLATE", "steel", [(0, 0), (.115, 0), (.125, .008), (.125, .020), (.05, .035), (.035, .07), (0, .07)], (d, s * (W - .066), -.09), "z", 18)                  # set inwards: on the road it stays within the truck's width


def trunk(b, v, g):
    """The arm in its working plane: a post with a turning ring, the lifting link, the hanging link; the trunk over both."""
    dp = g.dp
    b.box("ARM POST", "body", (dp - .11, dp + .11), (YP - .11, YP + .11), (-.06, 1.50), .012, 2)
    b.box("POST FOOT", "body", (g.c + .02, dp + .16), (YP - .20, YP + .20), (-.10, .02), .010)
    b.pipe("TRUNK ELBOW", "steel", [(g.c - .02, YP, 1.70), (dp, YP, 1.70), (dp, YP, 1.98)], R, 20, bend=.20)
    b.lathe("ELBOW FLANGE", "steel", [(R, -.02), (R + .05, -.02), (R + .05, .02), (R, .02)], (g.c + .02, YP, 1.70), "x", 24)
    for q in (.145, -.145):
        b.sheet("POST CHEEK", "body", rounded([(dp - .11, 1.30), (dp + .11, 1.30), (dp + .15, 1.90), (dp - .15, 1.90)], .03, 3), "side", YP + q - .008, YP + q + .008)
    b.lathe("TURN RING", "steel", [(R + .005, 1.89), (.225, 1.89), (.225, 1.93), (.215, 1.935), (.225, 1.94), (.225, 1.98), (R + .005, 1.98)], (dp, YP, 0), "z", 28)
    b.bolts([(dp + .195 * math.cos(t), YP + .195 * math.sin(t), 1.98) for t in np.arange(12) * math.pi / 6], "z", .013)
    slew = 14.0 if g.dig else 90.0
    e = dp + ARM
    zh = ZA + .10 + R + .02
    with b.move("trunk_turn", (dp, YP, 1.98), "z", 180.0, slew):
        for q in (.115, -.115):
            b.sheet("ARM CHEEK", "body", rounded([(dp - .12, 1.985), (dp + .30, 1.985), (dp + .34, ZA + .10), (dp + .16, ZA + .12), (dp - .06, ZA + .02)], .03, 3), "side", YP + q * 1.6 - .008, YP + q * 1.6 + .008)
        with b.move("trunk_lift", (dp + .24, YP, ZA), "y", 35.0, 6.0 if g.dig else 0.0):
            for q in (.17, -.17):                                                  # two beams, the trunk in a saddle over them
                b.beam("ARM BEAM", "body", (dp + .20, YP + q, ZA), (e, YP + q, ZA - .02), .070, .19, .012)
            for d in (dp + .55, dp + 1.05):
                b.beam("ARM CROSS", "body", (d, YP - .17, ZA), (d, YP + .17, ZA), .07, .06, .005)
                a = np.linspace(-2.5, -.65, 9 if b.close else 4)
                b.bent_plate("TRUNK SADDLE", np.array([[(-(d + k), YP + (R + .012) * math.cos(t), zh + (R + .012) * math.sin(t)) for t in a] for k in (-.05, .05)]), .006, "body", away=(-d, YP, zh), angle=50)
            b.pipe("LIFT PIN", "steel", [(dp + .24, YP - .21, ZA), (dp + .24, YP + .21, ZA)], .028, 12)
            b.pipe("ELBOW PIN", "steel", [(e, YP - .23, ZA - .02), (e, YP + .23, ZA - .02)], .030, 12)
            c0, q = (e, zh - .30), .30                                              # it turns down over a drum of rollers
            for t in np.linspace(.05, 1.5, 4):
                b.pipe("TRUNK ROLLER", "black", [(c0[0] + (q - R - .025) * math.sin(t), YP - .14, c0[1] + (q - R - .025) * math.cos(t)), (c0[0] + (q - R - .025) * math.sin(t), YP + .14, c0[1] + (q - R - .025) * math.cos(t))], .022, 10)
            b.ribbed("TRUNK", [(dp, YP, 1.98), (dp + .01, YP, 2.10), (dp + .10, YP, zh - .06), (dp + .36, YP, zh), (e - .5, YP, zh), (e, YP, zh), (e + q * .72, YP, zh - q * .29), (e + q, YP, zh - q), (e + q, YP, zh - q - .16)], R, pitch=.055, n=16)
            with b.move("trunk_hang", (e, YP, ZA - .02), "y", 60.0, -6.0 if g.dig else 0.0):
                x = e + q
                for s in (.17, -.17):
                    b.beam("HANG BEAM", "body", (e, YP + s, ZA), (e + .02, YP + s, .86), .065, .15, .012)
                b.beam("HANG CROSS", "body", (e + .01, YP - .17, ZA - .34), (e + .01, YP + .17, ZA - .34), .07, .07, .005)      # what the ram pushes: a cross tube with a lug forward
                b.box("RAM LUG", "body", (e - .10, e + .01), (YP - .022, YP + .022), (ZA - .385, ZA - .295), .010)
                for z in (1.62, 1.02):
                    b.beam("HANG CROSS", "body", (e + .02, YP - .17, z), (e + .02, YP + .17, z), .06, .06, .005)
                    b.lathe("TRUNK BAND", "steel", [(R - .004, -.035), (R + .010, -.035), (R + .010, .035), (R - .004, .035)], (x, YP, z), "z", 22)
                    b.beam("BAND ARM", "body", (e + .04, YP, z), (x - R + .01, YP, z), .10, .05, .004)
                top = zh - q - .10
                if g.dig:
                    end = -v.frame_z + .03
                    b.ribbed("TRUNK", [(x, YP, top), (x, YP, .6), (x, YP, end + .42)], R, pitch=.055, n=16)
                    mouth(b, (x, YP, end), (0, 0, 1))
                else:
                    b.ribbed("TRUNK", [(x, YP, top), (x, YP, .95), (x - .015, YP, .62), (x - .13, YP, .38), (x - .36, YP, .26), (x - .62, YP, .235)], R, pitch=.055, n=16)
                    mouth(b, (x - 1.02, YP, .235), (-1, 0, 0))
            b.ram((e - .78, YP, ZA - .15), (e - .07, YP, ZA - .34), .042, .5, "black")
            b.sheet("RAM LUG", "body", rounded([(e - .86, ZA - .02), (e - .70, ZA - .02), (e - .73, ZA - .20), (e - .83, ZA - .20)], .02, 3), "side", YP - .055, YP - .040)
            b.sheet("RAM LUG", "body", rounded([(e - .86, ZA - .02), (e - .70, ZA - .02), (e - .73, ZA - .20), (e - .83, ZA - .20)], .02, 3), "side", YP + .040, YP + .055)
            b.beam("ARM CROSS", "body", (e - .78, YP - .17, ZA - .01), (e - .78, YP + .17, ZA - .01), .16, .05, .005)
        for q in (.115, -.115):                                                       # two rams from the ring's cheeks to the first cross
            b.ram((dp + .20, YP + q, 2.02), (dp + .55, YP + q, ZA - .05), .036, .5, "black")
        if b.near:
            for k in (-.03, .03):
                b.hose([(dp - .10, YP + .19, 1.99), (dp + .15, YP + .24 + k, ZA + .04), (dp + .9, YP + .215, ZA + .05 + k), (e - .15, YP + .215, ZA + .04 + k), (e + .02, YP + .22, ZA - .25)], .011, "rubber", 6) if not g.dig else None


def mouth(b, at, up):
    """The steel mouth: a tube with teeth of its own weight in hard steel, a collar with two handles; ``up`` = the way the trunk goes on."""
    with b.set_at(at, onto((float(up[0]), float(up[1]), float(up[2])))):
        r = R * .98
        b.lathe("MOUTH TUBE", "steel", [(r - .012, 0), (r, 0), (r, .40), (r + .012, .40), (r + .012, .46), (r - .012, .46)], (0, 0, 0), (1, 0, 0), 24)
        b.lathe("MOUTH RING", "steel", [(r - .012, -.004), (r + .014, -.004), (r + .014, .05), (r - .012, .05)], (0, 0, 0), (1, 0, 0), 24)
        if b.near:
            for k in range(8):
                t = 2 * math.pi * k / 8
                y, z = (r + .002) * math.cos(t), (r + .002) * math.sin(t)
                b.box("MOUTH TOOTH", "steel", (0, .045), (y - .016, y + .016), (z - .016, z + .016), .003)
            for s in (1, -1):
                b.pipe("MOUTH HANDLE", "yellow_hose", [(-.16, s * r, 0), (-.16, s * (r + .13), 0), (-.36, s * (r + .13), 0), (-.36, s * r, 0)], .015, 8, bend=.04)


def rear(b, v, g):
    L = g.L
    b.box("REAR PLATFORM", "body", (g.c + .02, L - .03), (-W + .02, W - .02), (-.06, -.01), .005)
    b.box("ROOM END", "body", (g.c - .008, g.c - .002), (-W + .01, W - .01), (LOW, FLOOR - .10), 0)
    b.chequer((g.c + .04, L - .05), (-W + .05, YP - .25), -.0096, "alu", pitch=.075)
    b.box("REAR BEAM", "body", (L - .04, L), (-W, W), (-.13, .035), .008, 2)
    for s in (1, -1):
        b.stripes("front", tuple(sorted((s * .45, s * (W - .02)))), (-.12, .025), L, lean=s, out=-1)
    b.end_lamps(L + .002, 1.13, .10)
    if b.near:                                                                      # the lance on its hook, a compressed-air reel, the radio box
        b.hose_drum((g.c + .20, .10, 1.30), .21, .16, .024, .9, "y", "yellow_hose", "galv", "air_reel")
        for q in (-.03, .23):                                                       # it stands on the platform, clear of the box that tips
            b.beam("REEL FOOT", "body", (g.c + .20, q, -.01), (g.c + .20, q, 1.33), .05, .012, 0)
        b.box("REEL FOOT", "body", (g.c + .10, g.c + .30), (-.06, .26), (-.012, .0), 0)
        b.pipe("REEL FOOT", "body", [(g.c + .20, -.03, .55), (g.c + .20, .23, .55)], .014, 8)
        # the valve block of the arm with its levers and lines, on the platform beside the post
        y = YP - .34 if YP > 0 else YP + .34
        b.box("VALVE BLOCK", "steel", (g.c + .06, g.c + .17), (y - .11, y + .11), (.72, .86), .006)
        b.box("VALVE POST", "body", (g.c + .09, g.c + .14), (y - .025, y + .025), (-.01, .72), .004)
        for k in range(4):
            q = y - .075 + .05 * k
            b.pipe("VALVE LEVER", "steel", [(g.c + .115, q, .86), (g.c + .125, q, .98)], .006, 6)
            b.lathe("VALVE KNOB", "black", [(0, -.012), (.011, -.006), (.011, .008), (0, .014)], (g.c + .127, q, .985), "z", 8)
            b.hose([(g.c + .17, q, .77), (g.c + .24, q, .72), (g.c + .22, y + (YP - y) * .5, .34 + .03 * k), (g.dp - .02 * k, YP - math.copysign(.125, YP - y), .55 + .03 * k), (g.dp - .03 + .02 * k, YP - math.copysign(.125, YP - y), 1.28)], .011, "rubber", 7)
        b.pipe("AIR LANCE", "steel", [(g.c + .10, .42, .02), (g.c + .10, .42, 1.42)], .014, 8)
        b.box("LANCE GRIP", "yellow_hose", (g.c + .07, g.c + .13), (.36, .48), (1.05, 1.10), .010)
        b.pipe("SPADE", "wood", [(g.c + .10, .54, .20), (g.c + .10, .54, 1.25)], .016, 8)
        b.sheet("SPADE BLADE", "steel", rounded(rect(.45, .0, .63, .28, 0), .05, 3), "front", g.c + .094, g.c + .100)
        b.push_buttons(g.c + .05, -W + .20, 1.30, "-x", 4, 2, "panel_grey") if not g.tip else None
    b.work_lamp(g.c + .02, -.95, TOP - .12, "rear_work", (-1, 0, -.8)) if not g.tip else None
    b.beacon(.70, W - .22, TOP + .12, "body_beacon", both=True)


@within
def make(b, v):
    g = shape(v)
    b.keep = ("TRUNK", "HOUSE DOOR", "BOX RIB", "BOX FRAME BAR", "SIDE SKIN", "MOUTH TUBE", "ARM BEAM", "HANG BEAM", "TRUNK ELBOW", "LOUVRE BACK") if b.near else ()
    b.subframe(.05, g.L - .06)
    house(b, v, g)
    box_(b, v, g)
    lockers(b, v, g)
    legs(b, v, g)
    trunk(b, v, g)
    rear(b, v, g)
    if v.livery == "band":
        for s in (1, -1):
            y0, y1 = sorted((s * (W + .001), s * (W + .004)))
            b.box("SECOND BAND", "body", (g.a + .005, g.c - .005), (y0, y1), (FLOOR - .088, FLOOR - .012), 0)
    if v.used != "new":
        soiled(b, v, g)
    if not g.tip:
        b.boxes = [((g.c, 2 * W, TOP - LOW), (-g.c / 2, 0, (TOP + LOW) / 2))]
        b.logo = [(s, -(g.a + g.c) / 2, 1.2, .5 * (g.c - g.a), .5, W + .002) for s in (1, -1)]
    low, room = (5 if v.livery == "low" else 4), (5 if v.livery == "house" else 4)
    return zones(b.done(1), [("SECOND BAND", 5), ("SIDE LOCKER", low), ("HOUSE", room), ("LOUVRE", room), ("SILENCER", room), ("BOX FLOOR", 4), ("BOX", 4), ("SIDE SKIN", 4), ("ROOF RIB", 4), ("FILTER CAP", 4), ("INSPECTION", 4), ("FLOOR BEAM", 4), ("AIR DUCT", 4), ("", 6)])


def soiled(b, v, g):
    """Clay: thick under the edge it tips over, thrown up at the rear, dry splashes low."""
    much = .30 if v.used == "worked" else .55
    if not g.tip:
        G = np.array([[(-d, -W - .0015, z) for d in np.linspace(g.a + .03, g.c - .03, 25)] for z in np.linspace(FLOOR + .32, FLOOR + .01, 6)])
        b.crust(G, np.full(G.shape, [0, -1.0, 0]), much, .004, 4, .08, lambda u, w: u ** 1.5, "earth", name="CLAY", run=1.6) if v.sides != "ribs" else None
        G = np.array([[(-d, -W - .0015, z) for d in np.linspace(g.a + .06, g.c - .06, 25)] for z in np.linspace(FLOOR - .11, LOW + .06, 9)])
        b.crust(G, np.full(G.shape, [0, -1.0, 0]), much, .003, 7, .08, lambda u, w: 1 - .7 * u, "earth", name="CLAY", run=2.2) if v.doors != "open" else None
    G = np.array([[(-d, y, -.008) for y in np.linspace(-W + .08, .55, 21)] for d in np.linspace(g.c + .06, g.L - .08, 7)])
    b.crust(G, np.full(G.shape, [0, 0, 1.0]), much + .12, .016, 9, .12, None, "earth", name="CLAY")


def letters(v):
    g = shape(v)
    if g.tip:
        return []
    if v.sides == "smooth":
        return [["side", -(g.c - .15), -(g.a + .15), 1.42, 1.98, .003]]
    return [["side", -(F - .10), -.10, 1.04, 1.36, .014]]


def high(v):
    return TOP + .12 + .24


def _ready(key, label, cab, box, second, works, livery, sides, **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": box, "vessel": box, "second": second, "works": works, **more}, {"livery": livery, "sides": sides})


READY = (
    _ready("yellow", "Yellow, ribs in sight", "RAL 1018", "RAL 1018", "RAL 9005", "RAL 1018", "plain", "ribs", frame="RAL 7021"),
    _ready("white_lime", "White, lime green arm", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 6018", "plain", "smooth", frame="RAL 7021"),
    _ready("green", "Green with a yellow band", "RAL 6024", "RAL 6024", "RAL 1021", "RAL 6024", "band", "smooth", frame="RAL 7021"),
    _ready("orange_grey", "Orange, grey lockers", "RAL 2004", "RAL 2004", "RAL 7016", "RAL 2004", "low", "ribs", frame="RAL 7016"),
    _ready("white_blue", "White, blue behind the cab", "RAL 9010", "RAL 9010", "RAL 5005", "RAL 5005", "house", "smooth", frame="RAL 7021"),
    _ready("red", "Red, black arm", "RAL 3020", "RAL 3020", "RAL 9005", "RAL 9005", "plain", "ribs", frame="RAL 9005"),
)
O = Option
MODULE = Body("suction_dig", "Suction excavator", make, weight=1, length=(5.6, 7.6, .05, 6.3), high=high, width=lambda v: 2.55, hangs=.86, short_frame=True, usual=BARE, gives=("closed",), least=lambda v: 6.0,
              standing=lambda v: v.pose != "road", letters=letters, ready=READY, painted={"vessel": "Box and house", "second": "Second colour", "works": "Arm, legs, rear"},
              fields=(Field("sides", "The box's sides", (O("ribs", "Ribs in sight", 6), O("smooth", "Smooth panels", 5))),
                      Field("livery", "Paint", (O("plain", "One colour", 6), O("band", "A band under the box", 3), O("low", "Lockers in the second colour", 3), O("house", "Behind the cab in the second colour", 2))),
                      Field("pose", "Stands", (O("road", "On the road", 9), O("dig", "Digging: legs down, trunk in the hole", 0), O("tip", "Box tipped to the side", 0))),
                      Field("doors", "Lockers", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("used", "Clay", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
              mass=lambda v: 4.6 + .72 * v.bed, asks=("bed", "frame_z"))
