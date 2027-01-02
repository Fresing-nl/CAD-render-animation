"""PYTHONPATH=<checkout>:<checkout>/tools python street.py OUT before|after INDEX [--normal] [--bench]
Use 1018u for before and the joined branch for after. One fresh process per street.
"""
import argparse
import resource
import time
from collections import Counter
from pathlib import Path

import bpy
import building_picture as P

from fresing_render.blender import buildings as BL
from fresing_render.core import building_draw as D, building_rows as R

STREETS = (("nl_thirties", "row"), ("gb_thirties", "semi"), ("it_old_town", "row"),
           ("plain", "row"), ("plain", "shop"), ("it_old_town", "shop"))


def size(pack):
    return sum(getattr(getattr(pack, k), "nbytes", 0) for k in pack.KEYS)


def run(args):
    style, kind = STREETS[args.index]
    args.out.mkdir(exist_ok=True, parents=True)
    name = f"{args.index}-{args.side}" + ("-normal" if args.normal else "")
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 960, 540, 100
    r.threads_mode, r.threads = "FIXED", 4
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    r.use_persistent_data = True
    sc.cycles.samples, sc.cycles.seed = 5, 1
    if args.bench:
        r.resolution_x, r.resolution_y, sc.cycles.samples = 640, 360, 3
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 3, 6
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (.48, .57, .72)
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.48, .65, .92, 1)
    light = bpy.data.lights.new("Sun", "SUN")
    light.angle, light.energy = .06, 3.8
    sun = bpy.data.objects.new("Sun", light)
    sun.rotation_euler = (.87, -.53, .05)
    sc.collection.objects.link(sun)
    start = time.perf_counter()
    kw = {"varied": True} if args.side == "after" else {}
    houses = R.street([(0, 0), (3000, 0)], 1018, kind, style, width=9, sides=(1,), **kw).buildings[:40]
    levels = (["full"]*10 if args.normal else ["close"]*2 + ["full"]*8) + ["light"]*30
    here = {id(b): lv for b, lv in zip(houses, levels)}
    BL.street(houses, lambda b: here[id(b)])
    bpy.context.view_layer.update()
    print("BUILD", name, time.perf_counter()-start, flush=True)
    P.ground(sc, 5, 2, kind == "row" and style != "it_old_town")
    eye = (1.3, min(2.6, houses[0].at[1]-5.5), 1.65)
    P.camera(sc, eye, (10, houses[0].at[1], 3.45), 26)
    for i in range(4 if args.bench else 1):
        cpu = time.process_time()
        wall = P.render(sc, str(args.out / (name+".jpg")))
        print("SHOT", name, i, wall, time.process_time()-cpu, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
    unique = {}
    triangles = memory = 0
    start = time.process_time()
    for b, level in zip(houses, levels):
        d = D.draw(b, level)
        assert not d.said and d.level == D.LEVELS[level], d.said
        triangles += d.triangles()
        memory += size(d.mesh)
        for p in d.puts:
            unique[p.key] = size(p.pack)
    print("DRAW", name, triangles, memory + sum(unique.values()), time.process_time()-start, Counter(levels), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("side", choices=["before", "after"])
    parser.add_argument("index", type=int)
    parser.add_argument("--normal", action="store_true")
    parser.add_argument("--bench", action="store_true")
    run(parser.parse_args())
