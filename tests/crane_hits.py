"""Which pieces of a moving truck crane pass through each other (task 0897b): the drawn triangles of every body against those of the others, at the poses
of a motion. A joint's own neighbours touch by design (``JOINTED``)."""
from __future__ import annotations

import numpy as np
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles.cranes import moving as M

JOINTED = {("column", "main"), ("column", "lift_barrel"), ("lift_barrel", "lift_rod"), ("lift_rod", "main"), ("main", "link"), ("main", "outer"), ("main", "fold_barrel"),
           ("fold_barrel", "fold_rod"), ("fold_rod", "link"), ("fold_rod", "lever"), ("lever", "link"), ("lever", "outer"), ("link", "outer"), ("shackle", "hook"), ("main", "lift_barrel"), ("main", "fold_rod"), ("main", "lever"),
           ("column", "lift_rod")}


def boom(b):
    return b == "outer" or b.startswith(("ext", "ram"))


def joined(p, q) -> bool:
    if (p, q) in JOINTED or (q, p) in JOINTED or boom(p) and boom(q):
        return True
    if "shackle" in (p, q) and (boom(p) or boom(q)):
        return True
    return p[:3] in ("leg", "foo") and q[:3] in ("leg", "foo") and p.split("_")[1][0] == q.split("_")[1][0]


class Hits:
    def __init__(self, v, level="light"):
        self.c = M.crane_of(v)
        got, _hoses, _rest = M.bodies(v, level)
        self.parts = {}
        for b, ps in got.items():
            V, T, n = [], [], 0
            for p in ps:
                V.append(p.V)
                T.append(p.T + n)
                n += len(p.V)
            self.parts[b] = np.concatenate(V), np.concatenate(T)

    def at(self, st, other=None) -> dict:
        """{(body, body): [rows]} of everything that passes through something; ``other`` = {name: (vertices per row or fixed, triangles)}."""
        P = M.poses(self.c, st)
        out: dict = {}
        for i in range(len(st)):
            tree, box = {}, {}
            for b, (V, T) in self.parts.items():
                W = V @ P[b][i][:3, :3].T + P[b][i][:3, 3]
                box[b] = W.min(0), W.max(0), W, T
            for b, (V, T) in (other or {}).items():
                W = V[i] if V.ndim == 3 else V
                box[b] = W.min(0), W.max(0), W, T
            names = list(box)
            for k, p in enumerate(names):
                for q in names[k + 1:]:
                    if joined(p, q) or (box[p][0] > box[q][1]).any() or (box[q][0] > box[p][1]).any():
                        continue
                    for b in (p, q):
                        if b not in tree:
                            tree[b] = BVHTree.FromPolygons(box[b][2].tolist(), box[b][3].tolist())
                    if tree[p].overlap(tree[q]):
                        out.setdefault((p, q), []).append(i)
        return out
