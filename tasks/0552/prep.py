"""Task 0552: import a big model into an empty project (Draft or Normal), or update a project to revision B; timed.

    BLENDER_USER_RESOURCES=~/fr_user blender -b --python tasks/0552/prep.py -- import <step> <out.blend> <quality> <json>
    BLENDER_USER_RESOURCES=~/fr_user blender -b <project.blend> --python tasks/0552/prep.py -- update <stepB> <json>

Each run is a fresh Blender (the import cache is cleared first unless ``FR0552_KEEP_CACHE=1``). Writes one JSON line:
seconds, parts, objects, peak memory of Blender + its helpers (the Stress run's ``MemoryWatch``), and the save time.
Based on 0468's ``prep.py``.
"""
import importlib
import json
import os
import shutil
import sys
import time

import addon_utils
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
mode = argv[0]
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
P = mod.__name__


def m(name):
    return importlib.import_module(P + "." + name)


build = m("blender.build")
stress = m("pccheck.stress")
out = {"mode": mode, "version": importlib.import_module(P).__version__}


def parts():
    return sum(1 for _ in build.iter_parts(bpy.context.scene))


if mode == "import":
    step, blend, quality, js = os.path.abspath(argv[1]), os.path.abspath(argv[2]), argv[3], argv[4]
    bpy.ops.wm.read_homefile(app_template="fresing_render")
    m("blender.workspaces").use_all(bpy.context.scene)
    if os.environ.get("FR0552_KEEP_CACHE") != "1":
        cache = m("blender.ops_import").cache_root()
        if cache and os.path.isdir(cache):
            shutil.rmtree(cache, ignore_errors=True)     # a fresh read, as the first import of a new file
            out["cache cleared"] = True
    with stress.MemoryWatch() as w:
        t0 = time.time()
        res = bpy.ops.fresing.import_step(filepath=step, quality=quality)
        out["import s"] = round(time.time() - t0, 2)
    out["result"] = sorted(res)
    out["peak MB (Blender)"] = round(w.peak)
    out["peak MB (with helpers)"] = round(w.peak_total)
    out["parts"] = parts()
    out["objects"] = len(bpy.data.objects)
    out["quality"] = quality
    if argv[2] != "-":
        t0 = time.time()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        out["save s (background)"] = round(time.time() - t0, 2)
        out["file MB"] = round(os.path.getsize(blend) / 1e6, 1)
elif mode == "update":
    stepB, js = os.path.abspath(argv[1]), argv[2]
    sc = bpy.context.scene
    root = build.model_roots(sc)[0]
    out["parts before"] = parts()
    with stress.MemoryWatch() as w:
        t0 = time.time()
        res = bpy.ops.fresing.import_step(filepath=stepB, quality="normal", update_root=root.name)   # as stress.update
        out["update s"] = round(time.time() - t0, 2)
    out["result"] = sorted(res)
    out["message"] = sc.fresing.last_message
    out["update stats"] = build.model_roots(bpy.context.scene)[0].get("fr_update_stats", "")
    out["peak MB (Blender)"] = round(w.peak)
    out["peak MB (with helpers)"] = round(w.peak_total)
    out["parts"] = parts()
    out["objects"] = len(bpy.data.objects)
with open(js, "a") as fh:
    fh.write(json.dumps(out) + "\n")
print("PREP0552", json.dumps(out), flush=True)
