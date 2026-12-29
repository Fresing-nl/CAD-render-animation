"""Telehandler with a turning upper part, 5 t / 25 m, on four outriggers (task 0836f1). Our own design.

Sizes of the class (``tasks/0836/REFERENCES-f1.md``): 7.86 m to the fork face, 2.48 m wide, 3.05 m high, wheelbase 3.05 m. Below a flat frame with
a cross box at either end; above, on its slewing ring, the cab left, the engine right, the long boom between them.
"""
from __future__ import annotations

from ..forklifts import driver
from ..kit import Axle, Model
from ..parts import fr_badge, mirror
from ..spec import Design, Size
from ..telehandlers import *  # noqa: F401,F403
from ..telehandlers import boom, cab, fork_x, near, outrigger, wiper

WB, REAR, W, H = 3.05, -4.02, 2.48, 3.05
R, TW = .575, .43
HINGE, LOW, UP = (-3.38, 2.52), -4.0, 58.0
B = dict(length=5.73, sections=4, nose=.86, drop=1.45)
OUT = 2.4
MID = -1.62                                                                       # the slewing ring's middle


def way(sp):
    return (UP, OUT) if sp["boom"] == "up" else (LOW, .0)


def make(sp, level="near", split=False) -> Model:
    m, n = Model([]), level == "near"
    out = m.parts
    ang, far_ = way(sp)
    up, T = sp["boom"] == "up", "turret"
    # ---- lower frame: a long box, a cross box at either end for the outriggers
    F = soft([(rounded([(-3.95, .60), (.90, .60), (.90, .98), (.60, 1.08), (-3.60, 1.08), (-3.95, .98)], .05, 4), SIDE, -.52, .52)], .02)
    out.append(solid("FRAME", "chassis", F, 38))
    for x in (.82, -3.87):
        K = soft([(rounded([(x - .15, .50), (x + .15, .50), (x + .15, .84), (x + .09, .90), (x - .09, .90), (x - .15, .84)], .02, 3), SIDE, -.92, .92)], .012)
        K = K - block(x - .112, x + .112, 3, .558, .782)
        out.append(solid("OUTRIGGER BOX", "body", K, 38))
    for x, t in ((.82, "f"), (-3.87, "r")):
        for s, u in ((1, "l"), (-1, "r")):
            outrigger(m, x, s, .67, up, f"leg_{t}{u}", 1.005, 1.45)
    # decks, steps and tool boxes between the wheels
    for s in (1, -1):
        D = soft([(rounded([(-2.36, .56), (-.70, .56), (-.70, 1.02), (-2.36, 1.02)], .05, 4), SIDE, .50, 1.18)], .025)
        D = groove(D, rect(-2.26, .64, -1.56, .94, .02, 2), SIDE, 1.15, 1.3) if n else D
        k = solid("TANK", "body", D, 38)
        out.append(k if s > 0 else k.mirrored())
        out.append(rbox("STEP", "chassis", (.46, .10, .03), (-1.12, s * 1.17, .44), .006, 1))
        out += [rbox("STEP HANGER", "chassis", (.03, .03, .16), (x, s * 1.19, .51), .003, 1) for x in (-1.33, -.91)]
        out += grip("STEP GRIP", "steel", (1.5, .5), (-1.53, s * .88, 1.022))
        for x in (0, -WB):
            a = np.radians(np.linspace(28, 152, 12 if n else 5))
            Q = np.stack([x + .665 * np.cos(a), np.full(len(a), s * 1.02), R + .665 * np.sin(a)], 1)
            out.append(bar("FENDER", "black", Q, [(0, -.215), (.012, -.215), (.012, .215), (0, .215)], np.stack([np.cos(a), 0 * a, np.sin(a)], 1), angle=30))
    # ---- the slewing ring
    out += [revolve("SLEWING RING", "castiron", [(.40, 1.07), (.62, 1.07), (.62, 1.14), (.60, 1.145), (.60, 1.19), (.40, 1.19)], 48, "z", closed=True).moved(t=(MID, 0, 0), node=T)]
    if n:
        out += [tube("RING BOLT", "steel", [(MID + .57 * math.cos(q), .57 * math.sin(q), 1.13), (MID + .57 * math.cos(q), .57 * math.sin(q), 1.205)], .014, 6, T) for q in np.arange(0, 2 * math.pi, math.pi / 12)]
    # ---- upper frame: two tall cheeks behind that carry the boom, a floor plate
    U = soft([(rounded([(-3.10, 1.19), (-.45, 1.19), (-.45, 1.32), (-2.30, 1.42), (-3.02, 2.66), (-3.52, 2.76), (-3.72, 2.50), (-3.50, 1.40)], [.04, .03, .03, .25, .12, .14, .14, .1], 6), SIDE, -.37, .37)], .02)
    U = U - block(-4, -.2, .48, 1.40, 3.2)
    out.append(solid("UPPER FRAME", "chassis", U, 38, T))
    C = soft([(rounded([(-2.98, 1.22), (-3.62, 1.22), (-3.98, 1.46), (REAR, 2.02), (-3.80, 2.20), (-2.98, 2.20)], [0, .08, .1, .12, .1, 0], 5), SIDE, -1.18, 1.18),
              (rounded([(-2.9, -1.18), (-3.62, -1.18), (REAR, -.76), (REAR, .76), (-3.62, 1.18), (-2.9, 1.18)], [0, .16, .16, .16, .16, 0], 5), TOP, 0, 4)], .035)
    C = C - block(-3.80, -2, .76, 1.4, 3)
    if n:
        C = groove(C, rect(-5, 1.70, -2, 1.72, 0), SIDE, 1.165, 1.4, .012)
        C = groove(C, rect(-5, 1.70, -2, 1.72, 0), SIDE, -1.4, -1.165, .012)
    out.append(solid("COUNTERWEIGHT", "body", C, 38, T))
    P = soft([(rounded([(-2.94, 1.26), (-.72, 1.26), (-.56, 1.50), (-.78, 1.92), (-1.10, 2.06), (-2.94, 2.16)], [.03, .06, .08, .10, .12, .05], 5), SIDE, -1.21, -.42),
              (rounded([(-1.21, 1), (-.3, 1), (-.3, 2.3), (-.98, 2.3), (-1.21, 1.94)], [0, 0, 0, .05, .08], 5), FRONT, -4, 0)], .025)
    if n:
        for u in ((-2.86, 1.36, -2.12, 1.90), (-2.04, 1.36, -1.36, 1.86), (-1.28, 1.36, -.82, 1.80)):
            P = groove(P, rect(*u, .03, 3), SIDE, -1.3, -1.16, .008)
    P = slots(P, [(x, 1.46, x + .036, 1.80) for x in np.arange(-2.76, -2.22, .07)], SIDE, -1.3, -1.18)
    out.append(solid("HOOD", "body", P, 38, T))
    out.append(tube("EXHAUST", "steel", bent([(-2.60, -.66, 2.08), (-2.60, -.66, 2.52), (-2.70, -.66, 2.62)], .06), .048, 14, T))
    out.append(rail("GRAB RAIL", "black", [(-2.84, -1.10, 2.10), (-2.84, -1.10, 2.44), (-1.40, -1.10, 2.36), (-1.40, -1.10, 1.98)], .016, .08, T))
    # ---- cab: tall, leaning forward, glass from the floor over the roof
    o = [(-1.94, 1.22), (-.62, 1.22), (-.44, 1.42), (-.30, 1.92), (-.66, 2.88), (-.84, H), (-1.86, H), (-2.02, 2.88), (-2.06, 1.60)]
    r = [.08, .08, .06, .14, .10, .08, .10, .12, .08]
    big = [(-1.68, 1.33), (-.70, 1.33), (-.56, 1.48), (-.44, 1.92), (-.78, 2.80), (-.92, 2.93), (-1.68, 2.93)]
    back = [(-1.95, 1.74), (-1.77, 1.74), (-1.77, 2.93), (-1.90, 2.86)]
    fr = rounded([(-.575, 1.27), (-.44, 1.42), (-.30, 1.92), (-.66, 2.88), (-.84, H), (-1.64, H)], [0, .06, .14, .10, .08, 0], 6)
    cab(m, o, r, .40, 1.225, [(big, [.05, .06, .06, .12, .10, .06, .05]), (back, .05)], fr, wall=.05, bars=[(x, H - .04) for x in (-1.0, -1.16, -1.32, -1.48)], node=T, back=[(-2.055, 1.74), (-2.024, 2.78)])
    k0 = len(out)
    out += [rbox("CAB FLOOR", "rubber", (1.30, .70, .02), (-1.24, .81, 1.29), .005, 1), rbox("SEAT STAND", "dark", (.44, .46, .36), (-1.52, .81, 1.48), .03, 1)]
    driver(m, -1.48, 1.66, 1.30, (-.92, 1.90), .50, console=False, y0=.81)
    out.append(rail("DOOR HANDLE", "black", [(-1.62, 1.22, 1.94), (-1.62, 1.265, 1.94), (-1.62, 1.265, 2.16), (-1.62, 1.22, 2.16)], .012, .02))
    out.append(rail("GRAB RAIL", "black", [(-1.86, 1.22, 1.76), (-1.86, 1.275, 1.78), (-1.84, 1.275, 2.44), (-1.84, 1.22, 2.46)], .014, .03))
    q = [p.moved(t=(-.18, 1.22, 2.42)) for p in mirror(.36, .20, .10, "black", n)] + [rail("MIRROR ARM", "black", [(-.62, 1.16, 2.62), (-.26, 1.26, 2.66), (-.18, 1.30, 2.46)], .012, .05)]
    out += q
    q = [p.moved(t=(-.24, 1.08, 2.30)) for p in mirror(.36, .20, .10, "black", n)] + [rail("MIRROR ARM", "black", [(-.80, .98, 1.90), (-.34, 1.10, 1.98), (-.24, 1.16, 2.28)], .014, .06)]
    out += [p.mirrored() for p in q]
    for p in out[k0:]:
        p.node = T if p.node == "body" else p.node
    wiper(m, (-.315, .70, 1.98), (-.36, 0, .93), size=.62, node=T)
    # ---- boom, moves with the turning part
    k0 = len(out)
    xf, zf, _, _ = boom(m, HINGE, ang, high=.46, wide=.36, out_=far_, y=0, mat="body", inner="chassis", taper=.86, load=sp["load"] == "pallet", forks=dict(width=1.30, z=.50, high=1.10, length=1.20, wide=.15, thick=.055, gap=.72), **B)
    a = math.radians(ang)
    q = np.array([HINGE[0] + 2.4 * math.cos(a) + .20 * math.sin(a), 0, HINGE[1] + 2.4 * math.sin(a) - .23 * math.cos(a)])
    out += cylinder("LIFT CYLINDER", (-2.50, 0, 1.50), q, .085, .62, T)
    # ---- lamps
    for s, t in ((1, "L"), (-1, "R")):
        lamp(m, f"dipped.{t}", "dipped", (1.00, s * .78, 1.05), .072, 1, "square", (.84, s * .78, .92))
    k0 = len(out)
    for s, t in ((1, "L"), (-1, "R")):
        lamp(m, f"work.{t}", "work", (-.74, .81 + s * .28, H + .07), .060, 1, "square", (-.88, .81 + s * .28, H - .01), 12)
    lamp(m, "work_rear", "work", (-2.02, .98, H + .04), .060, -1, "square", (-1.88, .98, H - .01), 18)
    if sp["extra"] == "beacon":
        beacon(m, (-1.78, .56, H - .005), .062, .13)
    for p in out[k0:]:
        p.node = T
    front_turns(m, .985, .60, 1.00, (.03, .12, .05))
    rear_lamps(m, REAR + .03, .74, .80, (.05, .26, .09), upright=False)
    for p in fr_badge(np.array([REAR + .012, 0, 1.86]), unit(-1.0, 0, .02), .16, n):
        p.node = T
        out.append(p)
    # ---- wheels
    w = [*lug_tyre(R, TW, .285, 20 if n else 0, .028), *rim(.285, TW, .12, 10, holes=0)]
    out += on_axle(w, 0, 1.02, R, ("wheel_fl", "wheel_fr")) + on_axle(w, -WB, 1.02, R, ("wheel_rl", "wheel_rr"))
    for x in (0, -WB):
        out += [rbox("AXLE", "castiron", (.22, 1.46, .20), (x, 0, R), .05, 1), rbox("AXLE BOX", "castiron", (.40, .34, .36), (x, 0, R), .10, 2)]
    m.axles = [Axle(0, 1.02, R, TW, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True, steered=True), Axle(-WB, 1.02, R, TW, {"L": "wheel_rl", "R": "wheel_rr"}, driven=True, steered=True)]
    m.skin = Hull(prism(cross([(-1.95, 1.22), (-.6, 1.22), (-.3, 1.92), (-.8, H), (-1.95, H)]), SIDE, .4, 1.22), prism(cross([(-2.94, 1.26), (-.6, 1.3), (-.8, 1.9), (-1.1, 2.06), (-2.94, 2.16)]), SIDE, -1.2, -.42), block(-3.95, .9, 1.04, .6, 1.2),
                  prism(cross([(-2.98, 1.22), (-3.6, 1.22), (REAR, 1.5), (REAR, 2.1), (-2.98, 2.2)]), SIDE, -1.1, 1.1))
    L = B["length"] + B["nose"] + .14 + 3 * far_
    m.skin.solid += m3.Manifold.cube([L, .34, .42]).translate([0, -.17, -.21]).rotate([0, -ang, 0]).translate([HINGE[0], 0, HINGE[1]])
    e = 1.45 if up else 0
    m.boxes = [((1.2, 1.0, .06), (xf + .6, 0, zf + .03)), ((.06, 1.3, 1.05), (xf - .03, 0, zf + .55)), ((.18, .3, 1.1), (xf - .3, 0, zf + .8)), *(((.24, 2.3 + 2 * e, .24), (x, 0, .67)) for x in (.82, -3.87))]
    return m


def size(sp) -> Size:
    a, o = way(sp)
    x = fork_x(HINGE, a, B["length"], B["sections"], o, B["nose"], B["drop"]) + 1.20
    up = sp["boom"] == "up"
    return Size(REAR - .05, x, 5.38 if up else W, 14.65 if up else 3.21)


DESIGN = Design("telehandler_rotating", "Turning upper part, 5 t / 25 m, four outriggers", "telehandler", size, make, offered=False, weight=1.5, colour="RAL 3020", waist=lambda sp: 1.2)
