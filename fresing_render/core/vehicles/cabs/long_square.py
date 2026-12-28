"""Type 2: long distance with a square front, 10 to 20 years old (task 0883c). Measured on a Volvo FH of 2015 and a Scania R (tasks/0883/REF-cabs.md); its face – wide bars
across the whole front, a dark band over them, oblong lamps in a row over a dark bumper – is ours. x forward from the front axle, z up from the road, metres.
Built as ``long_round.py`` is: read that first. The sizes – day, sleeper, high – are other rows for the back wall and the roof."""
from __future__ import annotations

import functools
import numpy as np

from .. import cab_kit
from ..cab_kit import Body, Cab, CabSize, CabType, arc, behind_hatch, cross, doorways, front_arch, front_line, front_slot, intake_bellows, less, pressing, side_slot, sym
from ..kit import Door, FRONT, SIDE, TOP, cutter, rbox, rect, revolve, rounded
from ..truck_frame import Cab as Module, Mount, Seam
from ..wheels import fender_liner

# the front in the middle, piece by piece (z, x)
BUMPER = [(.30, 1.345), (.35, 1.385), (.45, 1.408), (.62, 1.410), (.70, 1.402), (.91, 1.392)]
HATCH = [(.935, 1.398), (1.05, 1.404), (1.35, 1.402), (1.6, 1.392), (1.74, 1.380), (1.85, 1.360)]
CORE = [(.24, 1.04), (1.0, 1.08), (1.10, 1.20), (1.16, 1.255), (1.5, 1.268), (1.76, 1.274), (1.83, 1.288), (1.88, 1.304), (1.92, 1.308), (1.95, 1.302), (2.3, 1.272), (2.66, 1.240)]
SIZES = {                                                                          # (the back wall, the front over the screen, the roof, the header's upper edge)
    "day": (-.61, [(2.74, 1.226), (2.84, 1.185), (2.96, 1.08)], [(-.9, 2.95), (-.2, 2.965), (.3, 2.962), (.7, 2.942), (.92, 2.908), (1.06, 2.868), (1.2, 2.80)], 2.79),
    "sleeper": (-.87, [(2.86, 1.216), (3.02, 1.170), (3.14, 1.10), (3.3, .98)], [(-.9, 3.300), (-.1, 3.315), (.3, 3.298), (.70, 3.240), (.90, 3.185), (1.04, 3.125), (1.2, 3.03)], 2.98),
    "high": (-.87, [(2.86, 1.218), (3.05, 1.190), (3.24, 1.130), (3.38, 1.04), (3.5, .94)], [(-.9, 3.525), (-.1, 3.535), (.3, 3.515), (.70, 3.445), (.92, 3.380), (1.04, 3.325), (1.2, 3.21)], 3.17),
}
SLOT = sym(rounded([(0, .968), (.690, .968), (.735, 1.000), (.842, 1.560), (.820, 1.592), (0, 1.592)], [0, .02, .03, .03, .02, 0], 4))      # the field of the grille, wider above
BARS, RODS = (1.030, 1.215, 1.400), (1.120, 1.152, 1.305, 1.337, 1.490, 1.522)      # three broad bars, two slim ones over each; all of them arched
ARCHED = .032
BAND = sym(rounded([(0, 1.632), (.852, 1.632), (.872, 1.70), (.868, 1.835), (0, 1.835)], [0, .02, .02, .03, 0], 4))
GRIP = rounded([(.150, 1.752), (.800, 1.742), (.822, 1.768), (.818, 1.800), (.185, 1.806)], [.012, .012, .010, .012, .012], 4)
MOUTH = sym(rounded([(0, .698), (.565, .698), (.595, .730), (.595, .888), (0, .888)], [0, .015, .015, .02, 0], 4))
LAMP = rounded([(.640, .688), (1.120, .688), (1.186, .700), (1.186, .872), (1.120, .884), (.640, .884)], [.02, .02, .02, .02, .02, .02], 4)
SLIT = sym(rounded([(0, .565), (.400, .565), (.440, .625), (0, .625)], [0, .015, .015, 0], 4))
FOG = rounded([(.800, .452), (1.085, .452), (1.105, .566), (.800, .566)], .025, 5)
AZ, UNDER, ARCH = .500, 1.105, .67


