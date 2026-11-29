"""Study 0396 A: what Blender updates at each frame change on the stress model with a moving Simple sea (which IDs the
depsgraph reports, and the cost when each suspect is switched off).

    ~/venv/bin/python tasks/0396/probe_updates.py <folder with stress_topside.step>   -> results/probe_updates.json
"""
import collections
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import surroundings, world  # noqa: E402


def cost(sc, n=30):
    sc.frame_set(1)
    t0 = time.perf_counter()
    for f in range(2, 2 + n):
        sc.frame_set(f)
    return round((time.perf_counter() - t0) / n * 1000, 2)


bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.fresing.import_step(filepath=os.path.join(sys.argv[1], "stress_topside.step"), quality="draft")
sc = bpy.context.scene
s = sc.fresing
s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "ROUGH"
world.apply(sc, s)
bpy.context.view_layer.update()
seen = collections.Counter()


def h(scene, dg):
    for u in dg.updates:
        seen[(type(u.id).__name__, u.is_updated_geometry, u.is_updated_transform, u.is_updated_shading)] += 1


bpy.app.handlers.depsgraph_update_post.append(h)
sc.frame_set(2)
sc.frame_set(3)
bpy.app.handlers.depsgraph_update_post.remove(h)
out = dict(updates_two_frames={f"{k[0]} geom={k[1]} xform={k[2]} shading={k[3]}": v for k, v in seen.items()})
# who has animation data / drivers?
anim = collections.Counter()
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.node_groups, bpy.data.worlds, bpy.data.meshes, bpy.data.scenes):
    for idb in coll:
        ad = getattr(idb, "animation_data", None)
        nt = getattr(idb, "node_tree", None)
        if ad and (ad.drivers or ad.action):
            anim[f"{type(idb).__name__}: {len(ad.drivers)} drivers{' + action' if ad.action else ''}"] += 1
        if nt is not None and nt.animation_data and nt.animation_data.drivers:
            anim[f"{type(idb).__name__} node tree: {len(nt.animation_data.drivers)} drivers ({idb.name})"] += 1
out["animated"] = dict(anim)
out["frame_ms_as_made"] = cost(sc)
# switch suspects off one by one
w = sc.world
if w and w.node_tree and w.node_tree.animation_data:
    for fc in w.node_tree.animation_data.drivers:
        fc.mute = True
    out["frame_ms_world_drivers_muted"] = cost(sc)
for m in bpy.data.materials:
    if m.node_tree and m.node_tree.animation_data:
        for fc in m.node_tree.animation_data.drivers:
            fc.mute = True
out["frame_ms_material_drivers_muted_too"] = cost(sc)
for ob in bpy.data.objects:
    if ob.get(surroundings.TAG) and ob.animation_data:
        for fc in ob.animation_data.drivers:
            fc.mute = True
out["frame_ms_surroundings_object_drivers_muted_too"] = cost(sc)
for m in bpy.data.materials:                 # unmute again, then switch the surroundings' modifiers off one object at a time
    if m.node_tree and m.node_tree.animation_data:
        for fc in m.node_tree.animation_data.drivers:
            fc.mute = False
envs = [o for o in bpy.data.objects if o.get(surroundings.TAG)]
out["surroundings_objects"] = {o.name: [f"{m.type}:{getattr(m, 'node_group', None) and m.node_group.name}" for m in o.modifiers]
                               + [f"points={len(o.data.vertices)}" if o.type == "MESH" else o.type] for o in envs}
for o in envs:
    mods = [m for m in o.modifiers if m.show_viewport]
    if not mods:
        continue
    for m in mods:
        m.show_viewport = False
    out[f"frame_ms_without_modifiers_of {o.name}"] = cost(sc)
    for m in mods:
        m.show_viewport = True
# the drivers taken away (not only muted): the node trees keep no animation data
for m in bpy.data.materials:
    if m.node_tree and m.node_tree.animation_data:
        m.node_tree.animation_data_clear()
out["frame_ms_material_drivers_removed"] = cost(sc)
# and the hull foam's Geometry Nodes object hidden (it reads the scene time)
hf = bpy.data.objects.get("FR Sea: hull foam")
if hf is not None:
    hf.hide_viewport = True
    out["frame_ms_drivers_removed_hull_foam_hidden"] = cost(sc)
    hf.hide_viewport = False
# the app's Python handlers: time each one over 30 frame changes
spent = collections.Counter()
for lst_name in ("frame_change_pre", "frame_change_post", "depsgraph_update_pre", "depsgraph_update_post"):
    lst = getattr(bpy.app.handlers, lst_name)
    for i, fn in enumerate(list(lst)):
        def wrap(*a, _fn=fn, _n=f"{lst_name}: {getattr(fn, '__module__', '?')}.{getattr(fn, '__name__', '?')}"):
            t0 = time.perf_counter()
            try:
                return _fn(*a)
            finally:
                spent[_n] += time.perf_counter() - t0
        lst[i] = wrap
total = cost(sc)
out["frame_ms_with_handlers_timed"] = total
out["handler_ms_per_frame"] = {k: round(v / 31 * 1000, 2) for k, v in spent.most_common(12)}
s.sea_moving = False
world.apply(sc, s)
spent.clear()
out["frame_ms_still_sea"] = cost(sc)
out["handler_ms_per_frame_still_sea"] = {k: round(v / 31 * 1000, 2) for k, v in spent.most_common(6)}
print(out)
common.save("probe_updates", dict(model="stress model (invented topside), Draft, Simple sea Rough", **out))
