"""Type 4: the building-site cab (task 0883b). Its sizes were measured on drawings and photographs of real ones (tasks/0883/REF-cabs.md); its face – two mouths with upright
bars in one black mask, square lamps behind guard bars, a steel bumper in three with a skid plate and a tow eye – is ours. x forward from the front axle, z up from the road,
metres. The cab stands on steel coil springs. Built as ``long_round.py`` is: read that first."""
from __future__ import annotations

import functools
import numpy as np

from .. import cab_kit
from ..cab_kit import Body, Cab, CabSize, CabType, arc, band, cross, front_line, less, pressing, shield, sym
from ..kit import FRONT, SIDE, TOP, Door, cutter, rbox, rect, revolve, rounded, tube
from ..parts import dress
from ..slots import Slot, about, corners
from ..truck_frame import Cab as Module, Mount, Seam
from ..wheels import fender_liner

# the front in the middle, piece by piece (z, x)
BUMPER = [(.36, 1.28), (.42, 1.37), (.49, 1.475), (.53, 1.505), (.60, 1.512), (.80, 1.510), (.90, 1.485), (1.0, 1.470), (1.19, 1.452)]
HATCH = [(1.205, 1.392), (1.30, 1.386), (1.5, 1.372), (1.75, 1.354), (1.86, 1.338)]
CORE = [(.24, 1.02), (1.0, 1.05), (1.10, 1.17), (1.18, 1.255), (1.5, 1.265), (1.75, 1.268), (1.85, 1.275), (1.90, 1.296), (1.94, 1.303), (1.97, 1.298), (2.3, 1.250), (2.73, 1.190)]
SIZES = {                                                                          # (the back wall, the roof, its line)
    "short_day": (-.20, 3.04, [(-.9, 3.035), (-.2, 3.04), (.2, 3.04), (.6, 3.02), (.88, 2.975), (1.04, 2.92), (1.2, 2.83)]),
    "day": (-.42, 3.04, [(-.9, 3.035), (-.2, 3.04), (.2, 3.04), (.6, 3.02), (.88, 2.975), (1.04, 2.92), (1.2, 2.83)]),
    "sleeper_low": (-.83, 2.955, [(-.9, 2.945), (-.2, 2.955), (.3, 2.955), (.7, 2.94), (.95, 2.905), (1.07, 2.87), (1.2, 2.80)]),
}
MASK = sym(rounded([(0, 1.275), (.80, 1.275), (.905, 1.345), (.955, 1.650), (.915, 1.712), (0, 1.712)], [0, .05, .05, .05, .03, 0], 5))
UPPER = sym(rounded([(0, 1.530), (.868, 1.530), (.888, 1.660), (.870, 1.676), (0, 1.676)], [0, .02, .02, .015, 0], 4))
LOWER = sym(rounded([(0, 1.315), (.780, 1.315), (.832, 1.355), (.858, 1.494), (0, 1.494)], [0, .02, .02, .02, 0], 4))
MOUTH = sym(rounded([(0, .845), (.600, .845), (.668, .905), (.668, 1.095), (.620, 1.135), (0, 1.135)], [0, .03, .03, .03, .02, 0], 4))
LAMP = rounded([(.800, .762), (1.110, .762), (1.172, .827), (1.172, 1.090), (1.130, 1.138), (.765, 1.138), (.765, .797)], [.02, .03, .03, .03, .02, .02, .02], 4)
AZ, UNDER, ARCH = .520, 1.145, .705
FOLD = [(0, 1.80), (1.10, 1.70)]


@functools.lru_cache(8)                                          # (asked for at every layout of a truck)
def body(size) -> Body:
    rear, top, roof = SIZES[size]
    return Body(
        front=CORE + [(2.80, 1.172), (2.90, 1.125), (3.05, 1.0)], roof=roof,
        half=[(-.9, 1.206), (.2, 1.206), (.7, 1.200), (1.0, 1.188), (1.2, 1.178), (1.6, 1.165)],
        tuck=[(.24, .985), (.5, 1.0), (1.5, 1.0), (1.9, .990), (2.3, .974), (2.75, .955), (3.1, .93)],
        bow=[(.24, .030), (1.9, .036), (2.3, .040), (3.1, .045)],
        corner=[(.24, .16), (1.9, .17), (2.75, .15), (3.1, .15)],
        back=[(1.1, rear - .01), (2.0, rear), (2.8, rear + .035), (3.05, rear + .06)], rt=.10, rb=.028, crown=.035,
        rows=(1.84, 1.87, 1.90, 1.925, 1.95, 1.98))


