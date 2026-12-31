"""1018k comparisons. Run twice with the project venv, pointing to 1018c and 1018k respectively.

    python pictures.py CHECKOUT TEMP_DIR/before
    python pictures.py CHECKOUT TEMP_DIR/after
    python pictures.py CHECKOUT TEMP_DIR/times --measure

Two 800 x 450 frames form each 1600-wide pair. Run the measurements on an idle machine.
"""
import argparse
from collections import Counter
import math
from pathlib import Path
import statistics
import sys
import time

GB, NL, IT = "gb_thirties", "nl_thirties", "it_old_town"
# Style, target, direction towards camera, distance, lens, light.
# At street level the two triples are eye and target.
SHOTS = {
    "stack": (GB, (4.55, 4, 10.36), (-.94, -1, .26), 3, 25, "day"),
    "dormer": (NL, (4.7, .34, 6.85), (-.38, -1, .43), 3, 32, "cloud"),
    "courses": (IT, (1.27, 1.22, 11.31), (-.3, -1, .54), 3, 35, "day"),
    "light": ("plain", (7.4, 1.34, 7), (.35, -1, .77), 3, 38, "cloud"),
    "eaves": (GB, (.14, -.30, 5.08), (.58, -1, -.28), 3, 40, "day"),
    "box": (NL, (.14, -.29, 5.49), (.6, -1, -.39), 3, 45, "cloud"),
    "cowl": (GB, (4.52, 3.8, 10.94), (-.75, -1, .63), 1, 38, "cloud"),
    "lead": (GB, (4.15, 3.96, 9.7), (-1, -.38, .26), 1, 30, "day"),
    "bedding": (IT, (1.18, 1.13, 11.35), (.7, -1, .63), 1, 34, "day"),
    "drop": ("plain", (.14, -.34, 5.6), (.51, -1, -.52), 1, 34, "cloud"),
    "shoe": (GB, (.14, -.16, .27), (.65, -1, .38), 1, 36, "day"),
    "apron": (NL, (3.71, .31, 6.39), (-.53, -1, .65), 1, 39, "cloud"),
    "row": (NL, (-14, 4, 1.65), (-7, 7.8, 5.6), 0, 19, "day"),
    "lane": (IT, (-13, -2.5, 1.65), (-4, -5.7, 6.1), 0, 18, "cloud"),
}
SHOTS["clay"] = (*SHOTS["bedding"][:-1], "grey")


def houses():
    from fresing_render.core import building_draw as D, building_gen as G

    for style in (GB, IT, NL, "plain"):
        b = G.make("detached", 6, style=style)
        D.draw(b, "close")
        times = []
        for _ in range(5):
            start = time.perf_counter()
            d = D.draw(b, "close")
            times.append(time.perf_counter() - start)
        print(style, d.level, d.mesh.triangles(), max((p.pack.triangles() for p in d.puts), default=0),
              d.triangles(), round(statistics.median(times), 4), [round(t, 3) for t in times], flush=True)


def picture(name, folder, measure):
    import building_picture as BP
    import bpy
    from mathutils import Vector
    from fresing_render.blender import buildings as BL
    from fresing_render.core import building_gen as G

    style, at, v, distance, lens, light = SHOTS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 800, 450, 100
    sc.cycles.samples, sc.cycles.use_denoising = 5, True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 3, 2
    sc.render.threads_mode, sc.render.threads = "FIXED", 4
    if distance:
        b = G.make("detached", 6, style=style)
        if name in ("courses", "bedding", "lead", "shoe", "clay"):
            b.care = "old"
        BL.add(b, "close")
        BP.slab("path", -100, 100, -100, 100, -.001, BP.plain("paving", (.42, .39, .33), .87, .35, 2))
        eye, target = Vector(at) + Vector(v).normalized() * distance, at
    else:
        BP.CLOSE = 6
        eye, target = at, v
        if measure:
            bs, wide, pave, soft = BP.homes(style, half=500)
            bs = sorted(bs, key=lambda b: math.dist(b.at, eye[:2]))[:200]
            assert len(bs) == 200
            BP.ground(sc, wide, pave, soft)
            print(Counter(BP.level_of(b, eye) for b in bs), flush=True)
            BL.street(bs, lambda b: BP.level_of(b, eye))
        else:
            BP.do_street(sc, style, eye)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location, cam.data.lens = eye, lens
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    if light == "grey":
        BP.grey(sc)
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.83, .88, .95, 1) if light == "cloud" else (.51, .64, .85, 1)
    bg.inputs[1].default_value = 1.18
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle = (.75, 1.3) if light == "cloud" else (4.1, .04)
    sun.color = (1, .92, .78)
    ob = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(ob)
    ob.rotation_euler = Vector((.85, .55, -1)).to_track_quat("-Z", "Y").to_euler()
    for _ in range(3 if measure else 1):
        print(name, round(BP.render(sc, str(folder / (name + ".png"))), 3), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--measure", action="store_true")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    sys.path[:0] = [str(args.checkout.resolve()), str(args.checkout.resolve() / "tools")]
    if args.measure:
        houses()
    for key in (["row"] if args.measure else SHOTS):
        picture(key, args.folder.resolve(), args.measure)
