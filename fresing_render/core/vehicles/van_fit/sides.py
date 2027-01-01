"""Along a van's sides (task 0887f): tubes, a lit step, work lamps, mud flaps, marks. x from the front axle's middle, z from the road."""
from __future__ import annotations

import numpy as np

from ..kit import bar, rbox, tube
from ..parts import tagged
from ..van_frame import Field, Option, Thing
from ._fit import FINISH, METAL, SIDE, VAN, Fit, flank, laid, lamp, stripes
from ...lamps import Lamp

DOOR = ("side_right", "This goes with a sliding door on the right")


def bars(v):
    """A tube under each sill, bent in at both ends, with treads by the doors."""
    b, m, y = Fit(v), METAL[v.finish], v.van_width / 2 - .005
    x0, x1, z = -.52, -v.wheelbase + .52, .285
    P = [(x0, y - .16, z + .06), (x0 - .03, y - .07, z + .01), (x0 - .12, y, z), (x1 + .12, y, z), (x1 + .03, y - .07, z + .01), (x1, y - .16, z + .06)]
    b.pair([tube("SIDE BAR", m, P, .032, v.pick(18, 8, 4), spline=v.pick(5, 2, 0))])
    if v.near:
        for c in (-.98, (v.door_from + v.door_to) / 2):
            b.pair([rbox("STEP PAD", "black", (.42, .052, .010), (c, y, z + .030), .004 if b.close else 0, 1 if b.close else 0)])
            for k in range(9 if b.close else 0):
                b.pair([rbox("STEP PAD", "grey", (.010, .044, .004), (c - .18 + .045 * k, y, z + .0365), 0, 0)])
        for x in np.linspace(x0 - .30, x1 + .30, 4):
            b.pair([rbox("BAR HOLDER", "black", (.045, .16, .030), (float(x), y - .10, z + .015), .003 if b.close else 0, 1 if b.close else 0)])
    return b.done()


def step(v):
    """A step under each sliding door with a line of light in it."""
    b, y = Fit(v), v.van_width / 2 - .02
    w, c = v.door_from - v.door_to - .12, (v.door_from + v.door_to) / 2
    for s, q in ((1, "L"), (-1, "R")):
        if s > 0 and v.side_door != "both":
            continue
        b.box("SIDE STEP", "black", (w, .22, .038), (c, s * (y - .055), .315), .008, 2, lod=0)
        for k in range(4 if b.close else 0):
            b.box("STEP TREAD", "alu", (w - .06, .010, .004), (c, s * (y - .120 + .036 * k), .336), 0)
        for x in (c - w / 2 + .10, c + w / 2 - .10):
            b.box("STEP ARM", "chassis", (.05, .26, .05), (x, s * (y - .17), .285), .004)
        b.add(tagged(rbox("STEP LIGHT", "white_lamp", (w - .10, .008, .012), (c, s * (y + .056), .322), 0, 0), f"step.{q}", "face"))
        b.lamps.append(Lamp(f"step.{q}", "cab", (c, s * (y + .06), .322), (0.0, float(s) * .6, -.8), w - .10, .012, function="work"))
    return b.done()


def side_lamps(v):
    """High along both sides, so a crew can work beside the van."""
    b, z = Fit(v), v.roof_z - .185
    xs = (-1.70, v.rear + .55) if v.rear < -3.6 else (-1.70,)
    for k, x in enumerate(xs):
        y = flank(v, z, x, v.rear) + .058
        for s, q in ((1, "L"), (-1, "R")):
            lamp(b, f"work_side_{k + 1}.{q}", "work", (x, s * y, z), .135, .080, 90 * s, 32, function="work", cells=(4, 2) if b.close else (2, 1), foot=0, mat="white_lamp")
            b.box("LAMP BRACKET", "black", (.05, .070, .012), (x, s * (y - .050), z + .030), .002)
    return b.done()


def door_lamp(v):
    """One wide lamp over the sliding door."""
    b, z, x = Fit(v), v.roof_z - .185, (v.door_from + v.door_to) / 2
    y = flank(v, z, x, v.rear) + .050
    for s, q in ((1, "L"), (-1, "R")):
        if s > 0 and v.side_door != "both":
            continue
        lamp(b, f"work_door.{q}", "work", (x, s * y, z), .42, .048, 90 * s, 35, function="work", cells=(14, 1) if b.close else (4, 1), foot=0, mat="white_lamp")
        for d in (-.15, .15):
            b.box("LAMP BRACKET", "black", (.03, .060, .012), (x + d, s * (y - .042), z + .020), .002)
    return b.done()


