"""Boxes (task 0884e): glued, with joints, pressed steel or sheet and posts; doors or a roller at the rear, doors in the sides; one bed or stepped down behind the
neck, one deck or two. x = 0 the bed's front edge, z = 0 the bed (the low one)."""
from __future__ import annotations

import numpy as np

from ..trailer_chassis._kit import Bench
from ..trailer_frame import Body
from . import _closed as C

WALLS = C.choice("walls", "Walls", ("smooth", "Smooth", 3), ("panels", "Upright joints", 1), ("ribbed", "Pressed steel", 1), ("posts", "Sheet and posts, riveted", .7))
REAR = C.choice("rear", "Rear", ("doors", "Two doors", 5), ("roller", "Roller door", 1))
SIDE = C.choice("side", "Doors in the sides", ("none", "None", 4), ("right", "One, on the right", 1), ("both", "One on each side", .4))
ROOF = C.choice("roof", "Roof", ("closed", "Closed", 3), ("clear", "Lets light through", 1))
SIDE_DOOR = C.choice("side_door", "Side doors", ("closed", "Closed", 6), ("open", "Open", 1))
ROLLER = C.choice("roller", "Roller door", ("closed", "Closed", 6), ("open", "Open", 1))
POSES = {**C.OPEN, "side_door": {"open": {"door_side": 1.0, "door_side_l": 1.0}}}
MOVING = {**C.REAR_DOORS, "door_side": "Side door, right", "door_side_l": "Side door, left"}
ONLY = {"doors": ("rear", ("doors",)), "roller": ("rear", ("roller",)), "side_door": ("side", ("right", "both"))}


def _side_doors(v, d0, wide, z0, z1):
    """(holes left, right), and what draws the doors."""
    hole = [C.door_hole(d0, wide, z0, z1)]
    has = {"none": (False, False), "right": (False, True), "both": (True, True)}[v.side]
    return (hole if has[0] else (), hole if has[1] else ()), has


def _rear(s, v, L, w, H, **kw):
    if v.rear == "roller":
        C.roller(s, v, L, w, 0.0, H, v._got.get("roller") == "open")
    else:
        C.rear_doors(s, v, L, w, 0.0, H, **kw)


def make(v):
    s = Bench(v, zone=1)
    L, H, w, style = v.long, v.height, v.wide, v.walls
    steel = style in ("ribbed", "posts")
    d0, z1 = min(4.2, L * .36), H - .32
    holes, has = _side_doors(v, d0, 1.0, .02, z1)
    C.shell(s, v, L, H, w, style, "body" if style == "ribbed" else "alu", holes=holes, roof="clear" if v.roof == "clear" else "body", round_=.020 if steel else .045)
    for k, node in ((1, "door_side_l"), (-1, "door_side")):
        if has[0 if k > 0 else 1]:
            C.side_door(s, v, d0, 1.0, .02, z1, w / 2, k, node, steps=2)
    C.inside(s, v, L, H, w, (.95, 1.60) if H > 2.3 else (.95,), strips=v.roof != "clear")
    if v.load != "none":
        C.pallets(s, .10, L - .14, w - .10, H - .40, v.load)
    _rear(s, v, L, w, H, frame="body" if style == "ribbed" else "alu", bars=1 if style == "ribbed" else 2, hinges=3 if steel else 5)
    C.lamps(s, v, 1.09)
    if not steel:
        s.zone = 0
        s.tape(.2, L - .2, .06, w / 2 + .0012, (L + .012, 1.20, -.055))
    C.buffers(s, L, w, -.14, .26)
    return C.ready(s, v, w / 2, poses=POSES)


