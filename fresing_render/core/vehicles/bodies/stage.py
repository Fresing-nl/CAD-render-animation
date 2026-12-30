"""Stage truck (task 0893b): a side opens in two halves – the upper one is the stage's roof, the lower one its floor, with a second leaf that folds out – on legs that stand on the
road; a truss with lamps, loudspeakers, a backdrop, stairs. Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..kit import rect
from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R
from ._closed import FLOOR, REAR, SUB, W, Closed, bearing, height
from ._inside import MORE

SIDE, SPLIT = (.30, .32), .56            # from the ends to the opening; how much of it is the floor's half


def high(v) -> float:
    return v.height or R.tall(v, 2.85)


def make(v):
    b = Closed(v, high(v))
    s = 1 if v.side == "left" else -1
    name, up = "left" if s > 0 else "right", v.open == "set"
    a, e, z0, z1 = SIDE[0], b.L - SIDE[1], FLOOR + .03, b.top - .17
    things, holes, _ = R.shell(b, v, cut={name: ((a, e, z0, z1),)}, inner="black", behind=v.open == "rear")
    m = round(z0 + (z1 - z0) * SPLIT, 3)
    with b.only(s):
        leaves(b, v, a, e, z0, m, z1, up)
        if up:
            out = (m - z0) + (m - z0 - .12 if v.deep == "two" else 0)
            show(b, v, a, e, z0, m, z1, out)
    if up or v.open == "rear" or S.shows(v):
        R.lamps(b, 2, .8)
        if b.near and not up:                                                # on the road: cases on wheels, strapped along the wall
            for k, d in enumerate(np.arange(a + .3, e - .9, 1.0)):
                case(b, d, .10 if k % 2 else -.55, FLOOR, 1.0 if k % 3 else .7)
    if up:
        R.stairs(b, v, things)
    return R.finish(b, v, things)


def case(b, d, y, z, tall):
    b.box("CASE", "black", (d, d + .80), (y, y + .60), (z + .12, z + .12 + tall), .010)
    for q in (d, d + .775):
        for w in (y - .002, y + .577):
            b.box("CASE EDGE", "alu", (q - .003, q + .028), (w, w + .027), (z + .118, z + .122 + tall), .003)
    for q in (d + .10, d + .70):
        for w in (y + .10, y + .50):
            b.rod("CASE WHEEL", "rubber", [(q, w - .02, z + .055), (q, w + .02, z + .055)], .055, 12)
            b.box("CASE WHEEL", "steel", (q - .02, q + .02), (w - .024, w + .024), (z + .05, z + .13), .003)


def leaves(b, v, a, e, z0, m, z1, up):
    """The two halves of the side, and the floor's second leaf folded inside."""
    y, f, t = b.h - .012, R.H.Face(b), .046
    lower, upper, tip = "stage_floor_l", "stage_roof_l", "stage_leaf_l"
    n = b.v.pick(3, 2, 1)
    b.across("STAGE FLOOR", "body", rect(a + .006, z0 + .004, e - .006, m - .003, .008, n), y - t, y + .002, both=True, node=lower)
    b.across("STAGE BOARDS", "ply_floor", rect(a + .03, z0 + .03, e - .03, m - .02, .004, 1), y - t - .012, y - t + .001, both=True, node=lower)
    b.across("STAGE ROOF", "body", rect(a + .006, m + .003, e - .006, z1 - .004, .008, n), y - t, y + .002, both=True, node=upper)
    if v.deep == "two":
        b.box("STAGE LEAF", "ply_floor", (a + .05, e - .05), (y - t - .052, y - t - .011), (z0 + .12, m - .006), .003, both=True, node=tip)
    if b.near:
        for node, p, q in ((lower, z0 + .004, m - .003), (upper, m + .003, z1 - .004)):
            g = R.H.Face(b, node)
            g.ring("STAGE EDGE", "alu", a + .005, e - .005, p, q, .050, y - t - .004, y + .006, .010, n)
            for d in np.linspace(a + .25, e - .25, max(3, round((e - a) / 1.3))):
                b.box("STAGE RIB", "alu", (d - .025, d + .025), (y - t - .030 if node == upper else y - .001, y - t + .002 if node == upper else y + .009), (p + .04, q - .04), .004, both=True, node=node)
        f.ring("STAGE FRAME", "alu", a - .045, e + .045, z0 - .040, z1 + .045, .046, y - .036, y + .004, .02, n)
        f.ring("STAGE SEAL", "rubber", a - .002, e + .002, z0 - .002, z1 + .002, .007, y - .030, y + .007, .01, n)
        for d in np.linspace(a + .30, e - .30, max(3, round((e - a) / 1.4))):
            for z in (z0 - .010, z1 + .008):
                b.rod("STAGE HINGE", "steel", [(d - .08, y + .008, z), (d + .08, y + .008, z)], .012, b.v.pick(10, 6, 3), both=True)
        for d in (a + .35, e - .35):
            b.box("STAGE CATCH", "galv", (d - .04, d + .04), (y, y + .014), (m - .06, m + .06), .004, both=True, node=lower)
    k = 1.0 if up else 0.0
    b.hinge(lower, (a, y + .008, z0 - .010), "x", -90, k)
    b.hinge(upper, (a, y + .008, z1 + .008), "x", 90 + (v.roof_up or 8), k)
    if v.deep == "two":
        b.hinge(tip, (a, y - t - .015, m - .004), "x", -180, k)
        for w in ("l", "r"):
            if f"stage_leaf_{w}" in b.doors:
                b.doors[f"stage_leaf_{w}"] = replace(b.doors[f"stage_leaf_{w}"], on=f"stage_floor_{w}")


