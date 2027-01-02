"""List triangle contacts on the replacement parts of every van, or the types on the command line.

Run in the environment with bpy. A contact can be a flange seated in its opening.
For each pair the first two names locate the joint for inspection. The last number
is the smallest overlap of the bounding boxes in metres, not penetration depth.
"""
from itertools import combinations
import sys

import bpy  # noqa: F401
import numpy as np
from mathutils.bvhtree import BVHTree

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, slots, van_frame as frame


def surfaces(pieces):
    for p in pieces:
        if len(p.T):
            yield p.name, p.V.min(0), p.V.max(0), BVHTree.FromPolygons(p.V.tolist(), p.T.tolist(), all_triangles=True)


def contacts(left, right):
    for p, x, y, a in left:
        for q, u, v, b in right:
            depth = np.minimum(y, v) - np.maximum(x, u)
            if depth.min() > 0 and a.overlap(b):
                yield p, q, round(float(depth.min()), 4)


def mounted(sp, slot, option):
    one = V.change(sp, **{slot: option})
    for p in frame.FRAME.layout(one).pieces():
        if p.kind == "part" and p.module.id.split("-")[0] == option:
            shape = modular.model_of(p, "close", False, frame.BUDGET)
            yield from modular.placed(shape, p).parts


def survey(kind):
    sp = V.new("van", design="van_" + kind)
    models = {}
    for field in V.fields(sp):
        if field.id not in slots.SLOTS:
            continue
        for o in field.options:
            if o.id not in (slots.NONE, slots.STANDARD) and not V.why_not(sp, field.id, o.id):
                models[field.id, o.id] = list(surfaces(mounted(sp, field.id, o.id)))
    tested = blocked = 0
    for (s, i), (t, j) in combinations(models, 2):
        if s == t:
            continue
        try:
            two = V.change(sp, **{s: i, t: j})
        except ValueError as exc:
            if not V.why_not(V.change(sp, **{s: i}), t, j):
                raise
            print("excluded", kind, i, j, exc)
            blocked += 1
            continue
        if two.get(s) != i or two.get(t) != j:
            blocked += 1
            continue
        tested += 1
        found = list(contacts(models[s, i], models[t, j]))
        if found:
            print("contact", kind, i, j, len(found), sorted(found, key=lambda x: -x[2])[:2])
    print("tested", kind, tested, blocked)


if __name__ == "__main__":
    for van in frame.modules("van"):
        if not sys.argv[1:] or van.id in sys.argv[1:]:
            survey(van.id)
