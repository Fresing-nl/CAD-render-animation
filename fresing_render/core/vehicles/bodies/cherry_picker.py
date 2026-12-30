"""Cherry picker (task 0894f; first version 0883i): the turret over the rear axles, a folded telescope that lies forward over the cab, the basket's arm folded back on top of
it, the basket on the deck behind the turret; four legs that slide out and stand on pads. ``SIZES`` = the makers' working heights and the body each needs
(tasks/0894/REF-special.md); ``shape(v)`` = where everything lies, ``stance(v)`` = how it stands: the drawing, the poses and a clip read both.

Angles (degrees): ``lift`` = the boom above the level, ``turn`` = the turret, ``arm`` = how far the basket's arm is folded open (180 = straight on), ``jib`` = the basket's
hanger against the arm. The basket stays level by itself and turns by ``basket``.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._booms import SUB, Rig, bend_line, box_line, circle, hull, math, np, rect, rounded, turn
from ._special import FRONT, plate  # noqa: F401

DECK = SUB + .16
# working height (m): the body it needs, sections of the boom, sections of the basket's arm, height of the first one, load in the basket (kg)
SIZES = {22: (4.4, 5, 1, .40, 300), 30: (5.2, 6, 1, .44, 400), 37: (5.8, 6, 1, .46, 500), 48: (6.6, 6, 2, .48, 600), 57: (7.4, 6, 3, .50, 600), 64: (8.2, 6, 3, .52, 600), 75: (9.0, 7, 3, .53, 600)}
TIP = 1.35                                                  # the boom's head, metres before the body's front wall
BASKET = (1.70, .86, 1.10)
STANCES = {  # turn, lift, out, arm, arm out, jib, basket, legs, feet
    "road": (0, 0, 0, 0, 0, 0, 0, 0, 0),
    "legs": (0, 0, 0, 0, 0, 0, 0, 1, 1),
    "work": (152, 62, .25, 205, .3, 150, 0, 1, 1),
    "over": (118, 74, .30, 236, .6, 150, 20, 1, 1),
    "far": (74, 24, .50, 190, .5, 140, 0, 1, 1),
}


def height(L) -> int:
    """The working height that goes with a body of L metres: the largest that fits on it."""
    return max((h for h, s in SIZES.items() if s[0] <= L + .011), default=22)


def stance(v):
    k = ("turn", "lift", "out", "arm", "arm_out", "jib", "basket", "legs", "feet")
    given = getattr(v, "stand", None)
    return SimpleNamespace(**dict(zip(k, given or STANCES.get(v.pose, STANCES["road"]))))


def shape(v):
    L = v.length
    m, (_l, n, na, h1, load) = height(L), SIZES[height(L)]
    g = SimpleNamespace(L=L, m=m, n=n, na=na, load=load)
    g.d = L - 1.86                                                        # the turret's axis
    g.hd = L - 1.36                                                       # the boom's hinge
    g.h1, g.w1 = h1, h1 * .78
    roof = v.cab_roof - v.frame_z if getattr(v, "cab_roof", 0) else 1.80
    g.zc = max(DECK + 1.62, roof + .055)                                   # the boom's underside
    g.zb = g.zc + h1 / 2                                                  # its middle
    g.pin = (g.hd, g.zc + h1 * .16)
    dh, dw = min(.050, .27 / (n - 1)), min(.042, .22 / (n - 1))
    g.sizes = [(g.w1 - k * dw, h1 - k * dh) for k in range(n)]
    g.out = [bend_line(w, h) for w, h in g.sizes]
    g.tip = -TIP
    ends = [g.tip + .20 + .12 * (n - 1 - k) for k in range(n)]
    g.sections = [(g.out[k], g.hd + .17 if k == 0 else g.hd - .10 - .10 * k, ends[k]) for k in range(n)]
    g.boom = g.hd - g.tip
    g.stroke = g.boom - .10 * n - .20 - .12 * n - .62
    # the basket's arm: over the boom, hinged on two pins a knuckle apart
    g.ah = .21 + .22 * (h1 - .40)
    g.aw = g.ah * .72
    g.az = g.zc + h1 + .045 + g.ah / 2
    g.p1, g.p2 = (g.tip, g.zb), (g.tip, g.az)
    g.end = L - 1.02                                                      # its far end, where the hanger is pinned
    g.arm = g.end - g.tip
    g.asec = [(box_line(g.aw - .034 * k, g.ah - .040 * k), g.tip + (.10 if k == 0 else .45 + .1 * k), g.end - .16 - .09 * (na - 1 - k)) for k in range(na)]
    g.astroke = max(0.0, g.arm - 1.35) if na > 1 else 0.0
    g.bz = DECK + .04                                                     # the basket's floor
    g.jz = g.bz + .56                                                     # the hanger's lower pin
    g.jib = g.az - g.jz
    g.legs = (.36, L - .42)
    g.reach = {22: .95, 30: 1.15, 37: 1.25}.get(m, 1.45)
    return g


def tops(v):
    """The highest point on the road, above the frame."""
    g = shape(v)
    return g.az + g.ah / 2 + .012


# ------------------------------------------------------------------------------------------------ the deck and the legs
def deck(b, v, g):
    y, L = 1.215, g.L
    wall = .042
    b.sheet("DECK", "alu", [(0, -y), (L, -y), (L, y), (0, y)], "top", DECK - .006, DECK)
    k = y - (.48 if v.deck == "chests" else .03)
    b.chequer((.04, L - .04), (-k, k), DECK, pitch=.070 + .008 * max(0, L - 5.2) + (.018 if v.deck == "chests" else 0))
    for s in (1, -1):                                                     # the edge: a folded rail with a lip, cut out where the legs come through
        cuts = [(0, g.legs[0] - .11), (g.legs[0] + .11, g.legs[1] - .11), (g.legs[1] + .11, L)]
        for a, c in cuts:
            b.beam("DECK RAIL", "body", (a, s * (y - .01), DECK - .050), (c, s * (y - .01), DECK - .050), wall, .108, .006)
    for d in (.012, L - .012):
        b.box("DECK RAIL", "body", (d - .012, d + .012), (-y, y), (DECK - .104, DECK + .004), .004)
    for d in np.arange(.55, L - .3, .62) if b.near else ():
        if min(abs(d - q) for q in g.legs) > .2:
            b.sheet("CROSS BEARER", "body", [(-y + .04, DECK - .008), (y - .04, DECK - .008), (y - .04, DECK - .05), (.62, SUB + .004), (-.62, SUB + .004), (-y + .04, DECK - .05)], "front", d - .004, d + .004)
    b.side_markers(y + .013, DECK - .052)
    b.tape(.55, L - .55, y + .0125, DECK - .088, .022)
    b.tape_rear(L + .001, .3, 1.15, DECK - .05)


def sides(b, v, g):
    """What stands on the deck's edge."""
    y, a, c = 1.20, 1.10, g.d - .58
    if v.deck == "sides":
        for s in (1, -1):
            for d0, d1 in ((a, (a + c) / 2 - .02), ((a + c) / 2 + .02, c)):
                b.sheet("DROP SIDE", "alu", rounded([(d0, DECK + .004), (d1, DECK + .004), (d1, DECK + .40), (d0, DECK + .40)], .008, 1), "side", *sorted((s * (y - .025), s * y)), .003)
                for z in (.10, .20, .30) if b.close else ():
                    b.box("DROP SIDE RIB", "alu", (d0 + .01, d1 - .01), tuple(sorted((s * (y - .001), s * (y + .005)))), (DECK + z - .012, DECK + z + .012), .002)
                for d in np.linspace(d0 + .15, d1 - .15, 3) if b.near else ():
                    b.box("SIDE HINGE", "galv", (d - .03, d + .03), tuple(sorted((s * y, s * (y + .010)))), (DECK - .02, DECK + .09), .002)
            for d in (a - .03, (a + c) / 2, c + .03):
                b.box("SIDE POST", "alu", (d - .018, d + .018), tuple(sorted((s * (y - .04), s * (y + .004)))), (DECK, DECK + .43), .004)
                if b.near:
                    b.box("SIDE LATCH", "galv", (d - .012, d + .012), tuple(sorted((s * (y + .004), s * (y + .024)))), (DECK + .30, DECK + .39), .004)
    elif v.deck == "chests":
        for s in (1, -1):
            n = max(1, round((c - a) / 1.45))
            b.box("TOOL CHEST TOP", "alu", (a - .01, c + .01), tuple(sorted((s * (y - .45), s * (y + .006)))), (DECK + .52, DECK + .54), .004)
            b.lockers("TOOL CHEST", "alu", a, c, DECK + .006, DECK + .52, y, .44, n=n, side=s, node=f"chest_{'l' if s > 0 else 'r'}", hinge="top")
    else:
        for s in (1, -1):
            pts = [(a, s * (y - .03)), (c, s * (y - .03))]
            for q in pts:
                b.pipe("DECK GUARD", "galv", [(q[0], q[1], DECK), (q[0], q[1], DECK + .09)], .016, 8)
            b.pipe("DECK GUARD", "galv", [(a, pts[0][1], DECK + .09), (c, pts[1][1], DECK + .09)], .016, 8)


