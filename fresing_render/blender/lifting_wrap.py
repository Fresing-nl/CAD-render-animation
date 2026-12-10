"""Slings round a part in the app (PREP 0604 – a prototype on the branch ``prep/0604-slings-in-app``; never merged).

Proves the design in ``tasks/0604_prep/DESIGN.md``:

* **The stored end** – a "Round a part" end keeps its place on the load as a lifting point of the gear window does
  (task 0546), but in a collection of its own, ``FRLiftLoad.wraps`` (``FRLiftWrap``: ``node`` = the end node's id,
  ``obj`` = the part, ``co`` = the clicked spot in the part's own coordinates, ``axis`` = the part's direction there in
  its own coordinates when a CAD round face gave one, else 0) – so nothing that reads ``ld.points`` (Rigging's legs,
  lengths, masses, the plan) ever takes a wrap for a padeye. The end's choices (hitch, wraps, turn, choke place, pads) stay in the set's text (``core/lifting_set``,
  0602's node keys); the part and the spot are filled into a COPY of the set when it is solved (``filled``), so a set
  saved to the library never carries one project's part.
* **The click** – any face of a part of the load (not only a hole): ``spot_of_hit``.
* **The plane preview** – the slice round the hovered spot, as a closed line in the world (``preview``), cached per
  part mesh: what the window's POST_VIEW handler would draw while the mouse moves.
* **The wrap** – ``solve``: the ends as ``core/lifting_wrap.End`` from the parts' meshes at rest (world), the load's
  mass and CoG, a hook straight over the CoG; ``core/lifting_wrap.solve`` → ``Result`` (paths in the load's rest
  frame).
* **Drawn** – ``draw``: each path as one mesh (a plain flattened band along the middle line – 0603's shapes replace
  it), parented to the part so it rides with the load; tagged like the rest of the rigging (``lifting_rig.TAG``).
* **After a model update** – ``after_model_update`` moves a wrap to the new part by its uid (0345), as
  ``lifting_rig.after_model_update`` does for lift points; ``check_spots`` says whether the part changed under the spot
  (``core/lifting_wrap.CHANGED``) or is gone.
* **Over the balance point** – ``balance``: one sling – its spot moved along the part's axis under the CoG; two or
  more – the last one moved along its axis until the load hangs level (a 1-D search, a few solves).
"""

from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np
from mathutils import Vector

from ..core import lifting_set as LS
from ..core import lifting_wrap as LW
from . import build, lifting

WRAP = "FR wrap "                       # the drawn sling round a part (prototype look)
_MESH: dict = {}                        # {(mesh name, verts, polys): (V local, T)} – the part meshes read


# ---------------------------------------------------------------------------------------------------------------------
# the stored end (FRLiftLoad.wraps)

def end_ids(g) -> list:
    """The set's "Round a part" ends, in the set's order: [node id, …]."""
    return [n["id"] for n in LS.as_graph(g).nodes if n.get("kind") == LS.ROUND_PART]


def point_of(ld, nid: str):
    return next((p for p in ld.wraps if p.node == nid), None)


def mesh_local(ob):
    """(V, T) of a part's mesh in its own coordinates (m), read once per mesh (``foreach_get``)."""
    me = ob.data
    key = (me.name, len(me.vertices), len(me.polygons))
    hit = _MESH.get(key)
    if hit is not None:
        return hit
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get("co", V)
    T = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", T)
    _MESH[key] = (V.reshape(-1, 3), T.reshape(-1, 3))
    return _MESH[key]


def mesh_world(ob):
    V, T = mesh_local(ob)
    M = np.array(ob.matrix_world)
    return V @ M[:3, :3].T + M[:3, 3], T


