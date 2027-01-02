"""The large-street path of blender.buildings (1050b).

One collection per town. The independent tiles of 1018 plans stay in the
project, but only the houses in the film need Blender data. Build works
from evaluated cameras, after camera steps and hand keys have settled.
"""
from __future__ import annotations

import hashlib
import json
import math

import bpy
import numpy as np

from ..core import building as B, building_town as T
from . import buildings, compat

PLANS = "fr_town_plans"
INDEX = "fr_town_index"
ADDRESS = "fr_town_address"
DRAWING = "fr_town_drawing"


def towns(scene):
    return [c for c in scene.collection.children_recursive if c.library is None and PLANS in c]


def path(scene):
    """One view per different picture. Include cuts, animated lenses, parents and constraints."""
    camera = scene.camera
    if camera is None:
        return []
    r = scene.render
    old, sub = scene.frame_current, scene.frame_subframe
    views = {}
    try:
        for frame in range(scene.frame_start, scene.frame_end+1):
            scene.frame_set(frame)
            cam = scene.camera
            if cam is None or cam.type != "CAMERA":
                return []
            world = cam.matrix_world.normalized()
            eye = tuple(world.translation)
            clip = None
            if cam.data.type in ("PERSP", "ORTHO"):
                proj = cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),
                                              x=r.resolution_x, y=r.resolution_y,
                                              scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y)
                clip = T.planes(np.asarray(proj) @ np.asarray(world.inverted_safe()))
            views[eye, None if clip is None else clip.tobytes()] = (eye, clip)
    finally:
        scene.frame_set(old, subframe=sub)
        if scene.camera != camera:
            scene.camera = camera
    return list(views.values())


def _shape(plan, level, address):
    """Use complete local input. A different seed can mean a different wall or garden."""
    local = {k: v for k, v in plan.items() if k not in ("at", "turn", "level", "name")}
    private = not plan.get("made") or plan.get("edits") or plan.get("things")
    raw = json.dumps(local, sort_keys=True, separators=(",", ":")).encode()
    return f"{level}/{address if private else '-'}/{hashlib.sha256(raw).hexdigest()}"


def _discard(objects):
    if not objects:
        return
    meshes = {ob.data for ob in objects if ob.type == "MESH"}
    bpy.data.batch_remove(objects)
    unused = [me for me in meshes if not me.users]
    if unused:
        bpy.data.batch_remove(unused)


def _draw(coll, i, plan, level, key, shared):
    name = f"{coll.name} {i:03d}"
    b = B.from_data(plan)
    source = shared.get(key)
    if source is not None:
        ob = source.copy()
        ob.name = name
        ob.location = (*b.at, b.level)
        ob.rotation_euler.z = math.radians(b.turn)
        coll.objects.link(ob)
    else:
        ob, = buildings.add(b, level, name, coll, joined=True)
        shared[key] = ob
    ob[ADDRESS], ob[DRAWING] = i, key
    ob.hide_select = True
    return ob


def _sync(coll, views):
    """Retain unchanged addresses. Finish drawing replacements before retiring old objects."""
    existing = {ob[ADDRESS]: ob for ob in coll.objects if ADDRESS in ob}
    shared = {ob[DRAWING]: ob for ob in existing.values() if DRAWING in ob}
    wanted = T.visible(json.loads(coll[INDEX]), coll[PLANS], views)
    out = []
    created = []
    try:
        for i, plan, distance in wanted:
            level = buildings.level_at(distance, close=3.)
            key = _shape(plan, level, i)
            if i in existing and existing[i].get(DRAWING) == key:
                out.append(existing.pop(i))
            else:
                ob = _draw(coll, i, plan, level, key, shared)
                out.append(ob)
                created.append(ob)
    except Exception:
        _discard(created)
        raise
    _discard(list(existing.values()))
    return out


def make(scene, houses, name="Building", collection=None):
    if reason := compat.blocked(scene):
        raise RuntimeError(reason)
    index, plans = T.split(houses)
    views = path(scene)
    coll = bpy.data.collections.new(name)
    coll[PLANS] = plans
    coll[INDEX] = json.dumps(index)
    try:
        out = _sync(coll, views)
    except Exception:
        del coll[PLANS], coll[INDEX]
        raise
    (collection or scene.collection).children.link(coll)
    return out


def after_build(scene):
    found = towns(scene)
    if not found or compat.blocked(scene):
        return
    views = path(scene)
    for coll in found:
        _sync(coll, views)