def climb(b, v, g):
    """The way up: a short ladder at the left side behind the front leg, handles beside it."""
    d = .78
    for q in (-.17, .17):
        b.pipe("LADDER RAIL", "alu", [(d + q, 1.232, DECK - .02), (d + q, 1.236, DECK - .44)], .014, 8)
    for z in (-.22, -.42) if b.near else ():
        b.box("LADDER RUNG", "alu", (d - .17, d + .17), (1.218, 1.252), (DECK + z - .012, DECK + z + .012), .004)
    for q in (-.24, .24):
        b.pipe("GRAB HANDLE", "yellow_hose", [(d + q, 1.17, DECK), (d + q, 1.17, DECK + .62), (d + q, 1.02, DECK + .62), (d + q, 1.02, DECK)], .015, 8, bend=.05)


def leg_box(b, v, g):
    """The cross tubes the legs run in, one beside the other, bolted to the subframe."""
    for k, d in enumerate(g.legs):
        for s, q in ((1, -.085), (-1, .085)):
            b.box("LEG TUBE", "body", (d + q - .082, d + q + .082), (-1.0, 1.0), (.008, .218), .012)
        for s in (1, -1) if b.near else ():
            b.sheet("LEG TUBE PLATE", "body", rounded([(d - .24, -.19), (d + .24, -.19), (d + .20, .10), (d - .20, .10)], .03, 2), "side", s * .425 - .006, s * .425 + .006, .002)
            b.bolts([(d + a, s * .432, z) for a in (-.17, -.06, .06, .17) for z in (-.15, -.07)], "y", .012)
    e = stance(v)
    for k, d in enumerate(g.legs):
        for s, q in ((1, -.085), (-1, .085)):
            name = f"leg_{'front' if k == 0 else 'rear'}.{'L' if s > 0 else 'R'}"
            lamp = (f"leg_lamp_{'f' if k == 0 else 'r'}{'l' if s > 0 else 'r'}") if v.lights == "yes" else None
            b.leg(name, d + q, s, 1.118, .113, DECK + (.60 if g.m < 48 else .72), -v.frame_z, e.legs, e.feet, g.reach, post=.165, rest=.40, beam_mat="inner", tape=v.stripes == "yes", lamp=lamp)


