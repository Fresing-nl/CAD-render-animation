"""Type 5: electric (task 0883d). A cab that needs no air for an engine: a closed, smooth face, one thin line of light across it, black glass round the screen, cameras for
mirrors. Its sizes were measured on Volvo's drawings of such trucks (tasks/0883/REF-cabs.md); its face is ours. x forward from the front axle, z up from the road, metres.

One shell in four rows: day, sleeper and high differ behind the door and over the screen; **low entry** is the sleeper's shell 0.50 m further forward and 0.27 m lower, so that one
steps in ahead of the wheel. Built as ``long_round.py`` is: read that first."""
from __future__ import annotations

import functools

from dataclasses import dataclass

import numpy as np

from .. import cab_kit
from ..cab_kit import Body, Cab, CabSize, CabType, arc, cross, doorway, less, pressing, shield, sym
from ..kit import FRONT, SIDE, TOP, Door, cutter, plate, rbox, rect, rounded, tube
from ..slots import Slot, about, corners
from ..truck_frame import Cab as Module, Mount, Seam
from ..wheels import fender_liner


@dataclass(frozen=True)
class Row:
    """What differs between the sizes. The tables of the shell are drawn for the day cab: ``dx``, ``dz`` = where it stands."""
    rear: float                                                                    # its back wall, before it is moved
    top: float
    roof: tuple
    over: tuple                                                                    # the front over the screen (z, x)
    dx: float = 0.0
    dz: float = 0.0


LOW_ROOF = ((-.9, 2.950), (-.74, 2.953), (-.2, 2.966), (.40, 2.964), (.69, 2.935), (.90, 2.895), (1.06, 2.845), (1.2, 2.77))
LOW_OVER = ((2.80, 1.158), (2.90, 1.120), (3.05, 1.02))
ROWS = {
    "day": Row(-.42, 2.966, LOW_ROOF, LOW_OVER),
    "sleeper": Row(-.86, 2.966, LOW_ROOF, LOW_OVER),
    "high": Row(-.86, 3.350, ((-.9, 3.345), (-.2, 3.35), (.08, 3.34), (.25, 3.322), (.51, 3.268), (.79, 3.178), (.95, 3.105), (1.08, 3.03), (1.2, 2.95)), ((2.85, 1.142), (3.03, 1.092), (3.2, 1.02))),
    "low_entry": Row(-.836, 2.966, LOW_ROOF, LOW_OVER, .497, -.272),
}
HATCH = [(1.170, 1.350), (1.30, 1.357), (1.5, 1.353), (1.62, 1.345), (1.690, 1.334)]
CORE = [(.24, 1.02), (1.0, 1.05), (1.10, 1.12), (1.16, 1.235), (1.5, 1.255), (1.62, 1.262), (1.68, 1.285), (1.72, 1.315), (1.76, 1.324), (1.80, 1.3128), (1.832, 1.309), (1.952, 1.2936), (2.072, 1.2774), (2.192, 1.2603), (2.312, 1.2424), (2.432, 1.2237), (2.542, 1.2058), (2.653, 1.1871)]                                    # from 1.832 the screen: one even bend
# the lower part: for the three that stand over the wheel, and for the one one steps into ahead of it (as they stand, not moved)
BUMPER = {False: [(.33, 1.27), (.40, 1.335), (.46, 1.358), (.60, 1.363), (.85, 1.361), (1.02, 1.352), (1.140, 1.338)],
          True: [(.30, 1.80), (.345, 1.945), (.38, 1.969), (.45, 1.969), (.50, 1.930), (.56, 1.902), (.70, 1.893), (.874, 1.880)]}
LAMP = {False: rounded([(.862, .600), (1.075, .600), (1.150, .690), (1.165, .985), (1.120, 1.030), (.925, 1.030)], [.03, .05, .05, .04, .04, .04], 5),
        True: rounded([(.842, .530), (1.110, .530), (1.160, .580), (1.166, .765), (1.130, .800), (.900, .800)], [.03, .04, .04, .035, .035, .04], 5)}
MOUTH = {False: sym(rounded([(0, .500), (.560, .500), (.640, .560), (.690, .735), (0, .735)], [0, .05, .06, .035, 0], 5)),
         True: sym(rounded([(0, .560), (.560, .560), (.620, .590), (.655, .705), (0, .705)], [0, .03, .04, .03, 0], 5))}
TRAY = sym(rounded([(0, 1.250), (.730, 1.250), (.835, 1.310), (.865, 1.490), (.835, 1.520), (0, 1.520)], [0, .06, .06, .035, .03, 0], 6))
PLATE = sym(rounded([(0, 1.272), (.722, 1.272), (.812, 1.325), (.838, 1.480), (.815, 1.500), (0, 1.500)], [0, .05, .05, .025, .02, 0], 6))
AZ, UNDER = .496, 1.070
FOLDS = [([(-.86, 1.500), (-.01, 1.345), (1.12, 1.070)], .018, .035, .24), ([(-.86, 2.05), (0, 1.83), (1.12, 1.625)], .012, .035, .20)]


