"""The large-street path of blender.buildings (1050b).

One collection per town. The independent tiles of 1018 plans stay in the
project, but only the houses in the film need Blender data. Build works
from evaluated cameras, after camera steps and hand keys have settled.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import math

import bpy
import numpy as np

from ..core import building as B, building_town as T
from . import compat, live_made

PLANS = "fr_town_plans"
INDEX = "fr_town_index"
ADDRESS = "fr_town_address"
DRAWING = "fr_town_drawing"
WORK = "fr_town_view"


def towns(scene):
    return [c for c in scene.collection.children_recursive if c.library is None and PLANS in c]


def _projection(scene, cam):
    r = scene.render
    if cam.data.type not in ("PERSP", "ORTHO"):
        return None
    dg = bpy.context.evaluated_depsgraph_get()
    settings = getattr(scene, "fresing", None)
    anim = settings.animations.get(settings.anim_baked) if settings and settings.anim_baked else None
    if anim is None:
        return np.asarray(cam.calc_matrix_camera(dg, x=r.resolution_x, y=r.resolution_y,
                                                 scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y))
    return _film_projection(dg, cam, anim)


def _film_projection(dg, cam, anim):
    """Match the queue's sensor fit for square and upright films without altering the camera."""
    from . import camera_moves

    data = cam.data
    shape = camera_moves.Shape(anim, data)
    proj = np.array(cam.calc_matrix_camera(dg, x=round(900*shape.aspect), y=900))
    if not shape.mode or data.get(camera_moves.SHAPED) == shape.mode:
        return proj
    # In sensor units Blender shifts the picture by the same amount on both axes.
    vertical = shape.fit == "VERTICAL"
    height = 1. if vertical else 1./shape.aspect
    width = height*shape.aspect
    ortho = data.type == "ORTHO"
    scale = data.ortho_scale*shape.ortho if ortho else (shape.height if vertical else shape.width)/data.lens
    proj[0, 0], proj[1, 1] = 2./(width*scale), 2./(height*scale)
    axis, sign = (3, -2.) if ortho else (2, 2.)
    proj[0, axis], proj[1, axis] = sign*data.shift_x/width, sign*data.shift_y/height
    return proj


def _curves(owner, paths):
    """Ordinary F-curves only. Anything else needs the whole scene evaluated."""
    from . import animation

    ad = owner.animation_data
    if not ad:
        return []
    if ad.drivers or ad.nla_tracks or ad.action_influence != 1 or ad.action_blend_type != "REPLACE":
        return None
    if not ad.action:
        return []
    bag = animation._bag(owner)
    if bag is None or len(ad.action.layers) != 1:
        return None
    keys = [fc for fc in bag.fcurves if not (fc.mute or (fc.group and fc.group.mute) or fc.is_empty)]
    return keys if all(fc.data_path in paths for fc in keys) else None


def _simple(scene, cam):
    """Read ordinary camera keys without moving every machine part on every frame."""
    from mathutils import Matrix

    r = scene.render
    if (cam.parent or cam.constraints or any(m.camera for m in scene.timeline_markers)
            or r.frame_map_old != r.frame_map_new or cam.rotation_mode == "AXIS_ANGLE"
            or any(cam.delta_location) or any(cam.delta_rotation_euler)
            or tuple(cam.delta_rotation_quaternion) != (1., 0., 0., 0.)
            or min(cam.scale) <= 0 or min(cam.delta_scale) <= 0):
        return None
    rotation = "rotation_quaternion" if cam.rotation_mode == "QUATERNION" else "rotation_euler"
    values = {"location": cam.location.copy(), rotation: getattr(cam, rotation).copy()}
    keys = _curves(cam, values)
    data = cam.data
    optics = _curves(data, {"lens", "ortho_scale", "dof.focus_distance", "dof.aperture_fstop"})
    if keys is None or optics is None or any(fc.array_index >= len(values[fc.data_path]) for fc in keys):
        return None
    projection = _projection(scene, cam)
    field = "ortho_scale" if data.type == "ORTHO" else "lens"
    zoom = next((fc for fc in optics if fc.data_path == field), None)
    base = getattr(data, field)
    prop = data.bl_rna.properties[field]

    def frames():
        for frame in range(scene.frame_start, scene.frame_end+1):
            for fc in keys:
                values[fc.data_path][fc.array_index] = fc.evaluate(frame)
            proj = projection
            if zoom is not None and projection is not None:
                # A lens change scales the field but leaves clip planes and sensor shift alone.
                value = max(prop.hard_min, min(prop.hard_max, zoom.evaluate(frame)))
                proj = projection.copy()
                ratio = base/value if field == "ortho_scale" else value/base
                proj[0, 0] *= ratio
                proj[1, 1] *= ratio
            rot = values[rotation]
            if rotation == "rotation_quaternion":
                rot = rot.normalized()
            yield Matrix.LocRotScale(values["location"], rot, None), proj
            if not keys and zoom is None:
                break
    return frames()


