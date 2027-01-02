"""Type 3: town and region, a low cab (task 0883c). Measured on the drawings of a Volvo FL and on a Scania P (tasks/0883/REF-cabs.md); its face – a dark shelf under a deep screen, one
wide mouth between two upright lamps with a line of light down their outer edge – is ours. x forward from the front axle, z up from the road, metres. Built as ``long_round.py`` is: read
that first. The sizes – day, long day, sleeper, crew with four doors – are other rows for the back wall; the crew cab's roof lies 4 cm higher."""
from __future__ import annotations

import functools
import numpy as np

from .. import cab_kit
from ..cab_kit import Body, Cab, CabSize, CabType, arc, behind_hatch, cross, doorways, front_arch, front_line, front_slot, intake_bellows, less, pressing, rear_doors, rear_linings, side_slot, sym
from ..kit import Door, FRONT, SIDE, TOP, cutter, rbox, rect, revolve, rounded
from ..truck_frame import Cab as Module, Mount, Seam
from ..wheels import fender_liner

# the front in the middle, piece by piece (z, x)
BUMPER = [(.38, 1.250), (.43, 1.290), (.52, 1.316), (.70, 1.320), (.84, 1.314), (.945, 1.300)]
HATCH = [(.985, 1.272), (1.08, 1.284), (1.30, 1.280), (1.52, 1.268), (1.66, 1.254), (1.745, 1.236)]
CORE = [(.24, .96), (.90, .985), (.985, 1.07), (1.03, 1.128), (1.4, 1.142), (1.66, 1.150), (1.71, 1.165), (1.75, 1.180), (1.79, 1.184), (1.82, 1.176), (2.2, 1.086), (2.59, .985)]
BACK = {"day": -.270, "long_day": -.586, "sleeper": -.820, "crew": -1.565}
SHELF = sym(rounded([(0, 1.560), (.800, 1.560), (.880, 1.590), (.905, 1.90), (0, 1.90)], [0, .05, .03, 0, 0], 5))
MOUTH = sym(rounded([(0, 1.085), (.560, 1.085), (.690, 1.150), (.735, 1.330), (.700, 1.375), (0, 1.375)], [0, .06, .05, .03, .03, 0], 5))
INTAKE = sym(rounded([(0, .640), (.520, .640), (.560, .680), (.590, .815), (.560, .845), (0, .845)], [0, .02, .03, .03, .02, 0], 4))
LAMP = rounded([(.705, .600), (1.015, .575), (1.070, .620), (1.082, .860), (1.040, .895), (.735, .880)], [.03, .04, .03, .03, .04, .03], 5)
AZ, UNDER, ARCH, ACZ = .385, 1.040, .536, .505


@functools.lru_cache(8)                                          # (asked for at every layout of a truck)
def body(size) -> Body:
    rear, up = BACK[size], .039 if size == "crew" else 0.0
    return Body(
        front=CORE + [(2.66, .958), (2.74, .900), (2.84, .78)],
        roof=[(-1.7, 2.800 + up), (-.2, 2.800 + up), (.3, 2.796 + up * .8), (.6, 2.784 + up * .5), (.80, 2.760), (.92, 2.722), (1.04, 2.655), (1.2, 2.52)],
        half=[(-1.7, 1.106), (.2, 1.106), (.6, 1.103), (.85, 1.094), (1.02, 1.084), (1.3, 1.060)],
        tuck=[(.24, .985), (.5, 1.0), (1.45, 1.0), (1.8, .985), (2.2, .950), (2.62, .905), (2.9, .87)],
        bow=[(.24, .050), (1.7, .055), (2.2, .060), (2.8, .070)],
        corner=[(.24, .13), (1.7, .14), (1.9, .13), (2.6, .12), (2.9, .13)],
        back=[(1.0, rear), (2.2, rear + .004), (2.62, rear + .020), (2.85, rear + .045)], rt=.10, rb=.030, crown=.030,
        rows=(1.68, 1.71, 1.74, 1.77, 1.80, 1.83, 1.86))


def hatch_piece(B):
    return B.piece(.985, 1.745, .950, HATCH, wide=.004, rt=.014, rl=.014)


def bumper_piece(B):
    return B.piece(.38, .945, .890, BUMPER, wide=.008, rt=.014, rl=.040, rows=(.46,), corner=.02)


