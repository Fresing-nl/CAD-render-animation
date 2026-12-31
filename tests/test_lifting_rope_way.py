"""Task 0833e: no rope through steel. Every built-in crane is built (OpenCascade), its rope is worked out as the app draws it
(core/lifting_reeve.py), and at poses over the whole range of the boom's angle and length every straight piece of the rope –
its middle line and four lines on its skin – is shot at the crane's own solids. By default two cranes of each kind; all 12
with FRESING_ALL_ROPES=1 (run by hand for task 0833e: all clear)."""

import os

import numpy as np
import pytest

pytest.importorskip("bpy")
pytest.importorskip("OCP")

from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.core import lifting_reeve as RV  # noqa: E402
from fresing_render.demo_model import geom as g  # noqa: E402
from fresing_render.lifting_model import classes as C, equipment as E, make as MK  # noqa: E402

NAMES = list(C.CLASSES) if os.environ.get("FRESING_ALL_ROPES") else ["AT-40", "AT-500", "CC-100", "CC-1600", "KB-20", "KB-200"]
# what the rope is meant to touch: its sheaves, rollers and drum; the block; the rope drawn in the CAD (the app hides it)
TOUCHES = ("HEAD SHEAVE", "JIB HEAD SHEAVE", "BLOCK SHEAVE", "HOIST ROPE", "TIP SHEAVE", "JIB SHEAVE", "BOOM SHEAVE",
           "GUIDE SHEAVE", "HOIST WINCH DRUM", "ROPE GUIDE ROLLER", "ROPE WEDGE", "ROPE SOCKET", "ROPE ANCHOR", "WIRE ROPE",
           "HOOK", "BLOCK", "WINCH LINE", "FIXED HOOK")          # (the last: a loader crane shows the one hook or the other)
CLEAR = 4000.0                       # mm: the hook stays this high – lower, over the truck, it would be in the truck


def trees(L, root) -> dict:
    """{joint (None: stands still): (tree of all its parts in mm at the CAD pose, each face's part)}; cylinders aim by
    themselves and are left out."""
    aims = {n for cy in L.cylinders for n in list(cy["barrel"]) + list(cy["rod"])}
    all_ = {}
    for n, _u, W, _l, path in g.walk(root):
        if not isinstance(n, g.Part) or n.name.startswith(TOUCHES) or n.name in aims:
            continue
        joint = None
        for name in [q.node.name for q in path] + [n.name]:
            joint = C.moved_by(L, name) or joint
        P, T = tess(g.xform(n.shape, np.asarray(W)))
        Ps, Ts, names = all_.setdefault(joint, ([], [], []))
        b = len(Ps)
        Ps += P
        Ts += [(i + b, j + b, k + b) for i, j, k in T]
        names += [n.name] * len(T)
    return {j: (BVHTree.FromPolygons(P, T), names) for j, (P, T, names) in all_.items()}


def tess(shape):
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    BRepMesh_IncrementalMesh(shape, 2.0, False, 0.5, True)
    P, T = [], []
    e = TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        loc = TopLoc_Location()
        t = BRep_Tool.Triangulation_s(TopoDS.Face(e.Current()), loc)
        if t is not None:
            tr, b = loc.Transformation(), len(P) - 1
            P += [(q.X(), q.Y(), q.Z()) for q in (t.Node(i).Transformed(tr) for i in range(1, t.NbNodes() + 1))]
            T += [tuple(b + i for i in t.Triangle(i).Get()) for i in range(1, t.NbTriangles() + 1)]
        e.Next()
    return P, T


def frame(M, o):
    F = np.eye(4)
    F[:3, :3], F[:3, 3] = M[:3, :3], M[:3, :3] @ o + M[:3, 3]
    return F


