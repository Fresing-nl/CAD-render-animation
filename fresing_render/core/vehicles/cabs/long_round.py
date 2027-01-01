"""Long distance, round nose (task 0883b). Our own face on the proportions of today's long-haul cabs with the longer nose the EU allows since 2020.

Every number below is read from makers' drawings and stands with its source and our difference in ``tasks/0883/REF-cabs.md``. The sizes – sleeper,
high, extra high – are other rows for the roof and the header over the screen; screen, doors, lamps and steps are the same parts.
"""
from __future__ import annotations

import functools
import numpy as np

from .. import cab_kit
from ..cab_kit import Body, Cab, CabSize, CabType, arc, band, cross, less, pressing, shield, sym
from ..kit import FRONT, SIDE, TOP, Door, cutter, rbox, rect, revolve, rounded
from ..slots import Slot, about, corners
from ..truck_frame import Cab as Module, Mount, Seam
from ..wheels import fender_liner

# the front in the middle, piece by piece (z, x): the bumper; the hatch, whose lower edge overhangs it; what stands behind the hatch
BUMPER = [(.24, 1.50), (.30, 1.565), (.42, 1.60), (.55, 1.605), (.80, 1.59), (1.0, 1.566), (1.10, 1.548)]
HATCH = [(1.13, 1.600), (1.20, 1.574), (1.3, 1.541), (1.5, 1.534), (1.7, 1.524), (1.9, 1.507), (2.0, 1.489), (2.08, 1.470)]
CORE = [(.24, 1.26), (1.0, 1.28), (1.08, 1.40), (1.12, 1.44), (1.5, 1.455), (1.88, 1.462), (2.05, 1.446), (2.10, 1.436), (2.135, 1.418), (2.165, 1.385), (2.20, 1.336), (2.24, 1.320), (2.5, 1.287), (2.8, 1.243), (3.03, 1.203)]
ROOFS = {                                                    # (the front over the screen, the roof, the header's upper edge)
    "sleeper": ([(3.15, 1.175), (3.30, 1.13), (3.5, 1.05)], [(-.9, 3.355), (.0, 3.365), (.5, 3.345), (.85, 3.295), (1.05, 3.235), (1.2, 3.17)], 3.165),
    "high": ([(3.2, 1.17), (3.4, 1.105), (3.7, .98)], [(-.9, 3.685), (-.1, 3.69), (.2, 3.67), (.5, 3.605), (.75, 3.515), (.95, 3.42), (1.06, 3.355), (1.2, 3.25)], 3.33),
    "extra_high": ([(3.2, 1.17), (3.4, 1.105), (3.7, .98)], [(-.9, 3.855), (-.2, 3.86), (.1, 3.845), (.35, 3.785), (.55, 3.70), (.75, 3.60), (.95, 3.48), (1.06, 3.40), (1.2, 3.28)], 3.38),
}
SLOT = sym(rounded([(0, 1.300), (.70, 1.305), (.905, 1.350), (.935, 1.590), (.90, 1.622), (0, 1.618)], [0, .2, .05, .04, .04, 0], 6))
PLATE = sym(rounded([(0, 1.418), (.845, 1.423), (.872, 1.560), (.855, 1.588), (0, 1.585)], [0, .02, .03, .02, 0], 5))
SLIT = sym(rounded([(0, 1.325), (.58, 1.330), (.655, 1.388), (0, 1.386)], [0, .02, .015, 0], 4))
MOUTH = sym(rounded([(0, .585), (.60, .585), (.715, .660), (.800, 1.020), (.780, 1.052), (0, 1.058)], [0, .06, .10, .06, .03, 0], 6))
LAMP = rounded([(.880, .735), (1.04, .700), (1.170, .755), (1.192, 1.030), (1.150, 1.050), (.880, .970)], [.05, .12, .06, .04, .05, .05], 6)
FOG = rounded([(.80, .425), (1.12, .445), (1.160, .600), (.875, .612)], [.03, .04, .04, .05], 5)
AZ, UNDER, ARCH = .496, 1.105, .67
FOLDS = [([(-.86, 1.775), (0, 1.56), (1.12, 1.285)], .022, .035, .30), ([(-.86, 2.425), (0, 2.215), (1.12, 1.94)], .016, .035, .26)]


