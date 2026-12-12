"""Units in message texts (task 0536h) – no Blender.

``like(metres, "size", 0)`` is ``units.show`` with the decimals an older text had *while the user's unit is the Metric
standard for that kind and he has not set decimals of his own*: a message that said "12 mm" still says "12 mm" in Metric,
and says "0.5 in" (the unit's own decimals) in Imperial. Values are SI (metres, radians) unless ``stored=`` says another
unit; ``deg`` takes degrees.
"""

from __future__ import annotations

import math

from . import units


def like(value, kind: str, decimals: int | None = None, *, choice=None, **kw) -> str:
    ch = choice if choice is not None else units.current()
    if decimals is not None and "unit" not in kw and kind not in ch.preset.decimals \
            and ch.unit(kind).key == units.METRIC_UNITS[kind]:
        kw["decimals"] = decimals
    return units.show(value, kind, choice=ch, **kw)


def mm(metres, decimals: int = 0, **kw) -> str:
    """A length that was written "… mm" (a size, offset or gap)."""
    return like(metres, "size", decimals, **kw)


def m(metres, decimals: int = 1, **kw) -> str:
    """A length that was written "… m" (a distance, a person's height, a path)."""
    return like(metres, "distance", decimals, **kw)


def deg(degrees, decimals: int = 0, **kw) -> str:
    """An angle that was written "…°"."""
    return like(math.radians(degrees), "angle", decimals, **kw)


def old(value, kind: str, unit: str, decimals: int | None = None, *, choice=None, **kw) -> str:
    """A value whose text was written in ``unit`` (a key of ``kind`` that is not its Metric standard – a cable's line
    speed in m/min; task 0536f): in that unit with the old decimals while the user is on the Metric
    standard for the kind and has set no decimals of his own, in his own unit otherwise. ``value`` SI."""
    ch = choice if choice is not None else units.current()
    if kind not in ch.preset.decimals and ch.unit(kind).key == units.METRIC_UNITS[kind]:
        return units.show(value, kind, unit=unit, decimals=decimals, choice=ch, **kw)
    return units.show(value, kind, choice=ch, **kw)