def make(size="day", level="close", split=False, open_doors=(), mirrors="glass"):
    c = Cab(level)
    c.pivot = (1.090, 0.0, .960)
    c.swing = bool(split or open_doors)
    B, crew, bunk, short = body(size), size == "crew", size == "sleeper", size == "day"
    height, scores = pressing(lines=[([(B.rear + .05, 1.520), (.98, 1.480)], .012, .030, .16)])
    s = c.shell(B, height=height, scores=scores, keep=.60, tol=.0011)
    s.under = UNDER
    f0 = ARCH - .04
    over = [(f0, .20), (f0, ACZ)] + (arc(-.04, ACZ, ARCH, 4, 102, 28) + [(-.200, UNDER), (-1.9, UNDER)] if short else arc(-.04, ACZ, ARCH, 4, 116, 30) + [(-.34, UNDER), (-1.9, UNDER)])
    s.arch(over, trim=0)
    s.room("UNDERSIDE", cutter(rect(.42, .1, 1.8, .972, 0), SIDE, -1.7, 1.7))
    s.room("FRAME ROOM", cutter(rect(-.60, .1, .60, UNDER, .03, 3), FRONT, -1.9, 1.08))          # room for rails and engine
    front(c, B)
    for p in c.out:                                                                     # the lid's upper rear edge lies under the screen, inside: no strip of paint there
        if p.name == "HATCH" and not c.full:                                        # ("Full": a panel stays whole; its edge is inside there)
            m = p.V[p.T].mean(1)
            p.T = p.T[~((m[:, 0] < 1.0) & (m[:, 2] > 1.70))]
    # ---- the screen, deep and leaning, and the windows: the sill of the door steps down at the front, so one sees who stands beside it
    screen = sym(rounded([(0, 1.768), (.74, 1.774), (.925, 1.790), (.958, 1.806), (.900, 2.575), (0, 2.575)], [0, .4, .2, .030, .045, 0], 6))
    s.pane("WINDSCREEN", screen, "front", .034, lift=-.010)
    if c.near:                                                                          # behind the seam of glass and black edge: from 45 degrees one looked through it
        gone, s.S.taken = s.S.taken, []
        s.over("WINDSCREEN EDGE", s.by("pair", np.array([(.945, 1.812), (.898, 1.812), (.842, 2.555), (.888, 2.555)])), "frit", lift=-.017, gap=0, r=0, depth=.002)
        s.S.taken = gone
    glass = rounded([(.060, 1.815), (.40, 1.810), (.560, 1.665), (.890, 1.645), (.905, 1.80), (.785, 2.41), (.67, 2.490), (.060, 2.495)], [.05, .10, .08, .05, .2, .12, .10, .05], 6)
    s.pane("DOOR GLASS", glass, "side", .032, lift=-.014)
    s.handle(.165, 1.385, w=.25, rise=0)
    if crew:
        s.pane("QUARTER WINDOW", rounded([(-.120, 1.835), (-.110, 2.495), (-.560, 2.495), (-.430, 1.835)], [.05, .05, .05, .05], 5), "side", .034, lift=-.012)
        s.pane("DOOR GLASS", rounded([(-.600, 1.815), (-.760, 2.495), (-1.420, 2.495), (-1.420, 2.02), (-1.20, 1.815)], [.05, .06, .06, .16, .12], 6), "side", .032, lift=-.014)
        s.handle(-1.345, 1.385, w=.25, rise=0)
    elif bunk:
        s.pane("QUARTER WINDOW", rounded([(-.090, 1.835), (-.090, 2.490), (-.400, 2.490), (-.530, 2.02), (-.480, 1.835)], [.05, .05, .10, .12, .07], 6), "side", .030, lift=-.012)
    elif size == "long_day":
        slot = rounded(rect(-.42, 1.86, -.17, 2.36, 0), .03, 4)
        s.sunk("SIDE LOUVRE", slot, "side", .040, "black", "black", hole=False, r=.005)
        for z in np.arange(1.895, 2.34, .060):
            s.strip("LOUVRE BLADE", "black", [(-.41, z), (-.18, z)], [(-.036, .030), (-.030, .034), (-.001, .004), (-.004, -.002)], "side")
    arch_ = cross(np.array(over + [(-1.9, -1), (f0, -1)]))
    big = lambda q: max(arch_.offset(q).to_polygons(), key=len)
    door = less(rounded([(0, 1.0), (0, 2.590), (.64, 2.580), (.775, 2.520), (.850, 2.40), (.950, 1.98), (1.000, 1.66), (1.005, 1.4), (1.005, 1.012), (.45, 1.012)], [0, .035, .12, .08, .20, .4, .3, .3, .05, 0], 6), big(.075))
    low = less(rounded([(.03, 1.0), (.03, 1.300), (.45, 1.265), (.978, 1.120), (.978, 1.018), (.45, 1.018)], [0, .04, .15, .03, .03, 0], 5), big(.080))
    s.over("DOOR TRIM", s.s2(low), "black", lift=.012, r=.006, depth=.012)
    c.door(s, door, (.985, 1.075), degrees=78)
    if crew:
        back = less(rounded([(-.470, 1.045), (-.480, 1.62), (-.700, 2.590), (-1.500, 2.590), (-1.500, 1.045)], [.02, .30, .05, .05, .04], 6), big(.075))
        c.share = rear_doors(c, s, back, (-.500, 1.120), degrees=72)
    # ---- black round the screen
    s.panel("HEADER", sym([(0, 2.580), (1.5, 2.580), (1.5, 2.668), (0, 2.690)]), mat="body", deep=B.nose - .800, r=.006, lift=.006, depth=.03)
    s.panel("PILLAR TRIM", rect(.8, 1.800, 1.5, 2.576, 0), "pair", "black", B.nose - .905, r=.004, lift=.004)
    s.panel("COWL", sym([(0, 1.55), (1.5, 1.55), (1.5, 1.796), (.96, 1.796), (0, 1.762)]), mat="black", deep=B.nose - 1.025, r=.004)
    s.room("ENGINE ROOM", s.f(sym([(0, .1), (1.5, .1), (1.5, 1.030), (0, 1.030)]), B.nose - 1.010))      # tilted, nothing of the cab goes through the bumper
    s.panel("FRONT WALL", sym([(0, .1), (1.5, .1), (1.5, 1.55), (0, 1.55)]), mat="dark", deep=B.nose - 1.025, r=.002)
    c.back_fields(s, UNDER + .34, 2.50)
    s.cut("ROOF", cutter(rect(-1.9, 2.612, .800, 4.6, 0), SIDE, -1.7, 1.7), "body", gap=.008, r=.006, depth=.026, lift=.004)
    s.panel("SILL", rect(.30, .3, .985, 1.004, 0), "side", "black", r=.002, gap=.002)      # under the door, from the arch to the corner
    s.rest()
    s.strip("COWL LIP", "black", [(y, 1.766 + .014 * (abs(y) / .92) ** 3) for y in np.linspace(-.90, .90, 21)], [(0, -.028), (.014, -.024), (.018, -.012), (.006, -.004), (0, -.004)])
    s.wipers(1.792, (.70, -.08), .66, .066)
    # ---- on the sides
    s.flare([p for p in over[2:-1] if p[1] > .80], w=.105, out=.042, lip=.020, to=max(-.54, B.rear + .04))
    s.rear_arch(-.04, ACZ, ARCH, 126, 176, y=1.125)
    front_arch(c, -.04, ACZ, ARCH - .001, 24, 50, y=1.030)                                          # before the wheel, down to the steps
    s.strip("ROOF GUTTER", "black", [(max(B.rear + .08, -1.45), 2.604), (.1, 2.602), (.62, 2.592), (.76, 2.545)], [(0, -.009), (.014, -.007), (.018, .003), (.012, .007), (0, .004)], "side")
    s.marker(*((-.158, 1.182) if short else (-.45, 1.110)))
    if mirrors == "camera":
        c.camera_wing(s, .78, 2.55)
    else:                                                                               # two square heads on one upright bar
        c.mirrors([((.955, 1.270, 1.985), .40, .200, .130, 14, "black", ((-.46, .46),)), ((.945, 1.270, 2.310), .20, .200, .120, 14, "black", ((-.44, .44),))],
                  [([(.815, 1.030, 2.470), (.90, 1.13, 2.490), (.945, 1.235, 2.465), (.955, 1.262, 2.41)], .014), ([(.925, 1.060, 1.745), (.950, 1.14, 1.735), (.955, 1.235, 1.750), (.955, 1.262, 1.79)], .014),
                   ([(.945, 1.262, 2.41), (.955, 1.262, 1.79)], .012)],
                  [((.10, .07, .08), (.812, 1.030, 2.465)), ((.11, .06, .08), (.920, 1.072, 1.745))])
    c.front_mirror(s, -.80, 2.60)
    # ---- over the screen, on the roof, behind
    c.visor(s, 2.640, .90, reach=.13, drop=.095, sag=.010, off=.050, feet=(.22, .56, .82) if c.close else (), mat="smoke")
    for p in c.out:                                                                    # its feet go with it when another visor stands there
        if p.name == "VISOR FOOT":
            p.name = "SUN VISOR FOOT"
            p.V[:, 2] -= .022                                                          # under its skin, not through it
    s.roof_marker(.56, .845)
    c.hatch(s, .16)
    c.antenna(s, .50, .84)
    c.back_wall(s, tunnel=(.42, .24), intake=(-.84, 1.30, 2.56, .15, .26))
    intake_bellows(c, B.rear - .085, -.84, 1.02, 1.305, r=.060)
    if short:                                                                           # the cab ends over the wheel
        c.suspension(s, zf=.946, x0=-.42, front=.74, y=.470, wall=B.rear)
    else:
        c.suspension(s, zf=.946, x0=max(B.rear + .125, -1.30), front=.74)
    c.inside(s, 1.13, 1.52, .80, seats=(max(B.rear + .57, .10), .54), wheel=.60, bunk=bunk, curtain=bunk, low=1.62, split_z=1.70, seat_z=1.06, upper=False, up=.17)
    if crew:
        rear_linings(c, c.share)
        if c.near:                                                                      # the second row
            from ..parts import seat
            for y in (.62, 0.0, -.62):
                c.out += [p.moved(t=(-1.16, y, 1.06)) for p in seat(w=.50, near=c.near)]
    behind_hatch(c, s, (1.12, 1.50), .72)
    doorways(c, s, [(door, ("door_fl", "door_fr"), (.38, 1.46), (.60, 1.24))] + ([(back, ("door_rl", "door_rr"), (-1.02, 1.56), (-.98, 1.28))] if crew else []), 1.13)
    liner(c)
    c.usual_mounts(s, bumper=.52, grille=None, over=2.61, roof=(.45, B.rear + .20))
    P, N = front_line(c.shells[1].S, [(0, 1.60)])
    c.mount("grille", P[0], N[0])
    return c.done(s, UNDER, open_doors, logo=[(k, .47, 1.505, .56, .13, None) for k in (1, -1)], pivot=c.pivot, tilt=40.0 if crew else 55.0, hatch=((1.150, 0.0, 1.735), 95.0, ("HATCH", "GRILLE", "BADGE")),
                  travel={"up": (-.018, .038), "nod": .9, "lean": 1.0})


