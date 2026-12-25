"""Shared by the tests of the model for 3D printing (task 0871): the invented tracked machine as a job, made from its
maker's shapes without Blender, and small bodies to try the pieces with."""

from __future__ import annotations

import functools
import math
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)


def triangles(shape) -> tuple:
    """An OpenCascade shape as (points in m, triangles)."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    BRepMesh_IncrementalMesh(shape, 5.0, False, 0.25, False)
    V, T, n = [], [], 0
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        face, loc = TopoDS.Face(ex.Current()), TopLoc_Location()
        t = getattr(BRep_Tool, "Triangulation_s", None) or BRep_Tool.Triangulation
        t = t(face, loc)
        tr = loc.Transformation()
        for i in range(1, t.NbNodes() + 1):
            q = t.Node(i).Transformed(tr)
            V.append((q.X(), q.Y(), q.Z()))
        for i in range(1, t.NbTriangles() + 1):
            a, b, c = t.Triangle(i).Get()
            T.append((a - 1 + n, c - 1 + n, b - 1 + n) if face.Orientation() == TopAbs_REVERSED
                     else (a - 1 + n, b - 1 + n, c - 1 + n))
        n += t.NbNodes()
        ex.Next()
    return np.array(V) / 1000.0, np.array(T)


@functools.lru_cache(None)
def _machine():
    import make_test_print as mk

    from fresing_render.demo_model import geom as g
    root, meshes, ids, parts, parent = mk.model(), [], {}, [], {}
    asm = {j[2]: i + 1 for i, j in enumerate(mk.JOINTS)}
    for node, _uid, W, _label, path in g.walk(root):
        names = [c.node.name for c in path]
        bodies = [asm[n] for n in names if n in asm]
        for a, b in zip([0] + bodies, bodies):
            parent[b] = a
        if isinstance(node, g.Asm):
            continue
        if id(node) not in ids:
            ids[id(node)] = len(meshes)
            meshes.append(triangles(node.shape))
        M = np.array(W, float)
        M[:3, 3] /= 1000.0
        parts.append({"name": node.name, "mesh": ids[id(node)], "at": M.tolist(), "group": str(node.color),
                      "assembly": names[-2] if len(names) > 1 else "Top", "colour": list(node.color),
                      "bolt": "BOLT" in node.name, "body": bodies[-1] if bodies else 0})
    joints = []
    for i, (name, kind, _asm, at, way, lo, hi) in enumerate(mk.JOINTS):
        f = math.radians if kind == "ROTATE" else (lambda v: v / 1000.0)
        joints.append({"name": name, "kind": "TURN" if kind == "ROTATE" else "SLIDE", "origin": [x / 1000.0 for x in at],
                       "axis": list(way), "parent": parent[i + 1], "child": i + 1, "lo": f(lo), "hi": f(hi),
                       "style": "THREAD" if name == "Hook" else "AUTO"})
    return parts, joints, meshes


def machine(only=None, **settings) -> tuple:
    """(job, meshes) of the test machine; ``only`` = names of the joints that work, the rest stiff (and, for the crane,
    only what it stands on)."""
    parts, joints, meshes = _machine()
    parts, joints = [dict(p) for p in parts], [dict(j) for j in joints]
    if only is not None:
        by = {j["child"]: j for j in joints}
        keep = {j["child"] for j in joints if j["name"] in only}

        def home(b):
            while b and b not in keep:
                b = by[b]["parent"]
            return b
        parts = [p for p in parts if p["body"] in keep or (p["body"] == 0 and p["name"] in
                                                           ("CHASSIS FRAME", "PEDESTAL", "DECK PLATE"))]
        joints = [{**j, "parent": home(j["parent"])} for j in joints if j["child"] in keep]
    return {"parts": parts, "joints": joints, "settings": {"name": "Test machine", **settings}, "left": []}, meshes


CRANE = ("Crane slew", "Crane boom", "Crane knuckle", "Hook")


def closed(V, T) -> bool:
    """Every edge used exactly once each way (worked out here, not with the module's own check)."""
    T = np.asarray(T)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    n = int(T.max()) + 1
    a, b = e[:, 0] * n + e[:, 1], e[:, 1] * n + e[:, 0]
    return len(np.unique(a)) == len(a) and np.array_equal(np.sort(a), np.sort(b))
