"""Each diagonal reaches over two bays of this tall riveted river bridge."""

import numpy as np

from .. import rail_bridge_truss as T
from ..rail_work_row import Kind
from .truss import KIND as BASE
from .truss import SET, WIDER, beam, beside, carrying  # noqa: F401

KIND = Kind("whipple", "Whipple bridge", "Each diagonal reaches over two bays of this tall riveted river bridge.", "bridge",
            BASE.looks, 72., "Between piers", (40., 110.), least=40.,
            decks=("ballast", "timber"), years=(1870, 1930), countries=('nl', 'se'), for_what=("water",), posts="roof")


def plan(long):
    h = float(np.clip(long / 7., 8.6, 14.))
    n = max(8, T.panels(long, h))
    high = np.full(n + 1, h)
    high[[0, -1]] = 0.
    high[1:-1] += 2.5 * (1 - np.linspace(-1., 1., n-1)**2)
    return T.Plan(n, high, "whipple", riveted=True)


def hangers(s, at):
    return [q for a, b in T.ends_of(s, at) for q in T.hangers(s, a, b, plan(b - a))]


def build(m, s, at, under, ground):
    for a, b in T.ends_of(s, at):
        T.frames(m, s, a, b, plan(b - a))
