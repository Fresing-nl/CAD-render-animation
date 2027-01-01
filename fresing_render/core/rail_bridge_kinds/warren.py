"""The welded lattice bridge of today: smooth boxes, slopes that go up and down in turn."""

import numpy as np

from .. import rail_bridge_truss as T
from ..rail_work_row import Kind

KIND = Kind("warren", "Welded lattice bridge", "Smooth steel boxes that go up and down like a row of W's, with few parts: the long steel bridge of newer lines.", "bridge",
            (("green", "Green"), ("grey", "Grey"), ("blue", "Blue-grey"), ("red", "Dark red"), ("rust", "Bare, rusty")), 60.0, "Between piers", (34.0, 120.0),
            decks=("ballast", "timber"), years=(1930, 9999), countries=("nl", "jp", "de"), for_what=("water",), posts="roof")
WIDER, SET = T.WIDER, T.SET
beside, carrying = T.beside, T.carrying


def beam(s, span):
    return T.BEAM


def plan(s, long):
    h = float(np.clip(long / 8.0, 8.4, 14.0))
    n = T.panels(long, 1.25 * h, 11.0)
    high = np.full(n + 1, h)
    high[[0, -1]] = 0.0
    return T.Plan(n, high, "warren", riveted=False)


def hangers(s, at):
    return [q for a, b in T.ends_of(s, at) for q in T.hangers(s, a, b, plan(s, b - a))]


def build(m, s, at, under, ground):
    for a, b in T.ends_of(s, at):
        T.frames(m, s, a, b, plan(s, b - a))
