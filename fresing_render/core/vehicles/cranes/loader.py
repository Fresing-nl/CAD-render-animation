"""Loader cranes that stand folded, over the bed or at work (tasks 0883j, 0897a): ten sizes from 6 to 150 tm, 2 to 8 extensions, a jib, what hangs on the boom,
how it is worked, its hoses, its support legs. The numbers: ``_numbers.py``; the shape: ``_shape.py``, ``_tools.py``. For lifting plans it is swapped for the app's own crane
with joints and a load chart: ``blender/vehicle_crane.py``."""
from __future__ import annotations

import functools

from . import _numbers as N
from . import _shape
from .. import kit
from ..truck_frame import BUDGET, Crane, Field, Number, Option


def make(v):
    m = _shape.Work(v).make()
    for lean in (1, 2) if v.close else ():
        if kit.triangles(m.parts) <= BUDGET["crane"][0]:
            break
        m = _shape.Work(v, lean).make()
    return m


def room(v) -> float:
    """What it stands on, folded or at work; a jib, a winch or hose reels hang beside the boom, a seat before the column."""
    return round(max(N.of(v).room, _shape.deep(v)), 2)


TOOL_TONNES = {"hook": 0, "winch": .11, "grab": .38, "clamshell": .32, "fork": .30, "brick": .25, "pipe": .26, "auger": .17, "timber": .24, "basket": .16, "magnet": .55}
UP_TONNES = {"seat": .16, "stand": .12, "cabin": .42}


def mass(v) -> float:
    S = N.of(v)
    return round(S.tonnes * (1 + .055 * (N.count(v) - S.usual) + (.20 if N.asked(v, "jib") == "jib" else 0)) + TOOL_TONNES[v.tool] * N.tool_scale(S) + UP_TONNES.get(v.control, 0), 3)


@functools.lru_cache(512)
def _high(size, how, pose):
    S = N.EVERY[size]
    return max(S.high, _shape.seat_top(S, how) if how in _shape.UP else 0.0, S.high + .24 + .30 * S.s if pose == "bed" else 0.0)


def high(v) -> float:
    """On the road. At work it stands still, and no limit counts."""
    return round(_high(v.size, v.control, v.pose), 3)


def ahead(v) -> float:
    return _shape.BEFORE if v.pair == "front" else 0.0


def wrong(v, kind=_shape.Work):
    """What of its own does not go together on this truck."""
    if _shape.too_wide(v, kind):
        yield f"With a {({'seat': 'high seat', 'stand': 'high stand'}).get(v.control, v.control)} on it this crane is wider than the truck when it lies over the bed: fold it for the road", ("pose", "control", "crane_at", "jib")
    if v.pair == "rear" and v.crane_at == "rear":
        yield "The crane stands at the rear itself: a second pair of legs goes before the bumper", ("pair", "crane_at")
    elif v.pair == "rear" and N.asked(v, "to_wheel", 9.0) < _shape.REAR + .20:
        yield f"Behind the last wheels {max(0.0, v.to_wheel):.2f} m of the frame are free; legs at the rear need {_shape.REAR + .20:.2f} m", ("pair", "body_length", "crane_at")
    if v.swing == "fixed" and v.legs in ("auto", "up") and v.pose != "work" and N.asked(v, "wheels_at"):
        w = kind(v)
        near = min(abs(x - (-w.ahead + leg)) for x in v.wheels_at for leg in (w.front, 0.0))
        if near < .50 + w.pad + .05:
            yield "Legs that do not swing up hang in the way of a wheel here", ("swing", "crane_at", "axles")


SAID = {"xs": 2, "s": 4, "t14": 4, "m": 5, "t25": 4, "l": 3, "t45": 1.5, "xl": 1, "t100": .3, "t150": .1}               # how often each is seen
TOOLS = (Option("hook", "Hook", 8), Option("grab", "Grab with five claws", 1), Option("fork", "Pallet fork", 2), Option("clamshell", "Clamshell", 2), Option("winch", "Rope winch", 1),
         Option("brick", "Brick clamp", 2), Option("timber", "Timber grab", .5), Option("pipe", "Pipe grab", .3), Option("auger", "Earth auger", .3), Option("basket", "Basket for people", .3), Option("magnet", "Magnet", .3))
CONTROL = (Option("remote", "Remote control", 6), Option("levers", "Levers beside it", 3), Option("seat", "High seat", 2), Option("stand", "High stand", 1), Option("cabin", "Cabin on the column", .3))
POSE = Field("pose", "Stands", (Option("folded", "Folded for the road", 9), Option("bed", "Lying over the bed", 2), Option("work", "At work", 0)))
LEGS = Field("legs", "Support legs", (Option("auto", "As it stands", 9), Option("up", "In, swung up", 0), Option("out", "Out, above the road", 0), Option("down", "Down on plates", 0)))
SWING = Field("swing", "Legs for the road", (Option("up", "Swing up", 6), Option("fixed", "Do not swing up", 2)))
PAIR = Field("pair", "Second pair of legs", (Option("none", "None", 8), Option("rear", "Under the rear end", 2), Option("front", "Before the bumper", 1)))
HOSES = Field("hoses", "Hoses", (Option("outside", "Along the booms", 3), Option("inside", "Inside the booms", 2)))
AT_WORK = (Number("turn", "At work: turned from the rear, + to the right (behind the cab up to 105°)", -180, 180, 5, "°"),
           Number("reach", "At work: reach", 2, 24, .5),
           Number("lift", "At work: hook above the road", 0, 18, .5))
FIELDS = (
    Field("size", "Size", tuple(Option(i, N.SIZES[i].label, SAID[i]) for i in N.ON_TRUCKS)),
    Number("extensions", "Extensions", 2, 8, 1),
    Number("by_hand", "Of these pulled out by hand", 0, 4, 1),
    Field("jib", "Jib", (Option("none", "None", 8), Option("jib", "A jib at the end", 1))),
    Field("tool", "On the boom", TOOLS),
    Field("control", "Worked from", CONTROL),
    HOSES, SWING, PAIR, POSE, LEGS, *AT_WORK,
)
MODULE = Crane("loader", "Loader crane", make, version=4, weight=1, fields=FIELDS, asks=("frame_z", "crane_at", "to_front", "to_rear", "to_wheel", "wheels_at"), ahead=ahead, wrong=wrong, room=room, mass=mass, high=high, gives=("legs",),
               width=lambda v: 2.5, axles=lambda v: N.of(v).axles, needs=(("-closed", "A loader crane needs an open bed"),))


def axis(v) -> float:
    """How far behind its front the axis stands about which it turns."""
    return _shape.Work(v).ahead


# for lifting plans: the app's own crane that lifts about as much (tonne-metres are in the names on both sides)
WORKING = {"xs": "KB-20", "s": "KB-20", "t14": "KB-20", "m": "KB-20", "t25": "KB-20", "l": "KB-50", "t45": "KB-50", "xl": "KB-100", "t100": "KB-100", "t150": "KB-200"}
