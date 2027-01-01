"""Walk-in parcel van (task 0887e): a tall round-edged body from the cab to the rear, a sliding door at the driver's elbow, shelves along
both walls, a roller door and a step behind."""
from __future__ import annotations

import math

import numpy as np

from ..bodies import _closed as C
from ..bodies._closed import FLOOR
from ..kit import SIDE, plate
from ..spec import Field, Option
from ._kit import LOW_ASKS, NEEDS_LOW, Shell, body, clear_roof, high, one, over_cab, rear_steps, shelves_in, slide_door, tall_enough

W, REACH, LEAST = 2.16, 1.10, .28


def tall(v):
    return v.height or tall_enough(v, 2.30, LEAST)


def brow(b, z0):
    """What reaches over the cab: one leaning face, round into the roof and into the sides."""
    h, t = b.h, b.top - .015
    r = min(.34, t - z0 - .06)
    lean = .22
    arc = [(-REACH + lean + r - r * math.cos(a), t - r + r * math.sin(a)) for a in np.linspace(.25, math.pi / 2, b.v.pick(12, 7, 3))]
    line = [(.02, z0), (-REACH + .06, z0), (-REACH, z0 + .06), *arc, (.02, t)]
    steps = b.v.pick(5, 3, 2)
    for k in range(steps):                                                # the sides roll in towards the front: slices, each a little shorter
        f0, f1 = k / steps, (k + 1) / steps
        y0, y1 = h - .012 - .20 * f1, h - .012 - .20 * f0
        cut = .16 * (1 - math.sqrt(max(0.0, 1 - ((1 - (f0 + f1) / 2)) ** 2)))
        side = [(min(.02, d + cut) if d < -.02 else d, z) for d, z in line]
        b.put(plate("BROW", "body", [(-d, z) for d, z in side], SIDE, y0, y1), both=True)
    b.put(plate("BROW", "body", [(-d, z) for d, z in line], SIDE, -h + .212, h - .212))
    if b.near:
        b.box("BROW JOINT", "black", (-REACH + .10, .0), (-h + .10, h - .10), (z0 - .02, z0 + .004), .008)


def shelving(b, d0, d1, load):
    zs = [FLOOR + .55, FLOOR + 1.05, FLOOR + 1.55]
    y0, y1 = b.h - .50, b.h - .060
    for d in np.linspace(d0, d1, max(2, round((d1 - d0) / .95)) + 1):
        b.box("SHELF POST", "alu", (d - .015, d + .015), (y0, y0 + .03), (FLOOR, zs[-1] + .25), .003, both=True)
    shelves_in(b, d0, d1, y0, y1, zs, load, 2)
    if b.near:
        for z in zs:
            b.box("SHELF LIP", "alu", (d0, d1), (y0 - .004, y0 + .010), (z - .02, z + .05), .003, both=True)


def make(v):
    b = Shell(v, tall(v), W, low=True)
    side, rear = v.open in ("side", "all"), v.open in ("rear", "all")
    z0 = over_cab(v, b.down)
    b.floor("alu")
    C.front(b, z1=z0)
    where = {"right": (-1,), "both": (1, -1)}[v.side_door]
    for s in (1, -1):
        with b.only(s):
            b.side((slide_door(b, .12, FLOOR + 1.98, .82, share=1.0 if side else 0.0, window=True),) if s in where else (), d0=0.0)
            if b.near:                                                   # rub rails: this van stands against every kerb and gate post
                for z in (b.mid + b.arch + .08, b.mid + b.arch + .30):
                    for a, e in ((1.0, b.L - .12),) if s in where else ((.06, b.L - .12),):
                        b.box("RUB RAIL", "black", (a, e), (b.h - .014, b.h + .006), (z - .025, z + .025), .008, both=True)
    C.roof(b, mat="plate_white" if v.skylight == "yes" else "body", trim="body")
    brow(b, z0)
    C.rear(b, "roller", rear)
    rear_steps(b, FLOOR - .16)
    if side or rear:
        shelving(b, 1.15, b.L - .25, v.cargo != "none")
    return b.finish([((0, b.L), (-b.h, b.h), (.07, b.top)), ((-REACH, 0), (-b.h + .1, b.h - .1), (z0, b.top))], logo=-.0115)


def check(v, lay):
    yield from clear_roof(lay, "This body", LEAST, tall(v), "body", "body_height")


MODULE = body("parcel", "Walk-in parcel van", make, weight=2, length=(3.0, 5.0, .05, 4.6), gives=("floor", "closed", "low_floor"), floor_at=FLOOR - .20, asks=(*LOW_ASKS, "cab_roof"),
              needs=(("platform", "This body " + NEEDS_LOW),), usual={"at_rear": ("lamps",)},
              fields=(one("side_door", "Sliding door", ("right", "On the right", 3), ("both", "On both sides", 1)), one("skylight", "Roof", ("yes", "Lets the daylight in", 2), ("no", "Closed", 1)), high(2.15, 2.60),
                      Field("open", "Stands", (Option("closed", "Closed", 12), Option("side", "Side door open", 0), Option("rear", "Open at the rear", 0), Option("all", "Everything open", 0))),
                      one("cargo", "Inside", ("none", "Empty shelves", 1), ("parcels", "Parcels", 2))),
              high=tall, width=lambda v: W + (.10 if v.open in ("side", "all") else .06), mass=lambda v: .25 + .12 * v.bed, least=lambda v: .4, standing=lambda v: v.open != "closed", reach=lambda v: .28, check=check)