def spot_of_hit(ob, polygon: int, loc, normal):
    """(spot, axis) in the part's own coordinates for a click on its face: the axis of the CAD round face clicked (a
    pipe's outside), else (0, 0, 0) – the core then reads the direction from the mesh (``axis_at``)."""
    from . import joints
    Mi = ob.matrix_world.inverted()
    co = Mi @ Vector(loc)
    _o, d, desc = joints.axis_from_hit(ob, polygon, Vector(loc), Vector(normal))
    axis = (Mi.to_3x3() @ d).normalized() if desc.startswith("round face") else Vector((0.0, 0.0, 0.0))
    return tuple(co), tuple(axis)


def pick(ld, nid: str, ob, polygon: int, loc, normal):
    """The end ``nid``'s spot on the load: a click on any face of one of its parts. Raises ValueError in words."""
    if ob is None or ob not in lifting.load_parts(ld):
        raise ValueError("Not the load – click a part of the load (the parts of 8 Lifting plan > Load)")
    co, axis = spot_of_hit(ob, polygon, loc, normal)
    p = point_of(ld, nid)
    if p is None:
        p = ld.wraps.add()
    p.obj, p.co, p.axis, p.node = ob, co, axis, nid
    p.name = str(LS.as_graph(_graph(ld)).node(nid).get("name") or nid)
    lifting._READ.clear()
    return p


def pick_ray(scene, ld, nid: str, origin, direction):
    """A click along a ray (tests, the tour, the PC check): ``scene.ray_cast`` → ``pick``."""
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, normal, poly, ob, _M = scene.ray_cast(dg, Vector(origin), Vector(direction).normalized())
    if not hit:
        raise ValueError("Nothing under the mouse – click a part of the load")
    return pick(ld, nid, ob.original if hasattr(ob, "original") else ob, poly, loc, normal)


# ---------------------------------------------------------------------------------------------------------------------
# the plane preview (hover)

def preview(ob, loc, turn: float = 0.0, axis=None):
    """The slice round ``loc`` (world) of the part ``ob``: (closed outline as world points, the plane's axis) – what
    the window draws while the mouse moves over the part with a "Round a part" end selected. Raises LW.WrapError."""
    V, T = mesh_world(ob)
    sec = LW.section(V, T, np.asarray(loc, float), None if axis is None else np.asarray(axis, float), turn)
    hull3 = sec.to3(sec.hull)
    return np.vstack([hull3, hull3[:1]]), sec.n


# ---------------------------------------------------------------------------------------------------------------------
# the wrap

def _graph(ld) -> LS.Graph:
    from . import gear_nodes as GN
    return GN.graph(ld)


def filled(g, ld) -> LS.Graph:
    """A copy of the set whose round-part ends carry their part (its uid, else name) and spot (world, m) – what
    ``lifting_set.problems(solving=True)`` asks for. Never written back to the load."""
    g = LS.Graph.from_json(LS.as_graph(g).to_json())
    for n in g.nodes:
        if n.get("kind") != LS.ROUND_PART:
            continue
        p = point_of(ld, n["id"])
        if p is None or p.obj is None:
            continue
        n["part"] = str(p.obj.get(build.PROP_UID) or p.obj.name)
        n["spot"] = [float(x) for x in p.obj.matrix_world @ Vector(tuple(p.co))]
    return g


def ends(ld, g=None) -> tuple[list, list]:
    """(core ``End``s, problems in words) of the set's round-part ends, from the parts' meshes as they stand now."""
    g = _graph(ld) if g is None else g
    out, probs = [], []
    for n, leg, top in LW.wrap_ends(g):
        p = point_of(ld, n["id"])
        if p is None or p.obj is None:
            probs.append(f"Round a part {n.get('name', '')}: pick the spot on the part.")
            continue
        if leg is None:
            probs.append(f"Round a part {n.get('name', '')}: put a sling above it.")
            continue
        try:
            sling = LW.sling_of(leg)
        except LW.WrapError as exc:
            probs.append(str(exc))
            continue
        M = np.array(p.obj.matrix_world)
        V, T = mesh_world(p.obj)
        spot = (M @ np.r_[np.asarray(p.co, float), 1.0])[:3]
        a = np.asarray(p.axis, float)
        axis = M[:3, :3] @ a if np.linalg.norm(a) > 1e-9 else None
        out.append(LW.end_of(n, sling, V, T, spot, axis, top_target=(top or {}).get("kind", "crane_hook"),
                             top_node=(top or {}).get("id", "")))
    return out, probs


