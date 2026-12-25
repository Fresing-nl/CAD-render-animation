"""A box on two decks whose lower one lies between the wheels (task 0884e; Langendorf Flexliner: 4.00 m high over all, both decks 1.81 m high inside, a platform
lift at the rear). x = 0 the front edge, z = 0 the lower deck."""
from __future__ import annotations

import numpy as np

from ..trailer_chassis._kit import Bench, Door
from ..trailer_chassis.frame_closed import HOUSE, SLAB
from ..trailer_frame import Body
from . import _closed as C

POSES = {"platform": {"low": {"platform": 1.0}, "high": {"platform": 1.0, "platform_up": 1.0}}, "side_door": {"open": {"door_side": 1.0}}}
OUT = 1.90                               # metres the platform reaches behind the body when it lies flat


def make(v):
    s = Bench(v, zone=1)
    L, H, w = v.long, v.height, v.wide
    y, (e, up), low = w / 2, C.step_of(v), SLAB - .03
    r, top = v.tyre_r + .10, 2 * v.tyre_r + .05 - v.floor
    o = [(.03, up - .10), (e + .02, up - .10), (e + .02, -low)]
    for d in v.axles:                                                 # a wheel house round every wheel
        q = d + v.ahead
        o += [(q - r, -low), (q - r + .10, top - .08), (q - r + .24, top), (q + r - .24, top), (q + r - .10, top - .08), (q + r, -low)]
    o += [(L - .09, -low), (L - .09, H - .05), (.03, H - .05)]
    door = v.side == "right"
    d0, z1 = e + .45, 1.78
    C.shell(s, v, L, H, w, v.walls, outline=o, front_low=up - .10, holes=((), [C.door_hole(d0, 1.10, .02, z1)] if door else ()))
    if door:
        C.side_door(s, v, d0, 1.10, .02, z1, y, -1, "door_side")
    # inside: the houses over the wheels, the upper deck on beams that hang in the walls
    a, b = v.axles[0] + v.ahead - r, v.axles[-1] + v.ahead + r
    s.box("WHEEL HOUSE", "alu", (a, b), (HOUSE - .035, HOUSE), (0, top + .03), .004, both=True)
    s.box("WHEEL HOUSE", "alu", (a, b), (HOUSE - .035, y - .05), (top + .01, top + .03), .004, both=True)
    s.box("STEP WALL", "plate_white", (e + .008, e + .026), (-y + .06, y - .06), (0, up), .002)
    z = round((H - .06) / 2 + .02, 3)
    q = y - .061
    s.box("UPPER DECK", "wood", (.08, L - .16), (-q + .01, q - .01), (z - .012, z), 0, 0)
    for d in np.arange(.30, L - .2, .62 if s.near else 2.5):
        s.box("DECK BEAM", "alu", (d - .030, d + .030), (-q + .004, q - .004), (z - .070, z - .013), .004)
    s.box("DECK EDGE", "alu", (L - .16, L - .125), (-q + .01, q - .01), (z - .08, z + .008), .006)
    C.inside(s, v, L, H, w, (z + .90,), foot=e + .04)
    if v.load != "none":
        C.pallets(s, .12, L - .2, w - .10, H - z - .30, v.load, z)
        C.pallets(s, e + .10, a - .05, w - .10, z - .35, v.load)
    # the rear: a frame, the platform folded up before the lower half, a roller or its second half above
    C.rear_frame(s, v, L, w, 0.0, H, "alu", .10, .10, .12)
    for q in (y - .05,):
        s.box("LIFT RAIL", "steel", (L - .006, L + .030), (q - .045, q + .045), (-.02, H - .14), .006, both=True)
        s.box("LIFT RAIL SLOT", "dark", (L + .029, L + .0305), (q - .014, q + .014), (.02, H - .18), 0, 0, both=True)
    p, n = y - .105, "platform"
    s.box("PLATFORM", "alu", (L + .034, L + .078), (-p, p), (.040, .040 + OUT), .008, node=n)
    for k in range(int(OUT / .13) if s.near else 0):
        s.box("PLATFORM RIB", "alu", (L + .076, L + .084), (-p + .05, p - .05), (.12 + .13 * k, .145 + .13 * k), .002, node=n)
    s.box("PLATFORM SIDE", "body", (L + .030, L + .086), (p - .035, p), (.045, .035 + OUT), .006, both=True, node=n, zone=2)
    s.box("PLATFORM FOOT", "steel", (L + .032, L + .080), (-p, p), (-.03, .042), .010, node="platform_up")
    s.box("PLATFORM CARRIAGE", "steel", (L + .031, L + .060), (y - .098, y - .004), (-.02, .55), .006, both=True, node="platform_up")
    s.box("UPPER REAR", "body", (L - .060, L - .020), (-p, p), (.05 + OUT, H - .125), .004, zone=2)
    s.box("UPPER REAR RIM", "alu", (L - .062, L - .014), (-p, p), (.045 + OUT, .10 + OUT), .004)
    s.m.doors["platform_up"] = Door((s.x(L + .05), 0.0, 0.0), "slide", (0.0, 0.0, z))
    s.m.doors["platform"] = Door((s.x(L + .056), 0.0, .034), "y", 90.0, "platform_up")
    C.lamps(s, v, 1.09)
    return C.ready(s, v, y, [(e, L, y, -low, H), (0, e, y, up - .10, H)], POSES)


MODULE = Body(
    "box_low", "Box on two decks, the lower one between the wheels", make, weight=.6, asks=("long", "height", "wide", *C.STEP, "axles", "tyre_r"), needs=(("sunk", "This body is made for a lower deck between the wheels"),),
    fields=(C.choice("walls", "Walls", ("smooth", "Smooth", 3), ("panels", "Upright joints", 1)), C.choice("side", "Door in the side", ("none", "None", 2), ("right", "One, on the right", 1)),
            C.choice("load", "Inside", *((o.id, o.label, o.weight) for o in C.CARGO.options))),
    states=(C.choice("platform", "Lifting platform", ("up", "Folded up", 5), ("low", "Down at the lower deck", 1), ("high", "Up at the upper deck", 1)), C.choice("side_door", "Side door", ("closed", "Closed", 6), ("open", "Open", 1))),
    poses=POSES, only={"side_door": ("side", ("right",))}, high=lambda v: v.height, back=lambda v: .09 if v.platform == "up" else OUT + .08, height=(3.30, 3.80, .01, 3.70), dense=1.0, edge="box", mass=4.2,
    special=lambda v: v.platform != "up" or v.side_door == "open", side=lambda v: 1.10 if v.side_door == "open" and v.side == "right" else 0.0,
    moving={"platform": "Lifting platform, folds", "platform_up": "Lifting platform, up and down", "door_side": "Side door"})