@functools.lru_cache(8)                                          # (asked for at every layout of a truck)
def body(size) -> Body:
    rear, over, roof, _top = SIZES[size]
    return Body(
        front=CORE + over, roof=roof,
        half=[(-.9, 1.208), (-.4, 1.214), (.2, 1.214), (.7, 1.208), (1.0, 1.200), (1.2, 1.194), (1.6, 1.185)],
        tuck=[(.24, .985), (.5, 1.0), (1.5, 1.0), (1.9, .992), (2.3, .980), (2.7, .966), (3.1, .950), (3.6, .925)],
        bow=[(.24, .024), (1.9, .030), (2.3, .034), (3.1, .040)],
        corner=[(.24, .15), (1.8, .16), (2.0, .15), (2.75, .14), (3.5, .15)],
        back=[(1.1, rear), (2.0, rear + .012), (2.9, rear + .045), (3.5, rear + .085)], rt=.11, rb=.028, crown=.035,
        rows=(1.80, 1.83, 1.86, 1.89, 1.92, 1.95, 1.98))


def hatch_piece(B):
    return B.piece(.935, 1.850, 1.060, HATCH, wide=.004, rt=.016, rl=.012)


def bumper_piece(B):
    return B.piece(.30, .905, .98, BUMPER, wide=.008, rt=.012, rl=.040, rows=(.40, .66), corner=.02)