# --------------------------------------------------------------------------------------------- stepped down behind the neck
def stepped(v):
    """More room under the same roof: the bed low behind the neck. For furniture with doors in the sides; with two decks and higher than 4 m as in Great Britain."""
    s = Bench(v, zone=1)
    L, H, w, style = v.long, v.height, v.wide, v.walls
    e, up = C.step_of(v)
    d0 = e + .35
    two = v.decks == "2"
    z1 = min(H * .56, 2.10) if two else H - .40
    holes, has = _side_doors(v, d0, 1.25, .02, z1)
    C.shell(s, v, L, H, w, style, outline=C.outline(v, L, H), front_low=up - .14, holes=holes)
    for k, node in ((1, "door_side_l"), (-1, "door_side")):
        if has[0 if k > 0 else 1]:
            C.side_door(s, v, d0, 1.25, .02, z1, w / 2, k, node, steps=1)
    y = w / 2 - .061
    s.box("STEP WALL", "plate_white", (e + .012, e + .030), (-y, y), (.0, up), .002)
    s.box("STEP NOSE", "alu", (e - .06, e + .034), (-y, y), (up - .004, up + .006), .002)
    C.inside(s, v, L, H, w, (up + .95,), foot=e + .04)
    if two:
        z = _DECK(H)
        s.box("UPPER DECK", "wood", (e * .0 + .08, L - .16), (-y + .01, y - .01), (z - .012, z), 0, 0)
        for d in np.arange(.30, L - .2, .62 if s.near else 2.5):
            s.box("DECK BEAM", "alu", (d - .030, d + .030), (-y + .004, y - .004), (z - .095, z - .013), .004)
        s.box("DECK RAIL", "alu", (.08, L - .13), (y - .035, y + .002), (z - .16, z + .06), .006, both=True)
        s.box("DECK EDGE", "alu", (L - .16, L - .125), (-y + .01, y - .01), (z - .10, z + .008), .006)
    if v.load != "none":
        if two:
            z = _DECK(H)
            C.pallets(s, e + .06, L - .20, w - .10, z - .32, v.load)
            C.pallets(s, .10, L - .20, w - .10, H - z - .25, v.load, z)
        else:
            C.pallets(s, e + .06, L - .14, w - .10, H - .45, v.load)
            if e > 1.4:
                C.pallets(s, .10, e - .04, w - .10, H - up - .30, v.load, up)
    _rear(s, v, L, w, H, bars=2, hinges=5 if not two else 6)
    C.lamps(s, v, 1.09)
    C.buffers(s, L, w, -.10, .22)
    return C.ready(s, v, w / 2, [(e, L, w / 2, -.14, H), (0, e, w / 2, up - .14, H)], POSES)


_DECK = lambda H: round(min(2.42, H * .56), 3)                          # noqa: E731 – the upper deck's top


def _says(v):
    if v.decks == "2" and v.height < 3.40 - 1e-6:
        yield "Two decks need a body of 3.40 m at least", "body_decks", "body_height", "body_tall"


_PALLETS = C.CARGO
_LOAD = C.choice("load", "Inside", *((o.id, o.label, o.weight) for o in C.CARGO.options))
_ASKS = ("long", "height", "wide")
MODULES = (
    Body("box", "Box", make, version=2, weight=3, asks=_ASKS, fields=(WALLS, REAR, SIDE, ROOF, _LOAD), high=lambda v: v.height, height=(2.0, 3.10, .01, 2.73), dense=1.9, edge="box", needs=C.LEVEL,
         usual={**C.GUARDED, "under": ("air_tanks",)}, mass=2.4, states=(C.DOORS, ROLLER, SIDE_DOOR), poses=POSES, only=ONLY, special=lambda v: v.doors == "open" or v.side_door == "open",
         side=lambda v: max(C.at_doors(v) if v.rear == "doors" else 0, .95 if v.side_door == "open" and v.side != "none" else 0), moving=MOVING),
    Body("box_step", "Box, stepped down behind the neck", stepped, weight=.8, asks=(*_ASKS, *C.STEP), needs=(("low", "This body is made for a low bed behind a neck"),),
         fields=(WALLS, REAR, SIDE, C.choice("decks", "Decks", ("1", "One", 3), ("2", "Two", 1)), C.choice("tall", "Higher than 4 m", ("no", "No", 9), ("yes", "Yes, as in Great Britain", .3)), _LOAD),
         high=lambda v: v.height, height=(2.4, 4.10, .01, 3.13), dense=1.4, edge="box", usual={**C.GUARDED, "lamps": "small", "guards": "none", "stand": "square"}, mass=3.2, states=(C.DOORS, ROLLER, SIDE_DOOR), poses=POSES, only=ONLY, says=_says,
         special=lambda v: v.doors == "open" or v.side_door == "open" or v.tall == "yes", side=lambda v: max(C.at_doors(v) if v.rear == "doors" else 0, 1.20 if v.side_door == "open" and v.side != "none" else 0), moving=MOVING),
)
