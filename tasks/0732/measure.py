"""Task 0732: one mouse point of a terrain stroke in a scene of N objects, written at every move (before) and with the
overlay (after), and the write at the stroke's end. Invented scene: N objects over 2,000 shared small meshes, in
sub-assemblies of 20 under one root (no STEP import, so 100,000 take seconds). Blender as a Python module.

    ~/venv/bin/python tasks/0732/measure.py 11000 25000 100000
"""
import sys
import time

import bpy

sys.path.insert(0, ".")
import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_terrain as M  # noqa: E402
from fresing_render.blender import ops_maker_terrain as O  # noqa: E402


def fill(n):
    sc = bpy.context.scene
    coll = bpy.data.collections.new("parts")
    meshes = []
    for i in range(2000):
        me = bpy.data.meshes.new(f"m{i}")
        me.from_pydata([(0, 0, 0), (.1, 0, 0), (0, .1, 0), (0, 0, .1)], [], [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)])
        meshes.append(me)
    root = bpy.data.objects.new("root", None)
    coll.objects.link(root)
    sub = root
    for i in range(n):
        if i % 20 == 0:
            sub = bpy.data.objects.new(f"s{i}", None)
            sub.parent = root
            coll.objects.link(sub)
        ob = bpy.data.objects.new(f"p{i}", meshes[i % 2000])
        ob.parent = sub
        ob.location = (i % 50 * 0.3, i // 50 % 50 * 0.3, i // 2500 * 0.3)
        coll.objects.link(ob)
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()


for n in [int(a) for a in sys.argv[1:]] or [11000]:
    bpy.ops.wm.read_homefile(use_empty=True)
    t0 = time.time()
    fill(n)
    sc = bpy.context.scene
    M.make(sc, 200.0, 200.0, 0.5)
    bpy.context.view_layer.update()
    print(f"{n} parts: scene made in {time.time() - t0:.0f} s", flush=True)
    path = [(-30.0 + 2.0 * k, -40.0) for k in range(12 if n > 50000 else 30)]
    for brush in ("RAISE", "PAINT"):
        for live in (True, False):
            r = O.timed_stroke(sc, path, brush=brush, radius=5.0, strength=0.6, live=live)
            print(f"  {brush} {'written at every move' if live else 'overlay':22} point {r.point:7.1f} ms (worst "
                  f"{r.worst:.1f}), the write at the end {r.write:.0f} ms", flush=True)
