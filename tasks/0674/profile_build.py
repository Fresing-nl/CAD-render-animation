"""Task 0674: where the Blender side of an import goes – ``finish_import`` on a finished cache under cProfile.

    BLENDER_USER_RESOURCES=~/fr_user blender -b --python tasks/0674/profile_build.py -- <cache dir> <out.txt>

The cache is one the reader wrote (``time_import.py`` leaves it in the app's cache folder). Prints the 40 functions
with the most own time and the 40 with the most time including what they call.
"""
import cProfile
import importlib
import io
import os
import pstats
import sys
import time

import addon_utils
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
cache, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
P = mod.__name__
bpy.ops.wm.read_homefile(app_template="fresing_render")
importlib.import_module(P + ".blender.workspaces").use_all(bpy.context.scene)
ops_import = importlib.import_module(P + ".blender.ops_import")
pr = cProfile.Profile()
t = time.perf_counter()
pr.enable()
ops_import.finish_import(bpy.context, cache)
pr.disable()
whole = time.perf_counter() - t
s = io.StringIO()
st = pstats.Stats(pr, stream=s)
st.sort_stats("tottime").print_stats(40)
st.sort_stats("cumulative").print_stats(40)
with open(out, "w") as fh:
    fh.write(f"finish_import {whole:.1f} s on {os.path.basename(cache)}\n")
    fh.write(s.getvalue())
print(f"P0674 finish_import {whole:.1f} s", flush=True)