def make(size="sleeper", level="close", split=False, open_doors=(), mirrors="glass", free=9.0):
    c = Cab(level)
    c.pivot = (1.225, 0.0, 1.030)
    c.swing = bool(split or open_doors)
    B, long = body(size), size != "day"
    top = SIZES[size][3]
    # two straight lines pressed into the sides: under the windows and over the arch
    height, scores = pressing(lines=[([(B.rear + .05, 1.795), (1.10, 1.775)], .016, .030, .18)])
    s = c.shell(B, height=height, scores=scores, keep=.66, tol=.0011)
    s.under = UNDER
    over = [(ARCH - .02, .20), (ARCH - .02, .50)] + arc(-.02, .50, ARCH, 4, 116, 30) + [(-.36, UNDER), (-1.5, UNDER)]
    s.arch(over, trim=0)
    s.room("UNDERSIDE", cutter(rect(.55, .1, 1.8, .905, 0), SIDE, -1.7, 1.7))
    s.room("FRAME ROOM", cutter(rect(-.62, .1, .62, UNDER, .03, 3), FRONT, -1.2, 1.30))          # room for rails and engine
    front(c, B)
    # ---- the screen, upright and nearly flat, and the windows: the door's sill steps down at the front
    screen = sym(rounded([(0, 1.936), (.80, 1.940), (1.055, 1.950), (1.090, 1.962), (1.058, 2.662), (0, 2.662)], [0, .4, .2, .030, .035, 0], 6))
    s.pane("WINDSCREEN", screen, "front", .036, lift=-.010)
    glass = rounded([(.055, 2.020), (.50, 2.020), (.640, 1.900), (.985, 1.885), (.995, 2.05), (.952, 2.42), (.915, 2.535), (.78, 2.605), (.055, 2.618)], [.05, .10, .08, .05, .3, .2, .09, .15, .05], 6)
    s.pane("DOOR GLASS", glass, "side", .032, lift=-.014)
    if long:
        s.pane("QUARTER WINDOW", rounded([(-.075, 2.020), (-.075, 2.618), (-.40, 2.615), (-.565, 2.14), (-.50, 2.020)], [.045, .05, .12, .14, .08], 6), "side", .030, lift=-.012)
    arch_ = cross(np.array(over + [(-1.5, -1), (ARCH - .02, -1)]))
    big = lambda q: max(arch_.offset(q).to_polygons(), key=len)
    door = less(rounded([(0, 1.0), (0, 2.700), (.74, 2.682), (.945, 2.590), (1.005, 2.45), (1.052, 1.98), (1.062, 1.6), (1.062, .912), (.5, .912)], [0, .035, .20, .09, .15, .4, .3, .03, 0], 6), big(.050))
    s.handle(.175, 1.565, rise=0)
    low = less(rounded([(.03, 1.0), (.03, 1.200), (1.040, 1.150), (1.040, .917), (.5, .917)], [0, .04, .04, .03, 0], 5), big(.051))
    s.over("DOOR TRIM", s.s2(low), "black", lift=.012, r=.006, depth=.012)
    c.door(s, door, (1.045, 1.200), degrees=74)
    if long:                                                                           # the locker under the bunk: its flap, one from each side
        flap = rounded(rect(-.80, 1.300, -.10, 1.640, 0), .03)
        s.sunk("FLAP CATCH", rounded(rect(-.51, 1.572, -.39, 1.608, 0), .014, 4), "side", .022, "gloss", "dark", gap=.002, r=.003, hole=False)
        s.panel("LOCKER FLAP", flap, "side", gap=.008, r=.005, depth=.028, lift=.003)
    else:
        slot = rounded(rect(-.42, 1.98, -.16, 2.46, 0), .03, 4)
        s.sunk("SIDE LOUVRE", slot, "side", .040, "black", "black", hole=False, r=.005)
        for z in np.arange(2.015, 2.44, .060):
            s.strip("LOUVRE BLADE", "black", [(-.41, z), (-.17, z)], [(-.036, .030), (-.030, .034), (-.001, .004), (-.004, -.002)], "side")
    # ---- black round the screen
    if size == "high":                                                                 # the high roof: a name board over the screen between two lamps
        s.sunk("NAME BOARD", sym(rounded([(0, 2.885), (.66, 2.885), (.685, top - .040), (0, top - .025)], [0, .025, .025, 0], 4)), "front", .024, "gloss", "smoke", deep=B.nose - .985, hole=False, r=.005)
        s.sunk("ROOF LAMP POCKET", rounded([(.76, 2.895), (.96, 2.895), (.95, top - .055), (.78, top - .050)], .02, 4), "pair", .050, "gloss", "dark", deep=B.nose - .955, hole=False, r=.004)
        lamps = []                                                                     # two round ones over each other, as the ones in the bumper
        for y, z in ((.856, 2.955), (.860, 3.056)) if c.near else ():
            x = float(B.front_at(y, z)) - .034
            lamps += [revolve("ROOF LAMP", "reflector", [(0, -.030), (.032, -.018), (.044, .008), (.039, .010), (0, -.016)], 18 if c.close else 12, "x").moved(t=(x, y, z)),
                      revolve("ROOF LAMP GLASS", "clear", [(.041, .008), (.026, .015), (0, .018)], 18 if c.close else 12, "x").moved(t=(x, y, z))]
        c.pair(lamps)
    s.panel("HEADER", sym([(0, 2.668), (1.5, 2.668), (1.5, top), (0, top + .010)]), mat="gloss" if size == "high" else "body", deep=B.nose - .985, r=.006, lift=.008, depth=.03)
    s.panel("PILLAR TRIM", rect(.9, 1.960, 1.5, 2.664, 0), "pair", "black", B.nose - 1.060, r=.004, lift=.004)
    s.panel("COWL", sym([(0, 1.70), (1.5, 1.70), (1.5, 1.956), (1.09, 1.956), (0, 1.930)]), mat="black", deep=B.nose - 1.085, r=.004)
    s.room("ENGINE ROOM", s.f(sym([(0, .1), (1.5, .1), (1.5, 1.120), (0, 1.120)]), B.nose - 1.060))      # tilted, nothing of the cab goes through the bumper
    s.panel("FRONT WALL", sym([(0, .1), (1.5, .1), (1.5, 1.70), (0, 1.70)]), mat="dark", deep=B.nose - 1.085, r=.002)
    c.back_fields(s, UNDER + .36, 2.732 - .10)
    s.cut("ROOF", cutter(rect(-1.5, 2.732, .983, 4.6, 0), SIDE, -1.7, 1.7), "body", gap=.008, r=.006, depth=.026, lift=.004)
    s.panel("SILL", rect(.30, .3, 1.045, .919, 0), "side", "black", r=.002, gap=.002)     # under the door, from the arch to the corner
    s.rest()
    s.strip("COWL LIP", "black", [(y, 1.934 + .014 * (abs(y) / 1.05) ** 3) for y in np.linspace(-1.02, 1.02, 21)], [(0, -.030), (.016, -.026), (.020, -.012), (.006, -.004), (0, -.004)])
    s.wipers(1.964, (.80, -.10), .72, .070)
    # ---- on the sides
    s.flare([p for p in over[2:-1] if p[1] > .85], w=.080, out=.034, to=max(-.62, B.rear + .06))
    s.rear_arch(-.02, .50, ARCH, 129, 178)
    front_arch(c, -.02, .50, ARCH - .028, 14, 52, y=1.135)                                                 # before the wheel, down to the steps
    s.strip("ROOF GUTTER", "black", [(max(B.rear + .10, -.72), 2.722), (.2, 2.716), (.70, 2.700), (.88, 2.640)], [(0, -.010), (.018, -.008), (.022, .004), (.014, .008), (0, .004)], "side")
    s.marker(-.55, 1.180)
    if mirrors == "camera":
        c.camera_wing(s, .90, 2.66)
    else:                                                                               # an upright box with rounded shoulders on two short arms, a small wide one over it
        c.mirrors([((1.075, 1.390, 2.165), .52, .235, .165, 12, "black", ((-.47, .47),)), ((1.085, 1.385, 2.545), .20, .235, .150, 12, "black", ((-.44, .44),))],
                  [([(1.00, 1.15, 2.600), (1.06, 1.25, 2.620), (1.09, 1.36, 2.600), (1.09, 1.385, 2.56)], .018), ([(1.045, 1.18, 1.895), (1.08, 1.27, 1.885), (1.09, 1.36, 1.905), (1.09, 1.385, 1.95)], .018)],
                  [((.12, .08, .11), (.99, 1.160, 2.595)), ((.13, .07, .10), (1.03, 1.185, 1.895)), ((.08, .10, .06), (1.085, 1.388, 2.435))])
    c.front_mirror(s, -.94, 2.70)
    # ---- over the screen, on the roof, behind
    c.visor(s, 2.752, 1.08, reach=.15, drop=.135, sag=.008, off=.060, feet=(.24, .68, .92) if c.close else (), mat="body")
    for p in c.out:                                                                    # its feet go with it when another visor stands there
        if p.name == "VISOR FOOT":
            p.name = "SUN VISOR FOOT"
            p.V[:, 2] -= .022                                                          # under its skin, not through it
    s.roof_marker(.76 if size == "day" else .74, .90)
    c.hatch(s, {"day": .24, "sleeper": .47, "high": .10}[size])
    c.antenna(s, .60, .94)
    if size == "sleeper":
        c.roof_deflector(s, (.12, -.74), 3.88, 1.00)
        c.out[:] = [p for p in c.out if p.name != "ROOF DEFLECTOR EDGE"]                # its ends stood out as a spike
        if not c.away:
            for x in (-.64, -.28):
                c.pair([rbox("DEFLECTOR FOOT", "chassis", (.10, .06, .012), (x, .62, float(B.roof_at(x, .62)) + .002), .003, 1)])
    if long and (d := min(.42, free - .17)) > .15:
        c.deflectors(s, UNDER - .03, B.top - .12, d)
    c.back_wall(s, tunnel=(.48, .28), intake=(-.92, 1.9, B.top - .12, .20, .34))
    intake_bellows(c, B.rear - .105, -.92, 1.16, 1.905)
    if long:
        c.suspension(s, zf=1.02, x0=B.rear + .135, front=.88)
    else:                                                                               # the cab ends just behind the wheel
        c.suspension(s, zf=1.02, x0=B.rear - .10, front=.88, y=.495, wall=B.rear)
    c.inside(s, 1.42, 1.76, .92, seats=(.22 if long else .16, .62), wheel=.70, bunk=long, curtain=long, low=1.78, split_z=1.86, seat_z=1.30, upper=size == "high", shelf=None if size == "day" else 2.76, up=.14)
    doorways(c, s, [(door, ("door_fl", "door_fr"), (.40, 1.66), (.62, 1.36))], 1.42, tread=1.17)
    behind_hatch(c, s, (1.22, 1.66), .80)
    liner(c)
    c.usual_mounts(s, bumper=.40, grille=None, over=2.72)
    P, N = front_line(c.shells[1].S, [(0, 1.72)])
    c.mount("grille", P[0], N[0])
    return c.done(s, UNDER, open_doors, logo=[(k, .50, 1.665, .56, .16, None) for k in (1, -1)], pivot=c.pivot, tilt=60.0, hatch=((1.300, 0.0, 1.855), 100.0, ("HATCH", "GRILLE", "BADGE")),
                  travel={"up": (-.020, .045), "nod": 1.0, "lean": 1.0})