def front(c, B):
    """Below the screen: the hatch with its dark shelf and its mouth on the cab; on the frame the bumper with the lamps in its corners, dark below, the steps."""
    P = hatch_piece(B)
    h = c.shell(P)
    h.panel("CORNER PANEL", rounded([(.835, .5), (1.5, .5), (1.5, 2.2), (.880, 2.2), (.880, 1.52)], [0, 0, 0, 0, .10], 5), "pair", deep=P.nose - .9505, gap=.007, r=.008, depth=.040, lift=.017)
    h.sunk("GRILLE", MOUTH, "front", .075, "black", "dark", r=.010, gap=.003)
    h.panel("HATCH SHELF", SHELF, mat="black", deep=P.nose - 1.00, gap=.006, r=.006, depth=.03, lift=-.010)
    h.panel("HATCH", sym([(0, .5), (1.5, .5), (1.5, 2.2), (0, 2.2)]), deep=P.nose - .9505, gap=0, r=.004, depth=.05)
    h.mesh("GRILLE MESH", "gloss", MOUTH, .046, (.046, .046), .008, 1, thick=.010)
    h.across("GRILLE BAR", "body", MOUTH, (1.232,), [(-.055, -.026), (-.010, -.032), (.002, -.026), (.006, -.016), (.002, .018), (-.010, .030), (-.055, .026)], -.006, n=21, short=.006)
    h.frame("GRILLE FRAME", "black", MOUTH, [(-.036, -.004), (.002, -.004), (.008, .002), (.004, .012), (-.036, .014)])
    h.badge(1.468, .125)
    h.seal("CORNER SEAL", .895, 1.015, .040, 1.00)
    # ---- the bumper: painted, the lamps in its corners, a dark lip under it
    Q = bumper_piece(B)
    b = c.shell(Q, fixed=True)
    top_ = cutter([(.75, -1.10), *((float(Q.front_at(y, Q.top - .06)), y) for y in np.linspace(-1.10, 1.10, 41)), (.75, 1.10)], TOP, Q.top - .05, Q.top + .30)
    b.room("TILTING ROOM", lambda off=0.0: top_(off - .042))                            # the cab's hinge arms go up through the bumper's top
    b.headlamp("HEAD LAMP", LAMP, depth=.120, tilt=.01, lift=-.003, way=(-1, -.35, 0), bezel="bezel", floor="dark",
               modules=[("dipped.L", "dipped", .835, .745, .062, True, .070), ("main.L", "main", .962, .800, .046, True, .078)],
               lines=[("drl.L", "daytime", [(.975, .612), (1.030, .640), (1.052, .74), (1.056, .855)], .012, .018), ("position.L", "front_position", [(.752, .855), (.835, .860), (.905, .864)], .007, .026),
                      ("turn_front.L", "indicator", [(.735, .625), (.835, .617), (.935, .609)], .013, .028)],
               fins=[([(.902, .600), (.902, .74), (.902, .88)], .08, .008), ([(.925, .705), (.985, .705), (1.040, .705)], .08, .007)])
    b.sunk("INTAKE", INTAKE, "front", .110, "black", "dark")
    b.sunk("PLATE RECESS", rounded(rect(-.285, .448, .285, .580, 0), .015, 4), "front", .010, "black", "black", hole=False, r=.004, lift=.012)
    b.sunk("FOG LAMP POCKET", rounded(rect(.800, .438, .930, .528, 0), .030, 5), "pair", .060, "black", "black", way=(-1, -.1, 0), lift=.014)
    b.panel("LOWER LIP", sym(rounded([(0, .1), (1.5, .1), (1.5, .560), (.690, .545), (.600, .590), (0, .590)], [0, 0, 0, .06, .06, 0], 5)), mat="black", deep=Q.nose - .840, gap=.007, r=.008, depth=.045, lift=.012)
    b.panel("BUMPER", sym([(0, .1), (1.5, .1), (1.5, 1.4), (0, 1.4)]), deep=Q.nose - .990, r=.005, depth=.05)
    b.backing(.055)
    b.mesh("INTAKE MESH", "black", INTAKE, .060, (.046, .046), .008, 1)
    b.across("INTAKE SLAT", "black", INTAKE, (.742,), [(-.070, -.010), (-.004, -.020), (.004, -.012), (.004, .010), (-.004, .018), (-.070, .010)], .010)
    b.frame("INTAKE FRAME", "black", INTAKE, [(-.045, -.004), (.002, -.004), (.008, .002), (.004, .012), (-.045, .014)])
    b.radiator(INTAKE, .110, .860)
    x = float(Q.front_at(.865, .483)) - .018
    c.pair([revolve("FOG LAMP", "reflector", [(0, -.040), (.028, -.026), (.036, .002), (.032, .004), (0, -.022)], 18, "x").moved(t=(x, .865, .483)), revolve("FOG LAMP RIM", "gloss", [(.032, .004), (.039, .002), (.039, -.026), (.032, -.026)], 18, "x").moved(t=(x + .008, .865, .483)),
            revolve("FOG LAMP GLASS", "lens_glass", [(0, .010), (.021, .007), (.032, -.002), (.032, -.008)], 18, "x").moved(t=(x + .004, .865, .483))], (), True)
    b.plate(.514, out=.010)
    # ---- the steps: a dark box on the frame between bumper and wheel, two treads in it
    T = B.piece(.40, .940, .47, [(z, 1.20) for z in (.3, 1.0)], wide=.010, rt=.016, rl=.03)
    t = c.shell(T, fixed=True)
    t.steps(rounded([(.600, .470), (.900, .470), (.900, .905), (.560, .905)], [.03, .03, .03, .02], 4), (.500, .755), mat="black")
    t.cut("STEP HOUSING", t.s2(rect(.505, .1, .950, 1.1, 0)), "black", r=.010, depth=.04)


