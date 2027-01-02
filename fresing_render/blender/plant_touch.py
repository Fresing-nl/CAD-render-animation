"""Read the built film once. Only affected feet get strips in a static lookup mesh."""
import bpy
import numpy as np

from ..core import plant_motion as motion
from . import build, live_made, maker_scatter as MS, maker_world_parts, water_edge


def planters(scene):
    return [o for o in scene.objects if o.get(maker_world_parts.KEY) == "Seasonal plants"
            and o.type == "MESH" and "fr_strip" in o.data.attributes and o.modifiers.get("Plants") is not None]


def clear(scene):
    for ob in planters(scene):
        me = ob.data
        mod = ob.modifiers["Plants"]
        # Keep the same hidden data blocks for rebuild and undo.
        table = MS.get_input(mod, "Contacts")
        if table is not None:
            table.data.clear_geometry()
            table.data.update()
            me.attributes["fr_strip"].data.foreach_set("vector", np.zeros(len(me.vertices)*3, np.float32))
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


def _write(ob, field, frames, fps, step):
    """Row zero is calm. Trim leading zeros and constant tails (e.g. tracks).
    No per-frame RNA writes into a mesh being read by the dependency graph.
    """
    touched = field.touches.keys() | field.edges.keys()
    if not touched:
        return
    me = ob.data
    mod = ob.modifiers["Plants"]
    table = MS.get_input(mod, "Contacts")
    if table is None:
        data = live_made.made("meshes", bpy.data.meshes.new("FR contact map"))
        table = live_made.made("objects", bpy.data.objects.new("FR contact map", data))
        table.hide_viewport = table.hide_render = table.hide_select = True
        ob.users_collection[0].objects.link(table)
        MS.set_input(mod, "Contacts", table)
    MS.set_input(mod, "Interval", float(step))
    strips = np.zeros((len(me.vertices), 3), np.float32)
    rows = [np.zeros((1, 6), np.float32)]
    offset = 1
    seconds = frames/fps
    for i in sorted(touched):
        values = motion.response(seconds, field.touches[i], field.soft[i])
        if i in field.parked:
            hold = field.parked[i]
            values[values[:, 2] < hold[2]] = hold
        edges = field.edges[i]
        fixed = edges.get(-1, (np.inf, 0., 0., 0.))
        planes = np.tile(fixed[1:], (len(frames), 1))
        for index, edge in edges.items():
            if index >= 0 and edge[0] < fixed[0]:
                planes[index] = edge[1:]
        data = np.column_stack((values, planes)).astype(np.float32)
        data[np.abs(data) < .0001] = 0
        changes = np.flatnonzero(np.any(np.diff(data, axis=0), axis=1))
        start, end = (changes[0], changes[-1]+1) if changes.size else (0, 0)
        strips[i] = offset, start, end-start
        rows.append(data[start:end+1])
        offset += end-start+1
    all_rows = np.concatenate(rows)
    mesh = table.data
    mesh.vertices.add(len(all_rows))
    mesh.vertices.foreach_set("co", all_rows[:, :3].ravel())
    edge = mesh.attributes.get("fr_stop") or mesh.attributes.new("fr_stop", "FLOAT_VECTOR", "POINT")
    edge.data.foreach_set("vector", all_rows[:, 3:].ravel())
    mesh.update()
    me.attributes["fr_strip"].data.foreach_set("vector", strips.ravel())
    me.update()


def bake(scene, end):
    plants = planters(scene)
    if not plants:
        return
    clear(scene)
    if hasattr(scene, "fresing") and not scene.fresing.maker.plant_touch:
        return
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
    step = max(1, round(fps/12))
    frames = np.arange(1, end+step, step)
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
                scene.frame_set(min(end, int(frame)))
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
            _write(ob, field, frames, fps, step)
        finally:
            mod.show_viewport = shown
            scene.frame_set(original)
