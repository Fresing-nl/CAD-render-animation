"""The vehicle presets the app brings (task 0847b): the test car and the test truck, set up from their shapes as Set up a vehicle does,
written to fresing_render/data/vehicles/. Invented vehicles only. Run again when their models, the finder or the preset's format
change (tests/test_vehicle_presets.py says when):
    ~/venv/bin/python tools/make_vehicle_presets.py [folder]"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
MODELS = {"Test car": "test_car.step", "Test truck": "test_truck.step"}


def make(folder: str) -> list:
    import bpy

    from fresing_render.blender import build, ops_vehicle_rig, vehicle_presets
    from fresing_render.core import vehicle_presets as P
    out = []
    os.makedirs(folder, exist_ok=True)
    for name, model in MODELS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", model), quality="normal")
        scene = bpy.context.scene
        rig = ops_vehicle_rig.example(scene, build.model_roots(scene)[0])
        path = os.path.join(folder, name + P.EXT)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.text(vehicle_presets.preset_of(rig, name)))
        out.append(path)
    return out


if __name__ == "__main__":
    import bpy  # noqa: F401 - Blender as a module, before the add-on

    import fresing_render
    fresing_render.register()
    print("\n".join(make(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "fresing_render", "data", "vehicles"))))
