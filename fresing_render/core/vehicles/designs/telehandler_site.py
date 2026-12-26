"""Telehandler for the building site, 4 t / 17 m, two stabilisers in front (task 0836f1). Our own design.

Sizes of the class (``tasks/0836/REFERENCES-f1.md``): 6.10 m to the fork face, 2.38 m wide, 2.52 m high, wheelbase 2.85 m. Straight lines: a cab of flat
panes leaning forward, a long four-section boom over the whole machine, big lugged tyres.
"""
from __future__ import annotations

from ..forklifts import driver
from ..kit import Axle, Model
from ..parts import fr_badge, mirror
from ..spec import Design, Size
from ..telehandlers import *  # noqa: F401,F403
from ..telehandlers import boom, cab, fork_x, near, stabiliser, wiper

WB, REAR, W, H = 2.85, -3.85, 2.38, 2.52
R, TW = .615, .40
HINGE, LOW, UP = (-3.42, 1.90), -3.5, 52.0
B = dict(length=4.375, sections=4, nose=.62, drop=1.06)
OUT = 1.9


def way(sp):
    return (UP, OUT) if sp["boom"] == "up" else (LOW, .0)


def make(sp, level="near", split=False) -> Model:
    m, n = Model([]), level == "near"
    out = m.parts
    ang, far_ = way(sp)
    up = sp["boom"] == "up"
    # ---- frame: two plates' depth, rising at the front to the stabilisers' mast
    F = soft([(rounded([(-3.74, .62), (-3.50, .50), (.62, .50), (1.02, .60), (1.02, 1.12), (.62, 1.20), (.40, .98), (-3.74, .98)], [.04, .04, .06, .05, .06, .06, .1, .03], 4), SIDE, -.42, .42)], .02)
    out.append(solid("FRAME", "chassis", F, 38))
    T = soft([(rounded([(-2.72, .62), (-2.72, 1.30), (-3.10, 2.02), (-3.52, 2.10), (-3.72, 1.86), (-3.81, 1.36), (-3.81, .84), (-3.72, .66)], [0, .06, .1, .1, .1, .1, .06, .05], 5), SIDE, -.46, .46)], .025)
    T = T - block(-3.62, -1.0, .43, 1.36, 3)
    out.append(solid("TAIL", "body", T, 38))
    C = soft([(rounded([(-3.30, .66), (-3.62, .66), (REAR, .84), (REAR, 1.24), (-3.68, 1.34), (-3.30, 1.34)], [0, .05, .06, .06, .06, 0], 4), SIDE, -1.0, 1.0),
              (rounded([(-3.2, -1.0), (-3.66, -1.0), (REAR, -.74), (REAR, .74), (-3.66, 1.0), (-3.2, 1.0)], [0, .1, .1, .1, .1, 0], 4), TOP, 0, 3)], .03)
    for s in (1, -1):
        C = C - prism(cross(circle(-WB, R, .74, 40)), SIDE, *((.55, 2) if s > 0 else (-2, -.55)))
    out.append(solid("COUNTERWEIGHT", "body", C, 38))
    # ---- engine pod on the right between the wheels: flat panes, a chamfer all along, slots
    P = soft([(rounded([(-2.14, .72), (-.86, .62), (-.72, .90), (-.80, 1.34), (-1.10, 1.56), (-2.14, 1.62)], [.05, .06, .06, .08, .10, .06], 5), SIDE, -1.17, -.30),
              (rounded([(-1.17, .5), (-.2, .5), (-.2, 1.8), (-.92, 1.8), (-1.17, 1.34)], [0, 0, 0, .06, .08], 5), FRONT, -4, 0)], .025)
    if n:
        for u in ((-2.04, .82, -1.46, 1.28), (-1.40, .80, -.92, 1.28)):
            P = groove(P, rect(*u, .03, 3), SIDE, -1.3, -1.12, .008)
    P = slots(P, [(-1.96, z, -1.54, z + .034) for z in np.arange(.90, 1.22, .07)], SIDE, -1.3, -1.14)
    out.append(solid("HOOD", "body", P, 38))
    out += [tube("EXHAUST", "steel", bent([(-1.96, -.52, 1.56), (-1.96, -.52, 2.02), (-2.06, -.52, 2.12)], .06), .042, 14), revolve("AIR INTAKE", "black", [(0, .07), (.07, .055), (.085, 0), (.085, -.04), (.04, -.05), (.04, -.22), (0, -.22)], 20, "z").moved(t=(-1.62, -.56, 1.80))]
    # ---- fenders: flat plates with bent ends
    for s in (1, -1):
        for x, q in ((0, [(-.76, .86), (-.60, 1.22), (-.34, 1.36), (.40, 1.36), (.62, 1.24), (.74, 1.04)]), (-WB, [(.76, .86), (.60, 1.22), (.34, 1.36), (-.38, 1.36), (-.58, 1.26)])):
            Q = np.array([(x + u, s * 1.0, v) for u, v in q])
            out.append(post("FENDER", "black", Q, .016, .37, (.0, 0, 1), .004, .05))
            if n:
                out.append(rbox("FENDER ARM", "chassis", (.06, .50, .04), (x, s * .70, 1.335), .006, 1))
    # ---- cab on the left: flat panes, leaning forward, glass from the knees into the roof
    o = [(-2.12, .66), (-.98, .66), (-.70, .98), (-.62, 1.36), (-.98, 2.40), (-1.12, H), (-2.04, H), (-2.16, 2.40), (-2.22, 1.44)]
    r = [.05, .08, .06, .06, .05, .05, .06, .06, .05]
    big = [(-1.92, .78), (-1.04, .78), (-.82, 1.02), (-.75, 1.36), (-1.08, 2.32), (-1.16, 2.40), (-1.92, 2.40)]
    back = [(-2.13, 1.50), (-2.00, 1.50), (-2.00, 2.40), (-2.06, 2.38)]
    fr = rounded([(-.665, 1.15), (-.62, 1.36), (-.98, 2.40), (-1.12, H), (-1.72, H)], [0, .06, .05, .05, 0], 4)
    cab(m, o, r, .30, 1.185, [(big, [.05, .06, .05, .05, .05, .05, .05]), (back, .04)], fr, wall=.055, bars=[(x, H - .045) for x in (-1.24, -1.38, -1.52, -1.66)], back=[(-2.213, 1.54), (-2.167, 2.32)])
    out += [rbox("CAB FLOOR", "rubber", (1.10, .74, .02), (-1.50, .74, .73), .005, 1), rbox("SEAT STAND", "dark", (.44, .46, .40), (-1.76, .74, .93), .03, 1)]
    driver(m, -1.72, 1.12, .74, (-1.18, 1.42), .50, console=False, y0=.74)
    for z in (.36, .60):
        out.append(rbox("STEP", "chassis", (.46, .20, .03), (-1.50, 1.06, z - .04), .008, 1))
    out += [rbox("STEP HANGER", "chassis", (.03, .06, .40), (x, 1.10, .50), .004, 1) for x in (-1.72, -1.28)]
    out.append(rail("DOOR HANDLE", "black", [(-1.86, 1.18, 1.36), (-1.86, 1.225, 1.36), (-1.86, 1.225, 1.60), (-1.86, 1.18, 1.60)], .012, .02))
    out.append(rail("GRAB RAIL", "black", [(-2.10, 1.18, 1.30), (-2.10, 1.24, 1.32), (-2.08, 1.24, 1.96), (-2.08, 1.18, 1.98)], .014, .03))
    wiper(m, (-.64, .66, 1.42), (-.33, 0, .95), size=.62)
    for (mx, my, mz), s in (((-.62, 1.24, 1.98), 1), ((-.40, 1.10, 1.86), -1)):
        q = [p.moved(t=(mx, my, mz)) for p in mirror(.34, .20, .10, "black", n)]
        out += q if s > 0 else [p.mirrored() for p in q]
    out += [rail("MIRROR ARM", "black", [(-.90, 1.16, 2.10), (-.70, 1.26, 2.12), (-.62, 1.30, 2.0)], .012, .04), rail("MIRROR ARM", "black", [(-.90, -.90, 1.46), (-.46, -1.08, 1.56), (-.38, -1.16, 1.84)], .014, .06)]
    # ---- boom
    xf, zf, _, _ = boom(m, HINGE, ang, high=.40, wide=.32, out_=far_, y=0, mat="body", inner="chassis", taper=.86, load=sp["load"] == "pallet", forks=dict(width=1.25, z=.48, high=1.06, length=1.20, wide=.14, thick=.05, gap=.70), **B)
    a = math.radians(ang)
    for s in (1, -1):
        q = np.array([HINGE[0] + 1.9 * math.cos(a) + .14 * math.sin(a), s * .20, HINGE[1] + 1.9 * math.sin(a) - .14 * math.cos(a)])
        out += cylinder("LIFT CYLINDER", (-2.74, s * .20, 1.02), q, .055, .6)
    # ---- stabilisers and their mast
    M_ = soft([(rounded([(-.30, .62), (.30, .62), (.24, 1.30), (-.24, 1.30)], .04, 3), FRONT, .74, 1.0)], .012)
    out.append(solid("STABILISER MAST", "chassis", M_, 38))
    for s, t in ((1, "l"), (-1, "r")):
        stabiliser(m, .87, s, .22, .80, up, f"stab_{t}", .95)
    # ---- lamps
    for s, t in ((1, "L"), (-1, "R")):
        lamp(m, f"dipped.{t}", "dipped", (.74, s * .92, 1.44), .078, 1, "square", (.52, s * .92, 1.34))
        lamp(m, f"work.{t}", "work", (-1.02, .74 + s * .30, H + .075), .060, 1, "square", (-1.16, .74 + s * .30, H - .01), 12)
    lamp(m, "work_rear", "work", (-2.16, .92, H + .045), .060, -1, "square", (-2.02, .92, H - .01), 18)
    front_turns(m, .72, .92, 1.555, (.03, .14, .045))
    rear_lamps(m, REAR + .03, .56, 1.14, (.05, .26, .09), upright=False)
    if sp["extra"] == "beacon":
        beacon(m, (-1.94, .44, H - .005), .062, .13)
    out += fr_badge(np.array([-3.80, .0, 1.545]), unit(-.955, 0, .30), .14, n)
    # ---- wheels
    w = [*lug_tyre(R, TW, .315, 18 if n else 0, .040), *rim(.315, TW, .10, 10, holes=0)]
    out += on_axle(w, 0, .985, R, ("wheel_fl", "wheel_fr")) + on_axle(w, -WB, .985, R, ("wheel_rl", "wheel_rr"))
    for x in (0, -WB):
        out += [rbox("AXLE", "castiron", (.20, 1.44, .19), (x, 0, R), .05, 1), rbox("AXLE BOX", "castiron", (.38, .32, .34), (x, 0, R), .10, 2)]
    m.axles = [Axle(0, .985, R, TW, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True, steered=True), Axle(-WB, .985, R, TW, {"L": "wheel_rl", "R": "wheel_rr"}, driven=True, steered=True)]
    m.skin = Hull(prism(cross([(-2.15, .66), (-.95, .66), (-.65, 1.3), (-1.1, H), (-2.1, H)]), SIDE, .3, 1.18), prism(cross([(-2.14, .7), (-.8, .65), (-.8, 1.3), (-1.1, 1.56), (-2.14, 1.6)]), SIDE, -1.16, -.3), block(-3.8, 1.0, .84, .55, 1.0),
                  prism(cross([(-2.72, .7), (-2.72, 1.3), (-3.3, 2.05), (REAR, 1.3), (REAR, .8)]), SIDE, -.62, .62))
    L = B["length"] + B["nose"] + .14 + 3 * far_
    m.skin.solid += m3.Manifold.cube([L, .30, .36]).translate([0, -.15, -.18]).rotate([0, -ang, 0]).translate([HINGE[0], 0, HINGE[1]])
    m.boxes = [((1.2, .9, .06), (xf + .6, 0, zf + .03)), ((.06, 1.25, 1.0), (xf - .03, 0, zf + .53)), ((.16, .26, 1.0), (xf - .28, 0, zf + .72))]
    return m


def size(sp) -> Size:
    a, o = way(sp)
    x = fork_x(HINGE, a, B["length"], B["sections"], o, B["nose"], B["drop"]) + 1.20
    return Size(REAR, x, W, 10.81 if sp["boom"] == "up" else 2.68)


DESIGN = Design("telehandler_site", "Building site, 4 t / 17 m, two stabilisers", "telehandler", size, make, offered=False, weight=3.0, colour="RAL 1007", waist=lambda sp: 1.0)