def desk(b, v, g):
    """What the crew works the legs with, in a box at the deck's front left corner; two lashed pads for soft ground."""
    d = .34
    b.levers(d - .08, .90, DECK + .60, 5, "y")
    b.box("LEG CONTROLS", "body", (d - .20, d + .04), (.80, 1.02), (DECK, DECK + .60), .012)
    b.box("LEG CONTROLS DOOR", "alu", (d - .18, d + .02), (1.018, 1.028), (DECK + .04, DECK + .56), .010, 2)
    if b.near:
        b.box("DOOR LOCK", "black", (d + .0 - .025, d + .015), (1.027, 1.036), (DECK + .27, DECK + .33), .006)
        b.warning(d - .08, 1.028, DECK + .45, "side", .045)
    for k in range(3):                                                    # spare plates under the legs
        b.box("GROUND PLATE", "wood", (.62, 1.14), (-1.0, -.48), (DECK + .004 + k * .052, DECK + .050 + k * .052), .008)
    b.strap([(.88, -1.02, DECK + .002), (.88, -1.012, DECK + .155), (.88, -.99, DECK + .163), (.88, -.49, DECK + .163), (.88, -.468, DECK + .155), (.88, -.46, DECK + .002)], .04)


def hydraulics(b, v, g):
    """On the deck before the turret: the oil tank with its filter and level glass, the valve block of the legs, the hoses to the turret under a cover."""
    d0, d1 = 1.28, 1.74
    b.box("OIL TANK", "second", (d0, d1), (-.44, .44), (DECK + .05, DECK + .60), .035, 3)
    if not b.near:
        return
    for q in (-.36, .36):
        b.beam("TANK FOOT", "chassis", (d0 + .03, q, DECK + .025), (d1 - .03, q, DECK + .025), .05, .05, .004)
    b.lathe("OIL FILTER", "black", [(0, 0), (.075, 0), (.080, .01), (.080, .06), (.055, .08), (.055, .13), (0, .13)], (d0 + .16, .22, DECK + .595), "z", 20)
    b.lathe("FILLER CAP", "steel", [(0, 0), (.040, 0), (.040, .03), (.030, .045), (0, .045)], (d0 + .30, -.24, DECK + .595), "z", 16)
    b.box("LEVEL GLASS", "lens_glass", (d1 - .002, d1 + .010), (-.33, -.30), (DECK + .20, DECK + .46), .003)
    b.stickers(d1 + .001, .10, DECK + .44, "x", -1, "pw")
    b.box("VALVE BLOCK", "alu", (d1 + .05, d1 + .13), (-.22, .22), (DECK + .03, DECK + .20), .006)
    for k in range(5) if b.close else ():
        y = -.18 + .09 * k
        b.box("COIL", "black", (d1 + .06, d1 + .12), (y - .025, y + .025), (DECK + .20, DECK + .28), .006)
        b.hose([(d1 + .05, y, DECK + .12), (d1 + .02, y, DECK + .12), (d1 + .015, y * .9, DECK + .03), (d1 - .10, y * .9, DECK + .02)], .010)
    b.bundle([(d1 + .12, 0, DECK + .10), (d1 + .22, 0, DECK + .06), (g.d - .60, 0, DECK + .025), (g.d - .48, 0, DECK + .025)], 6, .012, ties=2)


# ------------------------------------------------------------------------------------------------ the turret and the boom
def turret(b, v, g, e):
    d, (hd, hz) = g.d, g.pin
    lo = DECK + .115
    b.slew_ring(d, DECK, .50, .11)
    with b.move("turret", (d, 0, DECK), "z", 360.0, e.turn):
        b.lathe("TURRET TABLE", "second", [(0, 0), (.52, 0), (.53, .01), (.53, .035), (.52, .045), (0, .045)], (d, 0, lo - .004), "z", 44)
        w = g.w1 / 2 + .055
        z0, r = lo + .04, .135
        o = [(d - .44, z0), (d + .36, z0), (d + .50, z0 + .30), (hd + .14, hz - .42), *[(hd + r * math.cos(t), hz + r * math.sin(t)) for t in np.radians(np.linspace(-10, 190, 12))], (hd - .17, hz - .30), (d + .02, z0 + .78), (d - .34, z0 + .42)]
        for s in (1, -1):
            b.box_beam("TURRET CHEEK", "second", o, *sorted((s * w, s * (w + .085))), web=.010, flange=.010)
            if b.near:
                b.lathe("PIN BOSS", "second", [(0, 0), (.105, 0), (.105, .018), (.09, .024), (0, .024)], (hd, s * (w + .085), hz), (0, s, 0), 24)
                b.lathe("BOOM PIN", "steel", [(0, 0), (.062, 0), (.062, .040), (.05, .046), (0, .046)], (hd, s * (w + .085), hz), (0, s, 0), 20)
                b.bolts([(hd + .083 * math.cos(t), s * (w + .110), hz + .083 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)], "y", .009)
        # the plates between the cheeks: the back that carries, the box at the foot
        b.beam("TURRET BACK", "second", (d + .40, 0, z0 + .06), (hd + .075, 0, hz - .34), 2 * w, .05, .004)
        b.box("TURRET FOOT", "second", (d - .44, d + .36), (-w, w), (z0 - .004, z0 + .020), .004)
        b.sheet("TURRET FRONT", "second", [(d - .19, z0 + .02), (d - .16, z0 + .02), (d + .08, z0 + .76), (hd - .12, hz - .36), (hd - .13, hz - .33), (d + .05, z0 + .78)], "side", -w, w)
        b.pipe("BOOM PIN", "steel", [(hd, -w - .02, hz), (hd, w + .02, hz)], .062, 18)
        # the luffing ram, pinned low at the front, to the boom's underside
        t = math.radians(e.lift)
        at = lambda x, z: (hd - (x * math.cos(t) - z * math.sin(t)), hz + x * math.sin(t) + z * math.cos(t))                 # noqa: E731
        x0 = 1.72
        q = at(x0, g.zc - .085 - hz)
        f = (d - .43, z0 + .20)                                              # its foot stands free before the cupboards, between two ears
        big = .078 + .16 * (g.h1 - .40)
        n0 = [math.hypot(hd - (x0) - f[0], g.zc - .085 - f[1])][0]
        b.cylinder((f[0], 0, f[1]), (q[0], 0, q[1]), big, .62, stroke=n0, mat="second")
        b.lugs("RAM LUG", "second", f, [(d - .55, z0 + .0), (d - .24, z0 + .0)], .095, 2.1 * big, .028)
        b.box("LUG PLATE", "second", (d - .56, d - .22), (-w, w), (z0 - .004, z0 + .024), .004)
        covers(b, v, g, z0, w)
        # hoses from the turret into the boom's tail
        a, c = at(-.02, g.zc + .10 - hz), at(.75, g.zc - .035 - hz)
        p1, p2 = at(.34, g.zc - .20 - hz), at(.18, g.zc - .33 - hz)
        b.bundle([(d + .20, 0, z0 + .14), (d + .28, 0, z0 + .55), (hd - .14 - .12 * math.sin(t), 0, hz - .56), (p2[0], 0, p2[1]), (p1[0], 0, p1[1]), (c[0], 0, c[1])], 6, .013, ties=4)
        _ = a
        if b.near:                                                         # the thick loops at the side: what goes up to the basket
            u = w + .125
            for s, k in ((1, 0), (1, .11), (-1, 0)):
                m, q = at(.95 + k, z - hz) if (z := g.zb - .02) else None, at(.45, g.zb - hz - .02)
                far = at(.62 + k, g.zc - .38 - k - hz)
                b.duct([(d + .12 - k, s * (w + .06), z0 + .52), (d + .10 - k, s * u, z0 + .74), *([(far[0], s * u, far[1])] if e.lift < 100 else []), (m[0], s * u, m[1] - .06), (m[0] + .02 * 0, s * (g.w1 / 2 + .045), m[1])], .036)
                _ = q
        with b.move("boom", (hd, 0, hz), "y", -80.0, -e.lift):
            boom(b, v, g, e)


