"""Made-up models for the model-update tests of task 1000g, written straight as stored imports (``tree.json`` and
``meshes.npz``, as ``importer/step_reader`` writes them), so 300 updates need no STEP file and no reader.

A model is a tree of plain nodes: ``asm(name, *children, at=…, turn=…)`` and ``box(name, size, at=…, turn=…)``. Sizes and
places in metres, ``turn`` in degrees about Z. ``tag`` is the maker's own mark of a part (which one it *is*, whatever its
name, size and place in a revision): it never reaches the cache, ``write`` returns {tag: part ID} to check against.
"""
from __future__ import annotations

import hashlib
import json
import math
import os

import numpy as np

# a box's 24 points (each face its own four: flat normals) and 12 triangles
_F = [((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, -1)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1), (0, 0, 1)),
      ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1), (0, -1, 0)), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)),
      ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), (-1, 0, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1), (1, 0, 0))]
_POS = np.array([p for f in _F for p in f[:4]], dtype=np.float32)
_NRM = np.array([f[4] for f in _F for _ in range(4)], dtype=np.float32)
_TRI = np.array([t for k in range(6) for t in ((4 * k, 4 * k + 1, 4 * k + 2), (4 * k, 4 * k + 2, 4 * k + 3))],
                dtype=np.int32)


class Node:
    def __init__(self, name, kind, kids=(), size=None, at=(0, 0, 0), turn=0.0, tag=None, instance="", color=None):
        self.name, self.kind, self.kids, self.size = name, kind, list(kids), size
        self.at, self.turn, self.tag, self.instance, self.color = tuple(at), turn, tag, instance, color

    def walk(self):
        yield self
        for k in self.kids:
            yield from k.walk()

    def matrix(self) -> list:
        c, s = math.cos(math.radians(self.turn)), math.sin(math.radians(self.turn))
        return [[c, -s, 0.0, self.at[0]], [s, c, 0.0, self.at[1]], [0.0, 0.0, 1.0, self.at[2]], [0.0, 0.0, 0.0, 1.0]]


def asm(name, *kids, **kw) -> Node:
    return Node(name, "assembly", kids, **kw)


def box(name, size, **kw) -> Node:
    return Node(name, "part", size=tuple(round(float(v), 6) for v in size), **kw)


def write(root: Node, folder: str, source: str = "MODEL.step") -> dict:
    """``root`` as a stored import in ``folder``. Returns {tag: part ID} of the nodes that have a tag."""
    os.makedirs(folder, exist_ok=True)
    nodes, metas, arrays, mesh_of, ids = [], [], {}, {}, {}

    def add(n: Node, parent: int, path: str, k: int) -> None:
        uid = f"{path}{n.name}#{k}"
        mesh = -1
        if n.kind == "part":
            mesh = mesh_of.get((n.name, n.size), -1)
            if mesh < 0:
                mesh = mesh_of[(n.name, n.size)] = len(metas)
                arrays[f"p{mesh}"] = _POS * np.array(n.size, dtype=np.float32)
                arrays[f"n{mesh}"], arrays[f"t{mesh}"] = _NRM, _TRI
                arrays[f"f{mesh}"] = np.arange(0, 13, 2, dtype=np.int32)
                metas.append({"name": n.name, "tris": 12, "palette": [], "bbox": [[0.0] * 3, list(n.size)], "axes": [],
                              "axis_faces": [], "axis_radii": [],
                              "key": hashlib.sha1(repr(n.size).encode()).hexdigest()})
        i = len(nodes)
        nodes.append({"uid": uid, "name": n.name, "instance": n.instance, "parent": parent, "matrix": n.matrix(),
                      "kind": n.kind, "mesh": mesh, "color": n.color})
        if n.tag is not None:
            ids[n.tag] = uid
        seen: dict = {}
        for kid in n.kids:
            seen[kid.name] = seen.get(kid.name, 0) + 1
            add(kid, i, uid + "/", seen[kid.name])

    add(root, -1, "", 1)
    np.savez(os.path.join(folder, "meshes.npz"), **arrays)
    from fresing_render.importer import step_reader
    info = {"version": step_reader.CACHE_VERSION, "source": os.path.join(folder, source), "source_size": 1,
            "source_mtime": 0.0, "quality": "draft", "units": "m", "nodes": nodes, "meshes": metas, "leave": {},
            "left_out": [], "skip_not_found": [], "hidden_candidates": [],
            "stats": {"unique_parts": len(metas), "placed_parts": sum(1 for n in nodes if n["kind"] == "part")}}
    with open(os.path.join(folder, "tree.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh)
    return ids


def tiles(n_parts: int, grow: int = 0, shift: int = 0) -> Node:
    """The speed model of the review (0997d): ``n_parts`` boxes in tiles of 100 different ones on a 100 mm pitch, named
    after five groups. The first ``grow`` of every tile are 20 mm taller, the first ``shift`` stand 10 mm further in X."""
    names = ("FRAME", "ISO 4017 M12", "DIN 912 M10", "COVER", "CABLE")
    out = []
    side = max(1, math.ceil(math.sqrt(n_parts / 100.0)))
    for t in range(n_parts // 100):
        ox, oy = (t % side) * 1.05, (t // side) * 1.05
        for k in range(100):
            size = (0.03 + 0.0003 * k, 0.04 + 0.0002 * k, 0.05 + 0.0001 * k + (0.02 if k < grow else 0.0))
            out.append(box(f"{names[k % 5]} {k:02d}", size,
                           at=(ox + (k % 10) * 0.1 + (0.01 if k < shift else 0.0), oy + (k // 10) * 0.1, 0.0)))
    return asm("TILES", *out)
