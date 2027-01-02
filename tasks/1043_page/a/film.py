"""From root, run with the project venv. See the round 3 report for encoding."""
from pathlib import Path
import runpy
import sys
import time

import bpy
from mathutils import Vector

draw = runpy.run_path(str(Path(__file__).with_name("draw.py")))
player = draw["player"]


def shot(dest, name, first, count, width=448, samples=3):
    sc, ob, wet, effects = draw["scene"](name, width, samples)
    if effects:
        ob.data.materials[0] = player.look.water(wet, "1043a", "moving", mapped=True)
        player._look(ob, "water", None)
        draw["river_look"].rings(ob)
    sc.render.use_persistent_data = True
    if effects:
        sc.cycles.diffuse_bounces = 1
        sc.cycles.max_bounces = 2
        sc.cycles.use_adaptive_sampling = False
        sc.cycles.denoising_prefilter = "FAST"
    sc.render.fps = 15
    sc.render.image_settings.quality = 96
    start = time.perf_counter()
    for i in range(count):
        sc.frame_set(i+1)
        if name.startswith("peat"):
            sc.camera.location = Vector((11.-.75*i/count, .23, 1.65))
            aim = Vector((8.-.40*i/count, 1.55, -.17))
            sc.camera.rotation_euler = (aim-sc.camera.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(dest/f"{first+i:03}.jpg")
        bpy.ops.render.render(write_still=True)
        print(name, i+1, round(time.perf_counter()-start, 2), flush=True)


if __name__ == "__main__":
    folder, name, start, count, *size = sys.argv[1:]
    draw["fresing_render"].register()
    shot(Path(folder).resolve(), name, int(start), int(count), *map(int, size))
    draw["fresing_render"].unregister()