def covers(b, v, g, z0, w):
    """The cupboards on the turret: valves on the left, the driver's emergency controls on the right; louvres, locks, a lifting eye."""
    d = g.d
    y0, y1 = w + .090, w + .33
    for s in (1, -1):
        o = rounded([(d - .20, z0 + .01), (d + .30, z0 + .01), (d + .40, z0 + .34), (d + .30, z0 + .60), (d + .06, z0 + .60), (d - .20, z0 + .36)], .045, 4 if b.close else 1)
        b.sheet("TURRET COVER", "second", o, "side", *sorted((s * y0, s * y1)), .022 if b.near else 0)
        if not b.near:
            continue
        b.sheet("COVER DOOR", "second", rounded([(d - .14, z0 + .06), (d + .24, z0 + .06), (d + .31, z0 + .32), (d + .24, z0 + .53), (d + .08, z0 + .53), (d - .14, z0 + .33)], .03, 3), "side", *sorted((s * (y1 - .001), s * (y1 + .006))), .003)
        for k in range(6) if b.close else ():
            b.beam("LOUVRE", "black", (d - .10 + k * .004, s * (y1 + .008), z0 + .12 + k * .026), (d + .08 + k * .004, s * (y1 + .008), z0 + .12 + k * .026), .006, .012, 0)
        b.box("DOOR LOCK", "black", (d + .20, d + .24), tuple(sorted((s * (y1 + .005), s * (y1 + .014)))), (z0 + .30, z0 + .36), .006)
        b.stickers(d + .02, s * (y1 + .0065), z0 + .40, "y", s, "wb")
        b.stickers(d - .02, s * (y1 + .0065), z0 + .085, "y", s, "p")
    if v.lights == "yes":
        b.work_lamp(d + .47, w + .22, z0 + .50, "turret_lamp", (1, 0, -.35), size=.09)
    b.push_buttons(d + .36, -(w + .21), z0 + .47, "-x", 2, 3, "yellow_hose", .034)


def boom(b, v, g, e):
    z = g.zb
    w, h = g.sizes[0]
    # the tail: doubled sides with the hinge, the closed end
    for s in (1, -1):
        o = hull([(g.hd, g.pin[1])], .115, [(g.hd + .17, g.zc + h * .92), (g.hd - .95, g.zc + h * .88), (g.hd - 1.30, g.zc + h * .55), (g.hd - .95, g.zc + h * .30)])
        b.sheet("BOOM DOUBLER", "body", o, "side", *sorted((s * (w / 2 - .001), s * (w / 2 + .012))), .003)
        b.lathe("HINGE BUSH", "steel", [(.055, 0), (.095, 0), (.095, .036), (.055, .036)], (g.hd, s * (w / 2 + .010), g.pin[1]), (0, s, 0), 22)
    b.box("BOOM TAIL", "body", (g.hd + .165, g.hd + .177), (-w / 2 + .012, w / 2 - .012), (g.zc + h * .30, g.zc + h - .012), .003)
    b.lugs("RAM LUG", "body", (g.hd - 1.72, g.zc - .085), [(g.hd - 1.42, g.zc + .012), (g.hd - 2.02, g.zc + .012)], .075, .17, .018)
    b.box("LUG PLATE", "body", (g.hd - 2.10, g.hd - 1.34), (-w * .30, w * .30), (g.zc - .010, g.zc + .012), .004)
    # what lies along the outside: the chain with its hoses, clips, the angle gauge
    a0 = g.sections[0][2] + .15
    if v.hoses == "chain":
        b.energy_chain(a0, g.hd - 1.35, w / 2 + .058, z - h * .16 - .03)
    else:
        for k in range(3):
            b.pipe("BOOM PIPE", "steel", [(a0, w / 2 + .022, z - h * .16 - .05 + k * .034), (g.hd - 1.35, w / 2 + .022, z - h * .16 - .05 + k * .034)], .010, 8)
        for d in np.arange(a0 + .2, g.hd - 1.4, .75) if b.near else ():
            b.box("PIPE CLAMP", "black", (d - .02, d + .02), (w / 2, w / 2 + .036), (z - h * .16 - .07, z - h * .16 + .038), .004)
    if b.close:
        b.dial((g.hd - .55, -(w / 2 + .034), z + .03), (0, -1, 0), .055, .15)
    mats = ("body", "inner") if v.inner == "paint" else ("body", {"grey": "panel_grey", "white": "plate_white", "black": "gloss"}.get(v.inner, "body"))
    if v.inner == "body":
        mats = ("body",)
    b.telescope("boom", g.sections, z, 0.0, g.stroke, e.out, -1, mats, "BOOM", tip=lambda: head(b, v, g, e, mats[-1]), marks=True)