def show(b, v, a, e, z0, m, z1, out):
    """All that stands when it plays: the legs, the truss with its lamps, loudspeakers, stairs, the cloth round the floor, the backdrop."""
    y, low, top = b.h, R.road(b), z0 - .02
    far = y + out - .10
    for d in np.linspace(a + .15, e - .15, max(3, round((e - a) / 2.2) + 1) if b.near else 3):   # the floor's legs
        for q in ((far, y + (m - z0) - .12) if v.deep == "two" else (far,)):
            b.rod("STAGE LEG", "galv", [(d, q, low + .01), (d, q, top - .02)], .024, b.v.pick(10, 6, 3), both=True)
            if b.near:
                b.box("STAGE LEG", "galv", (d - .07, d + .07), (q - .07, q + .07), (low, low + .014), .003, both=True)
    if v.skirt == "yes":
        b.box("STAGE SKIRT", "black", (a + .02, e - .02), (far + .06, far + .066), (low + .02, top + .02), 0, both=True, seg=0)
        for d in (a + .02, e - .026):
            b.box("STAGE SKIRT", "black", (d, d + .006), (y + .02, far + .066), (low + .02, top + .02), 0, both=True, seg=0)
    b.box("BACKDROP", "black", (a, e), (-b.h + R.IN + .06, -b.h + R.IN + .066), (FLOOR - .002, b.top - .12), 0, both=False, seg=0) if b.sides[0] > 0 else \
        b.box("BACKDROP", "black", (a, e), (b.h - R.IN - .066, b.h - R.IN - .06), (FLOOR - .002, b.top - .12), 0, seg=0)
    if not b.near:
        return
    import math
    tilt = math.radians(v.roof_up or 8)
    long = z1 - m
    edge = (y + long * math.cos(tilt) - .16, z1 + long * math.sin(tilt))      # the roof's free end
    under = edge[1] - .20
    truss(b, a + .10, e - .10, edge[0], under)
    if v.lights == "yes":
        for k, d in enumerate(np.linspace(a + .55, e - .55, max(3, round((e - a) / .8)))):
            b.rod("STAGE LAMP", "black", [(d, edge[0] + .12, under - .10), (d, edge[0] + .10, under - .25)], .010, b.v.pick(6, 4, 3), both=True)
            b.rod("STAGE LAMP", "black", [(d, edge[0] + .11, under - .24), (d, edge[0] - .10, under - .36)], (.060, .095), b.v.pick(18, 9, 4), both=True)
            b.rod("STAGE LAMP LENS", ("white_lamp", "lens_red", "lens_amber")[k % 3], [(d, edge[0] - .098, under - .359), (d, edge[0] - .108, under - .365)], .086, b.v.pick(18, 9, 4), both=True)
    for d in (a + .16, e - .16):                                             # the props of the roof
        b.rod("ROOF PROP", "alu", [(d, edge[0], z0 + .01), (d, edge[0], under + .02)], .028, 12, both=True)
        b.box("ROOF PROP", "galv", (d - .09, d + .09), (edge[0] - .09, edge[0] + .09), (z0 + .008, z0 + .022), .003, both=True)
    if v.sound == "yes":
        for d in (a + .42, e - .42 - .62):
            for k, h in enumerate((.62, .62, .78)):
                z = z0 + .016 + sum((.62, .62, .78)[:k])
                b.box("LOUDSPEAKER", "black", (d, d + .62), (y + .55, y + 1.15), (z, z + h - .004), b.v.pick(.012, .004, 0), both=True)
                b.box("LOUDSPEAKER GRILLE", "dark", (d + .03, d + .59), (y + 1.148, y + 1.158), (z + .03, z + h - .034), .004, both=True)
                r = .20 if k < 2 else .13
                b.rod("LOUDSPEAKER GRILLE", "grey", [(d + .31, y + 1.150, z + h / 2), (d + .31, y + 1.178, z + h / 2)], r, b.v.pick(26, 12, 5), both=True)
    for d in (e - 1.15,):                                                    # steps up to it, before its front edge
        n, rise = 5, (z0 - low) / 5
        for k in range(n - 1):
            q = far + .10 + .27 * k
            b.box("STAGE STEP", "ply_floor", (d, d + .95), (q - .01, q + .29), (z0 - rise * (k + 1) - .030, z0 - rise * (k + 1)), .003, both=True)
        for w in (d + .01, d + .94):
            b.across("STAGE STEP", "black", [(w - .012, low), (w + .012, low), (w + .012, z0 - rise - .02), (w - .012, z0 - rise - .02)], far + .07, far + .11, both=True)
            o = [(far + .08, z0 - rise - .03), (far + .08, z0 - rise - .20), (far + .10 + .27 * (n - 1) - .06, low), (far + .10 + .27 * (n - 1) + .02, low), (far + .10 + .27 * (n - 1) + .02, low + rise - .03)]
            b.run("STAGE STEP", "black", o, w - .012, w + .012, both=True)
    if v.rail == "yes":                                                      # rails at both ends of the floor
        for d in (a + .05, e - .05):
            for q in np.linspace(y + .12, far, 3):
                b.rod("STAGE RAIL", "black", [(d, q, z0), (d, q, z0 + 1.08)], .019, b.v.pick(10, 6, 3), both=True)
            for h in (.55, 1.08):
                b.rod("STAGE RAIL", "black", [(d, y + .12, z0 + h), (d, far, z0 + h)], .019, b.v.pick(10, 6, 3), both=True)