# a bar of the grille: broad and flat, its upper edge folded back, a groove under it (out, up)
BAR = [(-.070, -.030), (-.012, -.036), (.002, -.030), (.006, -.022), (.003, .020), (-.008, .034), (-.030, .040), (-.070, .040)]


def front(c, B):
    """Below the screen: the hatch with its bars, the band and the painted corners on the cab; on the frame the row of lamps, the dark bumper under it, the steps."""
    P = hatch_piece(B)
    h = c.shell(P)
    # the corners: a painted cheek that stands out, a deep slot in it that blows the side windows clean
    slot = rounded([(1.020, 1.010), (1.062, 1.010), (1.082, 1.560), (1.050, 1.560)], [.015, .015, .012, .012], 4)
    h.sunk("CORNER SLOT", slot, "pair", .050, "black", "dark", (-.7, -.7, 0), P.nose - 1.075, hole=False, r=.006, lift=.022)
    h.panel("CORNER PANEL", rounded([(.884, .5), (1.5, .5), (1.5, 2.2), (.905, 2.2), (.884, 1.62)], [0, 0, 0, 0, .10], 5), "pair", deep=P.nose - 1.0605, gap=.008, r=.010, depth=.045, lift=.022)
    h.sunk("HATCH GRIP", GRIP, "pair", .040, "black", "dark", (-1, 0, -.2), P.nose - 1.08, hole=False, r=.008, lift=-.012)
    h.panel("HATCH BAND", BAND, mat="black", deep=P.nose - 1.05, gap=.006, r=.006, depth=.03, lift=-.008)
    h.sunk("GRILLE", SLOT, "front", .085, "black", "dark", r=.008, gap=.003)
    h.panel("HATCH", sym([(0, .5), (1.5, .5), (1.5, 2.2), (0, 2.2)]), deep=P.nose - 1.0605, gap=0, r=.004, depth=.05)
    h.mesh("GRILLE MESH", "gloss", SLOT, .048, (.052, .030), .008, 0, thick=.010)
    h.across("GRILLE BAR", "body", SLOT, BARS, BAR, -.004, n=21, short=.006, bend=ARCHED)
    h.across("GRILLE ROD", "alu", SLOT, RODS, [(-.034, -.005), (-.006, -.0065), (.001, 0), (-.006, .0065), (-.034, .005)], .012, n=21, short=.004, bend=ARCHED)
    h.upright("GRILLE STAY", "black", SLOT, (-.40, .40), [(-.050, -.012), (-.028, -.010), (-.028, .010), (-.050, .012)], .010)
    h.frame("GRILLE FRAME", "black", SLOT, [(-.040, -.004), (.000, -.004), (.006, .002), (.002, .010), (-.040, .012)])
    h.badge(1.725, .118)
    h.seal("CORNER SEAL", .850, .975, .040, 1.10)
    # ---- the bumper: over it the row of the lamps with a low grille between them, under it dark plastic that stands out, in three
    Q = bumper_piece(B)
    b = c.shell(Q, fixed=True)
    top_ = cutter([(0.8, -1.16), *((float(Q.front_at(y, Q.top - .06)), y) for y in np.linspace(-1.16, 1.16, 41)), (0.8, 1.16)], TOP, Q.top - .05, Q.top + .30)
    b.room("TILTING ROOM", lambda off=0.0: top_(off - .045))                            # the cab's hinge arms go up through the bumper's top
    b.headlamp("HEAD LAMP", LAMP, depth=.125, tilt=0, lift=-.004, way=(-1, -.25, 0), bezel="bezel", floor="chrome",
               modules=[("main.L", "main", .738, .786, .070, False, .080), ("dipped.L", "dipped", .902, .786, .070, True, .075), ("turn_front.L", "indicator", 1.068, .786, .058, False, .072)],
               lines=[("position.L", "front_position", [(.852, .708), (.902, .708), (.952, .708)], .007, .030)],
               fins=[([(.820, .70), (.820, .786), (.820, .872)], .08, .008), ([(.985, .70), (.985, .786), (.985, .872)], .08, .010)])
    b.sunk("INTAKE", MOUTH, "front", .125, "black", "dark")
    b.sunk("FOG LAMP POCKET", FOG, "pair", .075, "black", "black", way=(-1, -.1, 0), lift=.018)
    b.sunk("LOWER SLOT", SLIT, "front", .090, "black", "dark", lift=.012)
    b.sunk("PLATE RECESS", rounded(rect(-.285, .398, .285, .532, 0), .015, 4), "front", .010, "black", "black", hole=False, r=.004, lift=.012)
    b.panel("BUMPER CORNER", rounded([(.700, .1), (1.5, .1), (1.5, .672), (.700, .672)], [0, 0, 0, .01], 4), "pair", "black", deep=Q.nose - .905, gap=.008, r=.010, depth=.045, lift=.018)
    b.panel("BUMPER", sym([(0, .1), (.92, .1), (.92, .672), (0, .672)]), mat="black", deep=Q.nose - 1.05, r=.010, depth=.05, lift=.012)
    b.panel("BUMPER LAMP PANEL", sym([(0, .5), (1.5, .5), (1.5, 1.4), (0, 1.4)]), deep=Q.nose - 1.055, r=.005, depth=.05, gap=.008)
    b.backing(.060)
    b.mesh("INTAKE MESH", "black", MOUTH, .070, (.052, .030), .008, 0)
    b.across("INTAKE BAR", "body", MOUTH, (.790,), [(q, .95 * v) for q, v in BAR], -.002, n=17, short=.006)
    b.across("INTAKE ROD", "alu", MOUTH, (.722, .862), [(-.034, -.005), (-.006, -.0065), (.001, 0), (-.006, .0065), (-.034, .005)], .008, n=17, short=.004)
    b.frame("INTAKE FRAME", "black", MOUTH, [(-.050, -.004), (.000, -.004), (.006, .002), (.002, .010), (-.050, .012)])
    b.radiator(MOUTH, .120, .885)
    b.across("LOWER SLOT BLADE", "black", SLIT, (.594,), [(-.050, -.007), (.004, -.008), (.010, 0), (.004, .008), (-.050, .007)], -.004)
    fog = []
    for y, z in ((.875, .509), (1.000, .509)):
        x = float(Q.front_at(y, z)) - .012
        fog += [revolve("FOG LAMP", "reflector", [(0, -.045), (.032, -.030), (.042, .002), (.037, .004), (0, -.025)], 18, "x").moved(t=(x, y, z)), revolve("FOG LAMP RIM", "gloss", [(.037, .004), (.045, .002), (.045, -.030), (.037, -.030)], 18, "x").moved(t=(x + .008, y, z)),
                revolve("FOG LAMP GLASS", "lens_glass", [(0, .010), (.024, .007), (.037, -.002), (.037, -.008)], 18, "x").moved(t=(x + .004, y, z))]
    c.pair(fog, (), True)
    b.plate(.465, out=.010)
    # ---- the steps: a box on the frame, two treads in it, the third is the cab's sill
    T = B.piece(.32, .872, .60, [(z, 1.24) for z in (.3, .9)], wide=.012, rt=.016, rl=.03)
    t = c.shell(T, fixed=True)
    t.steps(rounded([(.735, .400), (1.020, .400), (1.020, .845), (.700, .845)], [.03, .03, .03, .02], 4), (.440, .668), mat="black")
    t.cut("STEP HOUSING", t.s2(rect(.655, .1, 1.040, 1.0, 0)), "black", r=.010, depth=.04)


