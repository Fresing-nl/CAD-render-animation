"""Task 0589: the step-B export again from a saved catalogue project (catalogue_bpy.py's gantry_catalogue.blend).

usage: ~/venv/bin/python export_from_project.py <gantry_catalogue.blend> <out folder>
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from catalogue_bpy import MACHINE_ZERO, POSITIONS  # noqa: E402
from plc_client_bpy import REPO  # noqa: E402

sys.path.insert(0, REPO)


def main():
    import bpy  # noqa: I001 - bpy first: addon_utils is only there once bpy is loaded
    import addon_utils

    import fresing_render
    from fresing_render.blender import joints
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
    sc = bpy.context.scene
    axes = {}
    for j in sc.fresing.joints:
        lo, hi = joints.limits(j)
        axes[j.name] = {"kind": j.kind, "min": lo, "max": hi, "machine_zero": MACHINE_ZERO[j.name]}
    funcs = [{"name": lm.name, "seconds": lm.seconds, "description": lm.description,
              "rows": [{"joint": r.joint, "v0": r.v0, "v1": r.v1, "start": r.start, "end": r.end, "easing": r.easing}
                       for r in lm.rows]} for lm in sc.fresing.lead_motions]
    export = importlib.import_module("export_plc")
    for p in export.write(sys.argv[2], "Test gantry", axes, funcs, POSITIONS):
        print(p)
    os._exit(0)


if __name__ == "__main__":
    main()
