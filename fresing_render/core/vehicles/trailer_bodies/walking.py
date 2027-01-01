"""The walking floor (task 0884e): high aluminium walls of lying planks, a cover that rolls to the side, a floor whose planks push the load out, group by group.
x = 0 the bed's front edge, z = 0 the bed."""
from __future__ import annotations

import numpy as np

from ..trailer_chassis._kit import FRONT, Bench, Door, bar, plate
from ..trailer_frame import Body
from . import _closed as C

STROKE = .20                             # metres a group of planks slides
GROUPS = ("floor_a", "floor_b", "floor_c")


def _cover(s, v, L, H, w, away):
    """The cloth over its bows, rolled up on the right when it is open: the same points."""
    y, n, m = w / 2 - .010, v.pick(40, 26, 5), v.pick(14, 10, 5)
    U, W = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
    if away:
        a = (W + 1) * np.pi * 1.6
        r = .060 - .008 * (W + 1)
        Y, Z = -y - .010 + r * np.cos(a), H - .075 + r * np.sin(a)
    else:
        Y = W * y
        Z = H - .012 - .085 * W ** 2 - .014 * np.abs(np.sin(np.pi * U * (L / 1.5))) * (1 - W ** 4)
    C.sheet(s, "ROLL COVER", np.stack([s.x(.03 + (L - .06) * U), Y, Z], 2), up=(0, 0, 1))
    if not away:
        s.box("COVER FLAP", "tarp", (.03, L - .03), (y - .002, y + .010), (H - .32, H - .09), .003, both=True)
        for d in np.arange(.6, L - .2, 1.2) if s.near else ():
            s.box("COVER STRAP", "black", (d - .020, d + .020), (y + .008, y + .014), (H - .40, H - .10), 0, 0, both=True)
    s.tube("COVER CRANK", "galv", [(-.05, -y + .02, H - .10), (-.07, -y + .02, H - .14), (-.07, -y + .06, .95), (-.05, -y + .10, .86)], .012, 6)