def liner(c):
    """The wheel house: a dark shell over the wheel and the rubber flap behind it."""
    for k in (1, -1):
        f = fender_liner(-.02, .50, ARCH - .015, .72, 1.14, -4, 184, 30 if c.near else 10)
        c.fixed.append(f if k > 0 else f.mirrored())
        c.fixed.append(rbox("MUD FLAP", "black", (.012, .40, .40), (-ARCH - .02, k * 1.0, .42), .004, 1))


CAB = CabType("long_square", "Long distance, square front", (CabSize("sleeper", "Sleeper"), CabSize("day", "Day cab"), CabSize("high", "High roof")), make, "RAL 3020", 1.02, AZ, .507)


# --------------------------------------------------------------------------------------------- in the frame of a truck (tasks/0883/TRUCK-API.md)
FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def seam(v):
    B, size = body(v.cab_size), v.cab_size
    on = lambda at: float(B.roof_at(at)) - .012                                                                      # noqa: E731
    mounts = {"roof_front": Mount((.42, 0.0, on(.42)), half=.80, deep=.10), "roof_rear": Mount((B.rear + .37, 0.0, on(B.rear + .37)), half=1.0, deep=.24),
              "screen": Mount((1.26, 0.0, 2.74), FORE, 1.05, .09), "bumper": Mount((1.43, 0.0, .60), FORE, 1.05, .30), "grille": Mount((1.41, 0.0, 1.28), FORE, 1.05, .28),
              "door": Mount((-.55 if size != "day" else -.30, 1.218, 1.75), LEFT, .18, .50), "back": Mount((B.rear, 0.0, 1.8), (-1.0, 0.0, 0.0), 1.0, .6)}
    if size == "sleeper":                                                              # its own roof deflector stands there
        del mounts["roof_rear"]
    return Seam(back=B.rear, roof=3.90 if size == "sleeper" else B.top + .05, front=1.44, width=2.50, frame=1.02, side=-.95, behind=.21, middle=.10, mounts=mounts)      # (the intake stands beside y = .75)


