"""Two high plate girders with the track sunk between them: where there is little height under the rails."""

import numpy as np

from .. import rail_bridge_shapes as B
from ..rail_work_row import Kind

KIND = Kind("half_through", "Track between two girders", "Two high steel walls carry the track low between them. It needs little height over a street, so towns are full of it.", "bridge",
            (("green", "Green"), ("grey", "Grey"), ("blue", "Blue-grey"), ("red", "Dark red"), ("rust", "Bare, rusty")), 22.0, "Between piers", (10.0, 42.0),
            decks=("ballast", "timber"), years=(1890, 9999), countries=("uk", "nl", "de"), for_what=("road", "track"), posts="past")
WIDER = 0.62
FLOOR = 0.52
UPRIGHT = True                    # its ends are high walls: it stands where there is no room for slopes


def beam(s, span):
    return FLOOR


def high(s, span):
    return float(np.clip(span / 9.5, 1.5, 3.4)) + 0.25


def beside(s):
    return max(s.foot + 0.20, 2.60)


def carrying(s, u):
    l, r = s.edges(u)
    return np.stack([l + beside(s) + 0.26, r - beside(s) - 0.26], 1)


def build(m, s, at, under, ground):
    h = high(s, s.opening)
    for a, b in zip(at, at[1:]):
        a, b = B._ends(s, a, b)
        x = np.linspace(0.0, 1.0, 2)
        B.walled(m, s, a, b, beside(s) + 0.26, FLOOR, under, x, np.full(2, h), corner=0.55 * h)
