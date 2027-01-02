"""Measure the same saved stress_scene import and planted verge on both checkouts.

Run from each checkout with its Python. Argument is a folder with stress.blend
(the app's stress_scene.step imported at Draft). Second argument labels the run.
"""
import statistics
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from pictures import fresing_render, green_wind, maker_world_parts, patch, photo, weather


def run(folder, label):
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=str(folder/"stress.blend"))
    sc = bpy.context.scene
    rng = np.random.default_rng(128)
    rows = []
    patch(rows, rng, "hay_tuft meadow", 160, (.35, .63), (1., 28., -15., -1.))
    patch(rows, rng, "reed", 24, (1.1, 1.65), (2., 7., -18., -16.))
    photo.camera(sc, (4, -20, 1.8), (17, 7, 7), 24)
    list(maker_world_parts._plants(sc.collection, rows))
    ob = sc.objects["FR place Seasonal plants"]
    photo.sky(sc)
    if hasattr(sc.fresing.maker, "plant_wind"):
        sc.fresing.maker.plant_wind = 1.
    green_wind.bind(sc, ob)
    for k, v in (("wind", 6.), ("wind_x", 1.), ("wind_y", 0.)):
        sc[weather.prop(k)] = v
    sc.update_tag()
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 360, 100
    sc.cycles.samples = 4
    sc.cycles.use_denoising = True
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = False
    sc.render.image_settings.file_format = "JPEG"
    sc.render.filepath = str(folder/(label+".jpg"))
    parts = sum(o.get("fr_kind") == "part" for o in sc.objects)
    print("PARTS", parts, flush=True)
    file = folder/(label+".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=False, copy=True)
    play, render = [], []
    for f in range(1, 132):
        t = time.perf_counter()
        sc.frame_set(f)
        if f > 11:
            play.append(time.perf_counter()-t)
    print("PLAY", label, statistics.median(play), np.mean(play), flush=True)
    for f in (2, 13, 27, 38, 51, 65):
        sc.frame_set(f)
        t = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        render.append(time.perf_counter()-t)
        print("PICTURE", label, f, render[-1], flush=True)
    print("RESULT", label, file.stat().st_size, statistics.median(play), statistics.median(render[1:]), flush=True)
    fresing_render.unregister()


if __name__ == "__main__":
    run(Path(sys.argv[1]).absolute(), sys.argv[2])