@functools.lru_cache(8)                                          # (asked for at every layout of a truck)
def body(size) -> Body:
    over, roof, _top = ROOFS[size]
    return Body(
        front=CORE + over, roof=roof,
        half=[(-.9, 1.216), (-.4, 1.222), (.2, 1.222), (.7, 1.212), (1.0, 1.198), (1.2, 1.188), (1.6, 1.175)],
        tuck=[(.24, .985), (.5, 1.0), (1.3, 1.0), (1.9, .992), (2.3, .978), (3.0, .958), (3.4, .942), (3.9, .915)],
        bow=[(.24, .045), (1.9, .048), (2.3, .054), (3.1, .052), (3.6, .06)],
        corner=[(.24, .26), (.8, .30), (1.9, .30), (2.1, .26), (2.25, .20), (3.03, .19), (3.5, .19)],
        back=[(1.1, -.845), (2.0, -.825), (3.08, -.79), (3.86, -.74)], rt=.14, rb=.032, crown=.045,
        rows=(2.04, 2.085, 2.12, 2.145, 2.17, 2.195, 2.22, 2.25))


def make(size="sleeper", level="close", split=False, open_doors=(), mirrors="glass", free=9.0):
    c = Cab(level)
    c.pivot = (1.395, 0.0, 1.0)
    c.swing = bool(split or open_doors)
    B = body(size)
    height, scores = pressing(lines=FOLDS)
    s = c.shell(B, height=height, scores=scores, keep=.62, tol=.0011)
    s.under, top = UNDER, ROOFS[size][2]
    over = [(ARCH - .02, .20), (ARCH - .02, .50)] + arc(-.02, .50, ARCH, 4, 116, 30) + [(-.36, UNDER), (-1.5, UNDER)]
    s.arch(over, trim=0)
    s.room("UNDERSIDE", cutter(rect(.55, .1, 1.8, .772, 0), SIDE, -1.7, 1.7))
    s.room("FRAME ROOM", cutter(rect(-.62, .1, .62, UNDER, .03, 3), FRONT, -1.2, 1.30))          # room for rails and engine
    front(c, B)
    # ---- the screen, set in its black surround
    screen = sym(rounded([(0, 2.232), (.72, 2.238), (1.06, 2.262), (1.148, 2.275), (1.112, 2.985), (0, 2.985)], [0, .4, .3, .035, .05, 0], 6))
    s.pane("WINDSCREEN", screen, "front", .040, lift=-.010)
    # ---- windows and the door: the panes lie deeper than the frame round them
    glass = rounded([(.055, 2.332), (.60, 2.225), (1.052, 2.085), (1.060, 2.28), (.990, 2.68), (.925, 2.80), (.70, 2.895), (.055, 2.925)], [.05, .5, .05, .3, .2, .15, .3, .06], 6)
    s.pane("DOOR GLASS", glass, "side", .032, lift=-.014)
    quarter = rounded([(-.060, 2.345), (-.060, 2.95), (-.42, 2.94), (-.685, 2.555), (-.62, 2.485)], [.035, .05, .10, .07, .06], 6)
    s.pane("QUARTER WINDOW", quarter, "side", .030, lift=-.012)
    flare = cross(np.array(over + [(-1.5, -1), (ARCH - .02, -1)])).offset(.050)
    door = less(rounded([(0, 1.0), (0, 3.015), (.70, 2.985), (.945, 2.88), (1.022, 2.70), (1.090, 2.27), (1.108, 1.9), (1.105, .775), (.5, .775)], [0, .035, .25, .12, .2, .4, .3, .03, 0], 6), max(flare.to_polygons(), key=len))
    s.handle(.185, 1.735, rise=-.022)
    low = less(rounded([(.03, 1.0), (.03, 1.330), (1.075, 1.112), (1.075, .80), (.5, .80)], [0, .05, .05, .04, 0], 5), max(cross(np.array(over + [(-1.5, -1), (ARCH - .02, -1)])).offset(.105).to_polygons(), key=len))
    s.over("DOOR TRIM", s.s2(low), "body", lift=.013, r=.006, depth=.012)
    c.door(s, door, (1.09, 1.20))
    flap = rounded([(-.795, 1.275), (-.34, 1.245), (-.09, 1.29), (-.09, 1.455), (-.795, 1.455)], .025)
    s.sunk("FLAP CATCH", rounded(rect(-.50, 1.392, -.38, 1.428, 0), .014, 4), "side", .022, "gloss", "dark", gap=.002, r=.003, hole=False)
    s.panel("LOCKER FLAP", flap, "side", gap=.008, r=.005, depth=.028, lift=.003)
    # ---- black round the screen: the band over it, the pillars, the shelf the wipers stand on
    if size != "sleeper":                                                              # the high roofs: a lit name board between two lamps in the band
        board = sym(rounded([(0, 3.075), (.70, 3.075), (.76, top - .045), (0, top - .015)], [0, .03, .03, 0], 4))
        s.sunk("NAME BOARD", board, "front", .030, "gloss", "smoke", deep=B.nose - .985, hole=False, r=.005)
        s.sunk("ROOF LAMP POCKET", rounded([(.83, 3.085), (1.00, 3.085), (.99, top - .06), (.85, top - .05)], .02, 4), "pair", .055, "gloss", "dark", deep=B.nose - .955, hole=False, r=.004)
        for k in (1, -1):
            s.strip("ROOF LAMP", "chrome", [(k * .915, 3.10), (k * .915, top - .075)], [(-.036, -.008), (-.014, -.006), (-.014, .006), (-.036, .008)])
    head = sym(rounded([(0, 2.99), (1.5, 2.99), (1.5, top), (.9, top + .025), (0, top + .04)], [0, 0, 0, .3, 0], 6))
    s.panel("HEADER", head, mat="gloss", deep=B.nose - .985, r=.007, lift=.010, depth=.03)
    s.panel("PILLAR TRIM", rect(.9, 2.272, 1.5, 2.986, 0), "pair", "gloss", B.nose - 1.085, r=.004, lift=.004)
    s.panel("COWL", sym([(0, 1.80), (1.5, 1.80), (1.5, 2.268), (1.148, 2.268), (0, 2.225)]), mat="gloss", deep=B.nose - 1.115, r=.004)
    s.room("ENGINE ROOM", s.f(sym([(0, .1), (1.5, .1), (1.5, 1.205), (0, 1.205)]), B.nose - 1.115))      # tilted, nothing of the cab goes through the bumper
    s.panel("FRONT WALL", sym([(0, .1), (1.5, .1), (1.5, 1.80), (0, 1.80)]), mat="dark", deep=B.nose - 1.115, r=.002)
    # ---- the roof: a cap of its own over the sides, a gutter under its edge
    c.back_fields(s, UNDER + .40, 3.052 - .10)
    s.cut("ROOF", cutter(rect(-1.5, 3.052, .983, 4.6, 0), SIDE, -1.7, 1.7), "body", gap=.008, r=.006, depth=.026, lift=.004)
    s.rest()
    s.badge(2.022, .150)
    s.strip("COWL LIP", "black", [(y, 2.232 + .026 * (abs(y) / 1.06) ** 3) for y in np.linspace(-1.04, 1.04, 21)], [(0, -.034), (.016, -.030), (.020, -.014), (.006, -.004), (0, -.004)])
    s.wipers(2.262, (.86, -.06), .74, .075)
    # ---- on the sides
    s.flare([p for p in over[2:-1] if p[1] > .79])
    s.rear_arch(-.02, .50, ARCH, 129, 178)
    s.strip("BELT STRIP", "rubber", [(x, float(np.interp(x, (.06, .58, 1.03), (2.306, 2.218, 2.083)))) for x in np.linspace(.09, 1.02, 9)], [(-.012, -.009), (.008, -.007), (.010, .004), (-.012, .007)], "side")
    s.strip("ROOF GUTTER", "body", [(-.70, 3.042), (-.2, 3.036), (.3, 3.026), (.72, 3.000), (.90, 2.945)], [(0, -.010), (.016, -.008), (.020, .004), (.012, .008), (0, .004)], "side")
    s.marker(-.60, 1.165)
    if mirrors == "camera":
        c.camera_wing(s, .92, 2.985)
    else:
        c.mirrors([((1.115, 1.385, 2.615), .43, .235, .17, 14, "gloss", ((-.46, .46),)), ((1.115, 1.385, 2.270), .22, .235, .16, 14, "gloss", ((-.44, .44),))],
                  [([(1.03, 1.14, 2.875), (1.10, 1.24, 2.885), (1.135, 1.33, 2.86), (1.135, 1.38, 2.80)], .017), ([(1.075, 1.17, 2.075), (1.12, 1.27, 2.085), (1.135, 1.34, 2.12), (1.135, 1.38, 2.18)], .017)],
                  [((.12, .08, .10), (1.02, 1.160, 2.87)), ((.13, .07, .08), (1.06, 1.195, 2.075)), ((.09, .10, .05), (1.13, 1.385, 2.392))])
    c.front_mirror(s, -.98, 3.03)
    # ---- over the screen, on the roof, behind
    c.visor(s, 3.075, 1.10, reach=.17, drop=.10, sag=.02, off=.055, feet=(.22, .68, 1.02))
    s.roof_marker(.62 if size == "sleeper" else .80, .92)                               # (R48: within 400 mm of the vehicle's side, so one pair)
    c.hatch(s, .12 if size != "sleeper" else .40)
    c.antenna(s, .70, .98), c.antenna(s, .65, -.98, .16)
    if size == "sleeper":
        c.roof_deflector(s, (.10, -.74), 3.90, 1.02)
    if (long := min(.46, free - .17)) > .15:                                            # as long as there is room before the body or the crane
        c.deflectors(s, UNDER - .03, B.top - .10, long)
    c.back_wall(s, tunnel=(.48, .30), intake=(-.93, 2.0, B.top - .12, .20, .34))
    c.suspension(s)
    c.inside(s, 1.62, 2.02, .92, seats=(.24, .64), wheel=.70, bunk=True, curtain=True, low=2.02, split_z=2.12, seat_z=1.50, upper=size != "sleeper", shelf=3.05, up=.10)
    liner(c)
    c.usual_mounts(s, bumper=.50, grille=1.25, over=3.08)
    return c.done(s, UNDER, open_doors, logo=[(k, .50, 1.95, .60, .22, None) for k in (1, -1)], pivot=c.pivot, tilt=60.0, hatch=((1.44, 0.0, 2.09), 100.0, ("HATCH", "GRILLE", "CORNER VANE", "VANE STAY")),
                  travel={"up": (-.020, .050), "nod": 1.0, "lean": 1.0})