def _slots():
    B = body("sleeper")
    P, Q, wrap = hatch_piece(B), bumper_piece(B), (0, .4, .8, 1.0, 1.06, 1.10, 1.14, 1.165, 1.185, 1.200, 1.212)
    kw = dict(tags=("truck", "old", "square"))
    return (
        front_slot(Q, "bumper", [(-1.212, .30), (1.212, .30), (1.212, .905), (-1.212, .905)], wrap, back=1.050, drawn=("BUMPER", "LOWER SLOT", "PLATE RECESS", "NUMBER PLATE"), on="frame", room=(.12, .20), tags=(*kw["tags"], "wrap")),
        front_slot(Q, "intake", MOUTH, drawn=("INTAKE", "COOLER"), on="frame", inside="bumper", room=(.20, .05), **kw),
        front_slot(Q, "headlamps", LAMP, drawn=("HEAD LAMP", "DAY LIGHT", "INDICATOR"), pair=True, on="frame", inside="bumper", form="oblong", room=(.18, .05), **kw),
        front_slot(Q, "foglamps", FOG, drawn=("FOG LAMP",), pair=True, on="frame", inside="bumper", room=(.14, .05), **kw),
        front_slot(P, "hatch", [(-.880, .935), (.880, .935), (.880, 1.62), (.900, 1.850), (-.900, 1.850), (-.880, 1.62)], drawn=("HATCH", "BADGE"), room=(.12, .06), **kw),
        front_slot(P, "grille", SLOT, drawn=("GRILLE",), inside="hatch", room=(.20, .05), **kw),
        front_slot(B, "visor", [(-1.06, 2.670), (1.06, 2.670), (1.06, 2.850), (-1.06, 2.850)], drawn=("SUN VISOR",), open=False, room=(.10, .30), bare=True, out=.008, **kw),
        side_slot(B, "mirrors", 1.020, 2.250, (-.10, -.46, .42, .42), drawn=("MIRROR",), pair=True, on="door_fl", open=False, room=(.12, .42), **kw),
        side_slot(B, "markers", -.550, 1.180, (-.07, -.025, .07, .025), drawn=("SIDE MARKER",), pair=True, open=False, room=(.03, .05), **kw))


MODULE = Module("long_square", "Long distance, square front", lambda v: cab_kit.as_module("long_square", v, free=v.free), version=2, moves=("HATCH", "GRILLE", "BADGE"), asks=("doors", "free"), seam=seam, sizes=("sleeper", "day", "high"),
                tyre=(.46, .55), gives=("side_fairings", "air_intake"), tonnes=.30, colour="RAL 3020", often=3, waist=lambda v: 1.17, slots=_slots(), hinges={"door_fl": Door((1.045, 1.200, 0), "z", -74)}, about="Long-distance truck of 10 to 20 years ago", offered=True,
                usual={"axles": "4x2", "body": "tractor", "tyre": "315/70R22.5", "rim": "steel", "left": ("battery", ["tank", {"style": "drum"}]), "right": ("battery", ["tank", {"style": "alu"}])})