def knuckle(b, name, mat, p, q, r, gap, t=.022):
    """Two plates from pin to pin with webs between them."""
    o = hull([p, q], r)
    for s in (1, -1):
        b.sheet(name, mat, o, "side", *sorted((s * gap / 2, s * (gap / 2 + t))), .003)


def turner(b, at, r, wide, mat="black"):
    """A turning gear round a pin: a fat barrel with bolted covers at both ends."""
    b.lathe("ARM GEAR", mat, [(0, -wide / 2), (r * .86, -wide / 2), (r, -wide / 2 + .014), (r, wide / 2 - .014), (r * .86, wide / 2), (0, wide / 2)], at, "y", 26)
    for s in (1, -1):
        b.bolts([(at[0] + r * .66 * math.cos(t), at[1] + s * wide / 2, at[2] + r * .66 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)], "y", .010)


def head(b, v, g, e, mat):
    """The boom's head with the first pin, the knuckle on it, the arm on the second pin."""
    w, h = g.sizes[-1]
    d1 = g.sections[-1][2]
    r = .085
    fork = w / 2 + .012
    for s in (1, -1):
        b.sheet("BOOM HEAD", "body", hull([g.p1], r + .012, [(d1 + .26, g.zb + h * .42), (d1 + .26, g.zb - h * .30)]), "side", *sorted((s * (fork - .013), s * (fork + .012))), .003)
    b.box("BOOM HEAD PLATE", "body", (d1 - .012, d1 + .004), (-w / 2, w / 2), (g.zb - h / 2, g.zb + h / 2), .003)
    gap = 2 * fork + .030
    turner(b, (g.p1[0], 0, g.p1[1]), r, gap + .056, "black")
    half = e.arm / 2
    z1, z2 = g.p1[1], g.p2[1]
    with b.move("knuckle", (g.p1[0], 0, z1), "y", 120.0, half):
        knuckle(b, "KNUCKLE", "body", g.p1, g.p2, r + .016, gap)
        b.box("KNUCKLE WEB", "body", (g.tip - .092, g.tip - .080), (-gap / 2, gap / 2), (z1 + .03, z2 - .03), .003)
        turner(b, (g.p2[0], 0, z2), r * .9, gap + .056, "black")
        if b.near:
            for s in (1, -1):
                b.duct([(g.tip + .16, s * (gap / 2 + .06), z1 + .02), (g.tip - .03, s * (gap / 2 + .075), z1 + .01), (g.tip - .115, s * (gap / 2 + .075), (z1 + z2) / 2), (g.tip - .02, s * (gap / 2 + .075), z2 + .01), (g.tip + .20, s * (gap / 2 + .05), z2 + .02)] if e.arm == 0 else
                       [(g.tip - .02, s * (gap / 2 + .075), z1 + .02), (g.tip - .115, s * (gap / 2 + .075), (z1 + z2) / 2), (g.tip - .02, s * (gap / 2 + .075), z2 - .01)], .026)
        with b.move("arm", (g.p2[0], 0, z2), "y", 120.0, half):
            arm(b, v, g, e, gap)


def arm(b, v, g, e, gap):
    o, a0, a1 = g.asec[0]
    z = g.az
    for s in (1, -1):
        b.sheet("ARM HEAD", "body", hull([g.p2], .088, [(a0 + .55, z + g.ah * .36), (a0 + .55, z - g.ah * .36)]), "side", *sorted((s * (g.aw / 2 - .001), s * (g.aw / 2 + .012))), .003)
    for k in range(2) if b.near else ():
        b.pipe("BOOM PIPE", "steel", [(a0 + .3, -g.aw / 2 - .014, z - .03 + k * .03), (a1 - .1, -g.aw / 2 - .014, z - .03 + k * .03)], .008, 6)
    for d in np.arange(a0 + .7, a1 - .2, .9) if b.close else ():
        b.box("PIPE CLAMP", "black", (d - .015, d + .015), (-g.aw / 2 - .026, -g.aw / 2), (z - .045, z + .015), .003)
    b.telescope("arm", g.asec, z, 0.0, g.astroke / max(1, g.na - 1), e.arm_out, 1, ("body", "inner" if v.inner == "paint" else "body"), "BASKET ARM", tip=lambda: hanger(b, v, g, e))


def hanger(b, v, g, e):
    """The hanger between arm and basket, the ram that turns it, the basket that stays level."""
    z, d = g.az, g.end
    o, _a, a1 = g.asec[-1]
    w = np.abs(np.asarray(o)).max(0)[0] * 2
    for s in (1, -1):
        b.sheet("ARM FORK", "body", hull([(d, z)], .066, [(a1 - .10, z + .062), (a1 - .10, z - .062)]), "side", *sorted((s * (w / 2 - .002), s * (w / 2 + .012))), .002)
    turner(b, (d, 0, z), .062, w + .10, "black")
    jw = w - .020
    with b.move("hanger", (d, 0, z), "y", 170.0, e.jib):
        b.beam("BASKET HANGER", "body", (d, 0, z - .03), (d, 0, g.jz + .03), jw, .115, .008)
        for q in (z, g.jz):
            b.lathe("HANGER EYE", "body", [(0, -jw / 2), (.064, -jw / 2), (.064, jw / 2), (0, jw / 2)], (d, 0, q), "y", 22)
        if b.near:
            b.bundle([(d - .064, 0, z - .10), (d - .070, 0, (z + g.jz) / 2), (d - .066, 0, g.jz + .12)], 3, .009, ties=3)
        t = -e.lift + e.arm + e.jib
        with b.move("basket_level", (d, 0, g.jz), "y", 180.0, -t):
            mount(b, v, g, e, jw)


