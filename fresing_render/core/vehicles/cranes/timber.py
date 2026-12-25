"""Timber cranes (task 0897a): folded in a Z behind the cab or at the rear, the driver on a high seat, a grab for logs. The same knuckle crane as ``loader.py`` with a taller
column, two or three extensions and its hoses inside the booms. Sizes from two makers' sheets: ``tasks/0883/REF-cranes.md``."""
from __future__ import annotations

from . import _numbers as N
from ._kit import AT_WORK, HOSES, LEGS, POSE, SWING, TOOLS, shared
from ..truck_frame import Crane, Field, Number, Option

FIELDS = (
    Field("size", "Size", tuple(Option(i, S.label, 1) for i, S in N.TIMBER.items())),
    Number("extensions", "Extensions", 1, 3, 1),
    Field("tool", "On the boom", tuple(o for i in ("timber", "clamshell", "grab", "hook", "magnet") for o in TOOLS if o.id == i)),
    Field("control", "Worked from", (Option("seat", "High seat", 5), Option("cabin", "Cabin on the column", 2), Option("stand", "High stand", 1), Option("remote", "Remote control", 2))),
    Field("hoses", "Hoses", HOSES.options[::-1]), SWING, POSE, LEGS, *AT_WORK,
)
_ALL = shared()
MODULE = Crane("timber", "Timber crane", _ALL.pop("make"), weight=.6, fields=FIELDS, needs=(("-closed", "A timber crane needs an open bed"),), **{**_ALL, "places": ("behind_cab", "rear")})
