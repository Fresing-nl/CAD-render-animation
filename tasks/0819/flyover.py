"""Task 0819: a slow fly-over (10 s, 100 pictures) of 4 x 4 km of woods and meadows in Cycles – to look for an edge, a jump or
a flicker where far trees become fewer and wider.

    ~/venv/bin/python tasks/0819/flyover.py <out folder> [first] [last] [all: every tree drawn, as before the task]
    ffmpeg -framerate 10 -i <out>/f%03d.png -c:v libx264 -crf 24 -pix_fmt yuv420p flyover.mp4"""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A, sys.argv = sys.argv[1:], [sys.argv[0], sys.argv[1], "4000"]
import bench_render as B  # noqa: E402

FRAMES = 100


def main():
    out, first, last = A[0], int(A[1]) if len(A) > 1 else 0, int(A[2]) if len(A) > 2 else FRAMES - 1
    os.makedirs(out, exist_ok=True)
    B.fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    t, c, n = B.site(scene, 4000.0, step=5.0)
    from fresing_render.blender import maker_scatter as MS, maker_terrain as MT
    from fresing_render.core import scatter as S
    X, Y = t.grid(t._all())
    X, Y = X - c[0], Y - c[1]
    wood = (np.sin(X / 210 + 1.3 * np.sin(Y / 330)) + np.sin(Y / 170 + 1.1 * np.sin(X / 260 + 2)) > -0.55).astype(np.float32)
    for ly in MS.live(scene).layers:
        t.channels[S.PREFIX + ly.id][:] = wood
    t.touch()
    MT.update(scene)
    print("plants", sum(MS.count(scene, ly.id) for ly in MS.live(scene).layers), flush=True)
    if "all" in A:
        from fresing_render.blender import maker_scatter_view as V
        V.FORCE = False
        V.sync(scene)
        for ob in MS.layer_objects(scene).values():
            MS.set_input(ob.modifiers[MS.MOD], "Far", 1e6)
    B.light(scene)
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = "CYCLES", 8, True, "CPU"
    scene.view_settings.view_transform = "AgX"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 800, 450, 100
    r.use_persistent_data = False
    z0 = float(t.height(np.array([c[0]]), np.array([c[1] - 1500.0]))[0])
    for k in range(first, last + 1):
        s = k / (FRAMES - 1)
        B.camera(scene, (c[0] + 60.0 * s, c[1] - 1700.0 + 400.0 * s, z0 + 110.0), 6.0 - 12.0 * s, -9.0)
        r.filepath = os.path.join(out, f"f{k:03d}.png")
        bpy.ops.render.render(write_still=True)
        print("frame", k, flush=True)
    os._exit(0)


main()