def make(v):
    s = Bench(v, zone=1)
    L, H, w = v.long, v.height, v.wide
    y, top = w / 2, H - .11
    skin = "body" if v.skin == "painted" else "alu"
    o = [(.03, -.14), (L - .10, -.14), (L - .10, top), (.03, top)]
    s.side_plate("PLANK WALL", skin, o, (y - .034, y - .010))
    rows = np.arange(-.12, top - .1, .250 if s.near else .9)
    for z in rows:                                                     # hollow planks, a groove between two
        s.box("WALL PLANK", skin, (.035, L - .105), (y - .012, y - .001), (z + .008, min(z + .242 if s.near else z + .89, top)), .004, both=True)
    s.box("BOX FRONT", skin, (.004, .034), (-y + .04, y - .04), (-.14, top), .003)
    for z in rows if s.near else ():
        s.box("FRONT PLANK", skin, (-.006, .006), (-y + .09, y - .09), (z + .008, min(z + .242, top)), .004)
    s.box("CORNER POST", "alu", (0, .09), (y - .09, y), (-.14, top + .005), .035, v.pick(4, 3, 1), both=True)
    s.box("TOP RAIL", "alu", (.001, L - .012), (y - .060, y + .003), (top - .07, top + .035), .014, v.pick(3, 1, 0), both=True)
    s.box("TOP RAIL", "alu", (.0015, .075), (-y + .02, y - .02), (top - .07, top + .034), .014, 1)
    for d in np.linspace(.75, L - .75, max(3, round(L / 1.5))):        # bows over the top
        t = np.linspace(-1, 1, 9 if s.near else 3)
        s.add(bar("COVER BOW", "galv", [(s.x(d), q * (y - .05), H - .038 - .085 * q * q) for q in t], [(-.016, -.012), (.016, -.012), (.016, .012), (-.016, .012)], (0, 0, 1.0)))
    _cover(s, v, L, H, w, v.cover == "open")
    t = np.linspace(1, -1, 13 if s.near else 5)                        # the cover ends on a board at the front and on the doors' head
    for d0, d1 in ((.022, .046), (L - .072, L - .046)):
        s.add(plate("COVER BOARD", skin, [(-y + .03, top), (y - .03, top), *((q * (y - .03), H - .022 - .085 * q * q) for q in t)], FRONT, s.x(d1), s.x(d0)))
    # the floor: planks in three groups on their beams
    q = y - .045
    n = 21 if s.near else 9
    e = 2 * q / n
    for k in range(n):
        s.box("FLOOR PLANK", "alu", (.10 + STROKE, L - .13), (-q + k * e + .003, -q + (k + 1) * e - .003), (.004, .028), .003, 0, node=GROUPS[k % 3])
    for i, g in enumerate(GROUPS):
        s.box("FLOOR DRIVE", "steel", (L * .45 + .30 * i, L * .45 + .30 * i + .12), (-.50, .50), (-.20, -.130), .006, node=g)
        s.m.doors[g] = Door((s.x(L / 2), 0.0, .016), "slide", (STROKE, 0.0, 0.0))
    s.side_plate("FRONT SLOPE", "alu", [(.034, .03), (.34, .034), (.034, .52)], (-q, q), both=False)
    if v.load != "none":
        C.mound(s, v, .10 if v.load == "full" else L * .02 + .10, L - .18 if v.load == "full" else L * .62, 2 * q - .01, (H - .40) * (1 if v.load == "full" else .55), "wood" if v.goods == "wood" else "carton")
    # a platform and a ladder at the front
    s.box("PLATFORM", "alu", (-.30, .0), (.30, 1.05), (.86, .89), .004)
    for d in (.34, 1.01):
        s.tube("PLATFORM STAY", "alu", [(-.28, d, .86), (-.01, d, .60)], .014, 6)
    for d in (.34, .74):
        s.tube("LADDER", "alu", [(-.055, d, -.02), (-.055, d, H - .35)], .015, 6)
    for z in np.arange(.10, H - .4, .28):
        s.tube("LADDER RUNG", "alu", [(-.055, .34, z), (-.055, .74, z)], .012, 6)
    C.rear_doors(s, v, L, w, 0.0, top + .03, mat=skin, frame="alu", bars=1, hinges=5, head=.09, lining="alu")
    if s.near:                                                         # lying ribs hold the leaves against the load
        for z in np.linspace(.35, top - .35, 6):
            s.box("DOOR RIB", skin, (L - .006, L + .012), (.10, y - .16), (z - .035, z + .035), .006, both=True, node="door_rl", zone=2)
    C.lamps(s, v, 1.10, .20, .16)
    C.buffers(s, L, w, -.14, .24)
    return C.ready(s, v, y, [(0, L, y, -.14, H - .06)])


MODULE = Body(
    "walking", "Walking floor", make, weight=1.2, asks=("long", "height", "wide"), needs=C.LEVEL,
    fields=(C.choice("skin", "Walls", ("alu", "Bare aluminium", 2), ("painted", "Painted", 2)), C.choice("load", "Inside", ("none", "Empty", 2), ("half", "Half full", 1), ("full", "Full", 2)),
            C.choice("goods", "What it carries", ("wood", "Wood chips", 2), ("grain", "Grain", 1))),
    states=(C.DOORS, C.choice("cover", "Cover", ("closed", "Closed", 4), ("open", "Rolled up", 1))), poses=C.OPEN, only={"goods": ("load", ("half", "full"))}, high=lambda v: v.height, out=lambda v: .31, height=(2.0, 3.10, .01, 2.80), dense=2.0, edge="box",
    mass=3.3, special=lambda v: v.doors == "open", side=C.at_doors, usual={**C.GUARDED, "under": ("air_tanks",)}, moving={**C.REAR_DOORS, "floor_a": "Floor planks, first group", "floor_b": "Floor planks, second group", "floor_c": "Floor planks, third group"})
