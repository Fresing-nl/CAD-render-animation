"""A plain steering wheel (task 1017a: it shows what turns). It stands where the room's driver holds it; its column ends in the dashboard, wherever that is.
"""
from __future__ import annotations

import math

import numpy as np

from ..cab_room import Inner
from ..kit import Model, tube
from ..parts import steering


def make(v):
    a = math.radians(v.lean)
    c, d = math.cos(a), -math.sin(a)                                   # along the column, away from the driver: forward and down
    x, top, under = v.dash
    turned = [q.moved(np.array([[c, 0, -d], [0, 1, 0], [d, 0, c]]), (0, 0, 0)) for q in steering(.225, v.near)]
    to = (x + .07, 0, max(under + .05, min(top - .10, d / c * (x + .07))))
    return Model(turned + [tube("STEERING COLUMN", "dark", [(.05 * c, 0, .05 * d), to], .036, v.pick(16, 8, 6))], steer=((0.0, 0.0, 0.0), (-c, 0.0, -d)))


MODULE = Inner("plain_wheel", "Plain steering wheel", make, slot="in_wheel", asks=("lean", "dash"), weight=.5)
