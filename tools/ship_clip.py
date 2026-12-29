"""The clip for the owner's OK (task 0890f): a heavy transport ship sinks, a pontoon floats in over her deck, she comes up with it.

    ~/venv/bin/python tools/ship_clip.py --out /tmp/clip --shot sink --width 960 --samples 12          # the frames of one shot (--part 0/2: every second one)
    ~/venv/bin/python tools/ship_clip.py --out /tmp/clip --join                                         # all frames -> clip.mp4

The film is the app's own: ``ship_example.float_on`` with the sea and one Build. A shot shows a stretch of it, faster than it really goes (its speed is
written in the picture).
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
FPS = 16
# a shot: seconds, its first and last picture of the film (a share between the marks), camera (place, aim, lens) at its start and end
SHOTS = {"sink": (4.5, ("start", 0), ("down", 20), ((-215, -150, 34), (-20, 0, 2), 40), ((-190, -158, 30), (-20, 0, 2), 42)),
         "under": (4.0, ("under", -45), ("under", 25), ((-62, -32, 10), (-10, -8, 1), 30), ((-60, -31, 9), (-10, -8, 0), 30)),
         "in": (5.0, ("in", 0), ("out", -5), ((-120, 175, 85), (-20, 25, 0), 36), ((-120, 150, 80), (-20, 0, 0), 36)),
         "tow": (3.0, ("in", 160), ("in", 330), ((-70, 38, 6), (-25, 55, 4), 32), ((-68, 28, 5.5), (-22, 30, 4), 32)),
         "rise": (5.0, ("rides", -40), ("rides", 230), ((-75, -75, 13), (-15, -5, 2), 34), ((-70, -72, 12), (-15, -5, 3), 34)),
         "off": (4.0, ("dry", -30), ("dry", 130), ((-55, -34, 6), (-8, -18, 2), 32), ((-50, -36, 7), (-5, -16, 2.5), 32)),
         "done": (4.5, ("end", -190), ("end", 0), ((-190, -150, 40), (-20, 0, 6), 40), ((-165, -165, 44), (-20, 0, 6), 40))}


def film():
    import bpy
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import animation, ship_example as X, ship_moves as S
    it, _load = X.float_on(bpy.context, sea=True)
    got = X.built(bpy.context)
    assert not got["warnings"], got["warnings"]
    scene, B = bpy.context.scene, sorted(animation.active(bpy.context.scene).blocks, key=lambda b: b.start)
    fps, st = scene.render.fps, S.STATS[it.name]
    f = [int(b.start * fps) for b in B]
    lim, Z = S.limits(it.top), []
    for q in range(st["rides_from"], got["frames"], 4):
        scene.frame_set(q)
        Z.append((q, it.top.matrix_world.translation.z))
    dry = next(q for q, z in Z if z > -lim.deck + .1)
    under = 1
    while under < f[1] and (scene.frame_set(under), it.top.matrix_world.translation.z)[1] > -lim.deck:
        under += 4
    marks = {"start": f[0] + 1, "under": under, "down": f[1], "in": f[1], "out": f[2], "rides": st["rides_from"], "dry": dry, "end": got["frames"]}
    print(marks, flush=True)
    return scene, marks


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--shot", action="append", choices=list(SHOTS))
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--only", type=int, default=0, help="so many pictures of each shot, spread over it (a look before the whole render)")
    p.add_argument("--part", default="0/1")
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--join", action="store_true")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.join:
        import spmt_clip
        spmt_clip.SHOTS, spmt_clip.FPS = list(SHOTS), FPS
        return spmt_clip.join(a.out)
    import bpy
    import numpy as np
    from mathutils import Vector
    scene, marks = film()
    r = scene.render
    r.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.use_adaptive_sampling = "CYCLES", "CPU", a.samples, True, True
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_persistent_data, scene.cycles.max_bounces = a.width, a.width * 9 // 16, 100, True, 6
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 93
    if a.threads:
        r.threads_mode, r.threads = "FIXED", a.threads
    cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
    scene.collection.objects.link(cam)
    cam.data.clip_end, scene.camera = 20000, cam
    for m in scene.timeline_markers:
        m.camera = None
    k, of = map(int, a.part.split("/"))
    for shot in a.shot or SHOTS:
        seconds, (m0, d0), (m1, d1), one, two = SHOTS[shot]
        f0, f1, n = max(marks[m0] + d0, 1), min(marks[m1] + d1, marks["end"]), round(seconds * FPS)
        with open(os.path.join(a.out, f"{shot}.txt"), "w") as fh:
            fh.write(f"{(f1 - f0) / r.fps / seconds:.1f}")
        for i in (range(k, n, of) if not a.only else np.linspace(0, n - 1, a.only).round().astype(int).tolist()):
            path = os.path.join(a.out, f"{shot}_{i:04d}.jpg")
            if os.path.isfile(path):
                continue
            u = i / (n - 1)
            f = f0 + u * (f1 - f0)
            scene.frame_set(int(f), subframe=f - int(f))
            at, aim = Vector(one[0]).lerp(Vector(two[0]), u), Vector(one[1]).lerp(Vector(two[1]), u)
            cam.location, cam.rotation_euler, cam.data.lens = at, (aim - at).to_track_quat("-Z", "Y").to_euler(), one[2] + u * (two[2] - one[2])
            r.filepath = path
            bpy.ops.render.render(write_still=True)
        print(shot, n, flush=True)


if __name__ == "__main__":
    main()
