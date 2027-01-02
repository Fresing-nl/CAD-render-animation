"""Five straight lengths form the polygonal top of this American through bridge."""

import numpy as np

from .. import rail_bridge_truss as T
from ..rail_work_row import Kind
from .truss import KIND as BASE
from .truss import SET, WIDER, beam, beside, carrying  # noqa: F401

KIND = Kind("camel", "Camelback bridge", "Five straight lengths form the polygonal top of this American through bridge.", "bridge",
            BASE.looks, 72., "Between piers", (40., 110.), least=40.,
            decks=("ballast", "timber"), years=(1880, 1950), countries=('us',), for_what=("water",), posts="roof")


def plan(long):
    h = float(np.clip(long / 7., 8.6, 14.))
    n = max(8, T.panels(long, h))
    high = np.full(n + 1, h)
    high = np.interp(np.arange(n+1), [0, 1, n//2-1, n//2+1, n-1, n], [0., h, h*1.36, h*1.36, h, 0.])
    return T.Plan(n, high, "pratt", riveted=True)


def hangers(s, at):
    return [q for a, b in T.ends_of(s, at) for q in T.hangers(s, a, b, plan(b - a))]


def build(m, s, at, under, ground):
    for a, b in T.ends_of(s, at):
        T.frames(m, s, a, b, plan(b - a))
