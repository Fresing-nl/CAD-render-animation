"""Loader cranes that stand folded, over the bed or at work (task 0883j): five sizes, 2 to 8 extensions, a jib, what hangs on the boom, how it is
worked, its support legs. The numbers: ``_numbers.py``; the shape: ``_shape.py``, ``_tools.py``. For lifting plans it is swapped for the app's own crane
with joints and a load chart: ``blender/vehicle_crane.py``."""
from __future__ import annotations

import functools

from . import _numbers as N
from . import _shape
from .. import kit
from ..truck_frame import BUDGET, Crane, Field, Number, Option


def make(v):
    if v.pose == "moving":                                              # task 0897b: its arm and its legs are objects of their own
        from . import moving
        return moving.still(v)
    m = _shape.Work(v).make()
    for lean in (1, 2) if v.close else ():
        if kit.triangles(m.parts) <= BUDGET["crane"][0]:
            break
        m = _shape.Work(v, lean).make()
    return m


def room(v) -> float:
    """What it stands on, folded or at work; a jib, a winch or hose reels hang beside the boom, a seat before the column."""
    return round(max(N.of(v).room, _shape.deep(v)), 2)


def mass(v) -> float:
    S = N.of(v)
    return round(S.tonnes * (1 + .055 * (N.count(v) - S.usual) + (.20 if v.jib == "jib" else 0)) + {"hook": 0, "winch": .11, "grab": .38, "clamshell": .32, "fork": .30}[v.tool] * N.tool_scale(S) + (.16 if v.control == "seat" else 0), 3)


@functools.lru_cache(256)
def _high(size, seat, pose):
    S = N.SIZES[size]
    return max(S.high, _shape.seat_top(S) if seat else 0.0, S.high + .22 + .25 * S.s if pose == "bed" else 0.0)


def high(v) -> float:
    """On the road. At work it stands still, and no limit counts."""
    return round(_high(v.size, v.control == "seat", v.pose), 3)


FIELDS = (
    Field("size", "Size", tuple(Option(i, s.label, w) for (i, s), w in zip(N.SIZES.items(), (2, 4, 5, 3, 1)))),
    Number("extensions", "Extensions", 2, 8, 1),
    Field("jib", "Jib", (Option("none", "None", 8), Option("jib", "A jib at the end", 1))),
    Field("tool", "On the boom", (Option("hook", "Hook", 8), Option("grab", "Grab with five claws", 1), Option("fork", "Pallet fork", 2), Option("clamshell", "Clamshell", 2), Option("winch", "Rope winch", 1))),
    Field("control", "Worked from", (Option("remote", "Remote control", 6), Option("levers", "Levers beside it", 3), Option("seat", "High seat", 2))),
    Field("pose", "Stands", (Option("folded", "Folded for the road", 9), Option("bed", "Lying over the bed", 2), Option("work", "At work", 0), Option("moving", "Folded, ready to lift something", 0))),
    Field("legs", "Support legs", (Option("auto", "As it stands", 9), Option("up", "In, swung up", 0), Option("out", "Out, above the road", 0), Option("down", "Down on plates", 0))),
    Number("turn", "At work: turned from the rear, + to the right (behind the cab up to 105°)", -180, 180, 5, "°"),
    Number("reach", "At work: reach", 2, 24, .5),
    Number("lift", "At work: hook above the road", 0, 18, .5),
)
MODULE = Crane("loader", "Loader crane", make, version=3, weight=1, fields=FIELDS, asks=("frame_z", "crane_at"), room=room, mass=mass, high=high,
               width=lambda v: 2.5, axles=lambda v: N.of(v).axles, needs=(("-closed", "A loader crane needs an open bed"),))


def axis(v) -> float:
    """How far behind its front the axis stands about which it turns."""
    return _shape.Work(v).ahead


# for lifting plans: the app's own crane that lifts about as much (tonne-metres are in the names on both sides)
WORKING = {"xs": "KB-20", "s": "KB-20", "m": "KB-20", "l": "KB-50", "xl": "KB-100"}
