"""Study 0597 W: the public demo ship (her deck crane, no equipment) as a project for the wake pictures.

    ~/venv/bin/python tasks/0597/wake/make_ship.py <work folder>

Runs only these stages of the app's own demo build (``blender/demo.py``): the model (written by ``demo_model/make.py``,
imported at Normal), groups and looks, name and draft marks, the joints, the sea and light. No park, no quay scene
change, no animation. Writes <work>/ship.json (the project's path, seconds per stage).
"""
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

STAGES = ("model", "looks", "marks", "joints", "surroundings")


def main(work):
    from fresing_render.blender import demo
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    os.makedirs(work, exist_ok=True)
    t0 = time.time()
    out = demo.build_project(os.path.join(work, "Ship"), "9.9.9", small=False, only=STAGES)
    out["make_seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(work, "ship.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.endswith(".py")][0])
