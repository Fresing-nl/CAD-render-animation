"""Task 0594 prototype (branch only): pictures of the cell – builds it with ``cell_bpy.build`` (the first block's cut
needs the prototype's own frame handler, which a saved project does not keep), then renders stills or a clip with
the app's own light (``world.apply``) and draft quality on the processor.

usage: ~/venv/bin/python render_bpy.py --step <test_cell.step> --out <dir> --still T [T …] [--view wide] [--size WxH]
       ~/venv/bin/python render_bpy.py --step … --out … --clip T0 T1 --every 5 --size 640x360
"""
from __future__ import annotations

import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cell_bpy as CB  # noqa: E402

FPS = CB.FPS
VIEWS = {   # eye, look at, lens (m, mm)
    "wide": ((3.2, -6.4, 3.6), (-0.35, -0.65, 1.0), 28),
    "front": ((0.4, -4.6, 2.3), (-0.2, -0.6, 1.1), 35),
    "over": ((1.1, -4.9, 3.3), (-0.15, -0.95, 0.95), 26),
    "over2": ((-0.4, -4.3, 2.9), (0.0, -0.9, 0.95), 24),
    "vise": ((0.35, -1.55, 1.75), (-0.25, 0.0, 0.98), 40),
    "infeed": ((-1.3, -3.0, 1.9), (-1.6, -1.35, 0.9), 35),
    "outfeed": ((2.0, -2.35, 1.35), (2.45, -1.35, 0.88), 50),
    "crop": ((2.42, -1.72, 1.17), (2.53, -1.35, 0.915), 85),
}


def camera(bpy, sc, eye, at, lens):
    from mathutils import Vector
    cam = bpy.data.cameras.new("FR study cam")
    cam.lens = lens
    cam.clip_start = 0.01
    ob = bpy.data.objects.new("FR study cam", cam)
    sc.collection.objects.link(ob)
    ob.location = eye
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y")
    sc.camera = ob
    return ob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--still", type=float, nargs="*", default=[])
    ap.add_argument("--clip", type=float, nargs=2, default=None)
    ap.add_argument("--every", type=int, default=5)
    ap.add_argument("--size", default="2560x1440")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--view", nargs="*", default=["wide"])
    ap.add_argument("--hide", nargs="*", default=[], help="part names to hide (e.g. the doors for a look inside)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bpy, sc, by, tt, n, res, second = CB.build(a.step)
    from fresing_render.blender import render, world
    world.apply(sc, sc.fresing)
    render.apply_quality(sc, "draft", use_gpu=False)
    if a.samples:
        sc.cycles.samples = a.samples
    w, h = (int(v) for v in a.size.split("x"))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.image_settings.file_format = "PNG"
    for name in a.hide:
        for o in sc.objects:
            if o.name == name or o.name.startswith(name + "."):
                o.hide_render = True
    for view in a.view:
        camera(bpy, sc, *VIEWS[view])
        if a.clip:
            f0, f1 = int(a.clip[0] * FPS) + 1, int(a.clip[1] * FPS) + 1
            t = time.perf_counter()
            k = 0
            for f in range(f0, f1 + 1, a.every):
                sc.frame_set(f)
                sc.render.filepath = os.path.join(a.out, f"clip_{view}", f"{k:04d}.png")
                bpy.ops.render.render(write_still=True)
                k += 1
            print("clip seconds", round(time.perf_counter() - t, 1), "frames", k, flush=True)
        for T in a.still:
            sc.frame_set(int(round(T * FPS)) + 1)
            sc.render.filepath = os.path.join(a.out, f"still_{view}_{T:g}_{w}.png")
            t = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            print("still", view, T, "seconds", round(time.perf_counter() - t, 1), flush=True)


if __name__ == "__main__":
    main()
