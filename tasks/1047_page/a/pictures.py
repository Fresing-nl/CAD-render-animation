"""From the repository root with Blender 5.2.3 Python: pictures.py OUT field [first last]."""
from pathlib import Path
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, str(Path.cwd()))
import fresing_render
from fresing_render.blender import green_wind, maker_world_parts
from fresing_render.core import green_plan, weather
from tools import building_picture as photo


def plant(rows, rng, pid, x, y, h, role="herbs", level="normal"):
    p = dict(plant=pid, role=role, place=[x, y, 0.], size=[.05, .05, h], month=6,
             turn=rng.uniform(0, 6.28), variant=len(rows) % 3)
    rows.append(green_plan._appearance(p, level))


def patch(rows, rng, species, count, height, rect, role="herbs"):
    x0, x1, y0, y1 = rect
    for _ in range(count):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        plant(rows, rng, str(rng.choice(species.split())), x, y, rng.uniform(*height), role)


def view(sc, name):
    rng = np.random.default_rng(128)
    rows = []
    speed = 10
    if name == "field":
        patch(rows, rng, "meadow", 450, (.21, .36), (-4, 4, -.4, 5))
        patch(rows, rng, "hay_tuft straw_tuft hay_tuft", 245, (.45, .68), (-4, 4, -.45, 5))
        patch(rows, rng, "oxeye poppy", 22, (.55, .74), (-3, 3, -.2, 4))
        photo.camera(sc, (1.3, -2.35, 1.92), (0, 1.2, .36), 42)
    list(maker_world_parts._plants(sc.collection, rows))
    photo.slab("Soil", -90, 90, -90, 90, -.005, photo.plain("Soil", (.32, .36, .12), .96, .67, 9.))
    photo.sky(sc, "day")
    sc.view_settings.exposure = 1.1
    ob = sc.objects["FR place Seasonal plants"]
    green_wind.bind(sc, ob)
    for k, v in (("wind", speed), ("wind_x", 1), ("wind_y", 0)):
        sc[weather.prop(k)] = float(v)
    sc.update_tag()
    return ob


def run(folder, name, first=1, last=1):
    out = Path(folder)/name
    out.mkdir(exist_ok=True, parents=True)
    sc = photo.scene(640, 360, 5)
    sc.render.fps = 24
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    view(sc, name)
    for f in range(first, last+1):
        start = time.perf_counter()
        sc.frame_set(f)
        sc.render.filepath = str(out/f"{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
        print(name, f, round(time.perf_counter()-start, 3), flush=True)


if __name__ == "__main__":
    run(*sys.argv[1:3], *map(int, sys.argv[3:]))
    fresing_render.unregister()