def front(c, B):
    """Below the screen: pieces that stand in front of and behind each other. The hatch and the corner vanes go with the cab; the bumper in three pieces, its lip and
    the steps are bolted to the frame."""
    # ---- the hatch, a block of its own before the front wall; the tray in it, the pressed plate in the tray, the slit under it, the cooler behind both
    P = B.piece(1.13, 2.045, 1.118, HATCH, wide=.004, rt=.014, rl=.016, rows=(2.02,))
    dish, edge = shield(1.526, .36, 1.05, 2.12, .013, P.nose, ends=(1.350, 2.028), to=.905)
    h = c.shell(P, height=dish, scores=edge)
    h.over("CORNER VANE", h.f2(rounded([(1.012, 1.215), (1.5, 1.215), (1.5, 1.950), (1.052, 1.950)], [.03, 0, 0, .05], 5), P.nose - 1.120), "body", lift=.028, r=.005, depth=.040)
    h.sunk("VANE CHANNEL", rounded([(.976, 1.240), (1.5, 1.240), (1.5, 1.925), (1.014, 1.925)], [.04, 0, 0, .04], 5), "pair", .040, "dark", "dark", (-.8, -.6, 0), P.nose - 1.05, hole=False, r=.005)
    h.sunk("GRILLE", SLOT, "front", .072, "body", "dark", shrink=.955, r=.008, hole=False)
    h.panel("HATCH", sym(rounded([(0, 1.0), (1.5, 1.0), (1.5, 2.2), (1.02, 2.2), (.99, 2.020), (.56, 1.900), (0, 1.895)], [0, 0, 0, 0, .05, .20, 0], 6)), deep=P.nose - 1.1185, gap=0, r=.004, depth=.05)
    h.mesh("GRILLE MESH", "gloss", PLATE, .044, (.046, .038), .009, .45, thick=.010)
    h.frame("GRILLE FRAME", "gloss", PLATE, [(-.076, -.004), (-.026, -.004), (-.020, .002), (-.026, .012), (-.076, .012)])
    h.mesh("GRILLE SLIT", "black", SLIT, .056, (.044, .024), .007, 0, thick=.012)
    h.frame("GRILLE EDGE", "chrome", SLIT, [(-.076, -.003), (-.032, -.003), (-.027, .003), (-.032, .010), (-.076, .010)])
    h.seal("HATCH SEAL", 1.040, 1.175, .085, 1.215)
    # ---- the bumper: a middle and two corners that stand out from it, each with its edges turned in
    Q = B.piece(.245, 1.094, .98, BUMPER, wide=.004, rt=.018, rl=.045, rows=(.35,))
    b = c.shell(Q, fixed=True)
    top = cutter([(0.9, -1.16), *((float(Q.front_at(y, Q.top - .06)), y) for y in np.linspace(-1.16, 1.16, 41)), (0.9, 1.16)], TOP, Q.top - .06, Q.top + .30)
    b.room("TILTING ROOM", lambda off=0.0: top(off - .045))                              # the cab's hinge arms go up through the bumper's top
    b.headlamp("HEAD LAMP", LAMP, depth=.120, tilt=.03, lift=.004, way=(-1, -.6, 0), bezel="chassis", floor="dark",
               modules=[("dipped.L", "dipped", .942, .840, .056, True, .080), ("main.L", "main", 1.078, .848, .056, True, .095)],
               lines=[("drl.L", "daytime", [(.910, .968), (.985, .995), (1.060, 1.020), (1.125, 1.040), (1.155, 1.036), (1.165, 1.00)], .015, .020),
                      ("turn_front.L", "indicator", [(.905, .755), (.975, .742), (1.045, .738), (1.105, .752), (1.148, .785), (1.162, .86), (1.166, .945)], .010, .024),
                      ("position.L", "front_position", [(.900, .925), (.96, .942), (1.03, .962)], .007, .026)],
               fins=[([(1.008, .76), (1.010, .85), (1.014, .945)], .09, .010), ([(1.136, .78), (1.138, .88), (1.140, 1.00)], .09, .010),
                     ([(.895, .905), (1.0, .925), (1.13, .950)], .08, .009), ([(.895, .785), (1.0, .778), (1.12, .80)], .07, .007)])
    b.sunk("INTAKE", MOUTH, "front", .135, "black", "dark")
    b.sunk("FOG LAMP POCKET", FOG, "pair", .085, "gloss", "gloss", way=(-1, -.2, 0), lift=.016)
    b.panel("LOWER LIP", [(-1.5, .1), (1.5, .1), (1.5, .355), (-1.5, .355)], mat="black", deep=Q.nose - .70, gap=.012, r=.010, depth=.05, lift=-.028)
    corner = rounded([(.838, .20), (1.5, .20), (1.5, 1.3), (.838, 1.3), (.838, .700), (.775, .600), (.755, .365)], [0, 0, 0, 0, .06, .06, .02], 5)
    b.panel("BUMPER CORNER", corner, "pair", deep=Q.nose - 1.113, gap=.010, r=.008, depth=.045, lift=.014)
    b.sunk("PLATE RECESS", rounded(rect(-.30, .378, .30, .530, 0), .02, 4), "front", .016, "body", "body", hole=False, r=.006)
    b.panel("BUMPER", sym([(0, .1), (.92, .1), (.92, 1.4), (0, 1.4)]), deep=Q.nose - 1.113, r=.005, depth=.05)
    b.backing(.060)
    # in the mouth: a frame that stands out, blades one behind the other, the pressed grille, the cooler
    blade = [(-.075, -.024), (-.012, -.028), (.004, -.020), (.010, .006), (.002, .016), (-.065, .022)]
    b.mesh("INTAKE MESH", "black", MOUTH, .095, (.096, .046), .009, .55)
    b.across("INTAKE SLAT", "gloss", MOUTH, (.690, .792, .894, .996), blade, .022)
    b.across("INTAKE TRIM", "chrome", MOUTH, (.690, .792, .894, .996), [(-.004, .0075), (.0125, .0075), (.0125, .0115), (-.004, .0115)], .022)
    b.frame("INTAKE FRAME", "gloss", MOUTH, [(-.06, -.006), (.010, -.006), (.020, .004), (.014, .030), (-.012, .036), (-.06, .030)])
    b.radiator(MOUTH, .150, .93)
    # the fog lamp: a small unit in its pocket, a blade over it
    b.across("FOG LAMP BLADE", "gloss", FOG, (.578,), [(-.06, -.007), (.006, -.009), (.012, 0), (.004, .010), (-.06, .008)], .012, pair=True, short=.010)
    fog = []
    for y in (.930, .995, 1.060):
        x = float(Q.front_at(y + .02, .515)) - .010
        fog += [rbox("FOG LAMP", "reflector", (.030, .054, .050), (x - .022, y, .510), .010, 1), rbox("FOG LAMP", "dark", (.034, .008, .058), (x - .016, y + .0325, .510), .003, 0),
                revolve("FOG LAMP GLASS", "lens_glass", [(0, .012), (.012, .010), (.019, 0), (.019, -.012)], 14, "x").moved(t=(x - .006, y, .510))]
    c.pair(fog, (), True)
    b.plate(.455, out=.004)
    # ---- the steps: a box of its own on the frame, wider than the cab, two treads in it, the upper one under the door
    T = B.piece(.30, .740, .60, [(z, 1.42) for z in (.24, .8)], wide=.012, rt=.018, rl=.03)
    t = c.shell(T, fixed=True)
    t.steps(rounded([(.735, .395), (1.075, .395), (1.075, .770), (.700, .770)], [.03, .03, .03, .02], 4), (.440,), mat="black")
    t.cut("STEP HOUSING", t.s2(rect(.655, .1, 1.100, 1.0, 0)), "black", r=.010, depth=.04)


