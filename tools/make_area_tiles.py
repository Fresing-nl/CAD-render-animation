"""Task 0860h: the pictures of the three kinds on the Outdoor tab's Generate page (``fresing_render/data/generator/area_<kind>.jpg``,
256 x 256) – each made by the app itself: the area of that kind round the test crane, seen from above a corner. Run again when
the kinds or their looks change. Venv's bpy, no graphics card (~1 min a picture on 4 cores).

    ~/venv/bin/python tools/make_area_tiles.py [--kinds yard,quay] [--out <folder>] [--px 256] [--samples 48]
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# (size, number, seen from: degrees round the machine, how far, how high, what it looks at)
SHOWN = {"yard": ("S", 2, -55, 74.0, 46.0, (0.0, 6.0, 0.0)), "quay": ("S", 2, 55, 74.0, 40.0, (4.0, -10.0, 0.0)),
         "field": ("S", 2, -110, 74.0, 34.0, (6.0, 8.0, 0.0))}


def picture(kind: str, path: str, px: int, samples: int) -> str:
    import bpy
    from mathutils import Vector

    import fresing_render
    from fresing_render.blender import cameras, maker_area, ops_maker_area as OA
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_crane_a.step"), quality="draft")
    size, number, side, far, high, to = SHOWN[kind]
    OA.forget()
    OA.FORM.update(kind=kind, size=size)
    OA.generate(scene, number)
    at = Vector(maker_area.record(scene)["at"])
    a = math.radians(side)
    eye = at + Vector((far * math.cos(a), far * math.sin(a), high))
    cam = cameras.add_camera(scene, "HIGH", 46.0, "Tile")
    cam.matrix_world = (at + Vector(to) - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = eye
    cam.data.clip_end = 5000.0
    scene.camera = cam
    scene.fresing.live_update = False
    rd = scene.render
    rd.engine = "CYCLES"
    rd.resolution_x = rd.resolution_y = px
    rd.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.device = "CPU"
    rd.image_settings.file_format = "JPEG"
    rd.image_settings.quality = 88
    rd.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return f"{kind}: {time.perf_counter() - t0:.0f} s, {os.path.getsize(path) // 1024} KB"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kinds", default=",".join(SHOWN))
    ap.add_argument("--out", default=os.path.join(ROOT, "fresing_render", "data", "generator"))
    ap.add_argument("--px", type=int, default=256)
    ap.add_argument("--samples", type=int, default=48)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for kind in a.kinds.split(","):
        print(picture(kind, os.path.join(a.out, f"area_{kind}.jpg"), a.px, a.samples), flush=True)


if __name__ == "__main__":
    main()