def mount(b, v, g, e, jw):
    """The basket's own turning gear on its bracket, the weighing cell, the basket."""
    d, z = g.end, g.jz
    turner(b, (d, 0, z), .058, jw + .10, "black")
    for s in (1, -1):
        b.sheet("BASKET BRACKET", "body", hull([(d, z)], .060, [(d + .105, z + .055), (d + .105, z - .16), (d + .02, z - .16)]), "side", *sorted((s * (jw / 2 + .008), s * (jw / 2 + .020))), .002)
    p = d + .105
    b.lathe("BASKET POST", "steel", [(0, -.17), (.048, -.17), (.048, .06), (0, .06)], (p, 0, z), "z", 18)
    with b.move("basket", (p, 0, 0), "z", 200.0, e.basket):
        b.lathe("BASKET GEAR", "black", [(0, -.15), (.072, -.15), (.076, -.14), (.076, -.03), (.072, -.02), (0, -.02)], (p, 0, z), "z", 22)
        b.box("BASKET BEAM", "body", (p + .045, p + .085), (-.36, .36), (z - .16, z - .02), .006)
        basket(b, v, g, p + .085)


# ------------------------------------------------------------------------------------------------ the basket
def basket(b, v, g, d):
    """Its front edge at d, the floor at ``g.bz``: a floor of chequer plate, bent tubes, toe boards, the desk with its two joysticks, the gate at the back."""
    W, D, H = BASKET
    z = g.bz
    a, c = d, d + D
    tub = v.basket == "glass"
    if v.basket == "wide":
        W = 2.30
    y = W / 2
    b.box("BASKET FRAME", "body", (a, c), (-y, y), (z - .05, z - .006), .008)
    b.box("BASKET FLOOR", "alu", (a + .008, c - .008), (-y + .008, y - .008), (z - .006, z), 0)
    b.chequer((a + .03, c - .03), (-y + .03, y - .03), z, pitch=.05)
    n = 4 if b.close else 2
    ring = lambda k, r=.07: rounded([(a + k, -y + k), (c - k, -y + k), (c - k, y - k), (a + k, y - k)], r, n)                       # noqa: E731
    if tub:                                                                # a tub of glass fibre: nothing live gets through
        b.sheet("BASKET TUB", "body", ring(0, .10), "top", z, z + H, .004, holes=[ring(.012, .09)] if b.near else ())
        b.pipe("BASKET LIP", "black", [(p[0], p[1], z + H) for p in ring(.006, .10)], .018, 8, closed=True)
        b.box("BASKET STEP", "black", (c, c + .035), (-.18, .18), (z + .42, z + .46), .008)
    else:
        for zz, r in ((z + H, .021), (z + .74, .014), (z + .42, .014)):
            b.pipe("BASKET RAIL", "alu", [(p[0], p[1], zz) for p in ring(.022, .075)], r, 9 if b.close else 5, closed=True)
        b.sheet("TOE BOARD", "alu", ring(.0, .08), "top", z, z + .15, 0, holes=[ring(.004, .078)] if b.near else ())
        posts = [(a + .022, s * (y - .10)) for s in (1, -1)] + [(c - .022, s * (y - .10)) for s in (1, -1)] + [(c - .022, .33), (c - .022, -.33), (a + .022, .25), (a + .022, -.25)] + [(d + D / 2, s * (y - .022)) for s in (1, -1)]
        for p in posts:
            b.pipe("BASKET POST", "alu", [(*p, z - .01), (*p, z + H)], .016, 8 if b.close else 4)
        if v.basket == "wide":                                             # the side parts, one in the other, slide out
            for s in (1, -1):
                with b.move("basket_side." + ("L" if s > 0 else "R"), (0, 0, 0), "slide", (0, s * .75, 0), 1.0 if v.pose not in ("road", "legs") else 0.0):
                    k = .055
                    b.box("BASKET FLOOR", "alu", (a + k, c - k), tuple(sorted((s * (y - .80), s * (y + .012)))), (z + .004, z + .012), 0)
                    for zz, r in ((z + H - .05, .018), (z + .70, .013), (z + .38, .013)):
                        b.pipe("BASKET RAIL", "alu", [(a + k, s * (y - .80), zz), (a + k, s * (y + .012), zz), (c - k, s * (y + .012), zz), (c - k, s * (y - .80), zz)], r, 8 if b.close else 5, bend=.07 if b.close else 0)
                    for q in ((a + k, y - .10), (c - k, y - .10), (d + D / 2, y + .012), (a + k, y - .72), (c - k, y - .72)):
                        b.pipe("BASKET POST", "alu", [(q[0], s * q[1], z + .01), (q[0], s * q[1], z + H - .05)], .014, 8 if b.close else 4)
                    b.box("TOE BOARD", "alu", (a + k, c - k), tuple(sorted((s * (y + .010), s * (y + .014)))), (z + .01, z + .15), 0)
    if v.stripes == "yes" and not tub:
        for s in (1, -1):
            b.stripes("side", (a + .10, c - .10), (z + .02, z + .13), s * (y + .001 + (.016 if v.basket == "wide" else 0)), step=.10 if b.close else .25, lean=s, out=s)
        b.stripes("front", (-y + .10, y - .10), (z + .02, z + .13), c + .001, step=.10 if b.close else .25, lean=1, out=1)
    # the gate, its latch and sign; corner buffers
    if b.near and not tub:                                                # a swing gate in the back rail: a frame, its hinges, a sheet at its foot, a step under it
        x = c + .004
        b.pipe("BASKET GATE", "alu", [(x, -.29, z + .17), (x, -.29, z + H - .02), (x, .29, z + H - .02), (x, .29, z + .17), (x, -.29, z + .17)], .017, 9, bend=.05)
        b.pipe("BASKET GATE", "alu", [(x, -.29, z + .60), (x, .29, z + .60)], .013, 8)
        b.box("GATE SHEET", "alu", (x - .004, x + .003), (-.275, .275), (z + .185, z + .585), 0)
        b.stickers(x + .003, -.17, z + .44, "x", -1, "wbpl")
        for q in (z + .24, z + H - .12):
            b.pipe("GATE HINGE", "galv", [(x + .006, .315, q - .045), (x + .006, .315, q + .045)], .014, 10)
        b.box("BASKET STEP", "alu", (c, c + .11), (-.26, .26), (z - .075, z - .050), .004)
    if b.near:
        for s in (1, -1):
            b.box("GATE LATCH", "black", (c - .045, c + .006), (s * .30 - .03, s * .30 + .03), (z + .70, z + .78), .008) if not tub else None
            for q in (a + .02, c - .02):
                b.pipe("BASKET BUFFER", "rubber", [(q, s * (y - .02), z - .045), (q, s * (y - .02), z + .09)], .036, 12)
        for q in (-.55, .55):
            b.box("HARNESS EYE", "yellow_hose", (a + .012, a + .042), (q - .022, q + .022), (z + .715, z + .775), .006)
    # the desk: hood, face, joysticks, screen, stop button
    b.box("BASKET DESK", "black", (a + .035, a + .20), (-.27, .27), (z + .80, z + H - .035), .020, 2)
    b.sheet("DESK HOOD", "black", [(a + .02, z + H - .035), (a + .235, z + H - .055), (a + .235, z + H - .035), (a + .05, z + H + .115), (a + .02, z + H + .115)], "side", -.285, -.272)
    b.sheet("DESK HOOD", "black", [(a + .02, z + H - .035), (a + .235, z + H - .055), (a + .235, z + H - .035), (a + .05, z + H + .115), (a + .02, z + H + .115)], "side", .272, .285)
    b.box("DESK HOOD", "black", (a + .012, a + .024), (-.285, .285), (z + H - .035, z + H + .12), .003)
    if b.near:
        for s in (1, -1):
            b.lathe("JOYSTICK BOOT", "rubber", [(0, .035), (.012, .035), (.030, .004), (.034, 0), (0, 0)], (a + .135, s * .17, z + H - .035), "z", 14)
            b.pipe("JOYSTICK", "black", [(a + .135, s * .17, z + H - .01), (a + .135, s * .17, z + H + .055)], .007, 8)
            b.lathe("JOYSTICK KNOB", "black", [(0, .10), (.013, .098), (.019, .085), (.019, .06), (.010, .045), (0, .045)], (a + .135, s * .17, z + H - .012), "z", 14)
        b.box("DESK SCREEN", "glass", (a + .10, a + .17), (-.05, .05), (z + H - .036, z + H - .032), .004)
        b.lathe("STOP BUTTON", "red_hose", [(0, .03), (.017, .028), (.021, .020), (.010, .014), (.010, 0), (0, 0)], (a + .185, .085, z + H - .036), "z", 16)
        for k in range(4) if b.close else ():
            b.lathe("BUTTON", ("mark_green", "plate_white", "mark_blue", "yellow_hose")[k], [(0, .008), (.009, .007), (.010, 0), (0, 0)], (a + .185, -.10 + k * .028, z + H - .036), "z", 10)
    if v.lights == "yes":
        b.work_lamp(a + .045, y - .22, z + H + .03, "basket_lamp", (-1, 0, -.1), size=.08)