def rope(c, L, rj, rv, M, which):
    """[(frame, point in mm in the world)] of one rope with the crane's joints at ``M``."""
    head = np.array(L.pts["sheave"] if c.kind == "AT" else L.pts["tip"] if c.kind == "KB"
                    else L.pts.get("hook_sheave") or L.pts.get("tip") or L.pts["sheave"], float)
    block = np.array(L.hook_point, float) + np.array([0, 0, rj["block_above_hook"]])
    drum = np.array(rj["drum"]["centre"], float)
    ride = next(j for j in L.joints if j["name"] == "Hoist")["rides_on"]
    F = {"head": frame(M[ride], head), "block": frame(M["Hoist"], block), "drum": frame(M[rj["drum"]["joint"]], drum)}
    for k, q in enumerate(rv.guides, 1):
        F[f"guide {k}"] = frame(M[q.joint], np.array(q.centre) * 1000.0)
    frames = {k: m.copy() for k, m in F.items()}
    for m in frames.values():
        m[:3, 3] /= 1000
    pts = RV.path(rv, (drum - head) / 1000.0, (head - drum) / 1000.0, rope=which, frames=frames)
    return [(f, (F[f] @ np.r_[p * 1000.0, 1.0])[:3]) for f, p in pts]


def poses(c, L):
    lim = {j["name"]: j.get("limits") for j in L.joints}
    if c.kind == "AT":
        return [{"Luff": a, "Telescope": s, "Hoist": 3000.0 if a < 30 else 9000.0} for a in (0.0, 20.0, 45.0, c.luff_max)
                for s in (0.0, L.pts["stroke"])]
    if c.kind == "CC":
        return [{"Luff": float(a), "Jib": float(b), "Hoist": 8000.0} for a in np.linspace(*lim["Luff"], 3 if lim.get("Jib") else 7)
                for b in (np.linspace(*lim["Jib"], 3) if lim.get("Jib") else [0.0])]
    return [{"Main boom": float(a), "Knuckle": float(b), "Extension": s, "Hoist": 1500.0}
            for a in np.linspace(*lim["Main boom"], 3)
            for b in np.linspace(*lim["Knuckle"], 3) for s in (0.0, c.ext_stroke)]


def hits(c, solids, L, vals) -> dict:
    rj = E.reeving(c)
    rv = RV.from_data(rj, E.hook_blocks(c)[0]["falls"])
    M = C.motions(L, vals)
    r = rj["rope_d"] / 2.0
    out = {}
    for which in range(rv.ropes):
        pts = rope(c, L, rj, rv, M, which)
        for joint, (tree, names) in solids.items():
            back = np.linalg.inv(M[joint]) if joint else np.eye(4)
            for (fa, a), (fb, b) in zip(pts, pts[1:]):
                a, b = (back @ np.r_[a, 1.0])[:3], (back @ np.r_[b, 1.0])[:3]
                ln = float(np.linalg.norm(b - a))
                if ln < 60.0:                                 # (a piece of an arc in a groove)
                    continue
                u = (b - a) / ln
                w = np.cross(u, [0.0, 1.0, 0.0])
                w /= max(np.linalg.norm(w), 1e-9)
                y = np.cross(w, u)
                for o in (0 * w, w * r, -w * r, y * r, -y * r):
                    face = tree.ray_cast(Vector(a + o), Vector(u), ln)[2]
                    if face is not None:
                        out.setdefault(names[face], []).append((fa, fb))
    return out


@pytest.mark.parametrize("name", NAMES)
def test_no_rope_through_steel(name):
    c = C.CLASSES[name]
    root, L = MK.builder(c.kind)(c, False)
    L = C.layout(c)
    solids = trees(L, root)
    assert sum(len(set(v[1])) for v in solids.values()) > 40
    n = 0
    for v in poses(c, L):
        room = C.hook_point(L, dict(v, Hoist=0.0))[2] - CLEAR
        if room < 0.0:
            continue
        v["Hoist"] = min(v["Hoist"], room)
        n += 1
        bad = hits(c, solids, L, v)
        assert not bad, (name, v, {k: h[:2] for k, h in bad.items()})
    assert n >= 6
    # the check sees something: a wall put through the falls is hit
    p = np.array(L.hook_point, float) + [0.0, 0.0, 400.0]
    wall = [tuple(p + q) for q in ((-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0))]
    v = dict(poses(c, L)[-1], Hoist=3000.0)
    assert "WALL" in hits(c, {next(j["rides_on"] for j in L.joints if j["name"] == "Hoist"):
                          (BVHTree.FromPolygons(wall, [(0, 1, 2, 3)]), ["WALL"])}, L, v)