def liner(c):
    """The wheel house: a dark shell over the wheel and the rubber flap behind it."""
    for k in (1, -1):
        f = fender_liner(-.04, ACZ, ARCH - .015, .68, 1.040, -4, 180, 30 if c.near else 10)
        c.fixed.append(f if k > 0 else f.mirrored())
        c.fixed.append(rbox("MUD FLAP", "black", (.012, .34, .34), (-ARCH - .04, k * .93, .38), .004, 1))


CAB = CabType("town", "Town and region, low cab", (CabSize("day", "Day cab"), CabSize("long_day", "Long day cab"), CabSize("sleeper", "Sleeper"), CabSize("crew", "Crew cab")), make, "RAL 6018", .946, AZ, .390)


# --------------------------------------------------------------------------------------------- in the frame of a truck (tasks/0883/TRUCK-API.md)
FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def seam(v):
    B, size = body(v.cab_size), v.cab_size
    on = lambda at: float(B.roof_at(at)) - .010                                                                      # noqa: E731
    behind = .15 if size == "day" else .20 if size == "crew" else .28
    mounts = {"roof_front": Mount((.46, 0.0, on(.46)), half=.76, deep=.10), "roof_rear": Mount((B.rear + behind + .05, 0.0, on(B.rear + behind + .05)), half=.95, deep=behind),
              "screen": Mount((1.02, 0.0, 2.62), FORE, .90, .08), "bumper": Mount((1.33, 0.0, .52), FORE, 1.0, .12), "grille": Mount((1.29, 0.0, 1.23), FORE, .80, .15),
              "back": Mount((B.rear, 0.0, 1.7), (-1.0, 0.0, 0.0), .95, .5)}
    if size in ("long_day", "sleeper"):                                                # behind the others' door there is nothing, or a second one
        mounts["door"] = Mount(((B.rear - .05) / 2, 1.14, 1.60), LEFT, .18, .16)
    return Seam(back=B.rear, roof=B.top + .05, front=1.34, width=2.30, frame=.946, side=-.80, behind=.30 if size == "day" else .19, mounts=mounts)


