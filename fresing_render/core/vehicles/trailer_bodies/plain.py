"""Nothing, curtains, boxes and cooled boxes (task 0884a, from the twenty of 0836d1; in detail and more of them: 0884e). x = 0 the bed's front edge, z = 0 the bed."""
from __future__ import annotations

import numpy as np

from .. import trailer_walls as TW
from ..spec import Field, Number, Option                              # noqa: F401
from ..trailer_chassis._kit import Bench, Door
from ..trailer_frame import REAR_DOORS, Body


def _lamps(s, v, y=1.12, front=.07, rear=.065):
    """The white and red lamps at the upper corners."""
    s.zone = 0
    s.lamp("END MARKER", "outline_front.L", "outline_front", (.02, .09, .04), (-.006, y, v.height - front), (1, 0, 0), .008, "lens_white", both=True)
    s.outline_high(v.long, y, v.height - rear)


def _far(v, w):
    return [(0, v.long, w, -.14, v.height)]


def curtain(v):
    s = Bench(v, zone=1)
    L, H, boards = v.long, v.height, v.boards == "yes"
    post, cap = (.010, .10) if boards else (.045, .13)
    s.box("BOX FRONT", "body", (.005, .045), (-1.21, 1.21), (-.10, H - .06), .004)
    if boards:
        for y in (-.62, 0, .62):
            s.box("FRONT RIB", "body", (-.018, .01), (y - .035, y + .035), (0, H - .12), .008)
    s.box("CORNER POST", "alu", (0, .13), (1.17, 1.275), (-.12, H - .01), post, 3, both=True)
    s.box("CANT RAIL", "alu", (.01, L - .102), (1.19, 1.275), (H - cap, H), .030 if not boards else .010, 2, both=True)
    s.box("CANT RAIL", "alu", (0, .10), (-1.2, 1.2), (H - cap, H), .030 if not boards else .010, 2)
    TW.tarp_roof(s, -.08, L - .1, H, 2.42)
    low = -.13
    if boards:
        low = _boards(s, L, .80)
    TW.curtain(s, .13, L - .10, 1.250, low, H - cap + .01, .66 if not boards else .80, billow=.020 if boards else .014)
    TW.rear_doors(s, L, 2.55, 0, H, bars=2, frame="alu", head=.10 if boards else .14, mat="alu" if boards else "body")
    _lamps(s, v)
    if not boards:
        s.tape(.2, L - .2, -.055, 1.2775, (L + .011, 1.25, -.055, H - .06), H - .16)
        TW.buffers(s, L, 2.55, -.14, .26)
    return s.ready(_far(v, 1.275))


def _boards(s, L, H):
    """Drop boards in fields between posts, four planks high. -> where the curtain begins."""
    n = max(2, round(L / 2.7))
    posts = np.linspace(.09, L - .09, n + 1)
    for d in posts[1:-1]:
        s.box("BOARD POST", "alu", (d - .045, d + .045), (1.215, 1.27), (-.14, H + .05), .008, both=True)
    for a, b in zip(posts[:-1], posts[1:]):
        rows = 4 if s.near else 1
        for k in range(rows):
            h = H / rows
            s.box("DROP BOARD", "alu", (a + .055, b - .055), (1.235, 1.262), (.015 + k * h + .003, .015 + (k + 1) * h - .003), .006, both=True)
        for q in (.22, .78):
            s.box("BOARD HINGE", "steel", (a + (b - a) * q - .06, a + (b - a) * q + .06), (1.255, 1.275), (-.05, .08), .006, both=True)
        s.box("BOARD LATCH", "steel", (b - .16, b - .07), (1.258, 1.274), (H - .15, H - .05), .005, both=True)
    return H + .02


def box(v):
    s = Bench(v, zone=1)
    L, H, style = v.long, v.height, v.walls
    w = v.wide
    TW.walls(s, 0, L, 0, H, w, style, trim="body" if style == "ribbed" else "alu", low=.10 if style == "ribbed" else .16)
    if style == "ribbed":
        TW.rear_doors(s, L, w, 0, H, frame="body", bars=1, head=.12, hinges=3, post=.10)
    else:
        TW.rear_doors(s, L, w, 0, H, frame="alu", head=.12, hinges=5)
        s.zone = 0
        s.tape(.2, L - .2, .02, w / 2 - .0015, (L + .011, 1.25, -.055, H - .06), H - .20)
    _lamps(s, v, 1.10, .16 if style != "ribbed" else .06, .06)
    TW.buffers(s, L, w, -.14, .26)
    return s.ready(_far(v, w / 2))