def hook_over(ld, ends_, cog) -> np.ndarray:
    """A hook straight over the CoG, high enough for the longest sling (the rest hang; Hang on the hook uses the
    crane's own hook instead)."""
    top = max(float(np.max(e.V[:, 2])) for e in ends_)
    reach = max(e.sling.length for e in ends_)
    return np.array([cog[0], cog[1], top + reach])


def solve(scene, ld, hook=None) -> LW.Result:
    """The set's wraps on the load at rest: ``core/lifting_wrap.solve``. Raises ValueError in words."""
    g = _graph(ld)
    probs = LS.problems(filled(g, ld), solving=True)
    if probs:
        raise ValueError(probs[0])
    es, probs = ends(ld, g)
    if probs:
        raise ValueError(probs[0])
    if not es:
        raise ValueError("The set has no end round a part.")
    kg, _src = lifting.load_mass(scene, ld)
    if kg <= 0:
        raise ValueError("The load has no mass yet: enter it in 3 Lifting > Load.")
    cog = np.asarray(lifting.cog_world(ld), float)
    res = LW.solve(es, kg, cog, hook_over(ld, es, cog) if hook is None else hook)
    if res.problems:
        raise ValueError(res.problems[0])
    return res


# ---------------------------------------------------------------------------------------------------------------------
# drawn (a plain band – 0603's shapes take its place)

def band_mesh(path, n_side: int = 2):
    """A flattened band along the path's middle line: ``lay_width`` across (``side``), ``thickness`` thick (along
    ``normal``) – closed, 4 corners a ring. (V, T) in the path's rest frame."""
    P, S, N = np.asarray(path.points), np.asarray(path.side), np.asarray(path.normal)
    w = 0.5 * max(path.lay_width, 0.01)
    t = 0.5 * max(path.thickness, 0.003)
    ring = np.array([[-w, -t], [w, -t], [w, t], [-w, t]])
    V = (P[:, None, :] + ring[None, :, 0, None] * S[:, None, :] + ring[None, :, 1, None] * N[:, None, :]).reshape(-1, 3)
    F = []
    m = len(P)
    for i in range(m - 1):
        for k in range(4):
            a0, a1, b0, b1 = i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + k, (i + 1) * 4 + (k + 1) % 4
            F += [(a0, a1, b1), (a0, b1, b0)]
    F += [(0, 2, 1), (0, 3, 2), ((m - 1) * 4, (m - 1) * 4 + 1, (m - 1) * 4 + 2),
          ((m - 1) * 4, (m - 1) * 4 + 2, (m - 1) * 4 + 3)]
    return V, np.array(F)


def draw(scene, ld, res) -> list:
    """Each path as an object parented to its part (rides with the load: the hang's Child Of moves the part, the
    wrap goes with it). The objects are the rigging's (``lifting_rig.TAG``, ``ld.rig_objects``)."""
    from . import lifting_rig as RG
    out = []
    for path in res.paths:
        p = point_of(ld, path.end)
        part = p.obj
        V, F = band_mesh(path)
        me = bpy.data.meshes.new(WRAP + f"{ld.name} {path.name}")
        me.from_pydata(V.tolist(), [], F.tolist())
        me.update()
        ob = bpy.data.objects.new(me.name, me)
        (part.users_collection[0] if part.users_collection else scene.collection).objects.link(ob)
        ob.data.materials.append(RG._mat("round", path.colour))
        ob.parent = part
        ob.matrix_parent_inverse = part.matrix_world.inverted()
        ob[RG.TAG] = ld.name
        ob["fr_wrap"] = json.dumps({"end": path.end, "hitch": path.hitch, "angle": (path.choke or {}).get("angle")})
        ob.hide_select = True
        r = ld.rig_objects.add()
        r.obj = ob
        out.append(ob)
    return out


