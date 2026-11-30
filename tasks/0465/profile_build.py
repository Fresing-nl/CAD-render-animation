"""Study 0465: where building Blender's objects (and a model update's removal) goes on a big model.

    ~/venv/bin/python tasks/0465/profile_build.py <step> <out dir> [update <step rev B>]

Blender as a Python module; imports the STEP at Draft with cProfile on, prints the 25 functions with the most own
time and the 25 with the most time in all; with ``update`` it also profiles a model update to the second file.
"""
import cProfile
import io
import os
import pstats
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

STEP, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.fresing.import_step(filepath=STEP, quality="draft")        # fills the import cache (not profiled)
bpy.ops.wm.read_homefile(use_empty=True)


def prof(name, fn):
    pr = cProfile.Profile()
    t0 = time.time()
    pr.enable()
    fn()
    pr.disable()
    secs = time.time() - t0
    s = io.StringIO()
    st = pstats.Stats(pr, stream=s)
    st.sort_stats("tottime").print_stats(25)
    st.sort_stats("cumulative").print_stats(35)
    with open(os.path.join(OUT, f"{name}.txt"), "w") as fh:
        fh.write(f"{name}: {secs:.1f} s\n" + s.getvalue())
    print(name, round(secs, 1), "s", flush=True)


prof("import_from_cache", lambda: bpy.ops.fresing.import_step(filepath=STEP, quality="draft"))
print("objects", len(bpy.data.objects), "meshes", len(bpy.data.meshes), "collections", len(bpy.data.collections))
if len(sys.argv) > 4 and sys.argv[3] == "update":
    from fresing_render.blender import build
    root = build.model_roots(bpy.context.scene)[0]
    bpy.ops.fresing.import_step(filepath=sys.argv[4], quality="draft")       # cache of revision B (not profiled)
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.fresing.import_step(filepath=STEP, quality="draft")
    root = build.model_roots(bpy.context.scene)[0]
    prof("update", lambda: bpy.ops.fresing.import_step(filepath=sys.argv[4], quality="draft", update_root=root.name))