MARKER = {"day": (-.290, 1.252), "sleeper": (-.470, 1.190), "high": (-.470, 1.190), "low_entry": (-.195, 1.236)}               # the amber lamp on the side: ahead of the back wall's corner, clear of the arch


@functools.lru_cache(8)                                          # (asked for at every layout of a truck)
def body(size) -> Body:
    r = ROWS[size]
    x, z = lambda q: round(q + r.dx, 4), lambda q: round(q + r.dz, 4)
    return Body(
        front=[(z(a), x(b)) for a, b in (*CORE, *r.over)], roof=[(x(a), z(b)) for a, b in r.roof],
        half=[(x(a), b) for a, b in ((-1.4, 1.216), (-.9, 1.222), (.2, 1.222), (.7, 1.215), (1.0, 1.202), (1.2, 1.192), (1.6, 1.177))],
        tuck=[(.24 if a == .24 else z(a), b) for a, b in ((.24, .985), (.5, 1.0), (1.4, 1.0), (1.8, .996), (2.2, .986), (2.65, .968), (3.0, .950), (3.4, .925))],
        bow=[(.24, .040), (z(1.68), .044), (z(1.9), .050), (z(2.65), .050), (z(3.2), .055)],
        corner=[(.24, .21), (z(1.65), .22), (z(1.85), .185), (z(2.65), .170), (z(3.2), .17)],
        back=[(z(1.07), x(r.rear)), (z(1.9), x(r.rear + .015)), (z(2.65), x(r.rear + .045)), (z(3.35), x(r.rear + .085))], rt=.115, rb=.030, crown=.040,
        rows=tuple(z(q) for q in (1.655, 1.69, 1.72, 1.745, 1.78, 1.81, 1.84)))


