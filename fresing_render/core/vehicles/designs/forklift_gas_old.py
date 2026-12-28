"""Forklift, gas, 3 t: an old working one, square, its bottle on the back (task 0836f1). Our own design.

Sizes of the class (``tasks/0836/REFERENCES-f1.md``): 2.70 m to the fork face, 1.24 m wide, 2.17 m high, wheelbase 1.70 m. Folded plate, straight
posts, round lamps, painted wheels.
"""
from __future__ import annotations

from ..forklifts import *  # noqa: F401,F403
from ..forklifts import driver, guard, mast, near
from ..kit import Axle, Model
from ..parts import fr_badge
from ..spec import Design, Size
from ..wheels import tyre

WB, FACE, REAR, W, H = 1.70, .49, -2.21, 1.24, 2.17
R1, W1, R2, W2 = .345, .215, .285, .165


def bottle(out, at, n):
    """An 11 kg gas bottle lying across in its cradle, with straps, valve and collar."""
    x, y, z = at
    r, half = .150, .27
    prof = [(0, -half - .06), (r * .6, -half - .05), (r, -half + .02), (r, half - .04), (r * .72, half + .03), (.045, half + .06), (.045, half + .09), (0, half + .09)]
    out.append(revolve("GAS BOTTLE", "alu", prof, 28).moved(t=at))
    if n:
        out.append(revolve("BOTTLE COLLAR", "steel", [(.095, half + .02), (.100, half + .12), (.094, half + .12), (.089, half + .02)], 20, closed=True).moved(t=at))
        out.append(rbox("BOTTLE VALVE", "steel", (.03, .07, .05), (x, y + half + .10, z), .008, 1))
        out.append(hose([(x, y + half + .13, z), (x + .10, y + half + .16, z + .02), (x + .24, y + half + .08, z - .08), (x + .30, y + half + .02, z - .18)]))
    for s in (-.16, .14):
        out.append(revolve("BOTTLE STRAP", "steel", [(r + .001, s - .02), (r + .006, s - .02), (r + .006, s + .02), (r + .001, s + .02)], 28, closed=True).moved(t=at))
        out.append(rbox("BOTTLE CRADLE", "chassis", (.34, .05, .13), (x, y + s, z - r - .03), .008, 1))


