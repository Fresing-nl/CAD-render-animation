"""Run from either checkout with the Blender 5.2.3 Python module. Invented plots only."""
from pathlib import Path
import sys
import time

import bpy

ROOT = Path.cwd()
DEST = Path(__file__).resolve().parents[2] / "1043_page/h"
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tasks/1035/f")]
import fresing_render
from fresing_render.blender import world
from fresing_render.core import barrier_kinds as BK, extra_pieces as X
import barrier_pictures as pic


def finish(scene, key, light="noon", width=840):
    s = scene.fresing
    s.live_update = False
    s.background = "SKY"
    s.light_rotation = 148
    s.sky_weather = "OVERCAST" if light == "grey" else "SUN"
    s.sun_elevation = 18 if light == "morning" else 45
    world.apply(scene, s)
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples = 5
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, int(width*.64), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 87
    r.filepath = str(DEST / (key + ".jpg"))
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print("Seconds", key, time.perf_counter()-start, flush=True)


def boundary(key):
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    t = pic.land()
    old = key.startswith("old")
    hedge = "hedge" in key
    if hedge:
        kinds = ["beech", "holly", "hazel", "yew", "hawthorn"]
        if old:
            kinds = ["beech", "hedge", "mixed", "conifer", "hawthorn"]
        for j, k in enumerate(kinds):
            cut = "trimmed" if old else ("square", "round", "wild", "high", "wild")[j]
            b = X.Barrier(points=((2*j-4.98, 0), (2*j-3.02, 0)), style=k, height=1.38,
                          details={"cut": cut}, season="scene", id=str(j))
            pic.put(scene, t, X.in_month(b, 1 if "winter" in key else 5), BK.CLOSE)
        pic.camera(scene, (-4.65, -4.25, 1.59), (-.8, 0, .93), 24)
    else:
        kinds = ["wood"] * 3 if old else ["arched", "cottage", "trellis"]
        for j, k in enumerate(kinds):
            b = X.Barrier(points=((4*j-6, 0), (4*j-2.02, 0)), style=k, height=1.38,
                          gates=((2., 1.16, "swing", .21),) if j == 1 else (), age=.42, id=str(j))
            pic.put(scene, t, b, BK.CLOSE)
        pic.camera(scene, (-3., -3.4, 1.58), (-.45, 0, 1.03), 30)
    for i, k in enumerate(("conifer", "conifer", "laurel")):
        pic.put(scene, t, X.Barrier(points=((i*10-15, 7), (i*10-5, 7)), style=k, height=1.86,
                                     id=f"background{i}"), BK.NORMAL)
    pic.ground(scene, t, (-20, -8, 20, 40), 22000)
    finish(scene, key, "grey" if "winter" in key else "morning" if hedge else "noon")


if __name__ == "__main__":
    fresing_render.register()
    for name in sys.argv[1:]:
        boundary(name)