def make(size="day", level="close", split=False, open_doors=(), mirrors="camera", free=9.0):
    r, c, B = ROWS[size], Cab(level), body(size)
    low, long, dx, dz = r.dx > 0, r.rear < -.6, r.dx, r.dz
    c.pivot = (1.655, 0.0, .760) if low else (1.150, 0.0, 1.020)
    c.swing = bool(split or open_doors)
    F = lambda o: np.asarray(o, float) + [0, dz]                                    # an outline on the front, on the side: moved with the shell          # noqa: E731
    S = lambda o: np.asarray(o, float) + [dx, dz]                                                                                                       # noqa: E731
    height, scores = pressing(lines=[([tuple(S(p)) for p in line], a, b, w) for line, a, b, w in FOLDS])
    s = c.shell(B, height=height, scores=scores, keep=.66, tol=.0011)
    s.under, top = UNDER, B.top
    foot, ra, end = (.60, .640, 142) if low else (.665, .668, 122)                  # the arch: its front foot, its radius, where it runs into the lower edge
    over = [(foot, .20), (foot, .50)] + arc(-.02, .50, ra, 14 if low else 6, end, 30) + [(-1.5, UNDER if not low else .92)]
    s.arch(over, trim=0)
    s.room("UNDERSIDE", cutter(rect(foot - .10, .1, 2.6, .492 if low else .660, 0), SIDE, -1.7, 1.7))
    s.room("FRAME ROOM", cutter(rect(-.60, .1, .60, UNDER, .03, 3), FRONT, -1.2, 1.30 + dx))          # room for rails and drive unit
    front(c, B, low, F)
    # ---- the screen and the windows
    screen = sym(rounded([(0, 1.830), (.72, 1.834), (1.06, 1.852), (1.169, 1.862), (1.114, 2.655), (0, 2.655)], [0, .4, .3, .030, .045, 0], 6))
    s.pane("WINDSCREEN", F(screen), "front", .038, lift=-.010)
    glass = rounded([(.055, 1.890), (.62, 1.745), (.985, 1.700), (1.000, 1.95), (.952, 2.300), (.895, 2.440), (.70, 2.520), (.055, 2.556)], [.05, .5, .05, .4, .15, .10, .25, .05], 6)
    s.pane("DOOR GLASS", S(glass), "side", .032, lift=-.014)
    if long:                                                                        # black glass behind the door: with a pattern of short dashes, denser to the front
        quarter = rounded([(-.075, 1.950), (-.075, 2.565), (-.415, 2.560), (-.700, 2.175), (-.660, 2.105)], [.035, .045, .10, .07, .05], 6)
        s.pane("QUARTER WINDOW", S(quarter), "side", .030, lift=-.012)
    a_ = cross(np.array(over + [(-1.5, -1), (foot, -1)]))
    big = lambda q: max(a_.offset(q).to_polygons(), key=len)                                                                                            # noqa: E731
    if low:
        door = [(.487, 1.0), (.487, 2.372), (1.15, 2.336), (1.39, 2.275), (1.497, 2.190), (1.560, 1.83), (1.594, 1.45), (1.594, .490), (.55, .550)]
    else:
        door = [(-.010, 1.0), (-.010, 2.645), (.66, 2.608), (.895, 2.547), (1.000, 2.462), (1.063, 2.10), (1.098, 1.72), (1.098, .655), (.5, .715)]
    door = less(rounded(door, [0, .035, .25, .12, .10, .4, .3, .03, 0], 6), big(.050))
    s.handle(.190 + dx, 1.505 + dz, rise=-.018)
    trim = [(.03, 1.0), (.03, 1.215), (1.074, .985), (1.074, .690), (.5, .750)] if not low else [(.53, .80), (.53, .965), (1.572, .760), (1.572, .520), (.55, .580)]
    s.over("DOOR TRIM", s.s2(less(rounded(trim, [0, .04, .04, .03, 0], 5), big(.085))), "body" if not low else "gloss", lift=.012, r=.006, depth=.012)
    c.door(s, door, (1.075 + dx, 1.195), degrees=82 if low else 79)
    # ---- where it is charged: a flap on the driver's side, its catch beside it (on both sides: the skins are mirror images)
    if long:
        s.sunk("FLAP CATCH", rounded(rect(-.505 + dx, 1.630 + dz, -.385 + dx, 1.664 + dz, 0) if not low else rect(.015, 1.436, .135, 1.470, 0), .013, 4), "side", .020, "gloss", "dark", gap=.002, r=.003, hole=False)
        s.panel("LOCKER FLAP", rounded(rect(-.785 + dx, 1.395 + dz, -.085 + dx, 1.700 + dz, 0) if not low else rect(-.255, 1.262, .405, 1.500, 0), .028), "side", gap=.007, r=.005, depth=.028, lift=.002)
    # ---- one black visor: the band over the screen, the pillars, the shelf the wipers stand on
    hi = r.top > 3.2
    if hi:                                                                          # the high roof: a lit name board between two lamps
        board = sym(rounded([(0, 2.735), (.70, 2.735), (.745, 2.945), (0, 2.975)], [0, .03, .03, 0], 4))
        s.sunk("NAME BOARD", board, "front", .028, "gloss", "smoke", deep=B.nose - .97, hole=False, r=.005)
        s.sunk("ROOF LAMP POCKET", rounded([(.82, 2.750), (.985, 2.750), (.970, 2.930), (.835, 2.940)], .02, 4), "pair", .050, "gloss", "dark", deep=B.nose - .93, hole=False, r=.004)
        for k in (1, -1):
            s.strip("ROOF LAMP", "chrome", [(k * .902, 2.765), (k * .902, 2.925)], [(-.036, -.008), (-.014, -.006), (-.014, .006), (-.036, .008)])
    edge = top - (.300 if hi else .150)
    head = sym(rounded([(0, 2.661), (1.5, 2.661), (1.5, edge - dz if not low else edge - dz), (.9, edge - dz + .012), (0, edge - dz + .030)], [0, 0, 0, .3, 0], 6))
    s.panel("HEADER", F(head), mat="gloss", deep=B.nose - .955 - dx, r=.006, lift=.008, depth=.03)
    s.panel("PILLAR TRIM", F(rect(.9, 1.868, 1.5, 2.657, 0)), "pair", "gloss", B.nose - 1.092 - dx, r=.004, lift=.004)
    s.panel("COWL", F(sym([(0, 1.60), (1.5, 1.60), (1.5, 1.858), (1.166, 1.858), (0, 1.823)])), mat="gloss", deep=B.nose - 1.112 - dx, r=.004)
    s.room("ENGINE ROOM", s.f(sym([(0, .1), (1.5, .1), (1.5, (1.060 if low else 1.232)), (0, (1.060 if low else 1.232))]), B.nose - 1.100 - dx))      # tilted, nothing of the cab goes through the bumper
    s.panel("FRONT WALL", F(sym([(0, -.2), (1.5, -.2), (1.5, 1.60), (0, 1.60)])), mat="dark", deep=B.nose - 1.112 - dx, r=.002)
    c.back_fields(s, UNDER + .36, 2.665 + dz - .10)
    s.cut("ROOF", cutter(rect(-1.5, 2.668 + dz, .955 + dx, 4.6, 0), SIDE, -1.7, 1.7), "body", gap=.008, r=.006, depth=.026, lift=.004)
    s.rest()
    s.strip("COWL LIP", "black", [(y, 1.829 + dz + .022 * (abs(y) / 1.06) ** 3) for y in np.linspace(-1.06, 1.06, 21)], [(0, -.034), (.016, -.030), (.020, -.014), (.006, -.004), (0, -.004)])
    s.wipers(1.860 + dz, (.88, -.06), .76, .075)
    # ---- on the sides
    s.flare([(foot, .505), *over[2:-1]] if low else [p for p in over[2:-1] if p[1] > .668], w=.072, out=.026, to=max(-.60, B.rear + .06))
    if low:                                                                         # the pressed side bulges over this arch: the edge stands clear of it
        for p in c.out:
            if p.name == "ARCH FLARE":
                p.V[:, 1] += np.sign(p.V[:, 1]) * .011
    s.rear_arch(-.02, .50, ra, 146 if low else 133, 178)
    s.strip("ROOF GUTTER", "body", [tuple(S(p)) for p in ((max(r.rear + .10, -.70), 2.660), (-.1, 2.654), (.40, 2.638), (.70, 2.610), (.88, 2.558))], [(0, -.010), (.015, -.008), (.019, .004), (.012, .008), (0, .004)], "side")
    s.marker(*MARKER[size])
    if mirrors == "camera":
        c.camera_wing(s, .88 + dx, 2.660 + dz)
    else:
        c.mirrors([((1.110 + dx, 1.375, 2.300 + dz), .42, .225, .16, 14, "gloss", ((-.46, .46),)), ((1.110 + dx, 1.375, 1.965 + dz), .21, .225, .15, 14, "gloss", ((-.44, .44),))],
                  [([(1.00 + dx, 1.14, 2.515 + dz), (1.09 + dx, 1.24, 2.545 + dz), (1.125 + dx, 1.33, 2.53 + dz), (1.13 + dx, 1.37, 2.48 + dz)], .016), ([(1.07 + dx, 1.17, 1.79 + dz), (1.115 + dx, 1.27, 1.80 + dz), (1.13 + dx, 1.33, 1.83 + dz), (1.13 + dx, 1.37, 1.88 + dz)], .016)],
                  [((.12, .08, .10), (.995 + dx, 1.155, 2.51 + dz)), ((.13, .07, .08), (1.055 + dx, 1.190, 1.79 + dz)), ((.09, .10, .05), (1.125 + dx, 1.375, 2.085 + dz))])
    n = len(c.out)
    c.front_mirror(s, -.96, 2.700 + dz)
    for p in c.out[n:]:                                                             # it stays when the ones at the doors are changed
        p.name = "KERB " + p.name
    if not low:
        c.visor(s, 2.730, 1.07, reach=.16, drop=.10, sag=.018, off=.052, feet=(.22, .66, 1.0))
        own_feet(c)
    s.roof_marker((.70 if hi else .78) + dx, .905)
    c.hatch(s, (.16 if hi else .22) + dx)
    c.antenna(s, .66 + dx, .94), c.antenna(s, .60 + dx, -.94, .16)
    if (reach := min(.42, free - .17)) > .15 and not low and size != "day":         # as long as there is room before the body or the crane
        c.deflectors(s, UNDER - .02, top - .12, reach)
        for p in c.out:                                                             # the soft strip lies behind the fold pressed into the side
            if p.name == "FAIRING SEAL":
                p.V[:, 1] -= np.sign(p.V[:, 1]) * .013
    c.back_wall(s, tunnel=(.46, .26))
    if c.near and free > .55:                                                       # a tractor: a hoop on the frame holds the board with the trailer's plugs; the cab tilts away from it
        x = B.rear - behind(size) + .012
        c.fixed.append(tube("PLUG BOARD HOOP", "chassis", [(x, -.40, .98), (x, -.40, 1.62), (x, -.375, 1.685), (x, -.31, 1.71), (x, .31, 1.71), (x, .375, 1.685), (x, .40, 1.62), (x, .40, .98)], .019, 10))
    if long and not low:
        c.suspension(s, zf=.985, x0=max(B.rear + .12, -.735), front=.80)
    else:                                                                           # the day cab and the low one end over the wheel: springs behind the back wall, close to the rails
        c.suspension(s, zf=.985, x0=min(B.rear - .10, -.44), front=1.30 if low else .80, y=.495, wall=B.rear)
    c.inside(s, 1.225 if not low else 1.075, 1.600 + dz, .88 + dx, seats=(max(B.rear + .58, .16) if not low else .652, .60), wheel=.66 + dx, bunk=long and not low, curtain=long and not low, low=1.60 + dz, split_z=1.72 + dz,
             seat_z=1.165 if not low else .905, upper=hi, shelf=2.72 if hi else None, up=.10)
    # nobody looks through the joint where the hatch, the door and the wheel arch come together
    c.pair([rbox("HATCH SEAL", "rubber", (.030, .05, .11), (1.094 + dx, 1.107, 1.235 + dz), .004, 0), rbox("HATCH SEAL", "rubber", (.034, .05, .07), ((-.006, 1.150, 1.260) if not low else (.491, 1.150, .985)), .004, 0)])
    doorway(c, s, .60 + dx, 1.50 + dz, 1.27 + dz)
    for p in c.fixed:                                                               # the shield against daylight stands between the cab's round corner and the lamps
        if p.name == "ENGINE SHIELD" and abs(p.V[:, 1].mean()) > .5:
            p.V[:, 0] += .066
    liner(c, ra, 14 if low else -4)
    c.usual_mounts(s, bumper=.44 if not low else .42, grille=1.40 + dz, over=2.74 + dz, door=(.55 + dx, 1.45 + dz), roof=(.62 + dx, B.rear + .26))
    P, N = c.shells[1].on_front([(0, 1.38 + dz)])
    c.mount("grille", P[0], N[0])
    c.mount("bumper", (1.380, 0, .74) if not low else (1.980, 0, .59), (1, 0, 0))
    return c.done(s, UNDER, open_doors, logo=[(k, .50 + dx, 1.56 + dz, .56, .20, None) for k in (1, -1)], pivot=c.pivot, tilt=50.0 if low else 45.0,
                  hatch=((1.26 + dx, 0.0, 1.715 + dz), 100.0, ("HATCH", "GRILLE", "LIGHT LINE")), travel={"up": (-.020, .045), "nod": 1.0, "lean": 1.0})