def _slots():
    B = body("day")
    P, Q, wrap = hatch_piece(B), bumper_piece(B), (0, .3, .6, .85, .93, .98, 1.02, 1.05, 1.075, 1.095, 1.108, 1.118)
    kw = dict(tags=("truck", "now", "low"))
    return (
        front_slot(Q, "bumper", [(-1.118, .38), (1.118, .38), (1.118, .945), (-1.118, .945)], wrap, back=.955, drawn=("BUMPER", "LOWER LIP", "PLATE RECESS", "NUMBER PLATE"), on="frame", room=(.16, .20), tags=(*kw["tags"], "wrap")),
        front_slot(Q, "intake", INTAKE, drawn=("INTAKE", "COOLER"), on="frame", inside="bumper", room=(.20, .05), **kw),
        front_slot(Q, "headlamps", LAMP, drawn=("HEAD LAMP", "DAY LIGHT"), pair=True, on="frame", inside="bumper", form="upright", room=(.18, .05), **kw),
        front_slot(Q, "foglamps", rounded(rect(.800, .438, .930, .528, 0), .030, 5), drawn=("FOG LAMP",), pair=True, on="frame", inside="bumper", room=(.14, .05), **kw),
        front_slot(P, "hatch", [(-.835, .985), (.835, .985), (.880, 1.52), (.880, 1.745), (-.880, 1.745), (-.880, 1.52)], drawn=("HATCH", "BADGE"), room=(.12, .06), **kw),
        front_slot(P, "grille", MOUTH, drawn=("GRILLE",), inside="hatch", room=(.18, .05), **kw),
        front_slot(B, "visor", [(-.88, 2.510), (.88, 2.510), (.88, 2.700), (-.88, 2.700)], drawn=("SUN VISOR",), open=False, room=(.10, .30), bare=True, out=.006, **kw),
        side_slot(B, "mirrors", .900, 2.080, (-.14, -.46, .36, .42), drawn=("MIRROR",), pair=True, on="door_fl", open=False, room=(.12, .42), **kw))


MODULE = Module("town", "Town and region, low cab", lambda v: cab_kit.as_module("town", v), version=3, moves=("HATCH", "GRILLE", "BADGE"), asks=("doors",), seam=seam, engine_room=0.46, sizes=("day", "long_day", "sleeper", "crew"),
                tyre=(.37, .43), lift=(-.125, .12), gives=("air_intake",), tonnes=-.80, colour="RAL 6018", often=4, waist=lambda v: 1.10, slots=_slots(), hinges={"door_fl": Door((.985, 1.075, 0), "z", -78)}, about="Truck for town and region, low to climb into", offered=True,
                usual={"axles": "4x2", "body": "box", "tyre": "245/70R17.5", "rim": "steel", "height": "low", "left": ("battery", "side_guard"), "right": ("tank", "side_guard")})
