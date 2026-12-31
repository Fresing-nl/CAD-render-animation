"""Forklift, diesel, 3.5 t: today's, with a closed glass cab (task 0836f1). Our own design.

Sizes of the class (``tasks/0836/REFERENCES-f1.md``): 2.80 m to the fork face, 1.26 m wide, 2.32 m high, wheelbase 1.93 m. Taut lines, the cab
leans forward, its frame and the counterweight are one wedge seen from the side.
"""
from __future__ import annotations

from ..forklifts import *  # noqa: F401,F403
from ..forklifts import driver, mast, near
from ..kit import Axle, Model
from ..parts import fr_badge
from ..spec import Design, Size
from ..wheels import tyre

WB, FACE, REAR, W, H = 1.93, .49, -2.31, 1.26, 2.32
R1, W1, R2, W2 = .355, .235, .29, .17


def make(sp, level="near", split=False) -> Model:
    m, n = Model([]), level == "near"
    out, up = m.parts, 3.0 if sp["mast"] == "up" else .0
    # ---- the counterweight: a wedge with cut corners, its upper edge a sharp line
    side = rounded([(-1.30, .24), (-1.30, 1.12), (-1.72, 1.14), (-2.16, 1.06), (REAR, .84), (-2.28, .42), (-2.20, .24)], [0, .02, .15, .07, .07, .08, .05], 6)
    top = rounded([(-1.20, -.60), (-1.95, -.60), (-2.20, -.47), (REAR, -.22), (REAR, .22), (-2.20, .47), (-1.95, .60), (-1.20, .60)], [0, .16, .14, .10, .10, .14, .16, 0], 5)
    C = soft([(side, SIDE, -.62, .62), (top, TOP, 0, 1.4)], .026)
    for s in (1, -1):
        C = C - prism(cross(circle(-WB, R2, .352, 32)), SIDE, *((.34, .8) if s > 0 else (-.8, -.34)))
    C = C - soft([(rounded([(-.30, .52), (.30, .52), (.24, .86), (-.24, .86)], .03, 4), FRONT, -3, -2.13)], .012)
    C = slots(C, [(-.22, z, .22, z + .022) for z in np.arange(.55, .84, .048)], FRONT, -2.4, -2.07)
    if n:
        C = groove(C, rect(-2.6, 1.02, -1.0, 1.6, 0), SIDE, .50, .8, .006)
        C = groove(C, rect(-2.6, 1.02, -1.0, 1.6, 0), SIDE, -.8, -.50, .006)
    out.append(solid("COUNTERWEIGHT", "body", C, 38))
    # ---- hood and the frame between the wheels
    B = soft([(rounded([(-1.34, .24), (-.36, .24), (-.36, .60), (-.62, .66), (-.62, 1.02), (-.72, 1.08), (-1.34, 1.11)], [0, .03, .03, .06, .05, .06, 0], 5), SIDE, -.56, .56)], .022)
    B = groove(B, rect(-1.22, .36, -.70, 1.0, .03, 3), SIDE, .54, .7)
    B = groove(B, rect(-1.22, .36, -.70, 1.0, .03, 3), SIDE, -.7, -.54)
    out.append(solid("HOOD", "body", B, 38))
    F = soft([(rounded([(-.40, .26), (.26, .26), (.30, .60), (.20, 1.06), (.08, 1.16), (-.02, 1.10), (-.02, .66), (-.10, .58), (-.40, .58)], [0, .04, .05, .08, .06, .05, .08, .04, 0], 5), SIDE, -.385, .385)], .022)
    out.append(solid("FRONT", "black", F, 40))
    for s in (1, -1):
        arc = [(.42 * math.cos(a), R1 + .42 * math.sin(a)) for a in np.radians(np.linspace(40, 162, 13))]
        g = rounded([(.365, .58), *arc, (-.42, .47), (-.56, .47), (-.56, .60), (-.44, .69), (-.24, .86), (.10, .88), (.30, .76), (.365, .65)], [0] * 14 + [.02, .02, .08, .12, .14, .12, .06, .06], 5)
        p = solid("FENDER", "black", soft([(g, SIDE, .36, .63)], .016), 40)
        out.append(p if s > 0 else p.mirrored())
        out.append(rbox("STEP", "chassis", (.36, .20, .20), (-.50, s * .52, .36), .02, 1))
        out += grip("STEP GRIP", "steel", (.30, .15), (-.50, s * .53, .465))
    out.append(rbox("FLOOR MAT", "rubber", (.56, .76, .012), (-.32, 0, .586), .004, 1))
    driver(m, -.98, 1.10, .59, (-.26, 1.30))
    # ---- the cab: four slanted posts, a roof with a glass pane, windows all round
    zr = 2.27
    fr = [(.20, .53, .86), (.14, .53, 1.20), (-.22, .50, zr - .02)]
    rr = [(-1.86, .52, 1.12), (-1.74, .51, 1.62), (-1.42, .49, zr - .02)]
    for P, a in ((fr, .075), (rr, .12)):
        q = post("CAB POST", "black", P, a, .06, (1, 0, .3), .014, .22)
        out += [q, q.mirrored()]
    roof = soft([(rounded([(-1.56, zr - .06), (-.10, zr - .06), (-.13, zr + .015), (-.42, zr + .05), (-1.34, zr + .05), (-1.58, zr)], [.02, .02, .03, .2, .2, .03], 5), SIDE, -.56, .56),
                 (rounded([(-1.58, -.44), (-.09, -.50), (-.09, .50), (-1.58, .44)], .10, 5), TOP, 2, 3)], .014)
    hole = prism(cross(rect(-1.02, -.36, -.26, .36, .06, 4)), TOP, 2, 3)
    out.append(solid("CAB ROOF", "black", roof - hole, 40))
    out += [rbox("GUARD BAR", "black", (.022, .74, .035), (x, 0, zr), .004, 1) for x in np.linspace(-.92, -.36, 5)]
    out.append(pane("ROOF GLASS", rect(-1.02, -.36, -.26, .36, 0), TOP, zr + .03))
    # door: from the front post to the rear one, its frame and glass, handle
    door = [(.09, .70), (.10, 1.18), (-.24, 2.19), (-1.40, 2.19), (-1.60, 1.70), (-1.60, 1.20), (-.66, 1.18), (-.66, .70)]
    for s in (1, -1):
        d = framed("CAB DOOR", door, SIDE, s * .545, .045, .03, r=[.03, .1, .06, .06, .1, .05, .12, .05])
        out += d
        out.append(rail("DOOR HANDLE", "black", [(-.70, s * .55, 1.30), (-.70, s * .585, 1.30), (-.70, s * .585, 1.52), (-.70, s * .55, 1.52)], .010, .02))
        out.append(rail("GRAB RAIL", "black", [(-.02, s * .56, 1.42), (-.03, s * .61, 1.43), (-.17, s * .59, 1.86), (-.16, s * .54, 1.87)], .012, .03))
    # front and rear screens follow the posts
    for nm, a, b, w0, w1 in (("SCREEN", (.165, 1.14), (-.215, 2.20), .49, .46), ("REAR SCREEN", (-1.845, 1.20), (-1.47, 2.18), .47, .45)):
        a, b = np.array(a), np.array(b)
        L = np.hypot(*(b - a))
        up_ = np.array([(b - a)[0] / L, 0, (b - a)[1] / L])
        R = np.stack([[0, 1.0, 0], up_, np.cross([0, 1.0, 0], up_)], 1)
        flat = framed(nm, [(-w0, 0), (w0, 0), (w1, L), (-w1, L)], np.eye(3), .012 if nm == "SCREEN" else -.012, .035, .024, r=.04)
        out += [p.moved(R, (a[0], 0, a[1])) for p in flat]
        if n:
            q = 1 if nm == "SCREEN" else -1
            nn = R[:, 2] * q
            at = np.array([a[0], .05, a[1] + .02]) + nn * .03
            out.append(tube("WIPER", "black", [at, at + up_ * .30 + [0, .10, 0] + nn * .02, at + up_ * .56 + [0, .16, 0] + nn * .005], .008, 6))
            out.append(tube("WIPER BLADE", "black", [at + up_ * .24 + [0, .06, 0], at + up_ * .78 + [0, .24, 0]], .009, 5))
    # ---- mast, forks
    x = mast(m, .275, .82, 2.24, up, .135, .06, (-.02, .32, .70), .08, .12)
    out += carriage(1.18, .50, 1.18, 1.20, .125, .045, .56, (FACE, 0, .06 + up), bars=7)
    out.append(rbox("CARRIAGE BLOCK", "chassis", (max(FACE - x + .02, .04), .52, .42), ((FACE + x) / 2 - .05, 0, .34 + up), .01, 1, "forks"))
    if sp["load"] == "pallet":
        out += pallet_load((FACE, 0, .105 + up))
    # ---- lamps
    for s, t in ((1, "L"), (-1, "R")):
        lamp(m, f"dipped.{t}", "dipped", (.225, s * .585, 1.30), .058, 1, "square", (.12, s * .54, 1.28))
        lamp(m, f"work.{t}", "work", (-.05, s * .42, zr + .10), .062, 1, "square", (-.16, s * .42, zr + .02), 12)
        lamp(m, f"work_rear.{t}", "work", (-1.62, s * .36, zr + .055), .055, -1, "square", (-1.50, s * .36, zr), 18)
    front_turns(m, .21, .585, 1.40, (.02, .11, .035))
    rear_lamps(m, -1.90, .485, 1.32, (.06, .07, .30))
    if sp["extra"] == "beacon":
        beacon(m, (-1.30, -.34, zr + .05), .055, .11)
    out += fr_badge(np.array([-2.232, 0, .955]), unit(-.83, 0, .56), .115, n)
    # exhaust through the counterweight's top, LPG-free: a short stack beside the cab
    out.append(tube("EXHAUST", "chassis", bent([(-1.96, -.44, 1.05), (-1.96, -.44, 1.62), (-2.03, -.44, 1.72)], .06), .034, 12))
    # ---- wheels
    t1 = [tyre(R1, W1, .19, 40 if n else 12, n, True, .008), *rim(.19, W1, .06, 8, holes=0)]
    t2 = [tyre(R2, W2, .127, 36 if n else 10, n, True, .006), *rim(.127, W2, .04, 6)]
    out += on_axle(t1, 0, .5125, R1, ("wheel_fl", "wheel_fr")) + on_axle(t2, -WB, .485, R2, ("wheel_rl", "wheel_rr"))
    out += [rbox("AXLE", "castiron", (.24, .72, .22), (0, 0, R1), .04, 1), rbox("REAR AXLE", "castiron", (.16, .76, .13), (-WB, 0, R2), .03, 1)]
    m.axles = [Axle(0, .5125, R1, W1, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True), Axle(-WB, .485, R2, W2, {"L": "wheel_rl", "R": "wheel_rr"}, steered=True)]
    m.skin = Hull(views([([(-2.05, .2), (-.4, .24), (-.4, .6), (-.62, 1.1), (-2.16, 1.08), (REAR, .84)], SIDE, -.58, .58), ([(-.3, -.6), (-1.95, -.6), (REAR, -.25), (REAR, .25), (-1.95, .6), (-.3, .6)], TOP, 0, 2)]))
    m.boxes = [((.13, .82, 2.2), (.34, 0, 1.15)), ((.6, 1.1, .5), (-.1, 0, .6)), ((1.4, 1.0, .08), (-.82, 0, zr)), ((1.2, .7, .05), (1.09, 0, .08 + up)), ((.05, 1.1, 1.15), (.46, 0, .66 + up)),
               *(((.07, .06, 1.2), (x_, s * .52, 1.7)) for x_ in (.0, -1.65) for s in (1, -1))]
    return m


def size(sp) -> Size:
    return Size(REAR, FACE + 1.20, W, 4.26 if sp["mast"] == "up" else 2.48 if sp["extra"] == "beacon" else H + .08)


DESIGN = Design("forklift_diesel_cab", "Diesel, 3.5 t, today's, closed cab", "forklift", size, make, offered=False, weight=3.0, colour="RAL 3003", waist=lambda sp: .7)
