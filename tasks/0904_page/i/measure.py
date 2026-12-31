"""Task 0904i: what a tunnel and bridges of 200 m, each kind that can be that long, cost beside a project of 25,000 parts. ``~/venv/bin/python measure.py`` (nothing else running)."""

import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(os.path.dirname(os.path.dirname(HERE)))]

import bpy  # noqa: E402
import make_pictures as P  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402


def parts(n=25000, kinds=600):
    sc = bpy.context.scene
    ms = []
    for k in range(kinds):
        me = bpy.data.meshes.new(f"p{k}")
        a = 0.1 + 0.4 * (k % 7) / 7
        me.from_pydata([(x * a, y * a, z * a) for x in (0, 1) for y in (0, 1) for z in (0, 1)], [],
                       [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        ms.append(me)
    c = bpy.data.collections.new("parts")
    for i in range(n):
        ob = bpy.data.objects.new(f"part {i}", ms[i % kinds])
        ob.location = (-60 + (i % 100) * 0.7, 40 + (i // 100 % 25) * 0.7, 1 + (i // 2500) * 0.7)
        c.objects.link(ob)
    sc.collection.children.link(c)
    bpy.context.view_layer.update()


def moved(n=15):
    ob, out = bpy.data.objects["part 7"], []
    for k in range(n):
        ob.location.x += 0.01
        t = time.perf_counter()
        bpy.context.view_layer.update()
        out.append(time.perf_counter() - t)
    return float(np.median(out)) * 1000


def still():
    from fresing_render.blender import rails
    sc = bpy.context.scene
    rails.sync_for_render(sc)
    r = sc.render
    r.engine, sc.cycles.samples, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 1, 192, 108, 100
    r.filepath = "/tmp/measure.png"
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t


def main():
    fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    from fresing_render.blender import maker_rail_works as K
    from fresing_render.blender import maker_rails as W
    from fresing_render.blender import rail_works as RWB
    from fresing_render.blender import rails
    sc = bpy.context.scene
    P.ground(lambda x, y: P.dip(9.0, 105.0, 8)(x - 60.0, y) + 1.4 * P.hill()(x + 130.0, y), 440.0, 170.0, 1.0)
    parts()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.location, cam.rotation_euler = (60.0, -90.0, 6.0), (1.45, 0.0, 0.3)
    sc.collection.objects.link(cam)
    sc.camera = cam
    still()

    def row(name):
        a, b = moved(), min(still(), still())
        print(f"ROW {name}: move {a:.0f} ms, picture {b:.1f} s, memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.1f} GB", flush=True)
    P.tracks(1.8, half=205.0)
    row("tracks")
    t = time.perf_counter()
    P.add("tunnel", -130.0)
    print(f"ROW put a tunnel: {time.perf_counter() - t:.2f} s", flush=True)
    for kind in sys.argv[1:] or ("concrete", "girder", "warren", "viaduct", "trestle"):
        snap = W.snapshot(sc)
        t = time.perf_counter()
        wid = P.add(kind, 60.0, stretch=(-40.0, 160.0))
        took = time.perf_counter() - t
        faces = len(RWB.objects(rails.collection(sc))[wid].data.polygons)
        t = time.perf_counter()
        K.change(sc, wid, care="old")
        care = time.perf_counter() - t
        t = time.perf_counter()
        K.change(sc, wid, b=K.get(sc, wid).b - 5.0)
        end = time.perf_counter() - t
        print(f"ROW {kind}: {faces} faces, put {took:.2f} s, another look {care:.2f} s, an end moved {end:.2f} s", flush=True)
        row(f"tracks, tunnel, {kind} of 200 m")
        W.put_back(sc, snap)


if __name__ == "__main__":
    main()
