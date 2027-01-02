"""100 m tiles for 1018 buildings. Only the index is needed to rule a tile out (1050b).

Each address retains its complete building, including the seed that drives the
materials. The four drawings are all made from that same plan.
"""
from __future__ import annotations

import base64
import collections
from dataclasses import replace
import json
import math
import zlib

import numpy as np

from . import building as B

SIZE = 100


def tile(x, y):
    return f"{math.floor(x / SIZE)},{math.floor(y / SIZE)}"


def bounds(b):
    """World box, including upper floors, the front garden and room for trim."""
    points = [pt for p in b.parts for pt in p.outline]
    xs, ys = zip(*points)
    front = min(ys) - float(b.plot.get("front") or 0)
    corners = B.to_world(b, [(x, y) for x in (min(xs), max(xs)) for y in (front, max(ys))])
    xs, ys = zip(*corners)
    margin = max(3., *(max(p.roof.overhang, p.roof.verge) for p in b.parts))
    return (min(xs)-margin, min(ys)-margin, b.level-1.,
            max(xs)+margin, max(ys)+margin, b.level+B.top(b)+4.)


def encode(items):
    data = json.dumps(items, separators=(",", ":"), allow_nan=False).encode()
    return base64.b64encode(zlib.compress(data, 1)).decode("ascii")


def decode(text):
    return json.loads(zlib.decompress(base64.b64decode(text)))


def split(buildings):
    """A small tile index and independently readable plans. No Blender objects."""
    tiles = collections.defaultdict(list)
    templates = {}
    for i, b in enumerate(buildings):
        # A seed is a lookup hint only. Check the entire local building before
        # reusing its roof calculation and packed walls, even for generated rows.
        number = b.made.get("number")
        if isinstance(number, int) and not (b.edits or b.things):
            local = replace(b, at=[0., 0.])
            cached = templates.get(number)
            if cached is None or cached[0] != local:
                cached = local, bounds(local), B.to_data(local)
                templates[number] = cached
            _, box, plan = cached
            x, y = b.at
            box = (box[0]+x, box[1]+y, box[2], box[3]+x, box[4]+y, box[5])
            if x or y:
                plan = dict(plan, at=[B._r(x), B._r(y)])
        else:
            box, plan = bounds(b), B.to_data(b)
        tiles[tile(*b.at)].append((i, box, plan))
    index = {}
    plans = {}
    for key, items in tiles.items():
        boxes = np.array([box for _, box, _ in items])
        index[key] = [*boxes[:, :3].min(axis=0), *boxes[:, 3:].max(axis=0)]
        plans[key] = encode(items)
    return index, plans


def planes(matrix):
    """Inward world planes from Blender's world-to-clip matrix, including lens shift."""
    m = np.asarray(matrix, dtype=float)
    return np.vstack((m[3]+m[:3], m[3]-m[:3]))


def distances(boxes, views):
    """Nearest visible distance per box over all frames, infinity if always outside.

    For each plane test the corner furthest inside. This can admit a few
    extra houses at corners but never drops a house crossing a frame edge.
    None for the planes means a panoramic camera. No camera means show all
    at block level until Build has one.
    """
    boxes = np.asarray(boxes, dtype=float).reshape(-1, 6)
    if not views:
        return np.full(len(boxes), 1.e9)
    lo, hi = boxes[:, :3], boxes[:, 3:]
    centre, radius = (lo+hi)*.5, (hi-lo)*.5
    best = np.full(len(boxes), np.inf)
    for eye, clip in views:
        if clip is None:
            inside = slice(None)
        else:
            normals = clip[:, :3].T
            sides = centre @ normals + radius @ np.abs(normals) + clip[:, 3]
            inside = np.all(sides >= -1.e-6, axis=1)
        gap = np.maximum(0., np.abs(centre[inside]-eye)-radius[inside])
        best[inside] = np.minimum(best[inside], np.einsum("ij,ij->i", gap, gap))
    return np.sqrt(best)


def visible(index, plans, views):
    """Read only intersecting tiles. Yield address, source, distance for each visible house."""
    items = []
    for key, d in zip(index, distances(list(index.values()), views)):
        if math.isfinite(d):
            items.extend(decode(plans[key]))
    if items:
        for (i, _, plan), d in zip(items, distances([it[1] for it in items], views)):
            if math.isfinite(d):
                yield i, plan, d
