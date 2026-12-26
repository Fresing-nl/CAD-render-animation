"""Telehandler, compact, 2.5 t / 6 m: for halls and yards (task 0836f1). Our own design.

Sizes of the class (``tasks/0836/REFERENCES-f1.md``): 3.90 m to the fork face, 1.81 m wide, 1.92 m high, wheelbase 2.30 m. Round shapes: an egg
of a cab on the left, the boom low beside it, small wheels, the engine under a short round hood on the right.
"""
from __future__ import annotations

from ..forklifts import driver
from ..kit import Axle, Model
from ..parts import fr_badge, mirror
from ..spec import Design, Size
from ..telehandlers import *  # noqa: F401,F403
from ..telehandlers import boom, cab, fork_x, near, wiper

WB, REAR, W, H = 2.30, -2.92, 1.81, 1.92
R, TW = .42, .30
HINGE, LOW, UP = (-2.50, 1.46), -4.0, 48.0
B = dict(length=2.52, sections=2, nose=.42, drop=.78)
OUT = 2.0


def way(sp):
    up = sp["boom"] == "up"
    return (UP, OUT) if up else (LOW, .0)


def make(sp, level="near", split=False) -> Model:
    m, n = Model([]), level == "near"
    out = m.parts
    ang, far_ = way(sp)
    # ---- frame: a tub between the wheels, bumper behind
    F = soft([(rounded([(-2.86, .40), (-2.70, .32), (.30, .32), (.44, .44), (.40, .74), (.10, .82), (-2.86, .82)], [.05, .05, .06, .06, .08, .1, .03], 4), SIDE, -.40, .40)], .02)
    out.append(solid("FRAME", "chassis", F, 38))
    # the tail: two rounded cheeks that carry the boom's hinge, joined by a rounded counterweight
    T = soft([(rounded([(-2.10, .44), (-2.10, 1.18), (-2.26, 1.62), (-2.56, 1.66), (-2.80, 1.36), (REAR, .92), (-2.90, .48)], [0, .1, .16, .14, .3, .12, .08], 7), SIDE, -.42, .42)], .05)
    T = T - block(-2.72, -1.0, .32, .95, 3) - block(-3.2, -2.5, .30, 1.22, 3)
    out.append(solid("TAIL", "body", T, 38))
    out.append(rbox("REAR BUMPER", "chassis", (.14, 1.30, .22), (-2.84, 0, .52), .05, 3))
    # ---- engine pod on the right: a loaf with slots
    P = soft([(rounded([(-1.98, .50), (-.52, .50), (-.46, .86), (-.70, 1.12), (-1.50, 1.24), (-1.94, 1.16)], [.08, .10, .14, .2, .3, .14], 7), SIDE, -.90, -.20),
              (rounded([(-.90, .4), (-.10, .4), (-.10, 1.3), (-.58, 1.28), (-.84, 1.12), (-.90, .8)], [0, 0, 0, .15, .15, .2], 6), FRONT, -4, 0)], .045)
    if n:
        P = groove(P, rect(-1.86, .60, -.66, 1.02, .08, 4), SIDE, -1, -.84, .007)
    P = slots(P, [(x, .70, x + .032, .94) for x in np.arange(-1.72, -1.24, .06)], SIDE, -1, -.875)
    out.append(solid("HOOD", "body", P, 38))
    # ---- four round fenders
    for s in (1, -1):
        for x, a0, a1 in ((0, 22, 172), (-WB, 8, 140)):
            a = np.radians(np.linspace(a0, a1, 14 if n else 5))
            Q = np.stack([x + .485 * np.cos(a), np.full(len(a), s * .735), R + .485 * np.sin(a)], 1)
            out.append(bar("FENDER", "black", Q, [(0, -.15), (.014, -.15), (.022, 0), (.014, .15), (0, .165), (-.03, .165), (-.03, .155), (-.004, .145)] if s > 0 else [(.0, -.165), (.014, -.15), (.022, 0), (.014, .15), (0, .15), (-.004, -.145), (-.03, -.155), (-.03, -.165)], np.stack([np.cos(a), 0 * a, np.sin(a)], 1), angle=40))
    # ---- cab on the left: an egg, glass round the front and up into the roof
    o = [(-1.72, .50), (-.62, .50), (-.36, .78), (-.30, 1.16), (-.62, 1.80), (-.84, H), (-1.60, H), (-1.80, 1.76), (-1.84, 1.0)]
    r = [.10, .18, .20, .30, .22, .16, .16, .2, .1]
    big = [(-1.52, .60), (-.70, .60), (-.47, .86), (-.42, 1.16), (-.70, 1.70), (-.88, 1.83), (-1.52, 1.83)]
    back = [(-1.74, 1.08), (-1.60, 1.08), (-1.60, 1.82), (-1.71, 1.74)]
    fr = rounded([(-.335, 1.02), (-.30, 1.16), (-.62, 1.80), (-.84, H), (-1.34, H)], [0, .30, .22, .16, 0], 8)
    cab(m, o, r, .10, .905, [(big, [.08, .14, .15, .22, .16, .10, .06]), (back, .04)], fr, bars=[(x, H - .035) for x in (-.92, -1.06, -1.20)], back=[(-1.828, 1.20), (-1.803, 1.70)])
    out += [rbox("CAB FLOOR", "rubber", (1.12, .70, .02), (-1.14, .50, .56), .005, 1), rbox("SEAT STAND", "dark", (.42, .44, .28), (-1.38, .50, .70), .03, 1)]
    driver(m, -1.36, .84, .57, (-.84, 1.12), .46, console=False, y0=.50)
    out.append(rbox("STEP", "chassis", (.44, .14, .03), (-1.05, .84, .40), .008, 1))
    out += grip("STEP GRIP", "steel", (.40, .12), (-1.05, .84, .418))
    out.append(rail("DOOR HANDLE", "black", [(-1.46, .90, 1.02), (-1.46, .935, 1.02), (-1.46, .935, 1.20), (-1.46, .90, 1.20)], .010, .02))
    wiper(m, (-.325, .42, 1.06), (-.22, 0, .95), size=.42)
    Mr = [p.moved(t=(-.42, .98, 1.55)) for p in mirror(.24, .15, .08, "black", n)]
    out += Mr + [rail("MIRROR ARM", "black", [(-.52, .86, 1.50), (-.44, .96, 1.50), (-.42, 1.0, 1.55)], .010, .03)]
    Mr = [p.moved(t=(-.46, .82, 1.48)).mirrored() for p in mirror(.22, .15, .08, "black", n)]
    out += Mr + [rail("MIRROR ARM", "black", [(-.70, -.72, 1.10), (-.50, -.80, 1.24), (-.46, -.82, 1.46)], .012, .05)]
    # ---- boom
    xf, zf, _, _ = boom(m, HINGE, ang, high=.27, wide=.215, out_=far_, y=-.055, mat="body", inner="chassis", taper=.80, load=sp["load"] == "pallet", forks=dict(width=1.15, z=.42, high=.86, length=1.20), **B)
    a = math.radians(ang)
    q = np.array([HINGE[0] + 1.15 * math.cos(a) + .10 * math.sin(a), -.055, HINGE[1] + 1.15 * math.sin(a) - .13 * math.cos(a)])
    out += cylinder("LIFT CYLINDER", (-2.10, -.055, .84), q, .050, .6)
    # ---- lamps
    for s, t in ((1, "L"), (-1, "R")):
        lamp(m, f"dipped.{t}", "dipped", (.30, s * .60, .985), .062, 1, "round", (.12, s * .62, .90))
        lamp(m, f"work.{t}", "work", (-.78, .50 + s * .28, H + .05), .050, 1, "round", (-.90, .50 + s * .28, H - .02), 12)
    lamp(m, "work_rear", "work", (-1.80, .72, 1.82), .050, -1, "round", (-1.72, .72, 1.84), 16)
    front_turns(m, .26, .70, .975, (.03, .06, .05))
    rear_lamps(m, -2.835, .56, .80, (.05, .07, .22))
    if sp["extra"] == "beacon":
        beacon(m, (-1.48, .24, H - .005), .055, .11)
    out += fr_badge(np.array([-2.882, 0, 1.10]), unit(-.94, 0, .30), .11, n)
    out.append(tube("EXHAUST", "steel", bent([(-1.72, -.40, 1.15), (-1.72, -.40, 1.42), (-1.80, -.40, 1.50)], .04), .028, 12))
    # ---- wheels
    w = [*lug_tyre(R, TW, .215, 18 if n else 0, .026), *rim(.215, TW, .07, 8, holes=0)]
    out += on_axle(w, 0, .745, R, ("wheel_fl", "wheel_fr")) + on_axle(w, -WB, .745, R, ("wheel_rl", "wheel_rr"))
    for x in (0, -WB):
        out += [rbox("AXLE", "castiron", (.16, 1.10, .15), (x, 0, R), .04, 1), rbox("AXLE BOX", "castiron", (.30, .26, .26), (x, 0, R), .08, 2)]
    m.axles = [Axle(0, .745, R, TW, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True, steered=True), Axle(-WB, .745, R, TW, {"L": "wheel_rl", "R": "wheel_rr"}, driven=True, steered=True)]
    m.skin = Hull(prism(cross([(-1.8, .5), (-.6, .5), (-.32, 1.1), (-.8, 1.9), (-1.7, 1.9)]), SIDE, .1, .9), prism(cross([(-1.95, .5), (-.5, .5), (-.5, .9), (-1.4, 1.22), (-1.95, 1.18)]), SIDE, -.9, -.2), block(-2.9, .4, .8, .4, .85),
                  prism(cross([(-2.1, .5), (-2.1, 1.3), (-2.5, 1.65), (REAR, .9)]), SIDE, -.42, .42))
    b = math.radians(ang)
    L = B["length"] + B["nose"] + far_
    m.skin.solid += m3.Manifold.cube([L, .22, .24]).translate([0, -.165, -.12]).rotate([0, -math.degrees(b), 0]).translate([HINGE[0], 0, HINGE[1]])
    m.boxes = [((1.2, .85, .06), (xf + .6, -.055, zf + .03)), ((.06, 1.1, .8), (xf - .03, -.055, zf + .42)), ((.14, .2, .8), (xf - .26, -.055, zf + .55))]
    return m


def size(sp) -> Size:
    a, o = way(sp)
    x = fork_x(HINGE, a, B["length"], B["sections"], o, B["nose"], B["drop"]) + 1.20
    return Size(REAR, x, W, 5.48 if sp["boom"] == "up" else 2.06)


DESIGN = Design("telehandler_compact", "Compact, 2.5 t / 6 m, round cab", "telehandler", size, make, offered=False, weight=2.0, colour="RAL 5012", waist=lambda sp: .8)
