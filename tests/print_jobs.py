"""Shared by the tests of the model for 3D printing (task 0871): the example crane and two bare machines as jobs, made
from their shapes without Blender, and small bodies to try the pieces with."""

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


# ---- the machines: the example crane, and bare things for what it has not (task 0949a) ----------------------------

def geom():
    from fresing_render.demo_model import geom as g
    return g


def tilting_sets():
    """A beam with a track set on a pin at each end, and nothing else: (its tree, its joints)."""
    import make_test_print_crane as mk
    g, high, root = mk.g, 2650.0, mk.g.Asm("TEST.TILT")
    cheeks = [g.fuse(g.box(-300, y + s * 380 - 110, high, 600, 220, 600), mk.across(300, 220, 0, high, y + s * 380))
              for y in (-3600.0, 3600.0) for s in (-1, 1)]
    root.add(mk.part("BEAM", g.cut(g.fuse(g.box(-1800, -4300, 3100, 3600, 8600, 900), *cheeks), mk.across(101, 12000, 0, high)), mk.YELLOW))
    pin = mk.part("PIN", mk.across(100, 1000, 0, 0), mk.STEEL)
    post = mk.part("SET POST", g.cut(g.fuse(g.box(-450, -530, 450, 900, 1060, 300), g.box(-450, -250, 700, 900, 500, high - 700),
                                            mk.across(300, 500, 0, high)), mk.across(101, 2000, 0, high)), mk.YELLOW)
    table = []
    for n, y in enumerate((-3600.0, 3600.0), 1):
        root.add(pin, g.T(0, y, high))
        one = g.Asm(f"SET {n}.ASM")
        one.add(mk.track(1800.0, 700.0))
        one.add(post)
        root.add(one, g.T(0, y, 0))
        table.append((f"Set {n}", "ROTATE", f"SET {n}.ASM", (0.0, y, high), (0.0, 1.0, 0.0), -9.0, 9.0))
    return root, table


def post_with_arms():
    """An arm on a post that goes down past the ground, a second arm with a pivot of its own on its back."""
    import make_test_print_crane as mk
    g, z, x2, z2, root = mk.g, 3300.0, 2000.0, 4700.0, mk.g.Asm("TEST.POST")
    root.add(mk.part("POST", g.cut(g.fuse(g.box(-9000, -2000, 0, 8400, 4000, 900), g.box(-2200, -750, 400, 1500, 1500, 3400),
                                          *(g.fuse(g.box(-800, s * 620 - 130, z - 350, 800, 260, 850), mk.across(350, 260, 0, z, s * 620))
                                            for s in (-1, 1))), mk.across(141, 4000, 0, z)), mk.GREY))
    root.add(mk.part("POST PIN", mk.across(140, 1540, 0, z), mk.STEEL))
    arm = g.Asm("ARM.ASM")
    arm.add(mk.part("ARM", g.cut(g.fuse(g.box(0, -300, z - 350, 9000, 600, 700), mk.across(420, 600, 0, z),
                                        *(g.fuse(g.box(x2 - 300, s * 420 - 110, z + 200, 600, 220, z2 - z - 200),
                                                 mk.across(300, 220, x2, z2, s * 420)) for s in (-1, 1)),
                                        g.box(x2 - 300, -530, z + 200, 600, 1060, 160)),
                                 mk.across(141, 4000, 0, z), mk.across(81, 4000, x2, z2)), mk.YELLOW))
    arm.add(mk.part("ARM PIN", mk.across(80, 1060, x2, z2), mk.STEEL))
    back = g.Asm("BACK ARM.ASM")
    back.add(mk.part("BACK ARM", g.cut(g.fuse(g.box(x2, -300, z2 - 300, 6500, 600, 600), mk.across(300, 600, x2, z2)),
                                       mk.across(81, 4000, x2, z2)), mk.WHITE))
    arm.add(back)
    root.add(arm)
    return root, [("Arm", "ROTATE", "ARM.ASM", (0.0, 0.0, z), (0.0, 1.0, 0.0), -10.0, 50.0),
                  ("Back arm", "ROTATE", "BACK ARM.ASM", (x2, 0.0, z2), (0.0, 1.0, 0.0), -25.0, 3.0)]