def flaps(v):
    """Behind each wheel, with a plain edge."""
    b = Fit(v)
    y = v.van_width / 2 - .155
    for x in (0.0, -v.wheelbase):
        c = x - v.tyre_r - .10
        b.pair([rbox("MUD FLAP", "black", (.010, .265, .300), (c, y, .285), .003 if b.close else 0, 1 if b.close else 0)])
        if b.close:
            b.pair([rbox("MUD FLAP", "alu", (.012, .245, .018), (c, y, .150), .001, 1), rbox("MUD FLAP", "alu", (.014, .245, .022), (c - .001, y, .418), .001, 1)])
            for d in (-.09, 0, .09):
                b.pair([rbox("MUD FLAP", "dark", (.0115, .012, .200), (c, y + d, .280), 0, 0)])
    return b.done()


TAPES = {"road": ("mark_red", "mark_yellow", .30), "orange": ("orange_plate", "", 0), "line": ("mark_yellow", "", 0), "white": ("plate_white", "", 0)}


def tape(v):
    """A band along both sides between and behind the wheels."""
    b = Fit(v)
    a, ground, step_ = TAPES[v.style]
    z0, z1 = {"road": (.745, .915), "orange": (.74, .90), "line": (.80, .855), "white": (.80, .855)}[v.style]
    mid, h = (z0 + z1) / 2, z1 - z0
    for x0, x1 in ((-.60, -v.wheelbase + .56), (-v.wheelbase - .56, v.rear + .36)):
        if x0 - x1 < .15:
            continue
        xs = np.linspace(x0, x1, v.pick(14, 6, 2)) if x1 < -v.wheelbase else np.array([x0, x1])

        def lay(xa, xe, u0, u1, mat, lift):
            X = [x for x in xs if xe < x < xa]
            X = [xa, *X, xe]
            P = [(x, flank(v, mid, x, v.rear) + lift, mid) for x in X]
            b.pair([bar("SIDE MARK", mat, P, [(0, u0), (.0012, u0), (.0012, u1), (0, u1)], [0, 1.0, 0])])
        lay(x0, x1, -h / 2, h / 2, ground or a, .004)
        if step_ and v.near:
            w, c = x0 - x1, (x0 + x1) / 2
            from ..kit import SIDE as S, plate
            out = []
            for o in stripes(w, h, step_, 1.0):
                p = plate("SIDE STRIPE", a, o, S, 0, .0010)
                V = p.V + [c, 0, mid]
                V[:, 1] += [flank(v, mid, x, v.rear) + .0056 for x in V[:, 0]]
                out.append(laid(p, V))
            b.pair(out)
    return b.done()


RAIL = Field("style", "Marks", (Option("road", "Red and yellow", 2), Option("orange", "Orange band", 2), Option("line", "Yellow line", 3), Option("white", "White line", 1)))
MODULES = (
    Thing("side_bars", "Side bars", bars, weight=1.5, where="outside", slots=("sill",), fields=(FINISH,), asks=("van_width", "wheelbase", "door_from", "door_to"), mass=.018),
    Thing("side_step", "Lit step at the sliding door", step, weight=1, where="outside", slots=("step",), asks=("van_width", "door_from", "door_to", "side_door"), mass=.012, needs=(VAN, DOOR)),
    Thing("side_lamps", "Work lamps along the sides", side_lamps, weight=1, where="outside", slots=("side_lamps",), asks=(*SIDE, "rear"), mass=.003, needs=(VAN,),
          road=lambda v: "Work lamps at the sides stay off while driving"),
    Thing("door_lamp", "Work lamp over the sliding door", door_lamp, weight=1, where="outside", slots=("door_lamp",), asks=(*SIDE, "rear", "door_from", "door_to", "side_door"), mass=.001, needs=(VAN, DOOR),
          road=lambda v: "Work lamps at the sides stay off while driving"),
    Thing("mud_flaps", "Mud flaps", flaps, weight=2, where="outside", slots=("flaps",), asks=("van_width", "wheelbase", "tyre_r"), mass=.003, needs=(VAN,)),
    Thing("side_marks", "Marks along the sides", tape, weight=1, where="outside", slots=("marks",), fields=(RAIL,), asks=("van_width", "half_top", "roof_z", "wheelbase", "rear"), needs=(VAN,)),
)
