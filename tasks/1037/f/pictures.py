"""1037f – CPU views of generated areas. Run with the venv Python, e.g. pictures.py yard_tanks quay_ferry field_solar."""

from __future__ import annotations

import math
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, ROOT)


def picture(kind, use, number, path, samples):
    import bpy
    from mathutils import Vector

    import fresing_render
    from fresing_render.blender import cameras, maker_area, ops_maker_area as OA
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_crane_a.step"), quality="draft")
    size = "M"
    OA.forget()
    OA.FORM.update(kind=kind, size=size, fixed={"use_" + kind: use, "busy": 55})
    OA.generate(scene, number)
    at = Vector(maker_area.record(scene)["at"])
    plan = maker_area.planned(scene, kind, size, number, OA.fixed())[0].data
    points = plan["outline"]
    xs, ys = zip(*points)
    width = max(xs) - min(xs)
    to = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2 + (10 if kind == "quay" else 0), 1))
    side = 1 if kind == "quay" else -1
    a = math.radians(72 * side)
    far = max(89, width * 1.14)
    eye = at + to + Vector((far * math.cos(a), far * math.sin(a), far * .86))
    cam = cameras.add_camera(scene, "HIGH", 36.0, "Tile")
    cam.matrix_world = (at + Vector(to) - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = eye
    cam.data.clip_end = 5000.0
    scene.camera = cam
    scene.fresing.live_update = False
    rd = scene.render
    rd.engine = "CYCLES"
    rd.resolution_x, rd.resolution_y = 1000, 670
    rd.threads_mode = "FIXED"
    rd.threads = 3
    scene.cycles.max_bounces = 3
    rd.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.device = "CPU"
    rd.image_settings.file_format = "JPEG"
    rd.image_settings.quality = 85
    rd.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return f"{kind}: {time.perf_counter() - t0:.0f} s, {os.path.getsize(path) // 1024} KB"


if __name__ == "__main__":
    for key in sys.argv[1:]:
        kind, use = key.split("_", 1)
        path = os.path.join(os.environ.get("OUT", os.path.dirname(__file__)), key + ".jpg")
        print(picture(kind, use, 5, path, int(os.environ.get("SAMPLES", 6))), flush=True)
