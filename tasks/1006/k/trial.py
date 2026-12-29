"""1006k. Run from repository root with PYTHONPATH=. and the project's bpy venv."""
import sys
from pathlib import Path

import bpy
import addon_utils
import fresing_render
from fresing_render.blender import tour

STOPS = ("lead_motions", "productvideo", "cutaway", "sequence", "vehicle_drive_truck",
         "vessel", "soil", "weather_step", "clash", "cables", "gcode", "film")


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()


def build(folder):
    sets = [tour.find(s).set for s in STOPS]
    result = tour.build_all(str(folder), "1006k", only=tuple(sets))
    print(result, flush=True)
    assert set(result["files"]) == set(sets)


if __name__ == "__main__":
    start()
    build(Path(sys.argv[1]).resolve())
    fresing_render.unregister()
