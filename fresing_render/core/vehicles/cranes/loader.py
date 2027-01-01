"""Loader cranes that stand folded, over the bed or at work (tasks 0883j, 0897a): ten sizes from 6 to 150 tm, 2 to 8 extensions, a jib, what hangs on the boom,
how it is worked, its hoses, its support legs. The numbers: ``_numbers.py``; the shape: ``_shape.py``, ``_tools.py``. For lifting plans it is swapped for the app's own crane
with joints and a load chart: ``blender/vehicle_crane.py``."""
from __future__ import annotations

from . import _numbers as N
from . import _shape
from ._kit import AT_WORK, CONTROL, HOSES, LEGS, PAIR, POSE, SWING, TOOLS, high, mass, room, shared        # noqa: F401 - (tests and the lifting side ask here)
from ..truck_frame import Crane, Field, Number, Option

SAID = {"xs": 2, "s": 4, "t14": 4, "m": 5, "t25": 4, "l": 3, "t45": 1.5, "xl": 1, "t100": .3, "t150": .1}               # how often each is seen
FIELDS = (
    Field("size", "Size", tuple(Option(i, N.SIZES[i].label, SAID[i]) for i in N.ON_TRUCKS)),
    Number("extensions", "Extensions", 2, 8, 1),
    Number("by_hand", "Of these pulled out by hand", 0, 4, 1),
    Field("jib", "Jib", (Option("none", "None", 8), Option("jib", "A jib at the end", 1))),
    Field("tool", "On the boom", TOOLS),
    Field("control", "Worked from", CONTROL),
    HOSES, SWING, PAIR, POSE, LEGS, *AT_WORK,
)
_ALL = shared()
MODULE = Crane("loader", "Loader crane", _ALL.pop("make"), version=4, weight=1, fields=FIELDS, needs=(("-closed", "A loader crane needs an open bed"),), **_ALL)


def axis(v) -> float:
    """How far behind its front the axis stands about which it turns."""
    return _shape.Work(v).ahead


# for lifting plans: the app's own crane that lifts about as much (tonne-metres are in the names on both sides)
WORKING = {"xs": "KB-20", "s": "KB-20", "t14": "KB-20", "m": "KB-20", "t25": "KB-20", "l": "KB-50", "t45": "KB-50", "xl": "KB-100", "t100": "KB-100", "t150": "KB-200"}