def front(c, B, low, F):
    """Below the screen: the closed hatch with its tray and its line of light, which goes with the cab; on the frame the bumper in three pieces, its lip, the steps."""
    dx, dz = (ROWS["low_entry"].dx, ROWS["low_entry"].dz) if low else (0.0, 0.0)
    # ---- the hatch: over it the line of light in its groove, in the middle a tray with a closed plate, pressed with short dashes
    P = B.piece(1.170 + dz, 1.692 + dz, 1.100 + dx, [(z + dz, x + dx) for z, x in HATCH], wide=.004, rt=.014, rl=.014, rows=(1.555 + dz, 1.62 + dz))
    dish, edge = shield(1.02, 1.06, 1.05 + dz, 1.80 + dz, .009, P.nose, ends=(1.195 + dz, 1.545 + dz), to=1.09, fade=(.10, .05))
    h = c.shell(P, height=dish, scores=edge)
    line = F(sym(rounded([(0, 1.588), (1.052, 1.588), (1.070, 1.606), (1.052, 1.624), (0, 1.624)], [0, .016, .010, .016, 0], 4)))
    h.sunk("LIGHT LINE", line, "front", .024, "gloss", "gloss", hole=False, r=.003, gap=.003)
    day = [(y, 1.606 + dz) for y in np.linspace(.300, 1.030, 15)]                       # (only a bright line of glass: a daytime lamp may be 1.50 m high at most, UN R48)
    rod = [(-.024, -.0095), (-.017, -.0095), (-.0135, 0), (-.017, .0095), (-.024, .0095)]
    h.strip("LIGHT LINE MIDDLE", "lens_glass", [(y, 1.606 + dz) for y in np.linspace(-.285, .285, 9)], rod)
    h.strip("LIGHT LINE LAMP", "lens_white", day, rod, two=True)
    h.sunk("GRILLE", F(TRAY), "front", .026, "gloss", "black", shrink=.985, r=.007, hole=False)
    h.panel("HATCH", F(sym([(0, .9), (1.5, .9), (1.5, 2.2), (0, 2.2)])), deep=P.nose - 1.1005 - dx, gap=0, r=.004, depth=.05)
    # nothing goes in here: the plate is closed. Short upright ribs run in from its ends, further apart the nearer to the middle
    ribs_ = np.cumsum([.030 * 1.115 ** i for i in range(12)])
    h.upright("GRILLE RIB", "black", F(PLATE), [k * (.838 - q) for q in ribs_ for k in (1, -1)], [(-.024, -.0085), (-.010, -.0070), (-.006, -.0030), (-.006, .0030), (-.010, .0070), (-.024, .0085)], .004, lean=.030)
    h.badge(1.386 + dz, .130)
    h.seal("HATCH SEAL", 1.070 + dz, 1.215 + dz, .050, 1.112 + dx)
    # ---- the bumper: a middle and two corners with the lamps, a mouth for the brakes' air low down
    front_, z1 = BUMPER[low], .876 if low else 1.142
    Q = B.piece(.300 if low else .330, z1, 1.612 if low else 1.115, front_, wide=.006, rt=.013, rl=.030, rows=(.40, .47) if low else (.42,))
    b = c.shell(Q, fixed=True)
    top = cutter([(.8 + dx, -1.16), *((float(Q.front_at(y, Q.top - .06)), y) for y in np.linspace(-1.16, 1.16, 41)), (.8 + dx, 1.16)], TOP, Q.top - .06, Q.top + .30)
    b.room("TILTING ROOM", lambda off=0.0: top(off - .040))                              # the cab's hinge arms go up through the bumper's top
    z = (lambda q: q) if not low else (lambda q: .530 + (q - .640) * .270 / .415)                                                                       # noqa: E731
    near_, far_ = (.955, 1.068) if low else (.990, 1.010)
    b.headlamp("HEAD LAMP", LAMP[low], depth=.120, tilt=.02, lift=.003, way=(-1, -.5, 0), bezel="gloss", floor="dark",
               modules=[("dipped.L", "dipped", near_, .672 if low else .926, .044, True, .070), ("main.L", "main", far_, .672 if low else .774, .044, True, .078)],
               lines=[("turn_front.L", "indicator", [(.930, .775), (1.02, .775), (1.110, .775)] if low else [(.940, 1.005), (1.03, 1.005), (1.115, 1.003)], .008, .022),
                      ("drl.L", "daytime", [(.918, .748), (1.02, .748), (1.118, .748)] if low else [(.930, .976), (1.03, .976), (1.128, .974)], .009, .022),
                      ("position.L", "front_position", [(.885, .555), (1.00, .555), (1.100, .555), (1.136, .592), (1.142, .690)] if low else [(.900, .628), (1.00, .628), (1.066, .628), (1.124, .696), (1.134, .83), (1.140, .955)], .010, .022)],
               fins=[([(.880, .605), (1.0, .605), (1.12, .605)], .08, .007), ([(.910, .726), (1.02, .726), (1.13, .726)], .08, .007)] if low else
                    [([(.885, .696), (1.0, .696), (1.11, .696)], .08, .008), ([(.915, .850), (1.01, .850), (1.115, .850)], .08, .008), ([(.930, .955), (1.03, .955), (1.13, .953)], .08, .006)])
    b.sunk("INTAKE", MOUTH[low], "front", .110, "black", "dark", r=.006)
    lip = .492 if low else .418
    b.panel("LOWER LIP", [(-1.5, .1), (1.5, .1), (1.5, lip), (-1.5, lip)], mat="black", deep=Q.nose - .70, gap=.010, r=.010, depth=.05, lift=.010 if low else -.020)
    corner = [(.800, .20), (1.5, .20), (1.5, 1.4), (.858, 1.4), (.858, .97), (.800, .57)] if not low else [(.775, .20), (1.5, .20), (1.5, 1.4), (.842, 1.4), (.842, .80), (.780, .52)]
    b.panel("BUMPER CORNER", rounded(corner, [0, 0, 0, 0, .08, .05], 5), "pair", deep=Q.nose - 1.1155 - dx, gap=.009, r=.008, depth=.045, lift=.012)
    b.sunk("BUMPER RECESS", rounded(rect(-.30, .755, .30, .885, 0), .02, 4) if not low else rounded(rect(-.30, .345, .30, .475, 0), .015, 4), "front", .010, "body", "body", hole=False, r=.005, lift=.010 if low else 0) if not low else None
    b.panel("BUMPER COVER", rounded(rect(.700, .800, .778, .878, 0) if not low else rect(.690, .752, .768, .824, 0), .014, 3), "pair", gap=.005, r=.003, depth=.02)      # over the tow eyes
    b.panel("BUMPER", sym([(0, .1), (1.0, .1), (1.0, 1.5), (0, 1.5)]), deep=Q.nose - 1.1155 - dx, r=.005, depth=.05)
    b.backing(.055)
    for p in b.out:                                                                         # what closes its joints goes with it when it is changed for another
        if p.name == "JOINT BACK":
            p.name = "BUMPER BACK"
    m = MOUTH[low]
    z0, z2 = m[:, 1].min(), m[:, 1].max()
    b.out.append(rbox("INTAKE SENSOR", "gloss", (.024, .110, .080), (float(Q.front_at(0, z0 + .03)) - .010, 0, (z0 + z2) / 2 - .01), .010, 2))                                # the eye of the brakes
    b.mesh("INTAKE MESH", "black", m, .080, (.080, .036), .008, .45)
    b.across("INTAKE SLAT", "gloss", m, np.linspace(z0, z2, 5 if not low else 4)[1:-1], [(-.055, -.014), (-.010, -.016), (.004, -.010), (.006, .004), (-.004, .012), (-.050, .014)], .022)
    b.frame("INTAKE FRAME", "gloss", m, [(-.045, -.005), (.008, -.005), (.016, .003), (.010, .020), (-.010, .025), (-.045, .022)])
    b.plate(.815 if not low else .412, out=.004 if not low else .018)
    # from the corner back round the cab: nobody looks in beside the lamp
    x1, x2, x3, z1, z2, z3 = (1.622, 1.548, 1.462, .500, .500, .860) if low else (1.122, 1.036, .966, .425, .640, 1.118)
    r = plate("CORNER RETURN", "body", rounded([(x3, z2), (x2, z2), (x2, z1), (x1, z1), (x1, z3), (x3, z3)] if not low else [(x3, z2), (x1, z2), (x1, z3), (x3, z3)], [.03, .012, .02, 0, 0, .03] if not low else [.03, 0, 0, .03], 4), SIDE, 1.178, 1.190, .004 if c.near else 0)
    r.V[:, 1] -= .10 * (x1 - r.V[:, 0]) + 1.1 * np.clip(x2 - r.V[:, 0], 0, 1) ** 2
    c.pair([r] + ([rbox("CORNER RETURN", "black", (.080, .012, .125), (1.582, 1.178, .432), .003, 0)] if low else []), (), True)
    # ---- the way in
    if low:                                                                          # one wide step ahead of the wheel, a black sill round it
        T = B.piece(.300, .466, .60, [(q, 1.60) for q in (.2, .8)], wide=.012, rt=.014, rl=.025)
        t = c.shell(T, fixed=True)
        t.steps(rounded([(.735, .345), (1.470, .345), (1.470, .464), (.735, .464)], [.02, .02, 0, 0], 4), (.400,), deep=.29, mat="black")
        t.cut("STEP HOUSING", t.s2(rect(.656, .1, 1.545, 1.0, 0)), "black", r=.010, depth=.04)
    else:
        T = B.piece(.325, .632, .56, [(q, 1.30) for q in (.24, .8)], wide=.012, rt=.018, rl=.03)
        t = c.shell(T, fixed=True)
        t.steps(rounded([(.735, .385), (1.000, .385), (1.000, .630), (.700, .630)], [.02, .02, 0, 0], 4), (.415,), mat="black")
        t.cut("STEP HOUSING", t.s2(rect(.650, .1, 1.030, 1.0, 0)), "black", r=.010, depth=.04)