def truss(b, d0, d1, y, z, wide=.24):
    """A square truss along the stage."""
    k = wide / 2
    for q, h in ((-k, -k), (k, -k), (-k, k), (k, k)):
        b.rod("TRUSS", "alu", [(d0, y + q, z + h), (d1, y + q, z + h)], .025, b.v.pick(10, 5, 3), both=True)
    n = max(4, round((d1 - d0) / (.42 if b.v.close else .9)))
    at = np.linspace(d0 + .03, d1 - .03, n + 1)
    for i, (p, q) in enumerate(zip(at, at[1:])):
        w = 1 if i % 2 else -1
        for o in ([(p, y - k * w, z - k), (q, y + k * w, z - k)], [(p, y - k, z - k * w), (q, y - k, z + k * w)], [(p, y + k, z - k * w), (q, y + k, z + k * w)]):
            b.rod("TRUSS", "alu", o, .010, b.v.pick(6, 4, 3), both=True)


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    out[v.side] = replace(out[v.side], closed="This side is the stage: things go in the other side, the front and the rear wall")
    return out


def stands(v):
    if v.rear == "wall":
        return [["door", {"wall": "rear", "at": .80, "wide": .90, "high": 1.99}]]
    return [["door", {"wall": "left" if v.side == "right" else "right", "at": .50, "wide": .90, "high": 1.99}]]


FIELDS = (Field("side", "Stage", (Option("right", "On the right", 3), Option("left", "On the left", 1))), Field("open", "Stands", (Option("closed", "Closed", 12), Option("rear", "Open at the rear", 0), Option("set", "Stage set up", 0))),
          height(2.5, 2.95), Field("rear", "Rear", (Option("double", "Two doors", 1), Option("roller", "Roller door", 0), S.CLOSED)), S.PLACES,
          Field("deep", "Stage floor", (Option("two", "Two leaves, deep", 3), Option("one", "One leaf", 1)), group=MORE), Number("roof_up", "Roof's slope", 0, 25, 1, "°", True, MORE),
          Field("lights", "Lamps on the truss", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Field("sound", "Loudspeakers", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE),
          Field("skirt", "Cloth round the floor", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Field("rail", "Rails at its ends", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE))
MODULE = Body("stage", "Stage truck", make, version=1, weight=0, fields=FIELDS, length=(5.5, 9.6, .05, 8.0), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("closed",), mass=lambda v: 1.8 + .32 * v.bed, asks=("bed", "frame_z"), usual=REAR, standing=lambda v: v.open == "set", reach=lambda v: .95 if v.rear == "wall" and v.open == "set" else 0.0, walls=walls, stands=stands, fitted=True, says=lambda v: {"roof_up": 8})