def make(size="day", level="close", split=False, open_doors=(), mirrors="glass", beacons=True, previous=False):
    c = Cab(level)
    c.pivot = (1.25, 0.0, 1.085)
    c.swing = bool(split or open_doors)
    B = body(size)
    long = size == "sleeper_low"
    height, scores = pressing(lines=[([(B.rear + .05, 1.80)] + FOLD, .018, .035, .20)])
    s = c.shell(B, height=height, scores=scores, keep=.70, tol=.0011)
    s.under = UNDER
    over = [(ARCH - .04, .20), (ARCH - .04, .52)] + arc(-.02, .52, ARCH, 4, 118, 30) + [(-.40, UNDER), (-1.5, UNDER)]
    s.arch(over, trim=0)
    s.room("UNDERSIDE", cutter(rect(.55, .1, 1.8, .800, 0), SIDE, -1.7, 1.7))
    s.room("FRAME ROOM", cutter(rect(-.62, .1, .62, UNDER, .03, 3), FRONT, -1.2, 1.30))          # room for rails and engine
    front(c, B)
    # ---- the screen and the windows
    screen = sym(rounded([(0, 1.966), (.72, 1.970), (1.06, 1.986), (1.122, 1.998), (1.086, 2.666), (0, 2.666)], [0, .4, .3, .030, .04, 0], 6))
    s.pane("WINDSCREEN", screen, "front", .038, lift=-.010)
    glass = rounded([(.055, 2.020), (.62, 1.985), (.70, 1.870), (1.020, 1.830), (1.030, 2.02), (.980, 2.42), (.930, 2.545), (.72, 2.620), (.055, 2.645)], [.05, .10, .08, .05, .3, .2, .10, .2, .05], 6)
    s.pane("DOOR GLASS", glass, "side", .032, lift=-.014)
    arch_ = cross(np.array(over + [(-1.5, -1), (ARCH - .04, -1)]))
    big = lambda q: max(arch_.offset(q).to_polygons(), key=len)
    door = less(rounded([(0, 1.0), (0, 2.725), (.70, 2.695), (.945, 2.595), (1.018, 2.46), (1.078, 1.98), (1.090, 1.6), (1.090, .790), (.5, .790)], [0, .035, .22, .10, .15, .4, .3, .03, 0], 6), big(.055))
    s.handle(.190, 1.545, rise=0)
    low = less(rounded([(.03, 1.0), (.03, 1.225), (1.064, 1.170), (1.064, .812), (.5, .812)], [0, .04, .04, .03, 0], 5), big(.075))
    s.over("DOOR TRIM", s.s2(low), "black", lift=.014, r=.006, depth=.012)
    c.door(s, door, (1.07, 1.19), degrees=79)
    if long:
        flap = rounded(rect(-.76, 1.345, -.11, 1.735, 0), .03)
        s.sunk("FLAP CATCH", rounded(rect(-.49, 1.665, -.37, 1.701, 0), .014, 4), "side", .022, "gloss", "dark", gap=.002, r=.003, hole=False)
        s.panel("LOCKER FLAP", flap, "side", gap=.008, r=.005, depth=.028, lift=.003)
    elif size == "day":                                                                # air for the cab: a louvre in the panel behind the door
        slot = rounded(rect(-.335, 1.95, -.095, 2.50, 0), .03, 4)
        s.sunk("SIDE LOUVRE", slot, "side", .040, "black", "black", hole=False, r=.005)
        for z in np.arange(1.985, 2.48, .060):
            s.strip("LOUVRE BLADE", "black", [(-.325, z), (-.105, z)], [(-.036, .030), (-.030, .034), (-.001, .004), (-.004, -.002)], "side")
    # ---- black round the screen
    top = B.top - .165
    s.panel("HEADER", sym([(0, 2.672), (1.5, 2.672), (1.5, top + .02), (0, top + .035)]), mat="gloss", deep=B.nose - .985, r=.006, lift=.008, depth=.03)
    s.panel("PILLAR TRIM", rect(.9, 1.992, 1.5, 2.668, 0), "pair", "black", B.nose - 1.080, r=.004, lift=.004)
    s.panel("COWL", sym([(0, 1.70), (1.5, 1.70), (1.5, 1.988), (1.12, 1.988), (0, 1.958)]), mat="black", deep=B.nose - 1.105, r=.004)
    s.room("ENGINE ROOM", s.f(sym([(0, .1), (1.5, .1), (1.5, 1.262), (0, 1.262)]), B.nose - 1.090))      # tilted, nothing of the cab goes through the bumper
    s.panel("FRONT WALL", sym([(0, .1), (1.5, .1), (1.5, 1.70), (0, 1.70)]), mat="dark", deep=B.nose - 1.105, r=.002)
    c.back_fields(s, UNDER + .36, (2.762 if not long else 2.752) - .10)
    s.cut("ROOF", cutter(rect(-1.5, 2.762 if not long else 2.752, .980, 4.6, 0), SIDE, -1.7, 1.7), "body", gap=.008, r=.006, depth=.026, lift=.004)
    s.rest()
    s.strip("COWL LIP", "black", [(y, 1.966 + .02 * (abs(y) / 1.06) ** 3) for y in np.linspace(-1.02, 1.02, 21)], [(0, -.034), (.016, -.030), (.020, -.014), (.006, -.004), (0, -.004)])
    s.wipers(1.996, (.84, -.06), .72, .072)
    # ---- on the sides
    s.flare([p for p in over[2:-1] if p[1] > .81], w=.105, out=.045, to=max(-.62, B.rear + .06))
    s.rear_arch(-.02, .52, ARCH, 132, 178, y=1.235, wide=.12, thick=.060)
    s.strip("ROOF GUTTER", "black", [(max(B.rear + .10, -.72), 2.752), (.2, 2.742), (.70, 2.715), (.90, 2.655)], [(0, -.010), (.018, -.008), (.022, .004), (.014, .008), (0, .004)], "side")
    s.marker(min(-.09, B.rear / 2 - .02), 1.215 if long or previous else 1.375)                       # (0903b: a short cab has the arch's edge where a long one has its lamp)
    if mirrors == "camera":
        c.camera_wing(s, .92, 2.70)
    else:                                                                               # stout heads in a bow of tube, two feet on the pillar
        bow = [(1.03, 1.15, 2.600), (1.08, 1.30, 2.640), (1.10, 1.465, 2.600), (1.10, 1.485, 2.30), (1.10, 1.465, 1.955), (1.08, 1.30, 1.915), (1.055, 1.17, 1.950)]
        c.mirrors([((1.115, 1.375, 2.405), .40, .215, .13, 8, "black", ((-.46, .46),)), ((1.115, 1.375, 2.070), .20, .215, .12, 8, "black", ((-.44, .44),))],
                  [(bow, .017)], [((.10, .07, .09), (1.02, 1.145, 2.600)), ((.11, .07, .09), (1.05, 1.180, 1.950))])
    c.front_mirror(s, -.94, 2.72)
    c.visor(s, 2.755, 1.06, reach=.19, drop=.10, sag=.015, off=.055, feet=(.25, .66, .98), mat="smoke")
    s.roof_marker(.76, .90)
    c.hatch(s, .28)
    if beacons:
        c.beacons(s, B.rear + .16, .84)
    c.antenna(s, .66, .92)
    c.back_wall(s, tunnel=(.46, .28), intake=(-.90, 1.85, B.top - .10, .22, .36))
    if long:
        c.suspension(s, zf=1.064, x0=B.rear + .115, front=.86, kind="coil")
    else:                                                                               # the cab ends over the wheel
        c.suspension(s, zf=1.064, x0=min(B.rear - .10, -.44), front=.86, kind="coil", y=.495, wall=B.rear)
    c.inside(s, 1.33, 1.72, .92, seats=(max(B.rear + .57, .12), .60), wheel=.70, bunk=long, curtain=False, low=1.74, split_z=1.86, seat_z=1.28, upper=False, up=.10)
    liner(c)
    c.usual_mounts(s, bumper=.70, grille=None, over=2.73, roof=(.62, B.rear + .22))
    P, N = front_line(c.shells[1].S, [(0, 1.80)])
    c.mount("grille", P[0], N[0])
    return c.done(s, UNDER, open_doors, logo=[(k, .50, 1.67, .52, .20, None) for k in (1, -1)], pivot=c.pivot, tilt=55.0, hatch=((1.31, 0.0, 1.88), 100.0, ("HATCH", "GRILLE", "HATCH BAR")),
                  travel={"up": (-.022, .040), "nod": 1.0, "lean": 1.1})


