"""The old lattice bridge with sloping ends: uprights pressed, slopes pulled."""

import numpy as np

from .. import rail_bridge_truss as T
from ..rail_work_row import Kind

KIND = Kind("truss", "Steel lattice bridge", "The train drives through two riveted frames of uprights and slopes with ties over it: for one long span.", "bridge",
            (("green", "Green"), ("grey", "Grey"), ("blue", "Blue-grey"), ("red", "Dark red"), ("rust", "Bare, rusty")), 60.0, "Between piers", (24.0, 110.0), least=24.0,
            decks=("timber", "ballast"), years=(1880, 1950), countries=("us", "nl"), for_what=("water",), posts="roof")
WIDER, SET = T.WIDER, T.SET
beside, carrying = T.beside, T.carrying


def beam(s, span):
    return T.BEAM


def plan(s, long):
    h = float(np.clip(long / 7.5, 8.4, 13.0))
    n = T.panels(long, h)
    high = np.full(n + 1, h)
    high[[0, -1]] = 0.0
    return T.Plan(n, high)


def hangers(s, at):
    return [q for a, b in T.ends_of(s, at) for q in T.hangers(s, a, b, plan(s, b - a))]


def build(m, s, at, under, ground):
    for a, b in T.ends_of(s, at):
        T.frames(m, s, a, b, plan(s, b - a))


