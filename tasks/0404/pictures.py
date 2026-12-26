"""Task 0404: the report's pictures – the test crane on a North Sea and in a Storm, at Quality Low / Medium / High,
seen from close (8 m above the water) and mid (40 m), 2560 x 1440, Cycles on the processor; 100 % crops of the close
views.

    ~/venv/bin/python tasks/0404/pictures.py <work folder> [<out folder>]

Writes <out>/0404_<sea>_<quality>_<view>.jpg, <out>/0404_<sea>_<quality>_crop.png and <work>/pictures.json (bake
and render times).
"""

import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402  (after bpy)
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

SEAS = (("NORTH_SEA", "north_sea"), ("STORM", "storm"))
LEVELS = ("LOW", "MEDIUM", "HIGH")
VIEWS = {"close": (8.0, 30.0), "mid": (40.0, 90.0)}       # height over the water, distance to the point looked at


def main(work, out):
    os.makedirs(work, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import cameras, ops_import, sea_detail, sea_settings, surroundings, world
    ops_import._ROOT_OVERRIDE[:] = [os.path.join(work, "cache")]
    bpy.ops.wm.read_homefile(use_empty=True)
    step = os.path.join(ROOT, "fresing_render", "data", "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    scene = bpy.context.scene
    s = scene.fresing
    s.env_detail, s.background = "DETAILED", "SEA"
    s.sea_moving = s.sea_foam = True
    s.use_gpu = False
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 2560, 1440
    scene.render.resolution_percentage = 100
    st = scene.render.image_settings
    st.file_format, st.quality = "JPEG", 92
    cam = cameras.add_camera(scene, "ISO", 35.0, "Pictures")
    scene.camera = cam
    times = {}
    for type_id, tag in SEAS:
        sea_settings.apply_type(scene, type_id)
        for q in LEVELS:
            s.sea.quality = q
            world.apply(scene, s)
            key = f"{tag}_{q.lower()}"
            if q != "LOW":
                t0 = time.perf_counter()
                info = sea_detail.bake_now(scene)
                times[key + "_bake_s"] = round(time.perf_counter() - t0, 1)
                times[key + "_bake_mb"] = round(info["bytes"] / 1e6)
                assert sea_detail.check(scene)
            level = surroundings.waterline(scene)
            for view, (h, d) in VIEWS.items():
                eye = Vector((-d * 0.7, -d * 0.7, level + h))
                at = Vector((0.0, 0.0, level))
                at = eye + (at - eye) * (d * 1.0 / (at - eye).length)
                cam.matrix_world = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
                cam.matrix_world.translation = eye
                scene.frame_set(36)
                path = os.path.join(out, f"0404_{key}_{view}.jpg")
                scene.render.filepath = path
                t0 = time.perf_counter()
                bpy.ops.render.render(write_still=True)
                times[f"{key}_{view}_render_s"] = round(time.perf_counter() - t0, 1)
                if view == "close":                     # 100 %: the middle of the lower half, 800 x 450 px
                    subprocess.run(["convert", path, "-crop", "800x450+880+900", "+repage",
                                    os.path.join(out, f"0404_{key}_crop.png")], check=True)
            if q != "LOW":
                sea_detail.remove(scene)
            print(key, json.dumps(times), flush=True)
            with open(os.path.join(work, "pictures.json"), "w") as f:
                json.dump(times, f, indent=1)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.endswith(".py")]
    main(args[0], args[1] if len(args) > 1 else os.path.join(ROOT, "tasks", "img"))