def front(c, B):
    """Below the screen: the hatch with its black mask on the cab; on the frame the steel bumper in three, the lamps behind their bars, the skid plate, the tow eye, the steps."""
    P = B.piece(1.205, 1.868, 1.06, HATCH, wide=.004, rt=.014, rl=.012)
    dish, edge = shield(1.02, .98, 1.10, 1.95, .010, P.nose, ends=(1.215, 1.862), fade=(.16, .20))
    h = c.shell(P, height=dish, scores=edge)
    bars = [(-.052, -.010), (-.010, -.012), (.004, -.006), (.004, .006), (-.010, .012), (-.052, .010)]
    for n, o in (("GRILLE UPPER", UPPER), ("GRILLE LOWER", LOWER)):
        h.sunk(n, o, "front", .085, "black", "dark", r=.007, gap=.003)
        h.upright("GRILLE BAR", "gloss", o, np.linspace(-.80, .80, 17), bars, .016)
        z0, z1 = np.asarray(o)[:, 1].min(), np.asarray(o)[:, 1].max()
        h.across("GRILLE SLAT", "black", o, np.linspace(z0, z1, 6)[1:-1], [(-.020, -.004), (0, -.006), (.002, .001), (-.018, .008)], .058, n=11)
        h.frame("GRILLE FRAME", "black", o, [(-.030, -.004), (.004, -.004), (.012, .003), (.008, .016), (-.030, .018)])
    h.panel("GRILLE MASK", MASK, mat="gloss", deep=P.nose - 1.05, gap=.006, r=.006, depth=.03, lift=.012)
    h.panel("HATCH", sym([(0, 1.0), (1.5, 1.0), (1.5, 2.2), (0, 2.2)]), deep=P.nose - 1.0605, gap=0, r=.004, depth=.05)
    h.badge(1.780, .115)
    h.seal("HATCH SEAL", 1.100, 1.245, .030, 1.100)
    # ---- the bumper: a steel middle, two corners round the lamps, the plate under it
    Q = B.piece(.37, 1.170, .88, BUMPER, wide=.010, rt=.012, rl=.045, rows=(.46,), corner=.05)
    b = c.shell(Q, fixed=True)
    top = cutter([(0.8, -1.16), *((float(Q.front_at(y, Q.top - .06)), y) for y in np.linspace(-1.16, 1.16, 41)), (0.8, 1.16)], TOP, Q.top - .06, Q.top + .30)
    b.room("TILTING ROOM", lambda off=0.0: top(off - .045))                              # the cab's hinge arms go up through the bumper's top
    b.headlamp("HEAD LAMP", LAMP, depth=.15, tilt=.02, lift=-.012, way=(-1, -.5, 0), bezel="chassis", floor="dark",
               modules=[("dipped.L", "dipped", .862, .965, .058, True, .075), ("main.L", "main", 1.036, .965, .058, True, .085)],
               lines=[("drl.L", "daytime", [(.790, 1.108), (.95, 1.108), (1.112, 1.108), (1.146, 1.076), (1.148, .97), (1.148, .86)], .014, .020),
                      ("turn_front.L", "indicator", [(.825, .795), (.95, .795), (1.085, .795)], .013, .028), ("position.L", "front_position", [(.949, 1.040), (.949, .965), (.949, .890)], .007, .026)],
               fins=[([(.949, .84), (.949, .96), (.949, 1.08)], .09, .009), ([(.79, .842), (.95, .842), (1.13, .842)], .08, .007)])
    b.sunk("INTAKE", MOUTH, "front", .155, "black", "dark")
    b.sunk("FOG LAMP POCKET", rounded(rect(.800, .575, 1.040, .690, 0), .022, 4), "pair", .080, "black", "black", way=(-1, 0, 0), lift=.026)
    b.sunk("TOW EYE POCKET", rounded(rect(-.095, .640, .095, .775, 0), .03, 4), "front", .110, "black", "dark", lift=0)
    b.panel("SKID PLATE", sym(rounded([(0, .1), (.70, .1), (.70, .400), (.610, .560), (0, .560)], [0, 0, .03, .04, 0], 4)), mat="alu", deep=Q.nose - .90, gap=.010, r=.006, depth=.05, lift=.012)
    # each corner in two: the steel foot, which stands out most, and over it the lamp's surround in the cab's colour
    foot = rounded([(.755, .20), (1.5, .20), (1.5, .785), (1.180, .785), (1.150, .735), (.800, .735), (.715, .66), (.715, .40)], [0, 0, 0, .01, .01, .02, .03, 0], 4)
    b.panel("BUMPER CORNER", foot, "pair", "black", deep=Q.nose - .930, gap=.010, r=.010, depth=.045, lift=.030)
    b.panel("BUMPER LAMP PANEL", rounded([(.745, .735), (1.5, .735), (1.5, 1.4), (.715, 1.4), (.715, .80)], [.01, 0, 0, 0, .03], 4), "pair", deep=Q.nose - 1.114, gap=.010, r=.007, depth=.045, lift=.006)
    if c.near:                                                                         # its bolts
        P, N = front_line(b.S, [(k * y, z) for y, z in ((.10, .425), (.34, .425), (.58, .425), (.30, .535), (.52, .535)) for k in (1, -1)])
        c.fixed += [dress(b.S, "SKID BOLT", "steel", p + n * .012, n, (.024, .024, .010), .004) for p, n in zip(P, N)]
    b.sunk("PLATE RECESS", rounded(rect(.140, .600, .640, .735, 0), .015, 4), "front", .008, "black", "black", hole=False, r=.004)
    b.panel("BUMPER", sym([(0, .1), (.90, .1), (.90, 1.5), (0, 1.5)]), mat="black", deep=Q.nose - 1.098, r=.005, depth=.05)
    b.backing(.060)
    b.mesh("INTAKE MESH", "black", MOUTH, .110, (.075, .050), .009, 0)
    b.across("INTAKE SLAT", "black", MOUTH, (.940, 1.040), [(-.090, -.012), (-.004, -.022), (.006, -.014), (.006, .012), (-.004, .020), (-.090, .012)], .030)
    b.frame("INTAKE FRAME", "black", MOUTH, [(-.05, -.005), (.012, -.005), (.024, .004), (.018, .030), (-.05, .034)])
    b.radiator(MOUTH, .140, .985)
    # the guard bars before the lamps, on two feet each
    bars = []
    for z in (.875, 1.030):
        y = np.linspace(.755, 1.160, 7)
        x = Q.front_at(y, z) + .036
        x[0], x[-1] = x[0] - .028, x[-1] - .028
        bars.append(tube("LAMP GUARD", "chassis", np.stack([x, y, 0 * y + z], 1).tolist(), .0095, 8, spline=2))
    for y in (.895, .998):
        bars.append(tube("LAMP GUARD", "chassis", [(float(Q.front_at(y, z)) + .036, y, z) for z in (.855, .95, 1.050)], .0075, 7))
    x = float(Q.front_at(.92, .632))
    for y in (.865, .975):
        bars += [revolve("FOG LAMP", "reflector", [(0, -.045), (.036, -.030), (.045, .004), (.040, .006), (0, -.025)], 18, "x").moved(t=(x - .036, y, .632)), revolve("FOG LAMP RIM", "gloss", [(.040, .006), (.047, .004), (.047, -.030), (.040, -.030)], 18, "x").moved(t=(x - .022, y, .632)),
                 revolve("FOG LAMP GLASS", "lens_glass", [(0, .008), (.026, .005), (.040, -.002), (.040, -.008)], 18, "x").moved(t=(x - .032, y, .632))]
    c.pair(bars, (), True)
    # the tow eye with its pin
    x = float(Q.front_at(0, .70))
    ring = [(x - .015 + .046 * np.cos(a), 0.0, .706 + .046 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 15)]
    c.fixed += [tube("TOW EYE", "steel", ring, .019, 8), rbox("TOW EYE", "castiron", (.05, .05, .07), (x - .088, 0, .706), .008, 1), revolve("TOW PIN", "steel", [(0, .085), (.013, .085), (.013, -.085), (0, -.085)], 10, "y").moved(t=(x - .040, 0, .706))]
    plate_ = len(c.fixed)
    b.plate(.668, out=.006)
    for p in c.fixed[plate_:]:
        p.V[:, 1] += .390
        p.V[:, 0] += float(Q.front_at(.39, .668) - Q.front_at(0, .668))
    # ---- the steps
    T = B.piece(.40, .758, .56, [(z, 1.36) for z in (.3, .9)], wide=.026, rt=.016, rl=.03)
    t = c.shell(T, fixed=True)
    t.steps(rounded([(.735, .480), (.915, .480), (.915, .790), (.715, .790)], [.02, .02, .02, .02], 4), (.520,), mat="alu")
    t.cut("STEP HOUSING", t.s2(rect(.655, .1, .940, 1.0, 0)), "black", r=.010, depth=.04)
    c.pair([rbox("LOW STEP", "alu", (.20, .19, .022), (.820, 1.120, .350), .004, 1)] + [rbox("LOW STEP STRAP", "chassis", (.012, .16, .15), (q, 1.120, .415), .003, 0) for q in (.722, .918)], (), True)


