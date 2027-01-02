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


def lines(shape, thing, points, profiles=None):
    """Retain the map node numbers at junctions. A cut has no map node."""
    tagged = np.column_stack((points, np.arange(len(points))))
    profile = profiles.get(thing.id) if profiles else None
    for index, part in enumerate(shape.cut_line(tagged)):
        a = np.asarray(part)
        nodes = tuple(thing.nodes[round(i)] if abs(i-round(i)) < 1e-8 and round(i) < len(thing.nodes)
                      else None for i in a[:, 2])
        key = thing.id
        if profile and (a[0,2] > 0 or a[-1,2] < len(points)-1):
            # Measured railway geometry and cant use metres along the
            # original line. Each retained run needs its own interval.
            key = f"{key}/edge{index}"
            _, metres = profile.points()
            lo, hi = np.interp(a[[0,-1],2], np.arange(len(points)), metres)
            if hi-lo <= 1e-6:
                continue
            profiles[key] = profile.cut(lo, hi)
        yield replace(thing, id=key, nodes=nodes), a[:, :2]


def keep_at(shape, rows, at):
    if not rows:
        return []
    xy = np.asarray([at(row)[:2] for row in rows])
    return [row for row, keep in zip(rows, shape.inside(*xy.T)) if keep]


class Brush:
    """Snapshot changed ground layers on the main thread. Copy only the
    overlap, in metres, so a change of tile count doesn't move a stroke."""

    def __init__(self, t, before, now, earlier=()):
        from copy import deepcopy
        self.kinds = set(earlier) | {k for k in ("ground", "paint", "plants") if before.get(k) != now.get(k)}
        self.origin, self.step, self.shape = t.origin, t.step, t.shape
        self.outline = t.outline
        if "ground" in self.kinds:
            self.base = t.base.copy()
        if "paint" in self.kinds:
            self.paint, self.slots = t.paint.copy(), deepcopy(t.slots)
        if "plants" in self.kinds:
            self.channels = {k: a.copy() for k,a in t.channels.items()}

    def apply(self, t):
        if not self.kinds:
            return
        if "paint" in self.kinds:
            t.slots = self.slots
        for tile in t.tile_ids():
            win = t.tile_window(*tile)
            x, y = t.grid(win)
            i = np.rint((x - self.origin[0]) / self.step).astype(int)
            j = np.rint((y - self.origin[1]) / self.step).astype(int)
            mask = (i >= 0) & (j >= 0) & (i < self.shape[1]) & (j < self.shape[0])
            mask &= t.inside(x, y)
            if self.outline:
                mask &= self.outline.inside(x, y)
            if not mask.any():
                continue
            src = j[mask], i[mask]
            if "ground" in self.kinds:
                t.base[win][mask] = self.base[src]
            if "paint" in self.kinds:
                t.paint[(slice(None), *win)][:, mask] = self.paint[(slice(None), *src)]
            if "plants" in self.kinds:
                for key, a in self.channels.items():
                    t.channel(key)[win][mask] = a[src]
        t.refresh_all()
