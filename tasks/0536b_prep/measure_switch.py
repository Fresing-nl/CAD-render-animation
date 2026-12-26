"""Prep P0536b: what a units switch costs on a big scene (bpy module, the prototype on prep/0536b-units-choice).

    ~/venv/bin/python tasks/0536b_prep/measure_switch.py [objects]

11,228 objects (225 meshes shared, parent chains of 10, like study 0536's switch_cost.py), saved and opened again; then
Metric -> Imperial -> Metric through the operator: time, objects the depsgraph reports, whether the project is marked
changed, and the cost of the load handler.
"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import bpy  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 11228
tmp = tempfile.mkdtemp()
os.environ["FRESING_UNITS_FILE"] = os.path.join(tmp, "fresing_units.json")
os.environ["FRESING_SETTINGS_FILE"] = os.path.join(tmp, "fresing_settings.json")
os.environ["FRESING_USAGE_FILE"] = os.path.join(tmp, "fresing_usage.json")
import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import units_choice as UC  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system, sc.unit_settings.length_unit = "METRIC", "MILLIMETERS"
meshes = []
for i in range(225):
    me = bpy.data.meshes.new(f"m{i}")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    meshes.append(me)
prev = None
for i in range(N):
    ob = bpy.data.objects.new(f"o{i}", meshes[i % 225])
    sc.collection.objects.link(ob)
    if i % 10 and prev is not None:
        ob.parent = prev
    prev = ob
bpy.context.view_layer.update()
p = os.path.join(tmp, "big.blend")
bpy.ops.wm.save_as_mainfile(filepath=p)
t = time.perf_counter()
bpy.ops.wm.open_mainfile(filepath=p)
print(f"open + load handler: {time.perf_counter() - t:.2f} s ({N} objects)")

seen = {"n": 0, "obj": 0, "scene": 0}


def h(scene, depsgraph):
    seen["n"] += 1
    seen["scene"] += depsgraph.id_type_updated("SCENE")
    seen["obj"] += sum(1 for u in depsgraph.updates if isinstance(u.id, bpy.types.Object))
    seen["moved"] = seen.get("moved", 0) + sum(1 for u in depsgraph.updates if u.is_updated_transform)


bpy.app.handlers.depsgraph_update_post.append(h)
for name in ("Imperial", "Metric", "Imperial"):
    dirty0 = bpy.data.is_dirty
    t = time.perf_counter()
    bpy.ops.fresing.units_use(name=name)
    bpy.context.view_layer.update()
    dt = time.perf_counter() - t
    print(f"switch to {name}: {dt * 1000:.0f} ms, scene units {sc.unit_settings.length_unit if False else bpy.context.scene.unit_settings.length_unit}, "
          f"depsgraph updates {seen}, dirty before/after {dirty0}/{bpy.data.is_dirty}")
    seen.update(n=0, obj=0, scene=0, moved=0)
t = time.perf_counter()
UC._after_undo()
print(f"undo handler with nothing to set: {(time.perf_counter() - t) * 1e6:.0f} µs")
t = time.perf_counter()
bpy.ops.wm.open_mainfile(filepath=p)
print(f"open an mm project as an imperial user (load handler sets the scene): {time.perf_counter() - t:.2f} s, "
      f"now {bpy.context.scene.unit_settings.length_unit}, dirty {bpy.data.is_dirty}")
