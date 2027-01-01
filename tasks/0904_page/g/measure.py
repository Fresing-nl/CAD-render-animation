"""Task 0904g: what bridges and a tunnel cost beside a project of 25,000 parts. ``~/venv/bin/python measure.py`` (nothing else running)."""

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
    sc = bpy.context.scene
    P.ground(lambda x, y: P.valley(x - 60.0, y) + 1.4 * P.hill(x + 80.0, y), 340.0, 170.0, 1.0)
    parts()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.location, cam.rotation_euler = (60.0, -70.0, 12.0), (1.45, 0.0, 0.3)
    sc.collection.objects.link(cam)
    sc.camera = cam
    still()

    def row(name):
        a, b = moved(), min(still(), still())
        print(f"ROW {name}: move {a:.0f} ms, picture {b:.1f} s, memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.1f} GB", flush=True)
    P.tracks(1.8)
    row("tracks")
    for kind, x in (("tunnel", -80.0), ("truss", 60.0)):
        t = time.perf_counter()
        wid = P.add(kind, x)
        print(f"ROW put {kind}: {time.perf_counter() - t:.2f} s", flush=True)
    row("tracks, tunnel, lattice bridge")
    for look in ("red", "grey"):
        t = time.perf_counter()
        K.change(sc, wid, look=look)
        print(f"ROW another look: {time.perf_counter() - t:.2f} s", flush=True)
    b = K.get(sc, wid).b
    t = time.perf_counter()
    K.change(sc, wid, b=b + 5.0)
    print(f"ROW an end dragged: {time.perf_counter() - t:.2f} s", flush=True)
    K.change(sc, wid, b=b)
    K.change(sc, wid, kind="girder")
    row("tracks, tunnel, beam bridge")


if __name__ == "__main__":
    main()
