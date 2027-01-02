"""One automatic vehicle detail choice for an entire film (1048a).

Check every frame, including cuts, zooms and moving parents. A vehicle that
comes close even once keeps Near. The Film socket is separate from the
user's Level, so taking the film off cannot lose a manual override.
"""
from __future__ import annotations

import json
import math

import numpy as np

from . import boats, vehicles as B


def _groups(scene):
    for root in scene.objects:
        if root.library is not None:
            continue
        if B.TEXT in root:
            mods = [o.modifiers.get(B.GROUP) for o in B._own_objects(root)]
            mods = [m for m in mods if m and m.node_group and m.node_group.get("fr_version") == B.DETAIL_VERSION]
            # An earlier project can share the upgraded group with a new
            # vehicle but have no extra meshes. Leave its live settings alone.
            if mods and any(B._slot(m, "Distant").value or B._slot(m, "Film").value for m in mods):
                yield root, mods
        elif boats.TEXT in root and root.get(boats.LEVEL) in ("near", "distant"):
            yield root, []


def _set(scene, root, mods, far):
    if not mods:
        level = "distant" if far else "near"
        if root.get(boats.LEVEL) != level:
            # Same pieces and lamps, including attachments and animation. Only
            # their geometry changes. Do not remake lights during Build.
            boats._put(scene, root, boats.spec(root), level)
        return
    for m in mods:
        slot = B._slot(m, "Film")
        choice = 0 if far is None else B.LEVELS["DISTANT" if far else "NEAR"]
        if slot.value != choice:
            # Same interface and socket identifiers as the live group.
            m.node_group = B.node_group(film=far is not None)
            B._slot(m, "Film").value = choice
            m.id_data.update_tag()


def clear(scene):
    for root, mods in _groups(scene):
        _set(scene, root, mods, None)


def _radius(root, mods):
    if mods:
        shape = B._slot(mods[0], "Near").value
        if shape is None or shape.get(B.PART + "_level", "").partition(":")[0] == "full" or any(not B._slot(m, "Distant").value for m in mods):
            return math.inf
        size = json.loads(shape["fr_vehicle_meta"])["size"]
        # The origin is at the front axle. Size excludes the mirrors.
        return math.hypot(max(abs(size["rear"]), abs(size["front"])), size["width"] / 2, size["height"]) + 1
    sp = boats.spec(root)
    d = boats.SP.design_of(sp)
    if d is None or d.frame is None or sp.get("made") != d.frame.version(sp):
        return math.inf
    size = d.size(sp)
    return math.hypot(max(abs(size.stern), abs(size.bow)), size.width / 2, max(size.height, size.deep))


def _fixed(ob):
    return not (ob.parent or ob.constraints or ob.animation_data)


def _simple(ob, allowed):
    """Only direct transform and lens keys. Other motion needs evaluation."""
    from bpy_extras import anim_utils
    ad = ob.animation_data
    if not ad:
        return True
    if ad.drivers or ad.nla_tracks or not ad.action or not ad.action_slot:
        return False
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    if not bag or any(fc.data_path not in allowed or fc.mute for fc in bag.fcurves):
        return False
    return sum(fc.data_path == "location" for fc in bag.fcurves) in (0, 3)


def _views(scene, end, moving):
    """Ordinary camera keys can be read without evaluating thousands of
    parked vehicles once per frame. Rigs and constrained cameras need Blender.
    """
    from . import rebake
    cam = scene.camera
    if (not moving and not cam.parent and not cam.constraints
            and _simple(cam, {"location", "rotation_quaternion", "rotation_euler"})
            and _simple(cam.data, {"lens", "dof.focus_distance", "ortho_scale"})
            and not any(m.camera for m in scene.timeline_markers)):
        for frame in range(1, end + 1):
            at = rebake._fcurve_values(cam, "location", 3, frame)
            lens = rebake._fcurve_values(cam.data, "lens", 1, frame)
            yield cam, (np.array(at) + cam.delta_location[:] if at else cam.matrix_world.translation[:]), lens[0] if lens else cam.data.lens
        return
    for frame in range(1, end + 1):
        scene.frame_set(frame)
        cam = scene.camera
        yield cam, cam.matrix_world.translation[:], cam.data.lens


def bake(scene, end):
    groups = list(_groups(scene))
    if not groups:
        return
    if scene.camera is None:
        clear(scene)
        return
    roots = [r for r, _ in groups]
    radius = np.array([_radius(*g) for g in groups])
    moving = [i for i, r in enumerate(roots) if not _fixed(r)]
    positions = np.array([r.matrix_world.translation[:] for r in roots])
    scale = np.array([max(abs(x) for x in r.matrix_world.to_scale()) for r in roots])
    far = np.isfinite(radius)
    start, sub = scene.frame_current, scene.frame_subframe
    pixels = max(scene.render.resolution_x, scene.render.resolution_y) * scene.render.resolution_percentage / 100
    try:
        for cam, at, lens in _views(scene, end, moving):
            if cam.data.type != "PERSP":
                far[:] = False
                break
            for i in moving:
                world = roots[i].matrix_world
                positions[i] = world.translation
                scale[i] = max(abs(x) for x in world.to_scale())
            sensor = cam.data.sensor_height if cam.data.sensor_fit == "VERTICAL" else cam.data.sensor_width
            distance = np.linalg.norm(positions - at, axis=1) - radius * scale
            far &= distance > B.DISTANT_FROM * scale * max(1., lens / 35 * 36 / sensor * max(1., pixels / 1920))
            if not far.any():
                break
    finally:
        if scene.frame_current != start or scene.frame_subframe != sub:
            scene.frame_set(start, subframe=sub)
    for (root, mods), use in zip(groups, far):
        _set(scene, root, mods, use)