def crane():
    import make_test_print_crane as mk
    return mk.model(), mk.JOINTS


# ---- the four examples of the review of 29 Dec 2026 (task 1010, tasks/1007/b/REVIEW-2nd.md) ------------------------

def upper():
    """The example crane without its HOOK (the block stays): slews, two booms, a hanging part."""
    root, table = crane()

    def without(a):
        a.children[:] = [c for c in a.children if c.node.name != "HOOK"]
        for c in a.children:
            if hasattr(c.node, "children"):
                without(c.node)
    without(root)
    return root, table


tilts = tilting_sets


def _chain_parts(names):
    """The named parts of ``test_chains.step``'s maker, each once: name -> node."""
    import make_test_chains as mk
    from fresing_render.demo_model import geom as g
    got = {}
    for node, _uid, W, _label, _path in g.walk(mk.model()):
        if not isinstance(node, g.Asm) and node.name in names:
            got[node.name] = node
    return mk, got


def slide():
    """A tip that slides out between two plates, a wheel at both ends."""
    mk, p = _chain_parts({"BOOM PLATES", "HEAD WHEEL", "TIP", "NOSE WHEEL"})
    root, tip = mk.G.Asm("TEST.SLIDE"), mk.G.Asm("TIP.ASM")
    root.add(p["BOOM PLATES"])
    root.add(p["HEAD WHEEL"])
    tip.add(p["TIP"])
    tip.add(p["NOSE WHEEL"])
    root.add(tip)
    return root, [("Travel", "SLIDE", "TIP.ASM", mk.HEAD, (1.0, 0.0, 0.0), 0.0, 1200.0)]


def wheels():
    """Two wheels between two plates; both turn without end about a lying axle."""
    mk, p = _chain_parts({"SPARE FRAME", "SPARE DRIVE", "SPARE IDLER"})
    root = mk.G.Asm("TEST.WHEELS")
    root.add(p["SPARE FRAME"])
    table = []
    for n, at in (("DRIVE", mk.SPARE[0]), ("IDLER", mk.SPARE[1])):
        a = mk.G.Asm(f"{n}.ASM")
        a.add(p[f"SPARE {n}"])
        root.add(a)
        table.append((n.capitalize(), "ROTATE", f"{n}.ASM", at, mk.Y, None, None))
    return root, table


REVIEW = (upper, tilts, slide, wheels)


@functools.lru_cache(None)
def _machine(make):
    from fresing_render.demo_model import geom as g
    (root, table), meshes, ids, parts, parent = make(), [], {}, [], {}
    asm = {j[2]: i + 1 for i, j in enumerate(table)}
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
    for i, (name, kind, _asm, at, way, lo, hi) in enumerate(table):
        f = math.radians if kind == "ROTATE" else (lambda v: v / 1000.0)
        joints.append({"name": name, "kind": "TURN" if kind == "ROTATE" else "SLIDE", "origin": [x / 1000.0 for x in at],
                       "axis": list(way), "parent": parent[i + 1], "child": i + 1, "lo": None if lo is None else f(lo), "hi": None if hi is None else f(hi),
                       "style": "THREAD" if name == "Hook" else "AUTO"})
    return parts, joints, meshes


def machine(make=crane, **settings) -> tuple:
    """(job, meshes) of a test machine: ``crane``, ``tilting_sets`` or ``post_with_arms``."""
    parts, joints, meshes = _machine(make)
    return {"parts": [dict(p) for p in parts], "joints": [dict(j) for j in joints],
            "settings": {"name": "Test machine", **settings}, "left": []}, meshes


CRANE = ("Slew", "Boom", "Boom bend", "Hook")


def closed(V, T) -> bool:
    """Every edge used exactly once each way (worked out here, not with the module's own check)."""
    T = np.asarray(T)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    n = int(T.max()) + 1
    a, b = e[:, 0] * n + e[:, 1], e[:, 1] * n + e[:, 0]
    return len(np.unique(a)) == len(a) and np.array_equal(np.sort(a), np.sort(b))
