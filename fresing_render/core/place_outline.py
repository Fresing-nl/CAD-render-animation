"""The applied selection. A blank choice keeps the original tiled rectangle."""
from __future__ import annotations

import math
from contextvars import ContextVar
from dataclasses import replace

import numpy as np

from . import place_shape

# A Make callback may read a cached map, a Dutch coast or an in-memory example.
# Bind the selection only around that callback, including on an AI trial.
selection = ContextVar("place_outline", default=None)


def read(text):
    if text:
        shape = place_shape.from_json(text)
        if shape.kind != "SQUARE":
            return shape
    return None


def ring(shape):
    """The cut in metres. Below 5 mm chord error even on the largest circle."""
    if shape.kind != "CIRCLE":
        return np.asarray(shape.points)
    n = 4 * math.ceil(math.pi / (4 * math.acos(1 - .005 / shape.radius)))
    a = np.arange(n) * (2 * math.pi / n)
    return shape.radius * np.column_stack((np.cos(a), np.sin(a)))


def middle(r):
    """Area centroid of the outer footprint. Extra points on one wall don't move it."""
    q = np.roll(r, -1, axis=0)
    w = r[:, 0]*q[:, 1] - r[:, 1]*q[:, 0]
    return (w @ (r+q)) / (3*w.sum()) if abs(w.sum()) > 1e-8 else r.mean(axis=0)


def lines(shape, thing, points):
    """Retain the map node numbers at junctions. A cut has no map node."""
    tagged = np.column_stack((points, np.arange(len(points))))
    for part in shape.cut_line(tagged):
        a = np.asarray(part)
        nodes = tuple(thing.nodes[round(i)] if abs(i-round(i)) < 1e-8 and round(i) < len(thing.nodes)
                      else None for i in a[:, 2])
        yield replace(thing, nodes=nodes), a[:, :2]


def keep_at(shape, rows, at):
    if not rows:
        return []
    xy = np.asarray([at(row)[:2] for row in rows])
    return [row for row, keep in zip(rows, shape.inside(*xy.T)) if keep]
