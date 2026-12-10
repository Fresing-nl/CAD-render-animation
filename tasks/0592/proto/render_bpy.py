"""Task 0592 prototype: pictures of the test line with the products drawn by Geometry Nodes (the "gn" way), rendered
with Cycles on the processor (the app's own studio light and Draft quality). Branch / study only.

    ~/venv/bin/python render_bpy.py --still FRAME [--size 2560x1440] [--samples N]
    ~/venv/bin/python render_bpy.py --clip FROM TO [--size 640x360] [--samples N]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import show_bpy as S  # noqa: E402


def camera(bpy, sc, eye, at, lens):
    from mathutils import Vector
    cam = bpy.data.cameras.new("FR study cam")
    cam.lens = lens
    ob = bpy.data.objects.new("FR study cam", cam)
    sc.collection.objects.link(ob)
    ob.location = eye
    d = Vector(at) - Vector(eye)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("-Z", "Y")
    sc.camera = ob
    return ob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=int, default=0)
    ap.add_argument("--clip", type=int, nargs=2, default=None)
    ap.add_argument("--size", default="2560x1440")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--view", default="wide")
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    import bpy

    from fresing_render.blender import render, world
    sc, named = S.set_up_line(bpy)
    r = S.flow.run(S.LINE, n=200)
    src, coll = S.product_source(bpy, sc, named)
    S.machine_keys(bpy, sc, named, r)
    S.show_gn(bpy, sc, src, coll, r)
    world.apply(sc, sc.fresing)
    render.apply_quality(sc, "draft", use_gpu=False)
    if a.samples:
        sc.cycles.samples = a.samples
    w, h = (int(v) for v in a.size.split("x"))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    if a.view == "wide":
        camera(bpy, sc, (7.4, -1.3, 3.6), (3.9, 2.35, 0.75), 30)
    else:                                                    # the transfer and the stopper, close
        camera(bpy, sc, (2.05, -0.9, 1.75), (3.3, 1.2, 0.85), 30)
    os.makedirs(a.out, exist_ok=True)
    if a.clip:
        sc.frame_start, sc.frame_end = a.clip
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = os.path.join(a.out, f"clip_{a.view}_", "")
        t = time.perf_counter()
        bpy.ops.render.render(animation=True)
        print("clip seconds", time.perf_counter() - t, "frames", a.clip[1] - a.clip[0] + 1)
    else:
        sc.frame_set(a.still)
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = os.path.join(a.out, f"still_{a.view}_{a.still}_{w}.png")
        t = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("still seconds", time.perf_counter() - t)


if __name__ == "__main__":
    main()