def liner(c):
    """The wheel house: a dark shell over the wheel and the rubber flap behind it."""
    for k in (1, -1):
        f = fender_liner(-.02, .52, ARCH - .015, .72, 1.13, -4, 184, 30 if c.near else 10)
        c.fixed.append(f if k > 0 else f.mirrored())
        c.fixed.append(rbox("MUD FLAP", "black", (.012, .40, .44), (-ARCH - .02, k * 1.0, .47), .004, 1))


CAB = CabType("site", "Building site", (CabSize("day", "Day cab"), CabSize("short_day", "Short day cab"), CabSize("sleeper_low", "Low sleeper")), make, "RAL 1021", 1.064, AZ, .538)


# --------------------------------------------------------------------------------------------- in the frame of a truck (tasks/0883/TRUCK-API.md)
FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
SIZE = {"day": "day", "short_day": "short_day", "sleeper": "sleeper_low"}


def seam(v):
    B = body(SIZE[v.cab_size])
    mounts = {"roof_front": Mount((.66, 0.0, B.top - .025), half=.80, deep=.09), "roof_rear": Mount((B.rear + .22, 0.0, B.top - .012), half=1.0, deep=.15),
              "screen": Mount((1.25, 0.0, 2.74), FORE, 1.05, .09), "bumper": Mount((1.54, 0.0, .80), FORE, 1.05, .32), "grille": Mount((1.42, 0.0, 1.50), FORE, 1.05, .23),
              "back": Mount((B.rear, 0.0, 1.8), (-1.0, 0.0, 0.0), 1.0, .5)}
    if v.cab_size != "short_day":                                                      # there is nothing behind its door
        mounts["door"] = Mount((B.rear + .21, 1.225, 1.95), LEFT, .18, .60)
    return Seam(back=B.rear, roof=B.top + .05, front=1.56, width=2.51, frame=1.064, side=-.93, behind=.32 if v.cab_size == "short_day" else .22, mounts=mounts)


