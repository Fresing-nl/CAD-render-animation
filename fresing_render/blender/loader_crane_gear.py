"""The slings of a truck crane's lifts in the project (task 0897b): made by Build, taken away by Stop. Shapes: ``core/loader_crane_gear.py``.

One set per lift, a child of the thing: the eye bolts or the strap round it (still), the slings (shape keys at a row of heights of the ring, one key each
frame the ring moves) and the ring. A set stands on its thing for the whole film; a thing lifted twice shows the set of the lift that is on.
"""
from __future__ import annotations

import math
from dataclasses import replace
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

from ..core import lifting_shapes as SH
from ..core import loader_crane_gear as G
from ..core import loader_crane_move as L

MARK = "fr_crane_gear"              # on every object of a set: which lift of the film
GROUP_VERSION = 1


# ------------------------------------------------------------------------------------------------ hoses
def hoses(coil=False):
    """Lines as round tubes."""
    from . import crane_chain, flex
    sockets = (("Radius", "NodeSocketFloat", .01), ("Material", "NodeSocketMaterial", None))
    if coil:
        sockets += (("Length", "NodeSocketFloat", 1.),)
    ng, fresh = crane_chain._group("FR truck winch" if coil else "FR crane hoses", sockets)
    if not fresh:
        return ng
    b = crane_chain._B(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    line = b.new("GeometryNodeMeshToCurve")
    b.link(gin.outputs["Geometry"], flex._sock(line.inputs, "Mesh"))
    ring = b.new("GeometryNodeCurvePrimitiveCircle", mode="RADIUS")
    ring.inputs["Resolution"].default_value = 10
    b.link(gin.outputs["Radius"], flex._sock(ring.inputs, "Radius"))
    tube = b.new("GeometryNodeCurveToMesh")
    if coil:
        trim = b.new("GeometryNodeTrimCurve", mode="LENGTH")
        b.link(line.outputs[0], trim.inputs["Curve"])
        b.link(gin.outputs["Length"], flex._sock(trim.inputs, "End"))
        line = trim
    b.link(line.outputs[0], tube.inputs["Curve"])
    b.link(ring.outputs[0], tube.inputs["Profile Curve"])
    tube.inputs["Fill Caps"].default_value = True
    mat = b.new("GeometryNodeSetMaterial")
    b.link(crane_chain._smooth(b, tube.outputs[0]), mat.inputs["Geometry"])
    b.link(gin.outputs["Material"], mat.inputs["Material"])
    b.link(mat.outputs[0], gout.inputs[0])
    return ng


def put(md, name: str, value) -> None:
    from .props_scale import _set
    _set(md, md.node_group, name, value)


# ------------------------------------------------------------------------------------------------ what hangs in it
def shape_of(P, T, hx, hy, high) -> G.Shape:
    """A thing's points and triangles in its own frame (0 = the middle of its box's top)."""
    n, m = (max(9, min(61, 2 * int(h / .03) + 1)) for h in (hx, hy))
    x, y = np.linspace(-hx, hx, n), np.linspace(-hy, hy, m)
    tree = BVHTree.FromPolygons(P.tolist(), T.tolist())
    z = np.full((n, m), -high)
    for i, a in enumerate(x):
        for j, b in enumerate(y):
            hit = tree.ray_cast((min(max(a, -hx + .004), hx - .004), min(max(b, -hy + .004), hy - .004), 1.0), (0, 0, -1), high + 2)[0]
            if hit is not None:
                z[i, j] = hit[2]
    return G.Shape(hx, hy, high, x, y, z, P, T)


def make(kind: str, t: L.Thing, P, T, k: float):
    """The gear for a thing: ``P`` its points in its own frame, ``k`` the crane's size."""
    if kind == "FORK":
        return G.Gear(G.fork_rig(t.high), kind="fork")
    s = shape_of(P, T, t.hx, t.hy, t.high)
    return (G.straps if kind == "STRAPS" else G.chains)(s, t.kg, k, replace(t, rig=0.0).slings())


def with_gear(t: L.Thing, kind: str, gear) -> L.Thing:
    if kind == "FORK":
        return replace(t, rig=gear.rig, stiff=True, wide=2 * (G.BACK + .08))
    return replace(t, rig=gear.rig)


# ------------------------------------------------------------------------------------------------ in the film
def _own(scene, name, me, ob, F, number):
    o = bpy.data.objects.new(name, me)
    o[MARK] = number
    o.parent = ob
    o.matrix_parent_inverse = Matrix((np.linalg.inv(np.array(ob.matrix_world, float)) @ F).tolist())
    o.hide_select = True
    (ob.users_collection[0] if ob.users_collection else scene.collection).objects.link(o)
    return o


def bake(k, b, job, t, f0: int, number: int) -> None:
    """One lift's set: made, and keyed from the frame ``f0`` on."""
    from . import gear_looks, lifting_rig, vehicles
    from ..core.vehicles import bake as VB
    from .animation import _channelbag, _write
    scene, gear, q = k.scene, job.gear_shape, job.box
    ob = scene.objects.get(job.thing)
    # the thing's frame in the world, where the thing stands in the scene now
    W0 = np.array(ob.matrix_world, float)
    F = np.eye(4)
    c, s = math.cos(q.yaw), math.sin(q.yaw)
    F[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    F[:3, 3] = q.x, q.y, q.top
    F = W0 @ np.linalg.inv(job.was) @ job.at @ F
    name = f"FR {ob.name[:40]} "
    obs = []
    if gear.kind == "fork":
        parts = G.fork(q.hx, q.hy, q.high, q.kg)
        a, names = VB._arrays(parts, SimpleNamespace(axles=[]), {})
        a["spray"][:] = 0.0
        o = _own(scene, name + "pallet fork", vehicles._mesh("FR crane fork", a, names, []), ob, F, number)
        root = scene.objects.get(job.truck)
        for key, x in vehicles.numbers(vehicles.spec(root), vehicles._library(vehicles.spec(root), root.type != "MESH")).items():
            o[key] = x
        obs.append(o)
    else:
        mat = lifting_rig._mat(gear.kind, gear.colour)
        steel = lifting_rig._mat("chain")
        still = gear_looks.mesh("FR sling ends", SH.join(*gear.still), np.eye(4), "shackle" if gear.kind == "chain" else mat)
        obs.append(_own(scene, name + "sling ends", still, ob, F, number))
        o = _own(scene, name + "slings", _slings(gear, mat), ob, F, number)
        obs.append(o)
        ring = np.clip(job.motion.ring, 0, gear.rig)
        H = np.array([h for h, _v in gear.shapes])
        rows = _few(f0, np.interp(ring, H, 10.0 * np.arange(len(H))))
        _write(_channelbag(o.data.shape_keys, "KEY"), "eval_time", 0, rows)
        bar, long, wide = gear.link
        me = gear_looks.mesh("FR crane ring", SH.master_link(bar, long, wide).moved(_rise(long / 2)), np.eye(4), steel)
        o = _own(scene, name + "ring", me, ob, F, number)
        obs.append(o)
        cb = _channelbag(o, "OBJECT")
        o.rotation_mode = "XYZ"
        _write(cb, "location", 2, _few(f0, G.low_of(ring, long)))
        _write(cb, "rotation_euler", 0, _few(f0, G.tilt_of(ring, long)))
    k.crane_sets.append((ob.name, f0, obs))


def _rise(z):
    M = np.eye(4)
    M[2, 3] = z
    return M


def _few(f0: int, v) -> list:
    """Keys of a number per frame, those where it only stands left out."""
    v = np.asarray(v, float)
    d = np.r_[True, np.abs(np.diff(v)) > 1e-6, True]
    return [(f0 + i, float(x), "LINEAR", "AUTO") for i, x in enumerate(v) if d[i] or d[i + 1]]


def _slings(gear, mat):
    V = gear.shapes[0][1]
    me = bpy.data.meshes.new("FR crane slings")
    me.from_pydata(V.tolist(), [], gear.faces.tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    o = bpy.data.objects.new("fr sling keys", me)
    try:
        for i, (_h, S) in enumerate(gear.shapes):
            key = o.shape_key_add(name=f"ring {i}", from_mix=False)
            key.interpolation = "KEY_LINEAR"
            key.data.foreach_set("co", S.astype("f4").ravel())
    finally:
        bpy.data.objects.remove(o)
    me.shape_keys.use_relative = False
    return me


def shown(sets) -> None:
    """A thing lifted more than once: only the set of the lift that is on."""
    from .animation import _channelbag, _write
    by = {}
    for name, f, obs in sets:
        by.setdefault(name, []).append((f, obs))
    for rows in by.values():
        rows.sort(key=lambda r: r[0])
        for i, (f, obs) in enumerate(rows if len(rows) > 1 else ()):
            end = rows[i + 1][0] if i + 1 < len(rows) else None
            keys = [(1, float(i > 0), "CONSTANT", "AUTO")] if f > 1 or not i else []
            keys += [(f, 0.0, "CONSTANT", "AUTO")] if i else []
            keys += [(end, 1.0, "CONSTANT", "AUTO")] if end is not None else []
            for o in obs:
                cb = _channelbag(o, "OBJECT")
                _write(cb, "hide_viewport", 0, keys)
                _write(cb, "hide_render", 0, keys)


def remove(scene) -> None:
    obs = [o for o in scene.objects if MARK in o]
    if not obs:
        return
    meshes = {o.data for o in obs if o.data is not None}
    acts = {a.action for x in (*obs, *(m.shape_keys for m in meshes if m.shape_keys is not None)) for a in (x.animation_data,) if a is not None and a.action is not None}
    bpy.data.batch_remove(obs)
    bpy.data.batch_remove([m for m in meshes if not m.users])
    bpy.data.batch_remove([a for a in acts if not a.users])