def own_feet(c):
    """The visor's feet go with it when it is changed for another."""
    for p in c.out:
        if p.name == "VISOR FOOT":
            p.name = "SUN VISOR FOOT"


def liner(c, r, a0=-4):
    """The wheel house: a dark shell over the wheel and the rubber flap behind it."""
    for k in (1, -1):
        f = fender_liner(-.02, .50, r - (.032 if a0 < 0 else .050), .72, 1.13, a0, 184, 30 if c.near else 10)
        c.fixed.append(f if k > 0 else f.mirrored())
        c.fixed.append(rbox("MUD FLAP", "black", (.012, .40, .40), (-r - .02, k * 1.0, .42), .004, 1))


CAB = CabType("electric", "Electric", (CabSize("day", "Day cab"), CabSize("sleeper", "Sleeper"), CabSize("high", "High roof"), CabSize("low_entry", "Low entry")), make, "RAL 9016", .985, AZ, .507)


# --------------------------------------------------------------------------------------------- in the frame of a truck (tasks/0883/TRUCK-API.md)
FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def behind(size):
    """Metres the springs of a short cab take behind its back wall."""
    return .10 if size in ("sleeper", "high") else .32


def seam(v):
    r = ROWS[v.cab_size]
    low, long, dx, dz = r.dx > 0, r.rear < -.6, r.dx, r.dz
    x, z = zip(*r.roof)
    on = lambda at: float(np.interp(at, x, z)) + dz - .012                                                              # noqa: E731
    back = r.rear + dx
    front_ = 1.40 + (.60 if low else 0)
    mounts = {"roof_front": Mount((.42 + dx, 0.0, on(.42)), half=.80, deep=.10), "roof_rear": Mount((back + (.36 if long else .22), 0.0, on(r.rear + .36)), half=1.0, deep=.28 if long else .15),
              "screen": Mount((1.18 + dx, 0.0, 2.74 + dz), FORE, 1.05, .09), "bumper": Mount((front_ - .02, 0.0, .74 if not low else .59), FORE, 1.05, .32 if not low else .26), "grille": Mount((1.37 + dx, 0.0, 1.38 + dz), FORE, 1.05, .16),
              "back": Mount((back + .015, 0.0, 1.8), (-1.0, 0.0, 0.0), 1.0, .6)}
    if long:                                                                            # there is nothing behind the day cab's door
        mounts["door"] = Mount((-.55 + dx, 1.225, 1.80 + dz), LEFT, .18, .60)
    return Seam(back=back, roof=r.top + dz + .06, front=front_, width=2.51, frame=.985, side=-.93, behind=behind(v.cab_size), mounts=mounts)


