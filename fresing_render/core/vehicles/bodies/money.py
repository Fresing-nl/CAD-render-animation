"""Money transport (task 0893b): an armoured body with a lock for the crew – two doors one after the other –, safes, narrow thick windows, a pass-through, heavy hinges and bolts.
Of no real company's look. Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

import numpy as np

from ..kit import rect
from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R
from ._closed import FLOOR, REAR, SUB, W, Closed, bearing, height
from ._inside import MORE


def high(v) -> float:
    return v.height or 2.15


def room(v) -> float:
    """The crew's room at the front: metres."""
    return v.crew or 1.70


def make(v):
    b = Closed(v, high(v), 2.40)
    things, holes, _ = R.shell(b, v, metal="galv", inner="grey", floor="alu")
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            armour(b, things, holes[name], name)
    if b.near:
        y = 2.40 / 2
        for z in (FLOOR + .30, FLOOR + .95, FLOOR + 1.60):                   # welded bands over the rear
            for a, e in S.spans(-y + .16, y - .16, [(q[0], q[1], q[2], q[3]) for q in rear_holes(b, things)], z - .05, z + .05, .10):
                b.box("ARMOUR BAND", "body", (b.L - S.FLAT - .002, b.L - S.FLAT + .012), (a, e), (z - .045, z + .045), .004)
        if v.eyes == "yes":
            for q in (-.95, .95):                                            # cameras at the rear corners, one on each side
                camera(b, b.L - .03, q, b.top - .10)
    if S.shows(v):
        inside(b, v, holes)
        R.lamps(b, 2, .0)
    if v.open != "closed":
        R.stairs(b, v, things, rail=False)
    return R.finish(b, v, things)


def rear_holes(b, things):
    return [(i.at - b.h, i.end - b.h, S.BASE + i.up, S.BASE + i.top) for i in things.on("rear")] + [(b.h - i.end, b.h - i.at, S.BASE + i.up, S.BASE + i.top) for i in things.on("rear")]


def camera(b, d, y, z):
    b.box("CAMERA", "plate_white", (d - .04, d + .10), (y - .035, y + .035), (z - .035, z + .035), .012)
    b.rod("CAMERA", "black", [(d + .098, y, z), (d + .108, y, z)], .026, 14)
    b.box("CAMERA", "galv", (d - .05, d - .035), (y - .05, y + .05), (z - .05, z + .05), .004)


def armour(b, things, holes, name):
    """Bands welded over the walls and a thick frame round every opening."""
    if not b.near:
        return
    y, f = b.h - .012, R.H.Face(b)
    for z in (FLOOR + .30, FLOOR + .95, FLOOR + 1.60):
        for a, e in S.spans(.12, b.L - .10, holes, z - .05, z + .05, .10):
            b.box("ARMOUR BAND", "body", (a, e), (y - .002, y + .011), (z - .045, z + .045), .004, both=True)
            if f.close:
                f.heads([(d, y + .011, z) for d in np.arange(a + .10, e - .05, .25)], .011, "body")
    for i in things.on(name):
        if i.sort == "door":                                                 # its bolts and a peephole's cover
            z0 = S.BASE + i.up
            for z in (z0 + .35, z0 + 1.0, z0 + 1.55):
                b.box("BOLT HOUSING", "steel", (i.end + .05, i.end + .17), (y - .001, y + .030), (z - .045, z + .045), .008, both=True)
            b.box("KEYPAD", "black", (i.end + .06, i.end + .15), (y - .001, y + .018), (z0 + 1.20, z0 + 1.34), .005, both=True)
            b.box("KEYPAD", "mark_green", (i.end + .075, i.end + .095), (y + .017, y + .0195), (z0 + 1.315, z0 + 1.325), 0, both=True, seg=0)


def inside(b, v, holes):
    c = room(v)
    R.wall_across(b, c, "grey", door=.05, wide=.72, tall=1.75, node="lock_door")
    if not b.near:
        return
    y = b.h - R.IN
    for s, name in ((1, "left"), (-1, "right")):                             # safes along both walls behind the lock
        with b.only(s):
            for a, e in S.spans(c + .06, b.L - .16, holes[name], FLOOR, FLOOR + 1.7):
                n = int((e - a) / .60)
                rows = 3
                for k in range(n):
                    d = a + .60 * k
                    for q in range(rows):
                        z = FLOOR + .06 + .54 * q
                        b.box("SAFE", "dark", (d + .004, d + .596), (y - .52, y + .002), (z, z + .532), .004, both=True)
                        b.across("SAFE DOOR", "grey", rect(d + .035, z + .035, d + .565, z + .497, .012, b.v.pick(3, 1, 1)), y - .538, y - .518, both=True)
                        if b.v.close:
                            b.rod("SAFE LOCK", "chrome", [(d + .44, y - .537, z + .27), (d + .44, y - .560, z + .27)], .036, 16, both=True)
                            b.box("SAFE LOCK", "chrome", (d + .30, d + .325), (y - .570, y - .537), (z + .20, z + .34), .004, both=True)
                            for h in (z + .10, z + .43):
                                b.rod("SAFE HINGE", "steel", [(d + .034, y - .534, h - .03), (d + .034, y - .534, h + .03)], .010, 8, both=True)
            seats = [q for q in S.spans(.14, c - .08, holes[name], FLOOR, FLOOR + 1.0) if q[1] - q[0] > .5]
            for a, e in seats:
                R.sofa(b, a, e, .46)


def walls(v, lay):
    return S.walls(v, lay, high(v), 2.40)


def stands(v):
    c = room(v)
    out = [["door", {"wall": "right", "at": .34, "wide": .72, "high": round(min(1.80, SUB + high(v) - .23 - S.BASE), 2)}], ["window", {"wall": "left", "at": round(c / 2 - .25, 2), "up": 1.18, "wide": .50, "high": .30, "hinge": "fixed"}]]
    out.append(["hatch", {"wall": "left", "at": round(c + .75, 2), "up": .80, "wide": .55, "high": .40}] if v.hatch == "side" else ["hatch", {"wall": "rear", "at": .93, "up": .80, "wide": .55, "high": .45}])
    out.append(["window", {"wall": "rear", "at": .35, "up": 1.32, "wide": .42, "high": .26, "hinge": "fixed"}])
    return out


FIELDS = (Field("open", "Stands", (Option("closed", "Closed", 12), Option("all", "Doors open", 0))), Field("hatch", "Hatch for the money", (Option("rear", "At the rear", 2), Option("side", "In the left side", 1))), height(2.0, 2.5), S.PLACES,
          Number("crew", "Crew's room, length", 1.5, 2.6, .05, "m", True, MORE), Field("eyes", "Cameras at the rear", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE))
MODULE = Body("money", "Money transport", make, version=1, weight=0, fields=FIELDS, length=(3.9, 6.4, .05, 4.4), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: 2.40, floor_at=FLOOR, bearing=bearing,
              gives=("closed",), mass=lambda v: 2.6 + .75 * v.bed, asks=("bed", "frame_z"), usual=REAR, standing=lambda v: v.open != "closed", reach=lambda v: .50 if v.open == "all" else 0.0, walls=walls, stands=stands, fitted=True, says=lambda v: {"crew": 1.70})