def make(sp, level="near", split=False) -> Model:
    m, n = Model([]), level == "near"
    out, up = m.parts, 3.0 if sp["mast"] == "up" else .0
    # ---- counterweight: a square casting with a stepped back and a hole for the pin
    side = rounded([(-1.28, .20), (-1.28, .98), (-2.02, .98), (REAR, .80), (REAR, .34), (-2.09, .20)], [0, 0, .05, .06, .06, .04], 4)
    top = rounded([(-1.2, -.60), (REAR, -.60), (REAR, .60), (-1.2, .60)], [0, .17, .17, 0], 7)
    C = soft([(side, SIDE, -.62, .62), (top, TOP, 0, 1.4)], .018, 10)
    for s in (1, -1):
        C = C - prism(cross(rounded([(-WB - .37, -1), (-WB + .37, -1), (-WB + .37, .56), (-WB + .22, .68), (-WB - .22, .68), (-WB - .37, .56)], .05, 3)), SIDE, *((.36, .8) if s > 0 else (-.8, -.36)))
    C = slots(C, [(x, .47, x + .045, .80) for x in np.arange(-.30, .28, .085)], FRONT, -2.4, -2.10, .010)
    out.append(solid("COUNTERWEIGHT", "body", C, 32))
    out += [rbox("TOW BLOCK", "chassis", (.10, .20, .16), (REAR + .02, 0, .30), .015, 1), tube("TOW PIN", "steel", [(REAR - .008, 0, .22), (REAR - .008, 0, .44)], .016, 8)]
    # ---- hood: a folded box with a lid and a latch
    B = soft([(rounded([(-1.32, .26), (-.50, .26), (-.50, .99), (-.56, 1.03), (-1.32, 1.03)], [0, .01, .03, .02, 0], 3), SIDE, -.50, .50)], .010, 8)
    B = groove(B, rect(-1.6, .90, -.3, 1.4, 0), SIDE, .47, .7) if n else B
    B = groove(B, rect(-1.6, .90, -.3, 1.4, 0), SIDE, -.7, -.47) if n else B
    B = slots(B, [(x, .52, x + .03, .78) for x in np.arange(-1.16, -.70, .06)], SIDE, .485, .7)
    B = slots(B, [(x, .52, x + .03, .78) for x in np.arange(-1.16, -.70, .06)], SIDE, -.7, -.485)
    out.append(solid("HOOD", "body", B, 32))
    # ---- side sills with an open step, flat front plate, square fenders
    for s in (1, -1):
        out.append(rbox("SILL", "body", (.92, .10, .26), (-.84, s * .555, .40), .012, 1))
        out.append(rbox("STEP", "chassis", (.34, .16, .03), (-.38, s * .53, .33), .006, 1))
        out.append(rbox("STEP HANGER", "chassis", (.03, .14, .26), (-.545, s * .53, .45), .005, 1))
        g = soft([(rounded([(.40, .40), (.40, .60), (.20, .78), (-.34, .78), (-.52, .60), (-.52, .57), (-.33, .74), (.18, .74), (.36, .58), (.36, .40)], .015, 3), SIDE, .37, .615)], .004, 6)
        p = solid("FENDER", "body", g, 25)
        out.append(p if s > 0 else p.mirrored())
    F = soft([(rounded([(-.52, .26), (.25, .26), (.25, .76), (.16, 1.20), (.06, 1.20), (.10, .76), (.02, .60), (-.52, .60)], .02, 3), SIDE, -.375, .375)], .008, 8)
    out.append(solid("FRONT", "body", F, 30))
    out.append(rbox("FLOOR MAT", "rubber", (.50, .74, .014), (-.25, 0, .607), .004, 1))
    driver(m, -.86, 1.03, .61, (-.20, 1.26), .46, console=False)
    if n:
        for y in (.10, .20):
            out.append(revolve("INSTRUMENTS", "gloss", [(0, 0), (.035, 0), (.040, .006), (.040, .02)], 16, "x").moved(t=(.050, y, 1.12)))
    # ---- straight posts, flat roof with bars lengthwise
    zr = 2.13
    guard(m, [[(.12, .50, .78), (.10, .50, 1.22), (-.26, .50, zr)], [(-1.46, .50, .96), (-1.46, .50, zr)]], (-1.46, -.26, .525, zr, zr), .055, .055, bars=8, across=False, bend=.02, bar_=(.045, .012))
    q = rbox("GUARD FRAME", "black", (1.20, .055, .055), (-.86, .50, zr), .008, 1)
    out += [q, q.mirrored()]
    bottle(out, (-1.82, 0, 1.17), n)
    # ---- mast
    x = mast(m, .27, .80, 2.12, up, .13, .06, (-.02, .31, .72), .08, .14, "chassis")
    out += carriage(1.10, .50, 1.22, 1.15, .125, .045, .60, (FACE, 0, .06 + up), bars=5, mat="chassis")
    out.append(rbox("CARRIAGE BLOCK", "chassis", (max(FACE - x + .02, .04), .52, .42), ((FACE + x) / 2 - .05, 0, .34 + up), .01, 1, "forks"))
    if sp["load"] == "pallet":
        out += pallet_load((FACE, 0, .105 + up))
    # ---- lamps: round, on brackets
    for s, t in ((1, "L"), (-1, "R")):
        lamp(m, f"dipped.{t}", "dipped", (.16, s * .575, 1.42), .078, 1, "round", (.02, s * .52, 1.42))
        out.append(rbox("LAMP BRACKET", "black", (.10, .06, .03), (.05, s * .53, 1.42), .004, 1))
    lamp(m, "work_rear", "work", (-1.56, .30, 1.98), .070, -1, "round", (-1.47, .30, 2.08), 14)
    front_turns(m, .15, .575, 1.29, (.03, .085, .045))
    rear_lamps(m, -1.50, .50, 1.30, (.05, .075, .22), plain=False)
    if sp["extra"] == "beacon":
        beacon(m, (-1.36, -.30, zr + .02), .068, .15)
    out += fr_badge(np.array([-1.0, .497, .845]), unit(0, 1.0, 0), .085, n)
    out.append(tube("EXHAUST", "steel", bent([(-1.40, -.40, .90), (-1.40, -.56, .98), (-1.40, -.56, 1.95), (-1.48, -.56, 2.04)], .05), .028, 10))
    # ---- wheels
    t1 = [tyre(R1, W1, .19, 36 if n else 12, n, True, .010), *rim(.19, W1, .07, 6, mat="plate_white", holes=6)]
    t2 = [tyre(R2, W2, .127, 32 if n else 10, n, True, .008), *rim(.127, W2, .045, 5, mat="plate_white")]
    out += on_axle(t1, 0, .5125, R1, ("wheel_fl", "wheel_fr")) + on_axle(t2, -WB, .49, R2, ("wheel_rl", "wheel_rr"))
    out += [rbox("AXLE", "castiron", (.24, .72, .22), (0, 0, R1), .04, 1), rbox("REAR AXLE", "castiron", (.16, .76, .13), (-WB, 0, R2), .03, 1)]
    m.axles = [Axle(0, .5125, R1, W1, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True), Axle(-WB, .49, R2, W2, {"L": "wheel_rl", "R": "wheel_rr"}, steered=True)]
    m.skin = Hull(views([([(-2.09, .2), (-.5, .26), (-.5, 1.03), (-2.02, .98), (REAR, .8), (REAR, .34)], SIDE, -.6, .6)]))
    m.boxes = [((.13, .80, 2.06), (.33, 0, 1.09)), ((.7, 1.1, .4), (-.1, 0, .58)), ((1.25, 1.05, .05), (-.86, 0, zr)), ((1.15, .72, .05), (1.06, 0, .08 + up)), ((.05, 1.0, 1.2), (.46, 0, .68 + up)),
               ((.30, .6, .30), (-1.82, 0, 1.17)), *(((.055, .055, 1.15), (x_, s * .5, 1.55)) for x_ in (-.05, -1.46) for s in (1, -1))]
    return m


def size(sp) -> Size:
    return Size(REAR, FACE + 1.15, W, 4.30 if sp["mast"] == "up" else 2.36 if sp["extra"] == "beacon" else H)


DESIGN = Design("forklift_gas_old", "Gas, 3 t, an old working one, square", "forklift", size, make, offered=False, weight=1.5, colour="RAL 1006", waist=lambda sp: .62)