# ---- what can be changed for another part (tasks/0903/PARTS-API.md): measured from the pieces above
_T = ("truck", "new", "closed_nose", "lamps_in_bumper")
_LOW = {False: dict(bumper=(1.362, 0, .736), intake=(1.363, 0, .617), headlamps=(1.317, 1.0, .815)), True: dict(bumper=(1.899, 0, .588), intake=(1.897, 0, .632), headlamps=(1.849, 1.0, .665))}
_BEND = {"bumper": ((0, 0), (.4, -.007), (.8, -.026), (1.0, -.044), (1.06, -.064), (1.10, -.087), (1.14, -.123), (1.18, -.160), (1.204, -.200)), "intake": ((0, 0), (.35, -.005), (.69, -.019)),
         "hatch": ((0, 0), (.4, -.007), (.8, -.027), (1.0, -.047), (1.06, -.068), (1.10, -.092), (1.14, -.130), (1.17, -.170), (1.19, -.210)), "grille": ((0, 0), (.3, -.004), (.6, -.015), (.865, -.032)),
         "visor": ((0, 0), (.35, -.007), (.7, -.028), (.9, -.046), (1.05, -.077))}
_bow = lambda i: tuple((-y, d) for y, d in _BEND[i][:0:-1]) + _BEND[i]                                                                                  # noqa: E731


