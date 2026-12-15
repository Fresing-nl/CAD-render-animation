"""Study 0749 – the invented test projects every prototype piece starts from (bpy module, branch only).

``make("crane" | "gantry" | "linkage" | …)`` builds a tour set's project with the app's own build function (the
same project the test tour and the lessons make) in a temporary folder and returns the scene; ``saved(scene, path)``
saves it. ``stress()`` imports the PC check's invented ~11,000-part model (slow: only for timing).
"""
from __future__ import annotations

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if REPO not in sys.path:
    sys.path.insert(0, REPO)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
os.environ.setdefault("FRESING_NO_USAGE", "1")
os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ.setdefault("FRESING_SELFTEST_NO_GPU", "1")

_REG = [False]


def register():
    import bpy  # noqa: I001 – bpy first: it makes addon_utils importable
    import addon_utils

    import fresing_render
    if not _REG[0]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        fresing_render.register()
        _REG[0] = True
    return bpy


def make(set_id: str, folder: str | None = None):
    """The tour set ``set_id`` built fresh: (scene, folder). Joints, cylinders, animations as the tour has them."""
    bpy = register()
    from fresing_render.blender import tour
    ts = tour.SETS[set_id]
    folder = folder or tempfile.mkdtemp(prefix=f"fr0749_{set_id}_")
    scene = tour._fresh(ts.models, folder)
    b = tour.Build(scene, folder, "0749")
    ts.build(b)
    bpy.context.view_layer.update()
    return bpy.context.scene, folder


def saved(path: str):
    import bpy
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def summary(scene) -> dict:
    from fresing_render.blender import joints
    s = scene.fresing
    return {
        "objects": len(scene.objects),
        "joints": [(j.name, j.kind, round(joints.get_value(j), 4), j.follows, bool(j.use_limits)) for j in s.joints],
        "cylinders": [c.name for c in s.cylinders],
        "mechanisms": [m.name for m in s.mechanisms],
        "lead_motions": [m.name for m in s.lead_motions],
        "animations": [(a.name, [(b.name, b.kind, b.joint) for b in a.blocks]) for a in s.animations],
        "shots": [x.name for x in s.shots],
    }


if __name__ == "__main__":
    import json
    import time
    for sid in sys.argv[1:] or ["crane", "gantry", "linkage"]:
        t = time.perf_counter()
        sc, f = make(sid)
        print(sid, round(time.perf_counter() - t, 1), "s", json.dumps(summary(sc), indent=1)[:3500])
