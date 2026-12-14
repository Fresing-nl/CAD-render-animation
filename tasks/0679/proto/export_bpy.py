"""Task 0679 prototype: a Fresing Render project → Blender 5.2's own glTF and USD exporters + "the machine file".

Runs in Blender as a Python module (the venv's ``bpy``) with this repository's Fresing Render package:

  ~/venv/bin/python export_bpy.py gantry <out dir>               the test gantry, its 4 joints, 3 lead motions
  ~/venv/bin/python export_bpy.py step <file.step> <out dir>     any STEP (the stress model, the 25k ship), no joints

What it writes into <out dir>: ``model.glb`` (export_scene.gltf), ``model.usdc`` (wm.usd_export), ``machine.json``
(the draft machine file, ``machine_file.py``) and ``export.json`` (times, sizes, counts). Nothing here is app code:
the app's own STEP import, joints and lead motions are used as they are; the exporters are Blender's.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "tasks", "0589", "proto"))
sys.path.insert(0, REPO)

import bpy  # noqa: E402

import machine_file  # noqa: E402


def gantry():
    from plc_client_bpy import set_up_model
    from fresing_render.blender import lead_motions as blm
    from fresing_render.core import lead_motions as core
    t0 = time.time()
    sc, _ob = set_up_model(bpy)
    deg = math.pi / 180
    blm.add(sc, "Pick", [core.Row("X", 0.0, -0.5, 0, 50), core.Row("Y", 0.0, -0.3, 0, 50),
                         core.Row("Z", 0.0, -0.15, 50, 100)], seconds=3.0,
            description="Over the pick place, then down")
    blm.add(sc, "Index carousel", [core.Row("Carousel", 0.0, 120 * deg, 0, 100, "LINEAR")], seconds=1.0,
            description="One pocket on")
    blm.add(sc, "Pick and index", [core.ChildRow("Pick", 0, 60, 0, 100, "LINEAR"),
                                   core.ChildRow("Index carousel", 40, 100, 0, 100, "LINEAR")], seconds=4.0,
            description="A composite: Pick, the carousel indexes meanwhile")
    return sc, time.time() - t0


def step(path):
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    t0 = time.time()
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return bpy.context.scene, time.time() - t0


def export(sc, out, prep_s):
    os.makedirs(out, exist_ok=True)
    info = {"prepare s": round(prep_s, 1), "objects": len(sc.objects),
            "meshes": len(bpy.data.meshes),
            "mesh objects": sum(1 for o in sc.objects if o.type == "MESH"),
            "triangles": sum(sum(len(p.vertices) - 2 for p in m.polygons) for m in bpy.data.meshes)}
    # the floor and cameras the app adds stay out of the model file: only the model's own tree
    # The joints' motion nodes are hidden by the app (the eye): with "selected only" Blender's exporters drop them and
    # hang the parts on the frame node (found here). Show them for the export.
    info["hidden empties shown for the export"] = sum(1 for o in sc.objects if o.type == "EMPTY" and o.hide_get())
    for o in sc.objects:
        if o.type == "EMPTY" and o.hide_get():
            o.hide_set(False)
        o.select_set(o.type in {"MESH", "EMPTY"} and not o.name.startswith("FR "))
    glb = os.path.join(out, "model.glb")
    t0 = time.time()
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_extras=True,
                              export_yup=True, export_apply=False, export_animations=False,
                              export_gpu_instances=os.environ.get("FR0679_GPU_INST", "1") == "1")
    info["glTF export s"] = round(time.time() - t0, 2)
    info["glTF MB"] = round(os.path.getsize(glb) / 1e6, 2)
    usd = os.path.join(out, "model.usdc")
    t0 = time.time()
    bpy.ops.wm.usd_export(filepath=usd, selected_objects_only=True, export_animation=False,
                          export_materials=True, generate_preview_surface=True, export_custom_properties=True,
                          use_instancing=True, export_textures_mode="KEEP")
    info["USD export s"] = round(time.time() - t0, 2)
    info["USD MB"] = round(os.path.getsize(usd) / 1e6, 2)
    t0 = time.time()
    doc = machine_file.from_scene(bpy, sc)
    with open(os.path.join(out, "machine.json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    info["machine file s"] = round(time.time() - t0, 3)
    info["machine file kB"] = round(os.path.getsize(os.path.join(out, "machine.json")) / 1e3, 1)
    # the joint values the reader must reproduce: the world place of one part per joint, at two function values
    info["check"] = machine_file.check_points(bpy, sc)
    import resource
    info["peak MB (this process)"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    with open(os.path.join(out, "export.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != "check"}))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "gantry":
        sc, s = gantry()
        export(sc, a[1], s)
    else:
        sc, s = step(a[1])
        export(sc, a[2], s)