def _edge(r, a0, a1, foot=()):
    """The outline of the wheel arch's edge about the wheel's middle."""
    return tuple((round(float(a), 3), round(float(b), 3)) for a, b in [(p + .072, q) for p, q in foot] + arc(0, 0, r + .072, a0, a1, 12) + arc(0, 0, r, a1, a0, 12) + list(foot))


def _sized(i):
    """What a slot is at another size: the low entry's nose is another one, and all of it stands further ahead and lower."""
    def at(v):
        r, low = ROWS[v.cab_size], v.cab_size == "low_entry"
        if i in ("grille", "hatch", "mirrors", "visor"):
            s = {q.id: q for q in SLOTS}[i]
            return {"at": tuple(round(a + b, 3) for a, b in zip(s.at, (r.dx, 0, r.dz)))}
        if i == "markers":
            return {"at": (MARKER[v.cab_size][0], 1.224, MARKER[v.cab_size][1])}
        if not low:
            return {}
        if i == "arches":
            return {"outline": _edge(.640, 14, 105, [(.620, .005)])}
        if i == "steps":
            return {"at": (1.085, 1.217, .383), "outline": corners(-.458, -.083, .458, .083)}
        z = _LOW[True][i]
        return {"bumper": {"at": z, "outline": corners(-1.204, -.284, 1.204, .284), "lean": ((-.284, -.10), (-.243, .039), (-.208, .068), (-.138, .067), (-.088, .032), (-.028, .004), (0, 0), (.284, -.021))},
                "intake": {"at": z, "outline": about(z, MOUTH[True]), "lean": ()},
                "headlamps": {"at": z, "outline": about(z, LAMP[True]), "lean": ((-.135, .019), (-.065, .004), (0, 0), (.135, -.009)), "form": "closed_flat"}}[i]
    return at