def liner(c):
    """The wheel house: a dark shell over the wheel and the rubber flap behind it."""
    for k in (1, -1):
        f = fender_liner(-.02, .50, ARCH - .015, .72, 1.14, -4, 184, 30 if c.near else 10)
        c.fixed.append(f if k > 0 else f.mirrored())
        c.fixed.append(rbox("MUD FLAP", "black", (.012, .40, .40), (-ARCH - .02, k * 1.0, .42), .004, 1))


CAB = CabType("long_round", "Long distance, round nose",
              (CabSize("sleeper", "Sleeper"), CabSize("high", "High roof"), CabSize("extra_high", "Extra high roof")), make, "RAL 5005", 1.02, AZ, .507)


# --------------------------------------------------------------------------------------------- in the frame of a truck (tasks/0883/TRUCK-API.md)
FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def seam(v):
    x, z = zip(*ROOFS[v.cab_size][1])
    on = lambda at: float(np.interp(at, x, z)) - .012                                                                # noqa: E731
    mounts = {"roof_front": Mount((.42, 0.0, on(.42)), half=.80, deep=.10), "roof_rear": Mount((-.50, 0.0, on(-.50)), half=1.0, deep=.28),
              "screen": Mount((1.25, 0.0, 3.08), FORE, 1.05, .09), "bumper": Mount((1.60, 0.0, .78), FORE, 1.05, .32), "grille": Mount((1.60, 0.0, 1.40), FORE, 1.05, .23),
              "door": Mount((-.55, 1.225, 2.0), LEFT, .18, .60), "back": Mount((-.845, 0.0, 1.8), (-1.0, 0.0, 0.0), 1.0, .6)}
    if v.cab_size == "sleeper":                                                        # its own roof deflector stands there
        del mounts["roof_rear"]
    return Seam(back=-.845, roof=3.92 if v.cab_size == "sleeper" else max(z) + .05, front=1.62, width=2.51, frame=1.02, side=-.95, behind=.21, mounts=mounts)


