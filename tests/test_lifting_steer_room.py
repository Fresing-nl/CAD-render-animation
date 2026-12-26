"""Task 0847f: the wheels of an all-terrain crane have room to steer: from one lock to the other no tyre and no rim touches the frame, an
axle, a brake or a mudguard – on the app's four cranes and on the smallest, the largest and the oddest one "Make a crane…" takes."""

from __future__ import annotations

import math

import numpy as np
import pytest

pytest.importorskip("OCP")
pytest.importorskip("bpy")
from mathutils.bvhtree import BVHTree  # noqa: E402
from test_lifting_mobile_look import CORNERS, NAMES, C, P, g, mobile  # noqa: E402

LOCK = (-38, -20, -8, 0, 8, 20, 38)
WHEEL = ("TYRE", "WHEEL RIM")


def mesh(shape, dev=3.0):
    """(points, triangles) of a shape."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    BRepMesh_IncrementalMesh(shape, dev, False, 0.35, False)
    ex, pts, tri = TopExp_Explorer(shape, TopAbs_FACE), [], []
    while ex.More():
        loc = TopLoc_Location()
        t, o = BRep_Tool.Triangulation_s(TopoDS.Face(ex.Current()), loc), len(pts) - 1
        for i in range(1, t.NbNodes() + 1):
            p = t.Node(i).Transformed(loc.Transformation())
            pts.append((p.X(), p.Y(), p.Z()))
        for i in range(1, t.NbTriangles() + 1):
            tri.append(tuple(q + o for q in t.Triangle(i).Get()))
        ex.Next()
    return np.array(pts), tri


def touches(c, root, axles) -> set:
    """{(wheel part, what it touches, degrees)}; ``axles`` = where they are, mm."""
    cache, wheels, rest = {}, {}, []
    for n, _u, W, *_ in g.walk(root):
        if not isinstance(n, g.Part):
            continue
        W = np.array(W, float)
        if id(n) not in cache:
            cache[id(n)] = mesh(n.shape)
        p, f = cache[id(n)]
        q = p @ W[:3, :3].T + W[:3, 3]
        if n.name in WHEEL:
            m = q.mean(0)
            wheels.setdefault((min(axles, key=lambda a: abs(a - m[0])), 1 if m[1] > 0 else -1), []).append((n.name, q, f))
        else:
            rest.append((n.name, q, f, q.min(0), q.max(0)))
    assert len(wheels) == 2 * len(axles)
    out, r = set(), c.wheel_r
    for (x, s), parts in wheels.items():
        mid = np.array([x, s * (c.width - 0.72 * r) / 2, r])
        near = [(n, BVHTree.FromPolygons(q.tolist(), f)) for n, q, f, a, b in rest if (a < mid + 1.2 * r).all() and (b > mid - 1.2 * r).all()]
        for deg in LOCK:
            a = math.radians(deg)
            Q = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            for name, q, f in parts:
                T = BVHTree.FromPolygons(((q - mid) @ Q.T + mid).tolist(), f)
                out |= {(name, n, deg) for n, B in near if T.overlap(B)}
    return out


@pytest.mark.parametrize("name", NAMES)
def test_the_apps_cranes_steer_freely(name):
    c = C.CLASSES[name]
    root, L = mobile.build(c)
    assert touches(c, root, L.pts["axles"]) == set()


@pytest.mark.parametrize("key", CORNERS)
def test_a_made_crane_steers_freely(key):
    c = P.to_class("AT", CORNERS[key](), "MADE")
    root, L = mobile.build(c)
    assert touches(c, root, L.pts["axles"]) == set()