def rest(b, v, g):
    """The stand behind the cab the boom lies in, with its rubber cradle; a stop for the basket's hanger."""
    d, w = .20, g.sizes[0][0]
    top = g.zc - .02
    for s in (1, -1):
        b.beam("BOOM REST", "second", (d, s * .46, DECK), (d, s * (w / 2 + .03), top - .14), .13, .13, .012)
        b.box("REST FOOT", "second", (d - .13, d + .13), (s * .46 - .13, s * .46 + .13), (DECK, DECK + .018), .003)
        b.bolts([(d + a, s * .46 + c, DECK + .018) for a in (-.10, .10) for c in (-.10, .10)], "z", .012)
        for q in (-1, 1) if b.near else ():
            b.sheet("REST GUSSET", "second", [(s * (.46 + q * .060), DECK + .018), (s * (.46 + q * .125), DECK + .018), (s * (.45 + q * .060), DECK + .16)], "front", d - .008, d + .008)
    b.beam("BOOM REST", "second", (d + .75, 0, DECK), (d + .05, 0, top - .22), .08, .08, .008)
    b.box("REST FOOT", "second", (d + .64, d + .86), (-.10, .10), (DECK, DECK + .016), .003)
    if b.near:
        b.beam("BOOM REST", "second", (d, -.40, DECK + .50), (d, .40, DECK + .50), .09, .09, .008)
    k = w / 2
    b.sheet("REST CRADLE", "second", [(-k - .10, top - .20), (k + .10, top - .20), (k + .10, top + .12), (k + .075, top + .12), (k * .46 + .05, top - .02), (-k * .46 - .05, top - .02), (-k - .075, top + .12), (-k - .10, top + .12)], "front", d - .05, d + .05, .004)
    b.sheet("REST PAD", "rubber", [(-k * .46 - .05, top - .021), (k * .46 + .05, top - .021), (k * .46 + .03, top + .018), (-k * .46 - .03, top + .018)], "front", d - .06, d + .06, .004)


