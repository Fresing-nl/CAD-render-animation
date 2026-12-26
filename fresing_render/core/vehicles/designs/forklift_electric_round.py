"""Forklift, electric, 2 t: three wheels, short and round (task 0836f1). Our own design.

Sizes of the class (``tasks/0836/REFERENCES-f1.md``): 1.98 m to the fork face, 1.15 m wide, 2.06 m high, wheelbase 1.25 m. The body is one
drop from the hood to the counterweight, the guard one arch from the dash to the rear.
"""
from __future__ import annotations

from ..forklifts import *  # noqa: F401,F403
from ..forklifts import driver, guard, lift_of, mast, near
from ..kit import Axle, Model
from ..parts import fr_badge
from ..spec import Design, Size
from ..wheels import tyre

WB, FACE, REAR, W, H = 1.25, .37, -1.61, 1.15, 2.06
R1, W1, R2, W2 = .229, .20, .19, .115


def make(sp, level="near", split=False) -> Model:
    m, n = Model([]), level == "near"
    out, up = m.parts, 3.0 if sp["mast"] == "up" else .0
    # ---- body: hood and counterweight in one drop
    side = rounded([(-.44, .12), (-.44, .97), (-1.06, .985), (-1.40, .90), (-1.60, .62), (REAR, .40), (-1.54, .13)], [.0, .05, .30, .30, .22, .12, .05], 8)
    top = rounded([(-.40, -.56), (-1.18, -.555), (REAR, -.36), (REAR, .36), (-1.18, .555), (-.40, .56)], [0, .40, .26, .26, .40, 0], 9)
    B = soft([(side, SIDE, -.60, .60), (top, TOP, 0, 1.2)], .045)
    B = B - block(-1.52, -.98, .62, 0, .44)                                          # the steered pair's room
    B = groove(B, rounded([(-.52, .60), (-1.12, .60), (-1.25, .52), (-1.25, 1.2), (-.52, 1.2)], .03, 3), SIDE, .535, .7) if n else B      # the battery's side door
    B = groove(B, rounded([(-.52, .60), (-1.12, .60), (-1.25, .52), (-1.25, 1.2), (-.52, 1.2)], .03, 3), SIDE, -.7, -.535) if n else B
    B = slots(B, [(-.24, z, .24, z + .018) for z in (.50, .54, .58, .62, .66)], FRONT, -2, -1.50)
    low = prism(cross([(-3, 0), (3, 0), (3, .30), (-3, .30)]), SIDE, -1, 1)
    out += [solid("BODY", "body", B - low, 40), solid("BODY SILL", "black", B ^ low, 40)]
    # ---- front: floor, wheel covers, dash
    F = soft([(rounded([(-.46, .13), (.20, .13), (.235, .55), (.17, .60), (.10, 1.00), (.01, 1.06), (-.05, 1.00), (-.06, .56), (-.12, .47), (-.46, .47)], [0, .03, .05, .05, .06, .04, .05, .08, .04, 0], 5), SIDE, -.36, .36)], .025)
    out.append(solid("FRONT", "black", F, 40))
    for s in (1, -1):
        c = [(.335 * math.cos(a), R1 + .335 * math.sin(a)) for a in np.radians(np.linspace(18, 150, 12))]
        g = rounded([(.32, .32), *c, (-.46, .47), (-.46, .56), (-.30, .60), (-.02, .66), (.17, .62), (.31, .48)], [0] * 13 + [0, 0, .1, .1, .1, .06], 4)
        g = views([(g, SIDE, .33, .57)]) if not n else soft([(g, SIDE, .33, .575)], .014)
        p = solid("FENDER", "body", g, 40)
        out.append(p if s > 0 else p.mirrored())
        out.append(rbox("STEP", "black", (.30, .22, .035), (-.30, s * .46, .37), .012, 1))
        out += grip("STEP GRIP", "steel", (.26, .16), (-.30, s * .46, .391))
    out += [rbox("FLOOR MAT", "rubber", (.36, .70, .012), (-.26, 0, .476), .004, 1)]
    # ---- driver, guard
    driver(m, -.80, .985, .48, (-.18, 1.17))
    guard(m, [[(.075, .45, .60), (.05, .45, .95), (-.10, .45, 1.60), (-.30, .44, 2.03), (-1.02, .43, 2.03), (-1.34, .43, 1.60), (-1.38, .43, .84)]],
          (-.36, -.98, .44, 2.025, 2.025), .06, .07, bars=7, bend=[0, .06, .30, .30, .34, .30, 0])
    # ---- mast, forks
    x = mast(m, .185, .74, 2.02, up, .115, .052, (-.02, .27, .52), .06, .10)
    fx = FACE
    out += carriage(.98, .43, 1.02, 1.10, .10, .038, .50, (fx, 0, .055 + up), bars=6)
    if sp["load"] == "pallet":
        out += pallet_load((fx, 0, .095 + up))
    out.append(rbox("CARRIAGE BLOCK", "chassis", (max(fx - x + .02, .04), .46, .36), ((fx + x) / 2 - .05, 0, .30 + up), .01, 1, "forks"))
    # ---- lamps
    for s, t in ((1, "L"), (-1, "R")):
        lamp(m, f"dipped.{t}", "dipped", (.075, s * .53, 1.52), .062, 1, "square", (-.08, s * .46, 1.52))
        lamp(m, f"work_rear.{t}", "work", (-1.34, s * .36, 1.94), .05, -1, "square", (-1.18, s * .40, 1.96), -14)
    front_turns(m, .03, .53, 1.42, (.02, .10, .03))
    rear_lamps(m, -1.405, .49, 1.20, (.05, .055, .26))
    if sp["extra"] == "beacon":
        beacon(m, (-1.0, .30, 2.06), .052, .10)
    N = np.array([-1.0, 0, .32]) / 1.05
    out += fr_badge(np.array([-1.545, 0, .775]), N, .10, n)
    # ---- wheels
    t1 = [tyre(R1, W1, .135, 40 if n else 12, False), *rim(.135, W1, .05, 6)]
    t2 = [tyre(R2, W2, .115, 32 if n else 10, False), *rim(.115, W2, .03, 5)]
    out += on_axle(t1, 0, .475, R1, ("wheel_fl", "wheel_fr")) + on_axle(t2, -WB, .085, R2, ("wheel_rl", "wheel_rr"))
    out.append(rbox("AXLE", "castiron", (.16, .60, .16), (0, 0, R1), .03, 1))
    m.axles = [Axle(0, .475, R1, W1, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True), Axle(-WB, .085, R2, W2, {"L": "wheel_rl", "R": "wheel_rr"}, steered=True)]
    # ---- far
    m.skin = Hull(views([(cross(side).simplify(.05).to_polygons()[0], SIDE, -.56, .56), (cross(top).simplify(.08).to_polygons()[0], TOP, 0, 1.2)]))
    m.boxes = [((.10, .74, 2.0), (.24, 0, 1.03)), ((.5, .8, .4), (-.15, 0, .35)), ((1.0, .9, .04), (-.62, 0, 2.03)), ((1.1, .62, .04), (.9, 0, .08 + up)),
               ((.05, .9, 1.0), (.35, 0, .58 + up)), *(((.05, .05, 1.1), (x_, s * .44, 1.48)) for x_ in (-.05, -1.36) for s in (1, -1))]
    return m


def size(sp) -> Size:
    return Size(REAR, FACE + 1.10, W, 4.10 if sp["mast"] == "up" else 2.20 if sp["extra"] == "beacon" else H)


DESIGN = Design("forklift_electric_round", "Electric, 2 t, three wheels, short and round", "forklift", size, make, offered=False, weight=2.0, colour="RAL 6018", waist=lambda sp: .6)
