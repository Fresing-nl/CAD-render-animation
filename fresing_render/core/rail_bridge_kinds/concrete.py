"""A smooth concrete box on slim piers: the usual bridge of the last fifty years."""

import numpy as np

from .. import rail_bridge_shapes as B
from ..rail_work_row import Kind

KIND = Kind("concrete", "Concrete box bridge", "One smooth concrete box on slim piers, with walkways and railings. Most new lines are built with it.", "bridge",
            (("weathered", "Weathered concrete"), ("new", "New concrete")), 24.0, "Between piers", (8.0, 70.0), years=(1960, 9999), countries=("nl", "fr", "jp", "de"),
            for_what=("dip", "water", "road"))
PIER, WHOLE = "round", True


def beam(s, span):
    return min(max(1.0, span / 16.0), 4.4)


def carrying(s, u):
    a, b = B.soles(s, u)
    return np.stack([a - 0.55, b + 0.55], 1)


def build(m, s, at, under, ground):
    B.box_deck(m, s, at, under)