SLOTS = (
    Slot("bumper", _LOW[False]["bumper"], corners(-1.204, -.404, 1.204, .404), drawn=("BUMPER", "LOWER LIP", "NUMBER PLATE"), on="frame", room=(.09, .20), tags=_T, bow=_bow("bumper"),
         lean=((-.404, -.100), (-.366, -.053), (-.336, -.030), (-.276, -.006), (-.136, 0), (0, 0), (.114, -.002), (.284, -.011), (.404, -.028)), sized=_sized("bumper")),
    Slot("intake", _LOW[False]["intake"], about(_LOW[False]["intake"], MOUTH[False]), drawn=("INTAKE",), on="frame", inside="bumper", room=(.14, .06), tags=_T, bow=_bow("intake"), sized=_sized("intake")),
    Slot("headlamps", _LOW[False]["headlamps"], about(_LOW[False]["headlamps"], LAMP[False]), drawn=("HEAD LAMP", "DAY LIGHT"), pair=True, on="frame", inside="bumper", room=(.24, .06), form="closed_tall", tags=_T,
         bow=((-.15, .015), (-.10, .011), (-.05, .007), (0, 0), (.04, -.011), (.08, -.030), (.11, -.050), (.14, -.078), (.166, -.112)), lean=((-.215, .002), (-.115, .002), (0, 0), (.105, -.003), (.215, -.011)), sized=_sized("headlamps")),
    Slot("hatch", (1.355, 0, 1.431), corners(-1.19, -.259, 1.19, .259), drawn=("HATCH", "LIGHT LINE", "BADGE"), room=(.10, .06), tags=_T, bow=_bow("hatch"),
         lean=((-.259, -.012), (-.181, 0), (-.081, .002), (0, 0), (.089, -.003), (.169, -.008), (.259, -.028)), sized=_sized("hatch")),
    Slot("grille", (1.356, 0, 1.385), about((0, 0, 1.385), TRAY), drawn=("GRILLE",), inside="hatch", room=(.10, .05), tags=_T, bow=_bow("grille"), sized=_sized("grille")),
    Slot("visor", (1.155, 0, 2.745), corners(-1.05, -.140, 1.05, .055), drawn=("SUN VISOR",), open=False, room=(.13, .36), bare=True, tags=_T, bow=_bow("visor"), lean=((-.140, .046), (-.055, .026), (0, 0), (.055, -.044)),
         only={"cab": ("sleeper", "day", "high")}, sized=_sized("visor")),
    Slot("mirrors", (.92, 1.187, 2.24), ((-.17, -.50), (.34, -.50), (.34, .32), (.10, .32), (.10, .53), (-.17, .53)), look="side", drawn=("MIRROR@side",), pair=True, on="door_fl", open=False, room=(.05, .45), tags=_T,
         bow=((-.17, 0), (.05, 0), (.14, -.020), (.20, -.060), (.26, -.120), (.34, -.200)), lean=((-.50, .010), (-.25, .004), (0, -.004), (.25, -.010), (.53, -.014)), sized=_sized("mirrors")),
    Slot("steps", (.840, 1.227, .479), corners(-.190, -.154, .190, .154), look="side", drawn=("STEP",), pair=True, on="frame", room=(.30, .05), tags=_T, sized=_sized("steps")),
    Slot("arches", (-.020, 1.244, .500), _edge(.668, 15, 116), look="side", drawn=("ARCH FLARE",), pair=True, room=(.06, .06), tags=_T, sized=_sized("arches")),
    Slot("markers", (-.470, 1.224, 1.190), corners(-.070, -.022, .070, .022), look="side", drawn=("SIDE MARKER",), pair=True, open=False, room=(.03, .05), tags=_T, sized=_sized("markers")),
)


def hinges(v):
    low = v.cab_size == "low_entry"
    return {"door_fl": Door((1.075 + ROWS[v.cab_size].dx, 1.195, 0), "z", -82 if low else -79)}


MODULE = Module("electric", "Electric, closed face", lambda v: cab_kit.as_module("electric", v, free=v.free), version=3, moves=("HATCH", "GRILLE", "LIGHT LINE"), asks=("doors", "free"), seam=seam, engine_room=0.39, sizes=("sleeper", "day", "high", "low_entry"),
                tyre=(.46, .54), tonnes=.90, colour="RAL 9016", often=1.5, waist=lambda v: 1.17 if v.cab_size != "low_entry" else .92, about="Battery truck with a closed, smooth face", offered=True,
                usual={"axles": "4x2", "body": "tractor", "tyre": "315/70R22.5", "rim": "cover", "left": ("traction", "skirts"), "right": ("traction", "skirts")}, slots=SLOTS, hinges=hinges)