def _behind(v):
    """The place of the air deflectors: a strip behind the back wall and the room over the roof."""
    rear, top, _roof = SIZES[SIZE[v.cab_size]]
    at = (rear, 1.18, 2.1)
    return {"at": at, "outline": about(at, ((rear - .23, 1.38), (rear + .12, 1.38), (rear + .12, top + .02), (.50, top + .02), (.50, 3.95), (rear - .23, 3.95)), "side")}


# what stands where on it and can be changed for another (task 0903b; the numbers of the front: tools/cab_slots.py)
_T = ("truck", "now", "site", "lamps_in_bumper")
SLOTS = (
    Slot("bumper", (1.51, 0, .77), ((1.23, -.4), (1.23, .4), (-1.23, .4), (-1.23, -.4)),
         drawn=("BUMPER", "SKID", "TOW", "PLATE RECESS", "NUMBER PLATE"), on="frame", room=(.22, .22), tags=_T,
         bow=((-1.23, -.30), (-1.193, -.21), (-1.132, -.117), (-1.045, -.052), (-.922, -.026), (-.738, -.017), (-.43, -.005), (0, 0), (.43, -.005), (.738, -.017), (.922, -.026), (1.045, -.052), (1.132, -.117), (1.193, -.21), (1.23, -.30)),
         lean=((-.33, -.108), (-.198, 0), (-.066, .001), (.066, -.008), (.198, -.036), (.33, -.05))),
    Slot("intake", (1.472, 0, .99), ((.599, -.143), (.665, -.084), (.665, .104), (.62, .144), (-.62, .144), (-.665, .104), (-.665, -.084), (-.599, -.143)),
         drawn=("INTAKE",), on="frame", inside="bumper", room=(.21, .07), tags=_T,
         bow=((-.668, -.015), (-.648, -.014), (-.615, -.013), (-.568, -.011), (-.501, -.009), (-.401, -.006), (-.234, -.002), (0, 0), (.234, -.002), (.401, -.006), (.501, -.009), (.568, -.011), (.615, -.013), (.648, -.014), (.668, -.015)),
         lean=((-.125, .023), (-.075, .011), (-.025, .003), (.025, -.003), (.075, -.009), (.125, -.013))),
    Slot("headlamps", (1.445, .97, .95), ((-.169, -.186), (.139, -.186), (.194, -.132), (.202, -.111), (.2, .139), (.159, .186), (-.193, .186), (-.205, .168), (-.203, -.152)),
         drawn=("HEAD LAMP", "DAY LIGHT", "LAMP GUARD"), pair=True, on="frame", inside="bumper", form="site", room=(.20, .08), tags=_T,
         bow=((-.205, .013), (-.164, .011), (-.123, .009), (-.082, .007), (-.041, .004), (0, 0), (.041, -.009), (.082, -.024), (.123, -.048), (.164, -.089), (.205, -.171)),
         lean=((-.168, .033), (-.101, .022), (-.034, .006), (.034, -.005), (.101, -.013), (.168, -.019))),
    Slot("foglamps", (1.485, .92, .632), ((-.12, -.057), (.12, -.057), (.12, .058), (-.12, .058)),
         drawn=("FOG LAMP",), pair=True, on="frame", inside="bumper", room=(.12, .06), tags=_T,
         bow=((-.12, .007), (-.096, .006), (-.072, .004), (-.048, .003), (-.024, .002), (0, 0), (.024, -.001), (.048, -.004), (.072, -.008), (.096, -.014), (.12, -.022)),
         lean=((-.037, 0), (-.022, .001), (-.007, .001), (.008, 0), (.023, 0), (.038, 0))),
    Slot("hatch", (1.37, 0, 1.537), ((1.19, -.332), (1.19, .331), (-1.19, .331), (-1.19, -.332)),
         drawn=("HATCH", "BADGE"), room=(.12, .07), tags=_T,
         bow=((-1.19, -.21), (-1.154, -.127), (-1.095, -.066), (-1.011, -.037), (-.892, -.028), (-.714, -.018), (-.416, -.006), (0, 0), (.416, -.006), (.714, -.018), (.892, -.028), (1.011, -.037), (1.095, -.066), (1.154, -.127), (1.19, -.21)),
         lean=((-.292, .019), (-.175, .012), (-.059, .004), (.058, -.004), (.174, -.013), (.291, -.027))),
    Slot("grille", (1.372, 0, 1.494), ((.799, -.217), (.887, -.161), (.904, -.141), (.952, .137), (.951, .155), (.917, .212), (.908, .216), (-.908, .216), (-.917, .212), (-.951, .155), (-.952, .137), (-.904, -.141), (-.887, -.161), (-.799, -.217)),
         drawn=("GRILLE",), inside="hatch", room=(.12, .06), tags=_T,
         bow=((-.952, -.03), (-.923, -.029), (-.876, -.026), (-.809, -.022), (-.714, -.017), (-.571, -.011), (-.333, -.003), (0, 0), (.333, -.003), (.571, -.011), (.714, -.017), (.809, -.022), (.876, -.026), (.923, -.029), (.952, -.03)),
         lean=((-.199, .014), (-.12, .009), (-.04, .003), (.039, -.002), (.119, -.007), (.198, -.013))),
    Slot("visor", (1.192, 0, 2.72), corners(-1.045, -.085, 1.045, .15),
         drawn=("SUN VISOR",), open=False, room=(.10, .30), bare=True, tags=_T,
         bow=((-1.065, -.076), (-1.033, -.058), (-.98, -.043), (-.905, -.036), (-.799, -.028), (-.639, -.018), (-.373, -.006), (0, 0), (.373, -.006), (.639, -.018), (.799, -.028), (.905, -.036), (.98, -.043), (1.033, -.058), (1.065, -.076)),
         lean=((-.04, .007), (-.024, .004), (-.008, .001), (.008, -.002), (.024, -.006), (.04, -.012))),
    Slot("mirrors", (1.05, 1.142, 2.32), corners(-.17, -.47, .34, .47), look="side", drawn=("MIRROR",), pair=True, on="door_fl", open=False, room=(.05, .55), tags=(*_T, "long_arm"),
         bow=((-.17, 0), (0, 0), (.34, -.03)), lean=((-.47, .026), (0, 0), (.47, -.022))),
    Slot("steps", (.798, 1.22, .55), corners(-.145, -.215, .145, .215), look="side", drawn=("STEP", "LOW STEP"), pair=True, on="frame", room=(.42, .06), tags=_T),
    Slot("arches", (-.02, 1.206, .52), band(0, 0, .655, .82, 25, 118), look="side", drawn=("ARCH FLARE",), pair=True, open=False, room=(.10, .10), tags=_T),
    Slot("deflectors", (-.42, 1.18, 2.1), corners(-.23, -.72, .92, 1.85), look="side", pair=True, open=False, room=(1.25, .05), tags=_T, sized=_behind,
         lean=((-.9, .026), (-.2, .012), (0, 0), (.3, -.015), (.8, -.06))),
    Slot("markers", (-.235, 1.206, 1.215), corners(-.066, -.021, .066, .021), look="side", drawn=("SIDE MARKER",), pair=True, open=False, room=(.03, .05), tags=_T, sized=lambda v: {"at": (min(-.09, SIZES[SIZE[v.cab_size]][0] / 2 - .02), 1.206, 1.215 if v.cab_size == "sleeper" else 1.375)}),
)
MODULE = Module("site", "Building site", lambda v: cab_kit.for_slots(cab_kit.as_module("site", v, SIZE[v.cab_size], beacons=False, previous=v._got.get("previous", False))), version=2, moves=("HATCH", "GRILLE", "HATCH BAR"), asks=("doors",), seam=seam, sizes=("day", "short_day", "sleeper"),
                tyre=(.49, .56), gives=("air_intake",), tonnes=.10, colour="RAL 1021", often=3, waist=lambda v: 1.45, about="Building-site truck, high on its wheels", offered=True, slots=SLOTS, hinges={"door_fl": Door((1.07, 1.19, 0), "z", -79)},
                usual={"axles": "6x4", "body": "tipper", "tyre": "315/80R22.5", "tread": "site", "rim": "site", "springs": "steel", "left": ("battery", "toolbox"), "right": ("tank",), "behind": ("stack",), "roof": ("beacons",)})
