"""Read the built film once. Only affected plants acquire curves, on the point mesh."""
import bpy
import numpy as np

from ..core import plant_motion as motion
from . import animation, build, maker_world_parts, water_edge

PATH = 'attributes["fr_push"].data['


def planters(scene):
    return [o for o in scene.objects if o.get(maker_world_parts.KEY) == "Seasonal plants"
            and o.type == "MESH" and "fr_push" in o.data.attributes]


def clear(scene):
    for ob in planters(scene):
        me = ob.data
        bag = animation._bag(me)
        if bag is not None:
            for fc in list(bag.fcurves):
                if fc.data_path.startswith(PATH):
                    bag.fcurves.remove(fc)
        me.attributes["fr_push"].data.foreach_set("vector", np.zeros(len(me.vertices)*3, np.float32))
        me.update()


def _kind(o):
    name = str(o.get(build.PROP_NAME) or o.name).lower()
    if o.get("fr_cable_part"):
        return "cable"
    if o.get("fr_track") or name.startswith("track "):
        return "track"
    if "rotor" in name or "helicopter" in name:
        return "rotor"
    if "exhaust" in name:
        return "exhaust"
    if o.get("fr_vehicle") or o.get("fr_vehicle_part") or "lorry" in name or "truck" in name:
        return "vehicle"
    return "solid"


def _boxes(o, transform, cable):
    if cable:
        # The evaluated cable is a tube. Keep successive rings together so the
        # empty space in a loop cannot mow the strip between its two ends.
        from . import paths
        v = np.empty((len(o.data.vertices), 3), np.float32)
        o.data.vertices.foreach_get("co", v.ravel())
        v = v @ transform[:3, :3].T + transform[:3, 3]
        for j in range(0, len(v), paths.SIDES):
            section = v[j:j+2*paths.SIDES]
            yield section.min(0), section.max(0)
    else:
        v = np.asarray(o.bound_box) @ transform[:3, :3].T + transform[:3, 3]
        yield v.min(0), v.max(0)


def _write(me, field, frames, fps):
    from bpy_extras import anim_utils
    if not field.touches:
        return
    ad = me.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new("FR plant contact")
    if ad.action_slot is None:
        ad.action_slot = ad.action.slots.new(id_type="MESH", name=me.name)
    bag = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)
    for i, events in field.touches.items():
        values = motion.response(frames/fps, events, field.soft[i])
        if i in field.parked:
            hold = field.parked[i]
            values[values[:, 2] < hold[2]] = hold
        for axis, line in enumerate(values.T):
            if not line.any():
                continue
            # Keep both ends of a hold and drop its identical interior.
            keep = np.r_[True, np.abs(np.diff(line, 2)) > 1e-6, True][:len(line)]
            fc = bag.fcurves.new(f"{PATH}{i}].vector", index=axis)
            pts = fc.keyframe_points
            pts.add(int(keep.sum()))
            pts.foreach_set("co", np.column_stack((frames[keep], line[keep])).astype(np.float32).ravel())
            pts.foreach_set("interpolation", np.ones(len(pts), np.int32))  # linear
            fc.update()
    me.update_tag()


def bake(scene, end):
    plants = planters(scene)
    if not plants:
        return
    clear(scene)
    actors = []
    for o in scene.objects:
        if o.type != "MESH" or o.get(build.PROP_EXCLUDED):
            continue
        if not (o.get(build.PROP_KIND) == "part" or any(k in o for k in (
                "fr_prop", "fr_item", "fr_vehicle", "fr_vehicle_part", "fr_cable_part", "fr_track"))):
            continue
        kind = _kind(o)
        moving = kind in ("cable", "rotor", "exhaust") or water_edge._moves(o) or bool(o.constraints)
        actors.append((o, kind, moving))
    if not actors:
        return
    fps = scene.render.fps/scene.render.fps_base
    frames = np.unique(np.r_[np.arange(1, end+1, max(1, round(fps/12))), end])
    original = scene.frame_current
    for ob in plants:
        me = ob.data
        roots = np.empty((len(me.vertices), 3), np.float32)
        me.vertices.foreach_get("co", roots.ravel())

        def values(name):
            a = np.empty(len(roots), np.float32)
            me.attributes[name].data.foreach_get("value", a)
            return a

        field = motion.Field(roots, values("fr_height"), values("fr_soft"))
        mod = ob.modifiers.get("Plants")
        if mod is None:
            continue
        shown = mod.show_viewport
        previous = {}
        try:
            mod.show_viewport = False
            inverse = np.array(ob.matrix_world.inverted_safe())
            for j, frame in enumerate(frames):
                scene.frame_set(int(frame))
                dg = bpy.context.evaluated_depsgraph_get()
                for actor, kind, moving in actors:
                    if j and not moving:
                        continue
                    obj = actor.evaluated_get(dg)
                    if obj.hide_render:
                        continue
                    matrix = inverse @ np.array(obj.matrix_world)
                    for k, (lo, hi) in enumerate(_boxes(obj, matrix, kind == "cable")):
                        prev = previous.get((actor, k))
                        velocity = np.zeros(3)
                        if prev is not None:
                            velocity = (lo+hi-prev[0]-prev[1])*.5*fps/(frame-frames[j-1])
                            previous[actor, k] = lo, hi
                            lo, hi = np.minimum(prev[0], lo), np.maximum(prev[1], hi)
                        else:
                            previous[actor, k] = lo, hi
                        if moving:
                            field.visit(j, lo, hi, velocity, kind)
                        else:
                            # Parked parts keep plants down throughout the shot.
                            field.visit(0, lo, hi, velocity, kind, parked=True)
            _write(me, field, frames, fps)
        finally:
            mod.show_viewport = shown
            scene.frame_set(original)
