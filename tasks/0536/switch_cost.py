"""Task 0536: what a unit switch costs on a big scene, and whether it touches parts (bpy as a module, no app).

Run: ~/venv/bin/python tasks/0536/switch_cost.py [objects]
A scene of N objects (default 11,228, the stress model's count; one shared mesh per 50 objects, a parent chain per 10,
a driver on every 20th object – what a model with joints looks like to Blender). Then:
1. Blender's own scene units switched (Metric/mm -> Imperial/in and back): time, what the depsgraph says changed.
2. An app-only switch (a value in a Python dict / the settings file) + a redraw tag: time.
3. Whether a switch marks a saved project as changed (bpy.data.is_dirty) – opened, switched, asked.
"""
import os
import sys
import tempfile
import time

import bpy

N = int(sys.argv[1]) if len(sys.argv) > 1 else 11228
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
meshes = []
for i in range(N // 50 + 1):
    me = bpy.data.meshes.new(f"m{i}")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
    meshes.append(me)
obs = []
for i in range(N):
    ob = bpy.data.objects.new(f"part {i}", meshes[i // 50])
    sc.collection.objects.link(ob)
    if i % 10:
        ob.parent = obs[-1]
    ob.location = (i * 0.001, 0, 0)
    obs.append(ob)
for i in range(0, N, 20):
    d = obs[i].driver_add("location", 2).driver
    d.type = "SCRIPTED"
    d.expression = "frame * 0.001"
bpy.context.view_layer.update()

seen = {}


def handler(scene, depsgraph):
    seen["objects"] = seen.get("objects", 0) + sum(1 for u in depsgraph.updates if isinstance(u.id, bpy.types.Object))
    seen["geometry"] = seen.get("geometry", 0) + sum(1 for u in depsgraph.updates if u.is_updated_geometry)
    seen["transform"] = seen.get("transform", 0) + sum(1 for u in depsgraph.updates if u.is_updated_transform)
    seen["ids"] = seen.get("ids", 0) + len(depsgraph.updates)


bpy.app.handlers.depsgraph_update_post.append(handler)
us = sc.unit_settings
us.system, us.length_unit = "METRIC", "MILLIMETERS"
bpy.context.view_layer.update()
seen.clear()


def timed(label, fn, reps=5):
    ts = []
    for _ in range(reps):
        seen.clear()
        t = time.perf_counter()
        fn()
        bpy.context.view_layer.update()
        ts.append(time.perf_counter() - t)
    print(f"{label}: {min(ts) * 1000:.2f} ms (best of {reps}), depsgraph updates seen: {dict(seen) or 'none'}")


def flip():
    if us.system == "METRIC":
        us.system, us.length_unit = "IMPERIAL", "INCHES"
    else:
        us.system, us.length_unit = "METRIC", "MILLIMETERS"


print(f"scene: {N} objects, {len(meshes)} meshes, {N // 20} drivers")
timed("baseline: an update with nothing changed", lambda: None)
timed("Blender's scene units flipped (system + length unit)", flip)
timed("one object moved (for scale)", lambda: setattr(obs[5], "location", (1, 2, 3)))
APP = {"length": "mm"}
timed("app-only: a value in Python changed (+ no tag)", lambda: APP.__setitem__("length", "in"))

path = os.path.join(tempfile.mkdtemp(), "u.blend")
bpy.ops.wm.save_as_mainfile(filepath=path)
bpy.ops.wm.open_mainfile(filepath=path)
print("after open: is_dirty =", bpy.data.is_dirty)
bpy.context.scene.unit_settings.system = "IMPERIAL"
print("after scene.unit_settings.system set from Python: is_dirty =", bpy.data.is_dirty)
