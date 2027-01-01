"""How the loads of ``goods.py``, ``long_goods.py`` and ``heavy_goods.py`` fit themselves to a bed (task 0884k)."""
from __future__ import annotations

import math

from ..spec import Field, Number, Option                                               # noqa: F401

FILL = Field("fill", "How much", (Option("full", "Full", 5), Option("half", "About half", 2), Option("few", "A few", 1)))
ASKS = ("load_long", "load_wide", "load_high", "load_tonnes")
NEEDS = (("floor", "It needs a bed to stand on"), ("open", "It needs an open bed"))
GAP = .02
STAKES = .25                            # between a row of stakes at each side a bed is this much narrower


def share(v) -> float:
    return {"full": 1.0, "half": .5, "few": .22}[v.fill]


def room(v) -> tuple:
    """(long, wide, high, tonnes) free; a load looked at by itself lies on a bed of 13.6 m."""
    return (v.load_long, v.load_wide, v.load_high, v.load_tonnes) if v.load_long > 0 else (13.5, 2.55, 2.7, 25.0)


def fit(free, one, gap=GAP) -> int:
    return max(0, math.floor((free + gap + 1e-6) / (one + gap)))


def how_many(v, most, each) -> int:
    """So many of ``most`` pieces of ``each`` tonnes: what the trailer can carry, and of that what was asked for; at least one."""
    can = min(most, math.floor(room(v)[3] / each + 1e-6))
    return max(1, round(can * share(v)))


def centres(n, one, gap=GAP) -> list:
    """The middles of n things side by side, round 0."""
    return [(k - (n - 1) / 2) * (one + gap) for k in range(n)]
