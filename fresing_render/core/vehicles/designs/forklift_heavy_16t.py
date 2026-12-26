"""Forklift, diesel, 16 t: for the quay and heavy parts, twin tyres in front, the cab high up (task 0836f1). Our own design.

Sizes of the class (``tasks/0836/REFERENCES-f1.md``): 5.54 m to the fork face, 2.54 m wide, 2.92 m high over the cab, wheelbase 3.60 m, forks 2.40 m.
"""
from __future__ import annotations

from ..forklifts import *  # noqa: F401,F403
from ..forklifts import driver, mast, near
from ..kit import Axle, Model
from ..parts import fr_badge, mirror
from ..spec import Design, Size
from ..wheels import tyre

WB, FACE, REAR, W, H = 3.60, .92, -4.62, 2.54, 2.98
R, TW = .565, .30


def make(sp, level="near", split=False) -> Model:
    m, n = Model([]), level == "near"
    out, up = m.parts, 4.0 if sp["mast"] == "up" else .0
    # ---- frame: two deep side plates, narrow between the front wheels
    fr = soft([(rounded([(-3.05, .42), (.35, .42), (.50, .62), (.50, 1.05), (.10, 1.32), (-.90, 1.30), (-1.15, 1.14), (-3.05, 1.14)], [0, .08, .06, .10, .10, .08, .08, 0], 4), SIDE, -.52, .52)], .02)
    out.append(solid("FRAME", "chassis", fr, 38))
    # ---- counterweight: heavy casting, chamfered all round
    side = rounded([(-2.98, .50), (-2.98, 1.62), (-3.70, 1.62), (-4.40, 1.44), (REAR, 1.18), (-4.58, .74), (-4.36, .50)], [0, .05, .3, .12, .12, .12, .08], 6)
    top = rounded([(-2.9, -1.20), (-4.02, -1.20), (-4.46, -.98), (REAR, -.60), (REAR, .60), (-4.46, .98), (-4.02, 1.20), (-2.9, 1.20)], [0, .25, .25, .2, .2, .25, .25, 0], 6)
    C = soft([(side, SIDE, -1.24, 1.24), (top, TOP, 0, 2)], .045)
    for s in (1, -1):
        arc = circle(-WB, R, .70, 40)
        C = C - prism(cross(arc) + cross([(-WB - .70, -1), (-WB + .70, -1), (-WB + .70, R), (-WB - .70, R)]), SIDE, *((.70, 1.5) if s > 0 else (-1.5, -.70)))
    C = C - soft([(rounded([(-.62, .80), (.62, .80), (.54, 1.30), (-.54, 1.30)], .05, 4), FRONT, -5, -4.44)], .02)
    C = slots(C, [(-.50, z, .50, z + .034) for z in np.arange(.86, 1.26, .072)], FRONT, -4.7, -4.36)
    out.append(solid("COUNTERWEIGHT", "body", C, 38))
    # ---- engine hood behind the cab: side doors with slots, a rounded top
    B = soft([(rounded([(-3.70, 1.20), (-2.18, 1.20), (-2.18, 1.98), (-3.30, 1.94), (-3.70, 1.72)], [0, 0, .12, .25, .1], 6), SIDE, -.60, .60),
              (rounded([(-.60, 1), (.60, 1), (.60, 1.86), (.44, 2.02), (-.44, 2.02), (-.60, 1.86)], [0, 0, .06, .1, .1, .06], 5), FRONT, -5, 0)], .03)
    for x in (-2.93, -2.28):
        for a, b in ((.57, .8), (-.8, -.57)):
            B = groove(B, rect(-3.55, 1.24, x, 1.78, .03, 3), SIDE, a, b) if n else B
    sl = [(x, 1.36, x + .035, 1.68) for x in np.arange(-3.44, -3.05, .07)]
    B = slots(slots(B, sl, SIDE, .575, .8), sl, SIDE, -.8, -.575)
    out.append(solid("HOOD", "body", B, 38))
    # ---- walkways, tanks, steps, rails on both sides
    for s in (1, -1):
        D = soft([(rounded([(-2.96, .62), (-1.02, .62), (-1.02, 1.12), (-2.96, 1.12)], .06, 4), SIDE, .50, 1.18)], .03)
        D = groove(D, rect(-2.86, .68, -1.98, 1.06, .02, 2), SIDE, 1.15, 1.3) if n else D
        k = solid("TANK", "body", D, 38)
        out.append(k if s > 0 else k.mirrored())
        out.append(rbox("WALKWAY", "alu", (1.96, .62, .025), (-1.99, s * .88, 1.135), .004, 1))
        out += grip("STEP GRIP", "steel", (1.9, .5), (-1.99, s * .88, 1.150))
        for z in (.46, .80):
            out.append(rbox("STEP", "chassis", (.46, .24, .03), (-1.40, s * 1.14, z), .008, 1))
        for x in (-1.61, -1.19):
            out.append(rbox("STEP HANGER", "chassis", (.03, .05, .76), (x, s * 1.215, .82), .004, 1))
            out.append(rail("GRAB RAIL", "black", [(x, s * 1.20, 1.14), (x, s * 1.20, 1.92 if x < -1.3 else 1.70), (x, s * 1.12, 2.0 if x < -1.3 else 1.76)], .018, .06))
        out.append(rail("GRAB RAIL", "black", [(-2.90, s * 1.14, 1.14), (-2.90, s * 1.14, 1.88), (-1.72, s * 1.14, 1.88), (-1.72, s * 1.14, 1.14)], .018, .09))
        # fenders over the twins: thin, bent round the wheel
        a = np.radians(np.linspace(12, 168, 14 if n else 6))
        P = np.stack([.66 * np.cos(a), np.full(len(a), s * .885), R + .66 * np.sin(a)], 1)
        out.append(bar("FENDER", "body", P, [(0, -.355), (.012, -.355), (.012, .355), (0, .355), (-.045, .355), (-.045, .345), (-.012, .345), (-.012, -.355)], np.stack([np.cos(a), 0 * a, np.sin(a)], 1), angle=30))
        out.append(rbox("MUD FLAP", "black", (.014, .66, .36), (-.665, s * .885, .52), .004, 1))
    out.append(rbox("CAB STAND", "chassis", (1.40, 1.16, .20), (-1.36, 0, 1.225), .02, 1))
    # ---- cab, on rubber feet over the frame's middle
    x0, x1, z0, zr, hw = -2.10, -.62, 1.36, 2.92, .66
    out += [rbox("CAB FOOT", "black", (.12, .12, .06), (x, y, 1.345), .02, 1) for x in (x0 + .2, x1 - .1) for y in (-.45, .45)]
    side = [(x0, z0), (x1 + .06, z0), (x1 + .10, 1.80), (x1 - .16, zr - .06), (x0 + .06, zr - .06)]
    cab = soft([(rounded([(x0, z0), (x1 + .06, z0), (x1 + .09, 1.74), (x0, 1.74)], [.04, .1, .03, .02], 4), SIDE, -hw, hw)], .02)
    cab = cab - block(x0 + .05, x1 + .02, 2 * hw - .10, z0 + .06, 2)
    out.append(solid("CAB", "body", cab, 38))
    q = [post("CAB POST", "black", [(x1 + .05, .62, 1.72), (x1 - .17, .60, zr - .04)], .07, .07, (1, 0, .3), .014, .02),
         post("CAB POST", "black", [(x0 + .05, .62, 1.72), (x0 + .09, .60, zr - .04)], .09, .07, (1, 0, 0), .014, .02),
         post("CAB POST", "black", [(-1.42, .625, 1.72), (-1.42, .60, zr - .04)], .06, .05, (1, 0, 0), .01, .02)]
    out += q + [p.mirrored() for p in q]
    roof = soft([(rounded([(x0 - .02, zr - .07), (x1 - .06, zr - .07), (x1 - .02, zr - .02), (x1 - .20, zr + .04), (x0 + .12, zr + .05), (x0 - .04, zr)], [.02, .02, .02, .1, .1, .03], 4), SIDE, -.68, .68),
                 (rounded([(x0 - .04, -.66), (x1 - .01, -.66), (x1 - .01, .66), (x0 - .04, .66)], .10, 5), TOP, 2, 4)], .018)
    out.append(solid("CAB ROOF", "body", roof, 38))
    for s in (1, -1):
        out += framed("CAB DOOR", [(-1.38, 1.44), (x1 + .03, 1.44), (x1 + .055, 1.72), (x1 - .16, zr - .09), (-1.38, zr - .09)], SIDE, s * .665, .05, .03, r=.05)
        out += framed("CAB WINDOW", [(x0 + .10, 1.78), (-1.46, 1.78), (-1.46, zr - .09), (x0 + .13, zr - .09)], SIDE, s * .655, .035, .025, r=.05)
        out.append(rail("DOOR HANDLE", "black", [(-1.30, s * .67, 1.86), (-1.30, s * .71, 1.86), (-1.30, s * .71, 2.06), (-1.30, s * .67, 2.06)], .012, .02))
        # mirrors out in front of the fenders
        M = [p.moved(t=(-.30, .96, 2.30)) for p in mirror(.36, .22, .11, "black", n)] + [rail("MIRROR ARM", "black", [(x1 - .02, .64, 2.0), (-.36, .92, 2.08), (-.28, 1.02, 2.14), (-.28, 1.05, 2.30)], .014, .06)]
        out += M if s > 0 else [p.mirrored() for p in M]
    for nm, a, b, w0, w1, q in (("SCREEN", (x1 + .085, 1.74), (x1 - .155, zr - .07), .59, .57, 1), ("REAR SCREEN", (x0 + .005, 1.80), (x0 + .045, zr - .07), .57, .55, -1)):
        a, b = np.array(a), np.array(b)
        L = np.hypot(*(b - a))
        up_ = np.array([(b - a)[0] / L, 0, (b - a)[1] / L])
        Rr = np.stack([[0, 1.0, 0], up_, np.cross([0, 1.0, 0], up_)], 1)
        out += [p.moved(Rr, (a[0], 0, a[1])) for p in framed(nm, [(-w0, 0), (w0, 0), (w1, L), (-w1, L)], np.eye(3), .012 * q, .04, .024, r=.05)]
        if n:
            nn, at = Rr[:, 2] * q, np.array([a[0], .0, a[1] + .02]) + Rr[:, 2] * q * .03
            out += [tube("WIPER", "black", [at, at + up_ * .45 + [0, .10, 0] + nn * .03, at + up_ * .70 + [0, .14, 0] + nn * .005], .010, 6),
                    tube("WIPER BLADE", "black", [at + up_ * .34 + [0, .05, 0], at + up_ * 1.0 + [0, .22, 0]], .010, 5)]
    driver(m, -1.62, 1.72, 1.42, (-1.02, 1.98), .52)
    out += [rbox("SEAT STAND", "dark", (.40, .46, .30), (-1.62, 0, 1.57), .03, 1), rbox("CAB FLOOR", "rubber", (1.34, 1.16, .014), (-1.34, 0, 1.43), .003, 1)]
    # ---- stack and air intake beside the hood
    out += [tube("EXHAUST", "steel", bent([(-2.45, -.42, 1.95), (-2.45, -.42, 2.90), (-2.56, -.42, 3.02)], .08), .055, 14), tube("EXHAUST GUARD", "chassis", [(-2.45, -.42, 2.02), (-2.45, -.42, 2.62)], .085, 16),
            tube("AIR INTAKE", "black", [(-2.45, .40, 1.95), (-2.45, .40, 2.44)], .055, 14), revolve("AIR INTAKE", "black", [(0, .10), (.09, .08), (.115, .0), (.115, -.06), (0, -.06)], 20, "z").moved(t=(-2.45, .40, 2.48))]
    # ---- mast: wide, its cylinders outside
    x = mast(m, .50, 1.46, 3.42, up, .24, .12, (-.30, .40, 1.42), .16, .30)
    out += carriage(2.44, .84, 1.60, 2.40, .22, .085, 1.30, (FACE, 0, .10 + up), bars=9)
    out.append(rbox("CARRIAGE BLOCK", "chassis", (max(FACE - x + .02, .06), .95, .70), ((FACE + x) / 2 - .08, 0, .56 + up), .015, 1, "forks"))
    if n:
        for s in (1, -1):                                                              # what shifts the forks sideways
            out += [tube("FORK SHIFT", "chrome", [(FACE - .15, s * .12, .46 + up), (FACE - .15, s * .62, .46 + up)], .028, 10, "forks"), tube("FORK SHIFT", "chassis", [(FACE - .15, s * .05, .46 + up), (FACE - .15, s * .34, .46 + up)], .045, 12, "forks")]
    if sp["load"] == "pallet":
        out += pallet_load((FACE, 0, .185 + up), wide=2.2, deep=2.2)
    # ---- lamps
    for s, t in ((1, "L"), (-1, "R")):
        lamp(m, f"dipped.{t}", "dipped", (.36, s * 1.05, 1.36), .080, 1, "square", (.10, s * 1.00, 1.22))
        lamp(m, f"work.{t}", "work", (x1 + .02, s * .50, zr + .13), .075, 1, "square", (x1 - .10, s * .50, zr + .03), 14)
        lamp(m, f"work_rear.{t}", "work", (x0 - .10, s * .50, zr + .10), .070, -1, "square", (x0 + .02, s * .50, zr + .01), 16)
    front_turns(m, .33, 1.05, 1.49, (.03, .16, .05))
    rear_lamps(m, -4.40, .90, 1.30, (.08, .30, .10), upright=False)
    if sp["extra"] == "beacon":
        beacon(m, (-1.85, -.42, zr + .05), .070, .14)
    out += fr_badge(np.array([-4.475, 0, 1.385]), unit(-.76, 0, .65), .16, n)
    # ---- wheels: twins in front, single behind
    ty, rm = tyre(R, TW, .30, 40 if n else 12, n, True, .014), rim(.30, TW, .10, 10, .72, hub=.42)
    turn = np.diag([-1., -1., 1.])
    one = [ty, *rm]
    pair = one + [p.moved(turn, (0, -.345, 0)) for p in ((ty, rm[0]) if n else ())]
    out += on_axle(pair, 0, 1.06, R, ("wheel_fl", "wheel_fr")) + on_axle(one, -WB, 1.02, R, ("wheel_rl", "wheel_rr"))
    out += [rbox("AXLE", "castiron", (.42, 1.30, .40), (0, 0, R), .08, 2), rbox("REAR AXLE", "castiron", (.24, 1.60, .22), (-WB, 0, R), .04, 1)]
    m.axles = [Axle(0, 1.06, R, TW, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True, twin=True), Axle(-WB, 1.02, R, TW, {"L": "wheel_rl", "R": "wheel_rr"}, steered=True)]
    m.skin = Hull(views([([(-4.4, .5), (-1.1, .5), (-1.1, 1.18), (-2.98, 1.2), (-2.98, 1.6), (-4.4, 1.44), (REAR, 1.1)], SIDE, -1.18, 1.18), ([(0, -1.2), (-4.1, -1.2), (REAR, -.7), (REAR, .7), (-4.1, 1.2), (0, 1.2)], TOP, 0, 2)]))
    m.boxes = [((.24, 1.46, 3.3), (.62, 0, 1.8)), ((1.5, 1.2, .75), (-2.95, 0, 1.55)), ((1.5, 1.32, .38), (-1.36, 0, 1.55)), ((1.4, 1.3, .12), (-1.38, 0, zr)), ((1.6, 1.0, .8), (-.3, 0, .85)),
               ((2.4, 1.5, .08), (2.12, 0, .14 + up)), ((.07, 2.4, 1.55), (.86, 0, .9 + up))]
    return m


def size(sp) -> Size:
    return Size(REAR, FACE + 2.40, W, 5.72 if sp["mast"] == "up" else 3.55)


DESIGN = Design("forklift_heavy_16t", "Diesel, 16 t, twin tyres, cab high up", "forklift", size, make, offered=False, weight=1.0, colour="RAL 2011", waist=lambda sp: 1.2)
