"""What 2,000 things for gardens cost: time to set down, memory of the shapes, and a small picture with and without them.

    ~/venv/bin/python tasks/1015_page/c/many.py [number]"""
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.blender import garden_things as GT  # noqa: E402
from fresing_render.core import garden_things as G  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
bpy.ops.mesh.primitive_plane_add(size=800)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
s.camera, cam.location, cam.rotation_euler = cam, (0, -190, 60), (1.25, 0, 0)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
s.collection.objects.link(sun)
sun.data.energy, sun.rotation_euler = 3, (.8, .3, 0)
s.render.engine, s.cycles.samples, s.cycles.use_denoising = "CYCLES", 4, False
s.render.resolution_x, s.render.resolution_y, s.render.filepath = 480, 270, "/tmp/many.png"


def shot():
    t = time.perf_counter()
    bpy.ops.render.render()
    return time.perf_counter() - t


shot()
empty = shot()
r = np.random.default_rng(3)
ids = list(G.things())
rows = [(G.ask(ids[i % len(ids)], number=int(r.integers(1000)), wear=float(r.random())), (float(r.uniform(-140, 140)), float(r.uniform(-140, 140)), 0.0), float(r.uniform(0, 360))) for i in range(n)]
t = time.perf_counter()
ob = GT.add_many(s, rows)
bpy.context.view_layer.update()
first = time.perf_counter() - t
t = time.perf_counter()
GT.add_many(s, rows)
again = time.perf_counter() - t
tri = sum(len(m.polygons) for m in bpy.data.meshes)
print(f"{n} things of {len(ids)} kinds: first time {first:.2f} s (shapes drawn), again {again:.2f} s; {len(GT.shapes())} shapes, {tri:,} faces kept in all")
GT.remove(GT.things(s)[-1])
full = shot()
print(f"picture 480 x 270, 4 samples: {empty:.2f} s without them, {full:.2f} s with them")