def make(v):
    b, g, e = Rig(v), shape(v), stance(v)
    b.keep = ("BOOM", "BOOM INNER", "BASKET ARM", "BASKET ARM INNER", "BASKET HANGER", "RAM BARREL", "RAM ROD", "TURRET CHEEK", "TURRET COVER", "TURRET BACK", "KNUCKLE", "RAM LUG", "ARM FORK", "ARM HEAD", "BOOM HEAD", "LEG POST", "LEG BEAM", "LEG PAD", "BASKET RAIL", "BASKET POST", "BASKET FRAME", "BASKET FLOOR",
              "BASKET TUB", "BASKET DESK", "BOOM REST", "BOOM COLLAR", "BOOM INNER COLLAR", "DROP SIDE", "TOOL CHEST TOP", "SLEW RING", "TOE BOARD") if v.near else ()
    b.subframe()
    deck(b, v, g)
    sides(b, v, g)
    climb(b, v, g)
    leg_box(b, v, g)
    rest(b, v, g)
    desk(b, v, g)
    hydraulics(b, v, g)
    turret(b, v, g, e)
    if v.lights == "yes":
        b.beacon(.10, -1.02, DECK, "body_beacon", both=False)
    # ---- the far shape
    if v.level == "light":
        b.out = far(b.out)
    b.boxes = [((g.L, 2.43, .22), (-g.L / 2, 0, DECK - .11))]
    if e.lift == 0 and e.turn == 0:
        b.boxes += [((g.L - g.d + .41, 1.1, 1.4), (-(g.L + g.d - .49) / 2, 0, DECK + .75)), ((g.hd + TIP, .34, .62), (-(g.hd - TIP) / 2, 0, g.zb + .12))]            # turret and basket in one
    if e.lift == 0 and e.turn == 0:                                        # the user's own logo: on the boom, above its hoses
        x0, x1 = -(g.hd - 1.40), -.10
        b.logo = [(s, (x0 + x1) / 2, g.zc + g.h1 * .71, .7 * (x1 - x0), g.h1 * .56, g.w1 / 2 - .002) for s in (1, -1)]
    m = b.done(1)
    inner = {}
    for p in m.parts:                                                      # each group in a colour of its own, when one is chosen
        if p.mat in ("second", "inner"):
            p.zone = {"second": 6, "inner": 5}[p.mat]
            p.mat = "body"
        elif p.mat == "body" and (p.name.startswith(("BOOM", "BASKET ARM", "ARM HEAD", "ARM FORK", "KNUCKLE", "BASKET HANGER", "HANGER EYE")) and not p.name.startswith("BOOM REST")):
            p.zone = 4
    _ = inner
    return m


def far(parts):
    """Far away: only what one sees of it from fifty metres."""
    keep = ("DECK", "BOOM", "BOOM INNER", "BASKET ARM", "BASKET HANGER", "TURRET", "TURRET CHEEK", "TURRET COVER", "BASKET", "LEG POST", "LEG BEAM", "RAM BARREL", "RAM ROD", "BASKET FRAME", "TOOL CHEST TOP", "DROP SIDE", "KNUCKLE", "TURRET TABLE", "LEG PAD", "BASKET TUB", "TOE BOARD", "BASKET DESK", "BOOM REST", "LEG ROD")
    return [p for p in parts if p.lamp or p.name in keep]


def letters(v):
    """A name stands on the boom's first section, behind the cab, clear of the chain."""
    g = shape(v)
    if stance(v).lift or stance(v).turn:
        return []
    return [["side", -(g.hd - 1.40), -.62, g.zc + g.h1 * .47, g.zc + g.h1 * .97, 0.0]]


def check(v, lay):
    if lay is not None and lay.frame_z + tops(v) > 4.0:
        return ((f"With this cab the boom lies {lay.frame_z + tops(v):.2f} m high: take a lower cab", ("cab", "body_length")),)
    return ()


def _ready(key, label, cab, body, frame=None, inner=None, turret=None, **more):
    p = {"scheme": "cab", "c1": cab, "c2": body, "vessel": more.pop("boom", body), "second": inner or body, "works": turret or body}
    return Ready(key, label, {**p, **({"frame": frame} if frame else {})}, more)


READY = (
    _ready("white_grey", "White, inner boom grey", "RAL 9016", "RAL 9016", "RAL 7021", "RAL 7035"),
    _ready("yellow", "Yellow, inner boom white", "RAL 1021", "RAL 1021", "RAL 7021", "RAL 9016"),
    _ready("red_white", "Red cab, white boom, red turret", "RAL 3020", "RAL 9016", "RAL 7021", "RAL 9016", "RAL 3020"),
    _ready("orange", "Orange, grey turret", "RAL 2011", "RAL 2011", "RAL 7021", "RAL 7035", "RAL 7016"),
    _ready("blue_white", "Blue cab, white boom, blue inner boom", "RAL 5010", "RAL 9016", "RAL 7021", "RAL 5010"),
    _ready("green_yellow", "Green, yellow boom", "RAL 6018", "RAL 6018", "RAL 7021", "RAL 1023", boom="RAL 1023"),
    _ready("black_white", "Black turret, white boom", "RAL 9016", "RAL 9005", "RAL 9005", "RAL 9016", "RAL 9005", boom="RAL 9016"),
    _ready("grey_red", "Grey, red boom", "RAL 7016", "RAL 7016", "RAL 7021", "RAL 7035", boom="RAL 3020"),
)

O = Option
MODULE = Body("cherry_picker", "Cherry picker", make, weight=1, version=2, length=(4.4, 9.0, .05, 5.8), high=tops, width=lambda v: 2.50, gives=("closed", "lifts_people"), least=lambda v: .6,
              fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("legs", "Legs out, boom down", 0), O("work", "Boom up over the rear", 0), O("over", "Up and over", 0), O("far", "Far out to the side", 0))),
                      Field("basket", "Basket", (O("fixed", "1.70 m wide", 6), O("wide", "Widens to 3.80 m", 4), O("glass", "Glass fibre tub, for power lines", 1))),
                      Field("deck", "On the deck", (O("sides", "Drop sides", 5), O("chests", "Tool chests", 4), O("plain", "Low rail", 3))),
                      Field("inner", "Inner boom", (O("paint", "In its own colour", 6), O("grey", "Grey", 3), O("white", "White", 2), O("black", "Black", 1))),
                      Field("hoses", "Hoses along the boom", (O("chain", "In a chain", 6), O("pipes", "Steel pipes", 4))),
                      Field("stripes", "Red and white stripes", (O("yes", "Yes", 8), O("no", "No", 2))),
                      Field("lights", "Lamps", (O("yes", "Beacon, leg and work lamps", 8), O("no", "None", 1)))),
              usual={"rear": ("lamps", "underrun"), "left": ("side_locker",), "right": ("side_locker",)}, check=check, mass=lambda v: 3.0 + .72 * v.bed, asks=("bed", "frame_z", "cab_roof"), letters=letters, ready=READY,
              painted={"vessel": "Boom", "second": "Inner boom and leg beams", "works": "Turret"})

_USED = (circle, rect, turn)
