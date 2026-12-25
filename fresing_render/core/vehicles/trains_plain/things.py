"""What stands on a roof, hangs under a floor and sits at an end, as plain shapes (task 0905a)."""
from __future__ import annotations

from ..train_frame import Field, Number, Option, Thing
from ..trains._kit import Bench

SEATED = ("rail_coach", "rail_metro", "rail_tram")
WIRED = ("rail_loco", *SEATED)


def pantograph(v):
    """One arm; x = 0 its front, z = 0 the roof. Raised its head stands ``v.reach_up`` above the roof."""
    s, w = Bench(v), float(v.head_wide) / 2
    up = v.reach_up
    s.box("PANTO BASE", "red_hose", (-1.9, -.3), (-.55, .55), (.16, .22), .01, 1)
    for x in (-1.8, -.4):
        s.box("INSULATOR", "castiron", (x - .06, x + .06), (.38, .5), (0, .16), .02, 1, both=True)
    knee, top = ((-.35, .30), (-1.75, .36)) if v.up == "no" else ((-.35, .22 + up * .48), (-1.1, up - .08))
    for y in (.1, -.1) if v.near else (0,):
        s.rail("PANTO ARM", "red_hose", [(-1.7, y, .24), (knee[0], y, knee[1])], .035, 8)
        s.rail("PANTO ARM", "red_hose", [(knee[0], y, knee[1]), (top[0], y * 2.5, top[1])], .022, 6)
    for x in (top[0] - .16, top[0] + .16):
        s.rail("PANTO HEAD", "castiron", [(x, -w, top[1] - .14), (x, -w + .35, top[1] + .06), (x, w - .35, top[1] + .06), (x, w, top[1] - .14)], .02, 6)
    s.boxes.append(((1.6, 1.0, .12), (-1.0, 0, .26)))
    return s.ready()


def roof_box(name, mat="grey", high=.35, wide=1.6):
    def make(v):
        s, L = Bench(v), v.long
        s.box(name, mat, (-L, 0), (-wide / 2, wide / 2), (-.02, high), .05, far=True)
        if v.near:
            for x in ((-L * .5,) if L < 1.6 else (-L * .28, -L * .72)):
                s.drum("ROOF FAN", "dark", [(0, high), (.32, high), (.32, high + .02), (0, high + .02)], (x, 0, 0), "z", (32, 20, 8))
        return s.ready()
    return make


def below(name, wide=1.2, deep=.55):
    def make(v):
        s, L = Bench(v), v.long
        s.box(name, "chassis", (-L, 0), (-wide, wide), (v.floor - .2 - deep, v.floor - .2), .06, far=True)
        return s.ready()
    return make


def tail_boards(v):
    """Two reflecting plates: what a goods train shows at its end. Triangles white at the sides, red above and below."""
    s = Bench(v)
    s.box("TAIL BOARD", "plate_white", (0, .015), (.85, 1.13), (1.45, 1.73), .003, 1, both=True)
    for z0, z1 in ((1.45, 1.53), (1.65, 1.73)):
        s.box("TAIL BOARD RED", "lens_red", (.015, .02), (.87, 1.11), (z0, z1), .003, 1, both=True)
    return s.ready()


def tail_lamps(v):
    s = Bench(v)
    for y in (.95, -.95):
        s.box("LAMP HOLDER", "chassis", (0, .08), (y - .1, y + .1), (1.45, 1.75), .02, 1)
    for y, n in ((.95, "L"), (-.95, "R")):
        s.lamp_at(f"tail.{n}", "red", (.095, y, 1.6))
    return s.ready()


def plough(v):
    s = Bench(v)
    s.box("SNOW PLOUGH", "chassis", (.05, .12), (-1.3, 1.3), (.12, .5), .01, 1)
    return s.ready()


def ladder(v):
    s = Bench(v)
    for y in (.75, 1.1):
        s.rail("LADDER", "steel", [(.06, y, v.floor - .3), (.06, y, v.high - .1)], .018, 6)
    for k in range(6 if v.near else 0):
        z = v.floor - .2 + (v.high - v.floor) * k / 6
        s.rail("LADDER", "steel", [(.06, .75, z), (.06, 1.1, z)], .012, 5)
    return s.ready()


LONG = Number("long", "Length", .4, 8.0, .1)
MODULES = (
    Thing("pantograph", "Pantograph", pantograph, weight=5, kinds=WIRED, room=lambda v: 2.0, high=lambda v: .45 if v.up == "no" else v.reach_up, most=4, mass=.25, close=False, power=25000, gives=("wire",), usual={"reach_up": 1.4},
          fields=(Field("up", "Raised", (Option("no", "Down"), Option("yes", "Up", 0))), Field("head_wide", "Head", (Option("1.95", "1950 mm"), Option("1.6", "1600 mm"))), Number("reach_up", "Raised: head above the roof", .6, 3.0, .05))),
    Thing("air", "Air conditioning", roof_box("ROOF UNIT"), weight=5, kinds=SEATED, room=lambda v: v.long, grow="long", likes=3.0, fields=(LONG,), high=lambda v: .35, most=6, mass=.5, close=False),
    Thing("cooler", "Cooler with fans", roof_box("COOLER", high=.12, wide=2.0), weight=4, kinds=WIRED, room=lambda v: v.long, grow="long", likes=2.4, fields=(LONG,), high=lambda v: .14, most=4, mass=.4, close=False),
    Thing("gear_box", "Electric gear in a box", roof_box("ROOF GEAR", "chassis", .3, 1.4), weight=3, kinds=WIRED, room=lambda v: v.long, grow="long", likes=2.0, fields=(LONG,), high=lambda v: .32, most=6, mass=.6, close=False),
    Thing("fuel_tank", "Fuel tank", below("FUEL TANK"), where="below", asks=("floor",), weight=4, kinds=("rail_loco", "rail_coach"), room=lambda v: v.long, grow="long", likes=3.0, fields=(LONG,), high=lambda v: .55, most=2, mass=1.2, close=False),
    Thing("battery", "Battery box", below("BATTERY BOX", deep=.5), where="below", asks=("floor",), weight=3, kinds=("rail_loco", *SEATED), room=lambda v: v.long, grow="long", likes=1.6, fields=(LONG,), high=lambda v: .5, most=4, mass=1.0, close=False),
    Thing("tool_box", "Tool box", below("TOOL BOX", 1.25, .4), where="below", asks=("floor",), weight=2, kinds=("rail_wagon",), room=lambda v: v.long, grow="long", likes=1.0, fields=(LONG,), high=lambda v: .4, most=4, mass=.1, close=False),
    Thing("tail_boards", "Tail boards", tail_boards, where="end", weight=1, kinds=("rail_wagon",), needs=(("-tail_lamps", "Tail boards or tail lamps, not both"),), mass=.01, close=False),
    Thing("tail_lamps", "Tail lamps", tail_lamps, where="end", asks=("end",), weight=1, kinds=("rail_wagon",), gives=("tail_lamps",), mass=.01, close=False),
    Thing("plough", "Snow plough", plough, where="end", weight=1, kinds=("rail_loco", "rail_coach"), mass=.2, close=False),
    Thing("ladder", "Ladder", ladder, where="end", asks=("floor", "high"), weight=1, kinds=("rail_wagon",), mass=.03, close=False),
)
