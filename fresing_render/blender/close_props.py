"""The Close-up forms of the props (task 0918): those ``core/props_detail.CLOSE`` has a shape for. A prop needs no mark: its
kind stands on it (``fr_prop``), so the props of older projects get them too. The assets pack's props keep their own."""

from __future__ import annotations

import numpy as np

from ..core import props_detail as P
from . import surroundings as sur
from .close_up import Source, Thing


def _things(ob, _near) -> list:
    from . import assets_scene
    kind = ob.get(sur.PROP_TAG)
    if kind not in P.CLOSE or assets_scene.is_pack(ob.data):
        return []
    lo, hi = P.CLOSE[kind].box
    return [Thing("prop", {"kind": kind}, box=np.array([lo, hi], float))]


def make(recipe: dict, have: list):
    from . import close_looks, lifting_wrap
    m = P.CLOSE[recipe["kind"]].shape()
    from ..core import gear_hardware as HW
    rows = HW.by_look(m)
    me = lifting_wrap.mesh_of("close-up", [(1, i, p) for i, (_k, p) in enumerate(rows)])
    names = P.CLOSE[recipe["kind"]].looks
    for k, _p in rows:
        me.materials.append(close_looks.prop(names[k]))
    close_looks.wear(me, m, rows)
    return me


def camera_near(scene, ob, name: str, away: float = 1.5):
    """A camera at eye height ``away`` m from a prop's front: for the test tour and the PC check."""
    import bpy
    from mathutils import Vector
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    scene.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_start = 35.0, 0.02
    bpy.context.view_layer.update()
    P = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mid = sum(P, Vector()) / 8
    front = (ob.matrix_world.to_3x3() @ Vector((-0.35, -1.0, 0.0))).normalized()
    cam.location = mid + front * away + Vector((0, 0, 0.75))
    cam.rotation_euler = (mid + Vector((0, 0, 0.08)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    bpy.context.view_layer.update()
    return cam


def check_near(scene, at_least: int = 1) -> str:
    """The picture of the active camera shows Close-up forms, the 3D view does not, and nothing of them is left. In words;
    raises with a plain reason."""
    from . import close_up
    was = close_up.counts()
    n = close_up.still(scene, (1920, 1080))
    try:
        if n < at_least:
            raise RuntimeError(f"{n} things from near in the picture, expected {at_least} or more")
        if close_up.in_view():
            raise RuntimeError("the 3D view shows the fine shapes without being asked")
        tris = sum(close_up._triangles(f.data) for f in close_up.forms().values())
    finally:
        close_up.drop()
    if close_up.counts() != was:
        raise RuntimeError("something of the fine shapes stayed in the project")
    return f"{n} from near ({tris:,} triangles), nothing of it left in the project"


CLOSE_UP = (Source("prop", make, tag=sur.PROP_TAG, things=_things),)
