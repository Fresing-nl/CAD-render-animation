"""A riveted lattice bridge whose upper edge is bent like a bow."""

import numpy as np

from .. import rail_bridge_truss as T
from ..rail_work_row import Kind

KIND = Kind("bow", "Lattice bridge with a bent top", "Riveted frames that rise to the middle like a bow: the great river bridges of a hundred years ago.", "bridge",
            (("green", "Green"), ("grey", "Grey"), ("blue", "Blue-grey"), ("red", "Dark red"), ("rust", "Bare, rusty")), 72.0, "Between piers", (45.0, 140.0),
            decks=("timber", "ballast"), years=(1860, 1930), countries=("uk", "de", "nl"), for_what=("water",), posts="roof")
WIDER, SET = T.WIDER, T.SET
beside, carrying = T.beside, T.carrying


def beam(s, span):
    return T.BEAM


def plan(s, long):
    top = float(np.clip(long / 6.2, 11.0, 19.0))
    n = T.panels(long, 0.62 * top, 8.0)
    x = np.linspace(-1.0, 1.0, n + 1)
    low = 8.4
    e = 1.0 - 2.0 / n
    high = low + (top - low) * (1.0 - (x / e) ** 2)
    high[[0, -1]] = 0.0
    return T.Plan(n, high)


def hangers(s, at):
    return [q for a, b in T.ends_of(s, at) for q in T.hangers(s, a, b, plan(s, b - a))]


def build(m, s, at, under, ground):
    for a, b in T.ends_of(s, at):
        T.frames(m, s, a, b, plan(s, b - a))
