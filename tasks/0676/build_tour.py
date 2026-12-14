"""Task 0676: build every test-tour set's project once (as the app's Help > Make test tour project does), into a
scratch folder. Blender 5.2.3 as a Python module (the web machine's venv).

    ~/venv/bin/python tasks/0676/build_tour.py <folder> [set ...]
"""
from __future__ import annotations

import json
import os
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO)

import bpy  # noqa: E402,F401
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402


def main():
    folder = sys.argv[1]
    only = tuple(sys.argv[2:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import tour
    t0 = time.time()
    out = tour.build_all(folder, "9.9.9", only=only)
    out["total"] = round(time.time() - t0, 1)
    with open(os.path.join(folder, "built.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print("BUILT", len(out["files"]), "errors", out["errors"], flush=True)


main()