def cooled(v):
    """Thick smooth walls, a stainless rear, the cooling machine on the front; for shops with a door in the side."""
    s = Bench(v, zone=1)
    L, H, w = v.long, v.height, v.wide
    TW.walls(s, 0, L, 0, H, w, "smooth" if v.cooler == "tall" else "panels", low=.16, trim="alu")
    if v.cooler == "tall":
        s.box("KICK STRIP", "stainless", (.1, L - .12), (w / 2 - .01, w / 2 + .002), (.02, .28), .003, both=True)
    if v.side == "door":
        _side_door(s, min(4.10, L * .4), H, w / 2)
    TW.rear_doors(s, L, w, 0, H, frame="stainless", head=.16, hinges=4, post=.12, sill=.18, leaf=.06)
    deep, wide, z = _cooler(v)
    TW.cooler(s, 0, z, wide, _MOST[v.cooler], v.cooler, v.ahead)
    _lamps(s, v, 1.12, .08, .08)
    round_it = v.cooler == "tall"        # (the corners of 0883k; the town one keeps its line)
    s.tape(.2, L - .2, .32, w / 2 - .0015, (L + .011, 1.27, -.10, H - .06) if round_it else (L + .011, 1.27, -.10), H - .20 if round_it else None)
    TW.buffers(s, L, w, -.19, .24)
    return s.ready([*_far(v, w / 2), (-deep, 0, wide / 2, *z)])


_MOST = {"tall": .43, "slim": .24}       # how far each cooling machine stands out before the wall, at most


def _cooler(v):
    """(how deep, how wide, (from, to) above the bed) of the cooling machine."""
    h, deep = v.height, TW.cooler_deep(0.0, v.ahead, _MOST[v.cooler])
    return (deep, 2.05, (round(max(.10, h - 2.05), 3), round(h - .15, 3))) if v.cooler == "tall" else (deep, 2.15, (round(max(.30, h - 1.65), 3), round(h - .10, 3)))


def _side_door(s, d0, H, y):
    """On the kerb's side, with a handle; its steps fold under the floor."""
    d1, z0, z1 = d0 + .90, .03, H - .42
    s.box("SIDE DOOR FRAME", "alu", (d0 - .07, d1 + .07), (-y + .02, -y - .010), (z0 - .06, z1 + .07), .010)
    s.box("SIDE DOOR", "body", (d0, d1), (-y + .03, -y - .014), (z0, z1), .012, node="door_side")
    s.tube("LOCK BAR", "galv", [(d1 - .12, -y - .023, z0 + .02), (d1 - .12, -y - .023, z1 - .02)], .014, 8, node="door_side")
    s.box("LOCK HANDLE", "galv", (d1 - .42, d1 - .10), (-y - .023, -y - .034), (z0 + .78, z0 + .82), .005, node="door_side")
    s.m.doors["door_side"] = Door((s.x(d0 - .06), -y - .028, 0.0), "z", 100.0)
    for z in (z0 + .2, (z0 + z1) / 2, z1 - .2):
        s.box("BOX HINGE", "steel", (d0 - .06, d0 + .08), (-y, -y - .024), (z - .04, z + .04), .007)


_LEVEL = (("level", "A closed body needs a level bed from its front to its rear"),)
_YES = lambda i, label, first="no": Field(i, label, (Option(first, first.capitalize(), 2), Option("yes" if first == "no" else "no", "Yes" if first == "no" else "No", 1)))      # noqa: E731
_GUARDED = {"left": ("side_guard",), "right": ("side_guard",)}

MODULES = (
    Body("open", "Nothing on it", None, weight=3, closed=False, edge="painted", dense=2.2, gives=("open",), needs=(("floor", "This frame has no bed: it carries a tank, a container or a tipping body"),),
         usual={**_GUARDED, "edge": ("rings",)}, close=False),
    Body("bare", "Nothing on it", None, weight=.2, closed=False, dense=2.6, needs=(("-floor", "This frame has a bed: choose the body with a bed"), ("-saddles", "This frame is made for a tank or a silo"),
         ("-tips", "This frame is made for a tipping body"), ("-beam", "This frame is made for two turning beams")), usual=_GUARDED, close=False),
    Body("curtain", "Curtain sides", curtain, weight=6, asks=("long", "height"), fields=(_YES("boards", "Drop boards"),), high=lambda v: v.height, height=(2.0, 3.10, .01, 2.73), width=2.55, dense=1.9, edge="alu", needs=_LEVEL,
         usual={**_GUARDED, "under": ("air_tanks",)}, mass=1.9, moving=REAR_DOORS, close=False),
    Body("box", "Box", box, weight=3, asks=("long", "height", "wide"), fields=(Field("walls", "Walls", (Option("smooth", "Smooth", 3), Option("panels", "Upright joints", 1), Option("ribbed", "Pressed steel", 1))),),
         high=lambda v: v.height, height=(2.0, 3.10, .01, 2.73), dense=1.9, edge="box", needs=_LEVEL, usual={**_GUARDED, "under": ("air_tanks",)}, mass=2.4, moving=REAR_DOORS, close=False),
    Body("reefer", "Refrigerated box", cooled, weight=3, asks=("long", "height", "wide", "ahead"), fields=(Field("cooler", "Cooling machine", (Option("tall", "Tall", 2), Option("slim", "Flat and wide", 1))),
         Field("side", "Door in the side", (Option("none", "None", 2), Option("door", "One, on the right", 1)))), high=lambda v: v.height, out=lambda v: _cooler(v)[0] + .02, height=(2.0, 2.90, .01, 2.72), conditioned=True,
         dense=1.8, edge="box", needs=_LEVEL, gives=("cooler",), usual={"left": ("fuel_tank", "side_guard"), "right": ("side_guard",), "under": ("air_tanks",), "width": 2.60}, mass=3.4, moving={**REAR_DOORS, "door_side": "Side door"}, close=False),
)
