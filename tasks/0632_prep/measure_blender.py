"""Prep 0632: photo grounds on the terrain – render cost and pictures (bpy module, Cycles CPU, no graphics card).

    ~/venv/bin/python tasks/0632_prep/measure_blender.py <folder with Poly Haven 1k maps> <out folder>

The folder holds one sub-folder per texture (``forrest_ground_01``, ``gravel_floor_02``, ``aerial_rocks_02``) with
Poly Haven's 1k JPEGs (diff, rough, disp, arm) – CC0, downloaded by hand for the prep, never committed. Makes a
120 m terrain with hills, paints gravel and rock patches, then renders the same two views (high: a crane's view of
the whole site; low: 1.7 m eye height) with (A) the app's own looks and (D) the photo grounds as task 0632 builds them
(the prep's variants B / C with their switches are gone – their numbers are in ``data/``), interleaved in 3 rounds;
prints the times and writes ``numbers.json`` (medians) and the pictures.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
fresing_render.register()
from fresing_render.blender import ground_photo as GPB  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import texture_material  # noqa: E402
from fresing_render.blender import workspaces  # noqa: E402
from fresing_render.core import libraries as LB  # noqa: E402
from fresing_render.core import texture_maps as TM  # noqa: E402

MT.register()
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
t = MT.make(sc, 120.0, 120.0, 0.5)
t.hills(amp=3.0, scale=40.0, seed=7, keep_flat=12.0)
for x, y, r in ((-8, 6, 9), (12, -10, 6), (-20, -18, 7)):
    t.paint_dab(1, x, y, r, edge_noise=0.5)
for x, y, r in ((25, 20, 8), (-30, 30, 10)):
    t.paint_dab(5, x, y, r, edge_noise=0.5)
MT.update(sc)

# sky + sun
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.6, 0.85, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
r = sc.render
r.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 24
sc.cycles.use_denoising = False
r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 360, 100
VIEWS = {"high": ((55, -55, 40), (0, 0, 0), 50), "low": ((0, -14, 1.7), (0, 10, 0.2), 35)}


def look_at(pos, at, lens):
    cam.location = Vector(pos)
    d = Vector(at) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def photo(slot, folder, name, size):
    files = [os.path.join(SRC, folder, f) for f in sorted(os.listdir(os.path.join(SRC, folder)))]
    mat = texture_material.build("FRM " + name, TM.recognise(files), size)
    mat.use_fake_user = True
    LB.stamp(mat, {"source": "polyhaven", "source_id": folder, "name": name, "licence": "CC0", "pass_on": "yes"})
    key = "own:lib" + folder
    pm = sc.fresing.project_materials.add()
    pm.name, pm.title, pm.blend_mat = key, name, mat.name
    t0 = time.perf_counter()
    MT.set_look(sc, slot, key)
    return time.perf_counter() - t0


def render_all(tag):
    times = {}
    for v, (pos, at, lens) in VIEWS.items():
        look_at(pos, at, lens)
        r.filepath = os.path.join(OUT, f"{tag}_{v}.png")
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        times[v] = round(time.perf_counter() - t0, 2)
    print(tag, times, flush=True)
    return times


nums = {"machine": f"web machine, {os.cpu_count()} cores, Cycles CPU, 640 x 360, 24 samples"}
# task 0632: the app's looks and the photo grounds as task 0632 builds them (Q2: breaker on the colour only, Metallic
# always unlinked), INTERLEAVED in 3 rounds – one machine's speed wanders ±10 % between runs; the medians count
import statistics
SL = ((0, "forrest_ground_01", "Forest ground 01", 2.0), (1, "gravel_floor_02", "Gravel floor 02", 2.0),
      (5, "aerial_rocks_02", "Aerial rocks 02", 4.0))
nums["set_look_s"] = {a[1]: round(photo(*a), 3) for a in SL}
keys = {a[0]: "own:lib" + a[1] for a in SL}
rounds = {"A": [], "D": []}
for rnd in range(3):
    for i in keys:
        MT.set_look(sc, i, "ground:" + MT.current(sc).slots[i].kind)
    rounds["A"].append(render_all(f"A_app_{rnd}"))
    for i, k in keys.items():
        MT.set_look(sc, i, k)
    rounds["D"].append(render_all(f"D_photo_{rnd}"))
nums["rounds"] = rounds
nums["D_x_app_median"] = {v: round(statistics.median(x[v] for x in rounds["D"]) /
                                   statistics.median(x[v] for x in rounds["A"]), 2) for v in VIEWS}
with open(os.path.join(OUT, "numbers.json"), "w") as fh:
    json.dump(nums, fh, indent=1)
print(json.dumps(nums, indent=1))