def put_on(scene, ld) -> dict:
    """Prototype of the window's Put on the load for a set with round-part ends: solve, draw, the words. A dict."""
    from . import lifting_rig as RG
    t0 = time.perf_counter()
    res = solve(scene, ld)
    RG._delete_drawn(ld)
    obs = draw(scene, ld, res)
    words = []
    for path in res.paths:
        for st, text in path.rating.checks:
            words.append((text, {"red": "bad", "amber": "warn"}.get(st, "ok")))
    words += [(n, "ok") for n in res.notes]
    return {"result": res, "objects": obs, "words": words, "ms": (time.perf_counter() - t0) * 1000.0}


# ---------------------------------------------------------------------------------------------------------------------
# after a model update, over the balance point

def after_model_update(scene, by_uid) -> None:
    """The load's parts are new objects: each wrap goes to its part's new object (the part's uid, task 0345)."""
    kept = {o.as_pointer() for o in by_uid.values() if o is not None}
    for ld in lifting.plan(scene).loads:
        for w in ld.wraps:
            ob = w.obj
            if ob is None or ob.as_pointer() in kept:
                continue
            uid = ob.get(build.PROP_UID)
            new = by_uid.get(uid) if uid is not None else None
            if new is not None and new != ob:
                w.obj = new


def check_spots(ld) -> list:
    """[(state, words)] for the ends whose part changed under the spot or is gone (``core/lifting_wrap.spot_words``)."""
    out = []
    g = _graph(ld)
    for nid in end_ids(g):
        p = point_of(ld, nid)
        name = g.node(nid).get("name", "")
        if p is None:
            continue
        if p.obj is None or p.obj.name not in bpy.data.objects:
            out.append(LW.spot_words(name, gone=True))
            continue
        V, T = mesh_local(p.obj)
        if LW.spot_distance(V, T, np.asarray(p.co, float)) > LW.CHANGED:
            out.append(LW.spot_words(name))
    return out


def balance(scene, ld, nid: str | None = None, tries: int = 14) -> float:
    """Over the balance point: the end ``nid`` (default: the last) moved along its part's axis so the load hangs
    level; returns the tilt left (degrees). One end: under the CoG at once; two or more: a secant search on the tilt
    (a few solves)."""
    g = _graph(ld)
    ids = end_ids(g)
    nid = nid or ids[-1]
    p = point_of(ld, nid)
    es, _ = ends(ld, g)
    e = next(x for x in es if x.node == nid)
    LW.prepare(e)
    a = np.asarray(e.sec.n, float)                         # the plane's normal = the part's axis there (world)
    M = np.array(p.obj.matrix_world)
    Mi = np.linalg.inv(M)
    spot0 = (M @ np.r_[np.asarray(p.co, float), 1.0])[:3]
    cog = np.asarray(lifting.cog_world(ld), float)

    def set_at(s):
        p.co = tuple((Mi @ np.r_[spot0 + a * s, 1.0])[:3])

    def tilt(s):
        set_at(s)
        r = solve(scene, ld)
        R = np.asarray(r.hang.poses[0])[:3, :3]             # the part's axis against the level (its roll about
        return math.degrees(math.asin(max(-1.0, min(1.0, float((R @ a)[2])))))   # the axis is no tilt to fix here)

    if len(ids) == 1:
        set_at(float((cog - spot0) @ a))
        return abs(tilt(float((cog - spot0) @ a)))
    s0, s1 = 0.0, 0.02
    f0, f1 = tilt(s0), tilt(s1)
    for _ in range(tries):
        if abs(f1) < 0.05 or abs(f1 - f0) < 1e-9:
            break
        s0, s1, f0 = s1, s1 - f1 * (s1 - s0) / (f1 - f0), f1
        f1 = tilt(s1)
    return abs(f1)
