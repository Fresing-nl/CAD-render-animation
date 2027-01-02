"""What every kind of crane on a truck or a van shares (task 0897a): how it is made, how much room it takes, what it weighs, how high it is, which of its own
choices do not go together. ``kind`` = the class that draws it (``_shape.Work`` or one of its own)."""
from __future__ import annotations

import functools

from . import _numbers as N
from . import _shape
from .. import kit
from ..truck_frame import BUDGET, Field, Number, Option


def make(v, kind=_shape.Work):
    if v.pose == "moving":
        from . import moving
        return moving.still(v)
    m = kind(v).make()
    for lean in (1, 2) if v.close else ():
        if kit.triangles(m.parts) <= BUDGET["crane"][0]:
            break
        m = kind(v, lean).make()
    return m


def room(v, kind=_shape.Work) -> float:
    """What it stands on, folded or at work; a jib, a winch or hose reels hang beside the boom, a seat before the column."""
    return round(max(N.of(v).room, _shape.deep(v, kind)), 2)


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
    return _shape.BEFORE if N.asked(v, "pair") == "front" else 0.0


def hangs(v) -> tuple:
    """Legs under the rear end take a piece of the frame's sides."""
    if N.asked(v, "pair") != "rear" or N.asked(v, "to_rear") is None:
        return ()
    x, half = v.to_rear + _shape.REAR, .10 * min(1.0, .55 + .45 * N.of(v).s) + .10
    return ((x + half, x - half),)


def too_long(v, kind=_shape.Work):
    """A crane at the rear that lies forward over the bed: does it end before the cab?"""
    free = N.asked(v, "to_board")
    if v.pose != "bed" or v.crane_at != "rear" or free is None:
        return
    w = kind(v)
    far = w.p.tip[0] + w.ahead + (.45 * N.tool_scale(w.S) if N.asked(v, "tool") in N.TURNED else .15)
    if far > free + 1e-6:
        yield f"Lying over the bed this crane reaches {far:.2f} m forward, up to the front wall there are {max(0.0, free):.2f} m: fold it for the road", ("pose", "size", "body_length", "crane_at")


def wrong(v, kind=_shape.Work):
    """What of its own does not go together on this truck."""
    if v.pose == "moving" and v.size in N.STIFF:
        from ..modular import Values
        v = Values(v._module, {**v._got, "pose": "bed"}, v.level, v.split)
    yield from too_long(v, kind)
    if _shape.too_wide(v, kind):
        yield f"With a {({'seat': 'high seat', 'stand': 'high stand'}).get(v.control, v.control)} on it this crane is wider than the truck when it lies over the bed: fold it for the road", ("pose", "control", "crane_at", "jib")
    if N.asked(v, "pair") == "rear" and v.crane_at == "rear":
        yield "The crane stands at the rear itself: a second pair of legs goes before the bumper", ("pair", "crane_at")
    elif N.asked(v, "pair") == "rear" and N.asked(v, "to_wheel", 9.0) < _shape.REAR + .20:
        yield f"Behind the last wheels {max(0.0, N.asked(v, 'to_wheel')):.2f} m of the frame are free; legs at the rear need {_shape.REAR + .20:.2f} m", ("pair", "body_length", "crane_at")
    hang = v.legs == "up" if v.pose == "work" else N.asked(v, "swing") == "fixed" and v.legs in ("auto", "up")
    if hang and N.asked(v, "swing") and N.asked(v, "wheels_at"):
        w = kind(v)
        near = min(abs(x - (-w.ahead + leg)) for x in N.asked(v, "wheels_at") for leg in (w.front, 0.0))
        if near < .80 + w.pad:    # the tyre, arch and mud flap
            yield ("Pushed in at work, the legs" if v.pose == "work" else "Legs that do not swing up") + " hang in the way of a wheel here", ("legs", "swing", "crane_at", "axles")


TOOLS = (Option("hook", "Hook", 8), Option("grab", "Grab with five claws", 1), Option("fork", "Pallet fork", 2), Option("clamshell", "Clamshell", 2), Option("winch", "Rope winch", 1),
         Option("brick", "Brick clamp", 2), Option("timber", "Timber grab", .5), Option("pipe", "Pipe grab", .3), Option("auger", "Earth auger", .3), Option("basket", "Basket for people", .3), Option("magnet", "Magnet", .3))
CONTROL = (Option("remote", "Remote control", 6), Option("levers", "Levers beside it", 3), Option("seat", "High seat", 2), Option("stand", "High stand", 1), Option("cabin", "Cabin on the column", .3))
STATIC_POSE = Field("pose", "Stands", (Option("folded", "Folded for the road", 9), Option("bed", "Lying over the bed", 2), Option("work", "At work", 0)))
POSE = Field("pose", "Stands", (*STATIC_POSE.options, Option("moving", "Ready to lift something", 0)))
LEGS = Field("legs", "Support legs", (Option("auto", "As it stands", 9), Option("up", "In, swung up", 0), Option("out", "Out, above the road", 0), Option("down", "Down on plates", 0)))
SWING = Field("swing", "Legs for the road", (Option("up", "Swing up", 6), Option("fixed", "Do not swing up", 2)))
PAIR = Field("pair", "Second pair of legs", (Option("none", "None", 8), Option("rear", "Under the rear end", 2), Option("front", "Before the bumper", 1)))
HOSES = Field("hoses", "Hoses", (Option("outside", "Along the booms", 3), Option("inside", "Inside the booms", 2)))
AT_WORK = (Number("turn", "At work: turned from the rear, + to the right (behind the cab up to 105°)", -180, 180, 5, "°"),
           Number("reach", "At work: reach", 2, 24, .5),
           Number("lift", "At work: hook above the road", 0, 18, .5))


def shared(kind=_shape.Work) -> dict:
    """What a crane module says about itself, for the class that draws it."""
    return dict(make=lambda v: make(v, kind), room=lambda v: room(v, kind), mass=mass, high=high, ahead=ahead, hangs=hangs, wrong=lambda v: wrong(v, kind), gives=("legs",), width=lambda v: 2.5,
                axles=lambda v: N.of(v).axles, asks=("frame_z", "crane_at", "to_front", "to_rear", "to_wheel", "wheels_at", "to_board", "bed_floor"))
