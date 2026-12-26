"""A seat that stands lower where the roof is low (task 0887a)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..parts import seat

HIGH = 1.36                                                      # the head rest above the floor, as in a truck


def seats(xs, ys, floor, high, near=True) -> list:
    """Seats in rows: their middles at x and y, on the floor, no higher than ``high`` above it."""
    d = max(0.0, HIGH - high)
    out = []
    for p in seat(w=.42, near=False):
        V = p.V - [0, 0, d]
        V[:, 2] = np.maximum(V[:, 2], 0)
        out.append(replace(p, V=V, mat="cloth" if p.mat == "seat" else p.mat))
    return [p.moved(t=(x, y, floor + .02)) for x in xs for y in ys for p in out]
