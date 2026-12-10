"""Prep 0403 – what the rig's sine modifiers cost per frame change (Blender as a module), throw-away.
Run: ~/venv/bin/python tasks/0403_prep/proto/rig_cost.py"""
import json, math, os, sys, time
import bpy

def channel(scene, ob, path, i, n):
    fc = ob.driver_add(path, i)
    d = fc.driver; d.type = "SCRIPTED"
    for nm, pr in (("f", "render.fps"), ("b", "render.fps_base")):
        v = d.variables.new(); v.name = nm; v.targets[0].id_type = "SCENE"; v.targets[0].id = scene
        v.targets[0].data_path = pr
    d.expression = "frame * b / f + 10.0"
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    g = fc.modifiers.new("GENERATOR"); g.use_additive = False; g.coefficients = (0.0, 0.0)
    for k in range(n):
        m = fc.modifiers.new("FNGENERATOR"); m.function_type = "SIN"; m.use_additive = True
        m.amplitude = 0.01; m.phase_multiplier = -(0.3 + 0.05 * k); m.phase_offset = k

out = {}
for n in (20, 40, 64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    ob = bpy.data.objects.new("v", None); sc.collection.objects.link(ob)
    for p, i in (("location", 2), ("rotation_euler", 0), ("rotation_euler", 1)):
        channel(sc, ob, p, i, n)
    for j in range(200):                                # 200 boxes riding on it
        c = bpy.data.objects.new(f"c{j}", None); sc.collection.objects.link(c); c.parent = ob
    t = time.perf_counter()
    for f in range(1, 201):
        sc.frame_set(f)
    out[n] = round((time.perf_counter() - t) / 200 * 1000, 3)
print(json.dumps({"ms_per_frame_by_sines_per_channel": out}))
with open(os.path.join(os.path.dirname(__file__), "..", "results", "rig_cost.json"), "w") as fh:
    json.dump({"machine": "4-core web machine, bpy 5.2.3 module", "ms_per_frame_by_sines_per_channel": out}, fh, indent=1)