def _behind(v):
    """The place of the air deflectors: a strip behind the back wall; on the low roof also the room over it."""
    at, top = (-.82, 1.19, 2.33), body(v.cab_size).top
    strip = ((-1.48, 1.06), (-.68, 1.06))
    return {"at": at, "outline": about(at, (*strip, (-.68, top + .02), (.06, top + .02), (.06, 3.94), (-1.48, 3.94)) if v.cab_size == "sleeper" else (*strip, (-.68, top - .08), (-1.48, top - .08)), "side")}


# what stands where on it and can be changed for another (task 0903b; the numbers of the front: tools/cab_slots.py)
_T = ("truck", "now", "new", "long", "round_nose", "lamps_in_bumper")
SLOTS = (
    Slot("bumper", (1.6, 0, .669), ((1.21, -.424), (1.21, .425), (-1.21, .425), (-1.21, -.424)),
         drawn=("BUMPER", "LOWER LIP", "PLATE RECESS", "NUMBER PLATE"), on="frame", room=(.22, .22), tags=_T,
         bow=((-1.21, -.28), (-1.174, -.22), (-1.113, -.16), (-1.028, -.086), (-.907, -.041), (-.726, -.024), (-.423, -.008), (0, 0), (.423, -.008), (.726, -.024), (.907, -.041), (1.028, -.086), (1.113, -.16), (1.174, -.22), (1.21, -.28)),
         lean=((-.354, -.03), (-.212, .002), (-.07, .004), (.071, -.005), (.213, -.019), (.355, -.038))),
    Slot("intake", (1.588, 0, .822), ((.599, -.235), (.681, -.184), (.701, -.167), (.715, -.147), (.724, -.123), (.797, .192), (.789, .216), (.778, .226), (.764, .23), (-.764, .23), (-.778, .226), (-.789, .216), (-.797, .192), (-.724, -.123), (-.715, -.147), (-.701, -.167), (-.681, -.184), (-.599, -.235)),
         drawn=("INTAKE",), on="frame", inside="bumper", room=(.21, .07), tags=_T,
         bow=((-.797, -.029), (-.773, -.028), (-.733, -.025), (-.677, -.021), (-.598, -.017), (-.478, -.011), (-.279, -.004), (0, 0), (.279, -.004), (.478, -.011), (.598, -.017), (.677, -.021), (.733, -.025), (.773, -.028), (.797, -.029)),
         lean=((-.217, .015), (-.13, .011), (-.044, .004), (.043, -.005), (.129, -.015), (.216, -.029))),
    Slot("headlamps", (1.493, 1.03, .876), ((.009, -.17), (.045, -.161), (.12, -.127), (.139, -.101), (.16, .139), (.154, .154), (.126, .17), (.102, .169), (-.126, .099), (-.144, .081), (-.148, .069), (-.148, -.114), (-.143, -.127), (-.123, -.145), (-.027, -.168)),
         drawn=("HEAD LAMP", "DAY LIGHT"), pair=True, on="frame", inside="bumper", form="long_round", room=(.20, .08), tags=_T,
         bow=((-.16, .053), (-.128, .048), (-.096, .041), (-.064, .031), (-.032, .017), (0, 0), (.032, -.022), (.064, -.052), (.096, -.091), (.128, -.149), (.16, -.28)),
         lean=((-.15, .015), (-.09, .009), (-.03, .003), (.03, -.004), (.09, -.011), (.151, -.021))),
    Slot("foglamps", (1.544, .98, .519), ((-.143, -.09), (.123, -.073), (.142, -.057), (.169, .045), (.167, .057), (.153, .075), (.142, .081), (-.085, .09), (-.11, .073), (-.164, -.06), (-.159, -.079)),
         drawn=("FOG LAMP",), pair=True, on="frame", inside="bumper", room=(.12, .06), tags=_T,
         bow=((-.169, .03), (-.135, .028), (-.101, .024), (-.068, .019), (-.034, .011), (0, 0), (.034, -.014), (.068, -.034), (.101, -.061), (.135, -.097), (.169, -.15)),
         lean=((-.071, -.001), (-.043, 0), (-.014, 0), (.014, 0), (.043, 0), (.072, -.001))),
    Slot("hatch", (1.53, 0, 1.587), ((1.222, -.457), (1.222, .458), (-1.222, .458), (-1.222, -.457)),
         drawn=("HATCH", "CORNER VANE", "VANE CHANNEL", "BADGE"), room=(.12, .07), tags=_T,
         bow=((-1.222, -.312), (-1.185, -.312), (-1.124, -.181), (-1.039, -.097), (-.916, -.045), (-.733, -.025), (-.428, -.009), (0, 0), (.428, -.009), (.733, -.025), (.916, -.045), (1.039, -.097), (1.124, -.181), (1.185, -.312), (1.222, -.312)),
         lean=((-.417, .055), (-.25, .009), (-.083, .004), (.084, -.004), (.251, -.017), (.418, -.042))),
    Slot("grille", (1.535, 0, 1.461), ((.7, -.155), (.882, -.114), (.906, -.088), (.932, .108), (.93, .127), (.903, .156), (.884, .161), (-.884, .161), (-.903, .156), (-.93, .127), (-.932, .108), (-.906, -.088), (-.882, -.114), (-.7, -.155)),
         drawn=("GRILLE",), inside="hatch", room=(.12, .06), tags=_T,
         bow=((-.932, -.049), (-.905, -.042), (-.858, -.035), (-.793, -.029), (-.699, -.023), (-.559, -.014), (-.326, -.005), (0, 0), (.326, -.005), (.559, -.014), (.699, -.023), (.793, -.029), (.858, -.035), (.905, -.042), (.932, -.049)),
         lean=((-.141, .005), (-.085, .003), (-.028, .001), (.028, -.001), (.085, -.003), (.141, -.006))),
    Slot("visor", (1.188, 0, 3.038), corners(-1.10, -.085, 1.10, .17),
         drawn=("SUN VISOR",), open=False, room=(.10, .30), bare=True, tags=_T,
         bow=((-1.105, -.141), (-1.072, -.104), (-1.017, -.069), (-.939, -.047), (-.829, -.036), (-.663, -.023), (-.387, -.008), (0, 0), (.387, -.008), (.663, -.023), (.829, -.036), (.939, -.047), (1.017, -.069), (1.072, -.104), (1.105, -.141)),
         lean=((-.043, .007), (-.026, .004), (-.009, .001), (.008, -.002), (.025, -.005), (.042, -.008))),
    Slot("mirrors", (1.05, 1.152, 2.51), corners(-.17, -.46, .34, .46), look="side", drawn=("MIRROR",), pair=True, on="door_fl", open=False, room=(.05, .55), tags=(*_T, "long_arm"),
         bow=((-.17, 0), (0, 0), (.34, -.03)), lean=((-.46, .024), (0, 0), (.46, -.018))),
    Slot("steps", (.878, 1.21, .52), corners(-.228, -.225, .228, .225), look="side", drawn=("STEP",), pair=True, on="frame", room=(.42, .06), tags=_T),
    Slot("arches", (-.02, 1.222, .50), band(0, 0, .635, .765, 25, 121), look="side", drawn=("ARCH FLARE",), pair=True, open=False, room=(.10, .10), tags=_T),
    Slot("deflectors", (-.82, 1.19, 2.33), corners(-.66, -1.27, .88, 1.61), look="side", drawn=("SIDE FAIRING", "FAIRING"), pair=True, open=False, room=(1.25, .06), bare=True, tags=_T, sized=_behind,
         lean=((-1.27, .026), (-.3, .012), (0, 0), (.6, -.03), (1.27, -.07))),
    Slot("markers", (-.60, 1.22, 1.165), corners(-.066, -.021, .066, .021), look="side", drawn=("SIDE MARKER",), pair=True, open=False, room=(.03, .05), tags=_T),
)
MODULE = Module("long_round", "Long distance, round nose", lambda v: cab_kit.for_slots(cab_kit.as_module("long_round", v, free=v.free)), version=2, moves=("HATCH", "GRILLE", "CORNER VANE", "VANE STAY"), asks=("doors", "free"), seam=seam, sizes=("high", "sleeper", "extra_high"),
                tyre=(.46, .54), gives=("side_fairings", "air_intake"), tonnes=.35, longer=.25, colour="RAL 5005", often=5, waist=lambda v: 1.17, about="Today's long-distance truck with the longer nose", offered=True, slots=SLOTS, hinges={"door_fl": Door((1.09, 1.20, 0), "z", -70)},
                usual={"axles": "4x2", "body": "tractor", "tyre": "315/70R22.5", "rim": "alloy", "left": (["tank", {"style": "alu"}], "skirts"), "right": (["tank", {"style": "alu"}], "battery", "skirts")})