def _evaluated(scene, camera):
    """Cuts, driven lenses and cameras on moving machines need Blender's dependency graph."""
    old, sub = scene.frame_current, scene.frame_subframe
    try:
        for frame in range(scene.frame_start, scene.frame_end+1):
            scene.frame_set(frame)
            cam = scene.camera
            yield cam.matrix_world.normalized(), _projection(scene, cam)
    finally:
        scene.frame_set(old, subframe=sub)
        if scene.camera != camera:
            scene.camera = camera


def path(scene):
    """One view per different picture. Include cuts, animated lenses, parents and constraints."""
    camera = scene.camera
    if camera is None or camera.type != "CAMERA":
        return []
    views = {}
    for world, proj in _simple(scene, camera) or _evaluated(scene, camera):
        eye = tuple(world.translation)
        clip = T.planes(proj @ np.asarray(world.inverted_safe())) if proj is not None else None
        views[eye, None if clip is None else clip.tobytes()] = (eye, clip)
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
    from . import buildings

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
        if level in ("light", "block"):
            from . import building_looks

            def finish(field, choice, age):
                if field in buildings.LK.OWN or level == "light" and field in ("roof", "wall"):
                    return buildings.material(field, choice, age)
                return building_looks.distant(field, choice, age)
            ob, = buildings._add(b, level, name, coll, joined=True, finish=finish)
        else:
            ob, = buildings.add(b, level, name, coll, joined=True)
        shared[key] = ob
    ob[ADDRESS], ob[DRAWING] = i, key
    ob.hide_select = True
    return ob


def _sync(coll, views):
    """Retain unchanged addresses. Finish drawing replacements before retiring old objects."""
    from . import buildings

    _discard([ob for ob in coll.objects if WORK in ob])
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
    watch()
    return out


def after_build(scene):
    found = towns(scene)
    if not found or compat.blocked(scene):
        return
    views = path(scene)
    for coll in found:
        _sync(coll, views)
    watch()


@lru_cache(maxsize=1)
def _working_plans(text):
    """Reuse just this square between timer ticks. No Blender references."""
    return T.decode(text)


def work_tile(coll, key, limit=None):
    """Fill just the missing addresses, never duplicate a film house or save a view mesh."""
    _discard([ob for ob in coll.objects if WORK in ob and ob[WORK] != key])
    if key is None or key not in coll[PLANS]:
        return False
    occupied = {ob[ADDRESS] for ob in coll.objects if ADDRESS in ob}
    shared = {ob[DRAWING]: ob for ob in coll.objects if WORK in ob}
    with live_made.updating():
        for i, _, plan in _working_plans(coll[PLANS][key]):
            if i in occupied:
                continue
            if limit == 0:
                return True
            ob = _draw(coll, i, plan, "light", _shape(plan, "light", i), shared)
            ob[WORK] = key
            ob.hide_render = True
            ob.is_runtime_data = ob.data.is_runtime_data = True
            live_made.made("objects", ob)
            live_made.made("meshes", ob.data)
            if limit is not None:
                limit -= 1
    return False


def before_save():
    """Undo restores the objects but can lose the Blender flag that keeps them out of a save."""
    for coll in bpy.data.collections:
        if coll.library is None and PLANS in coll:
            for ob in coll.objects:
                if WORK in ob and ob.library is None:
                    for part in (ob, ob.data):
                        if not part.is_runtime_data:
                            part.is_runtime_data = True


def _focus(windows):
    """Centre of the largest working 3D view. No extra houses in camera view."""
    views = []
    for window in windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                rv = area.spaces.active.region_3d
                if rv and rv.view_perspective != "CAMERA" and rv.view_distance <= T.SIZE:
                    views.append((area.width*area.height, rv))
    if views:
        rv = max(views, key=lambda pair: pair[0])[1]
        return T.tile(*rv.view_location[:2])
    return None


# A pause on one square before drawing. Never keep Blender references over undo or load.
_seen = {}


def tick():
    if live_made.undoing() or bpy.app.is_job_running("RENDER"):
        return .4
    active = False
    by_scene = {}
    for win in bpy.context.window_manager.windows:
        by_scene.setdefault(win.scene, []).append(win)
    for scene, windows in by_scene.items():
        found = towns(scene)
        if not found:
            continue
        active = True
        if any(w.screen.is_animation_playing for w in windows) or compat.blocked(scene):
            continue
        key = _focus(windows)
        uid = scene.session_uid
        if _seen.get(uid) == (key, True):
            continue
        if _seen.get(uid) != (key, False):
            _seen[uid] = (key, False)
            continue
        for coll in found:
            if work_tile(coll, key, limit=1):
                return .05
        _seen[uid] = (key, True)
    return .4 if active else None


def watch():
    _seen.clear()
    _working_plans.cache_clear()
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=.4)


def stop():
    _seen.clear()
    _working_plans.cache_clear()
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
