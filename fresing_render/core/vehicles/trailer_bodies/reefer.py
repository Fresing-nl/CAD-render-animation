"""Refrigerated bodies (task 0884e): thick walls, a stainless rear, the cooling machine on the front; one room or two, rails for hanging meat. x = 0 the bed's front
edge, z = 0 the bed. The id and choices of 0884a's stay."""
from __future__ import annotations

import numpy as np

from .. import trailer_walls as TW
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Body
from . import _closed as C

MOST = {"tall": .43, "slim": .24}        # how far each cooling machine stands out before the wall, at most
THICK = .070


def cooler_at(v):
    """(how deep, how wide, (from, to) above the bed) of the cooling machine."""
    h, deep = v.height, TW.cooler_deep(0.0, v.ahead, MOST[v.cooler])
    return (deep, 2.05, (round(max(.10, h - 2.05), 3), round(h - .15, 3))) if v.cooler == "tall" else (deep, 2.15, (round(max(.30, h - 1.65), 3), round(h - .10, 3)))


def make(v):
    s = Bench(v, zone=1)
    L, H, w = v.long, v.height, v.wide
    y, door = w / 2, v.side == "door"
    d0, z1 = min(4.10, L * .4), H - .42
    C.shell(s, v, L, H, w, "smooth" if v.cooler == "tall" else "panels", thick=THICK, low=.16, holes=((), [C.door_hole(d0, .90, .04, z1)] if door else ()), round_=.055)
    if v.cooler == "tall":
        s.box("KICK STRIP", "stainless", (.10, L - .12), (y - .006, y + .003), (.035, .28), .003, both=True)
        if s.near:
            s.box("KICK BEAD", "stainless", (.10, L - .12), (y - .004, y + .006), (.27, .285), .003, both=True)
    if door:
        C.side_door(s, v, d0, .90, .04, z1, y, -1, "door_side", steps=2)
    # inside: a floor with raised edges, the air's way under the roof, drains
    q = y - THICK - .006
    s.box("COOLED FLOOR", "alu", (.08, L - .12), (-q, q), (.002, .022), 0, 0)
    if s.near:
        for e in np.arange(-q + .06, q - .02, .10):
            s.box("FLOOR RIB", "alu", (.10, L - .14), (e - .008, e + .008), (.022, .030), 0, 0)
    s.box("KICK PLATE", "alu", (.08, L - .12), (q - .012, q + .002), (.02, .32), .003, both=True)
    s.box("COOLER INSIDE", "plate_white", (THICK, THICK + .13), (-.95, .95), (H - .75, H - .09), .02, 1)
    s.box("COOLER GRILLE", "black", (THICK + .125, THICK + .136), (-.80, .80), (H - .42, H - .14), .003)
    if v.rooms == "two":
        d = L * .55
        s.box("ROOM WALL", "plate_white", (d, d + .06), (-q + .01, q - .01), (.03, H - .10), .008)
        s.box("ROOM WALL SEAL", "black", (d + .010, d + .050), (-q, q), (.022, H - .085), .004)
        s.box("SECOND COOLER", "plate_white", (d + .10, d + .75), (-.62, .62), (H - .30, H - .075), .03, 2)
        s.box("COOLER GRILLE", "black", (d + .745, d + .756), (-.52, .52), (H - .26, H - .11), .003)
    else:
        s.box("AIR DUCT", "headliner", (.30, L - 1.6), (-.55, .55), (H - .115, H - .080), .010)
    if v.meat == "yes":
        for e in np.linspace(-q + .35, q - .35, 5):
            s.box("MEAT RAIL", "stainless", (.30, L - .20), (e - .020, e + .020), (H - .23, H - .14), .004)
        for d in np.arange(.6, L - .2, 1.2):
            s.box("MEAT RAIL BEAM", "alu", (d - .03, d + .03), (-q, q), (H - .14, H - .06), .004)
            if s.near:
                for e in np.linspace(-q + .35, q - .35, 5):
                    s.tube("MEAT HOOK", "stainless", [(d + .3, e, H - .22), (d + .3, e, H - .33), (d + .33, e, H - .37), (d + .36, e, H - .33)], .006, 5)
    if v.load != "none":
        C.pallets(s, .24, L - .16, w - .16, H - .55, v.load, .030)
    C.rear_doors(s, v, L, w, 0.0, H, frame="stainless", head=.16, hinges=4, post=.10, sill=.18, leaf=.075, rim=False)
    s.box("REAR LAMP HOUSING", "stainless", (L - .02, L + .008), (-.40, .40), (H - .12, H - .04), .006)
    deep, wide, z = cooler_at(v)
    TW.cooler(s, 0, z, wide, MOST[v.cooler], v.cooler, v.ahead)
    s.zone = 1
    C.lamps(s, v, 1.12)
    s.zone = 0
    s.tape(.2, L - .2, .36, y + .0012, (L + .012, 1.22, -.12))
    C.buffers(s, L, w, -.19, .24)
    return C.ready(s, v, y, [(0, L, y, -.16, H), (-deep, 0, wide / 2, *z)], POSES)


POSES = {**C.OPEN, "side_door": {"open": {"door_side": 1.0}}}
MODULE = Body(
    "reefer", "Refrigerated box", make, version=2, weight=3, asks=("long", "height", "wide", "ahead"),
    fields=(C.choice("cooler", "Cooling machine", ("tall", "Tall", 2), ("slim", "Flat and wide", 1)), C.choice("side", "Door in the side", ("none", "None", 2), ("door", "One, on the right", 1)),
            C.choice("rooms", "Rooms", ("one", "One", 3), ("two", "Two, each its own cold", 1)), C.choice("meat", "Rails for hanging meat", ("no", "No", 5), ("yes", "Yes", 1)),
            C.choice("load", "Inside", *((o.id, o.label, o.weight) for o in C.CARGO.options))),
    high=lambda v: v.height, out=lambda v: cooler_at(v)[0] + .02, height=(2.0, 2.90, .01, 2.72), conditioned=True, dense=1.8, edge="box", needs=C.LEVEL, gives=("cooler",),
    usual={"left": ("fuel_tank", "side_guard"), "right": ("side_guard",), "under": ("air_tanks",), "width": 2.60}, mass=lambda v: 3.4 + (.35 if v.rooms == "two" else 0) + (.7 if v.meat == "yes" else 0),
    states=(C.DOORS, C.choice("side_door", "Side door", ("closed", "Closed", 6), ("open", "Open", 1))), poses=POSES, only={"side_door": ("side", ("door",))},
    special=lambda v: v.doors == "open" or v.side_door == "open", side=lambda v: max(C.at_doors(v), .90 if v.side_door == "open" and v.side == "door" else 0), moving={**C.REAR_DOORS, "door_side": "Side door"})
