"""Prep 0632: photo grounds on the terrain – render cost and pictures (bpy module, Cycles CPU, no graphics card).

    ~/venv/bin/python tasks/0632_prep/measure_blender.py <folder with Poly Haven 1k maps> <out folder>

The folder holds one sub-folder per texture (``forrest_ground_01``, ``gravel_floor_02``, ``aerial_rocks_02``) with
Poly Haven's 1k JPEGs (diff, rough, disp, arm) – CC0, downloaded by hand for the prep, never committed. Makes a
120 m terrain with hills, paints gravel and rock patches, then renders the same two views (high: a crane's view of
the whole site; low: 1.7 m eye height) with (A) the app's own looks, (B) photo grounds without the repeat breaker,
(C) photo grounds with it; prints the times and writes ``numbers.json`` and the pictures.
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
nums["A_app_looks"] = render_all("A_app")
nums["set_look_s"] = {
    "forrest_ground_01 (slot 0)": round(photo(0, "forrest_ground_01", "Forest ground 01", 2.0), 3),
    "gravel_floor_02 (slot 1)": round(photo(1, "gravel_floor_02", "Gravel floor 02", 2.0), 3),
    "aerial_rocks_02 (slot 5)": round(photo(5, "aerial_rocks_02", "Aerial rocks 02", 4.0), 3),
}
GPB.NO_METAL["on"] = False
MT._slots_changed(sc, t)
nums["B0_photo_plain_metal_linked"] = render_all("B0_photo_metal")
GPB.NO_METAL["on"] = True
GPB.BREAKER["on"] = False
MT._slots_changed(sc, t)
nums["B_photo_plain"] = render_all("B_photo_plain")
GPB.BREAKER["on"] = True
t0 = time.perf_counter()
MT._slots_changed(sc, t)
nums["rebuild_3_groups_s"] = round(time.perf_counter() - t0, 3)
nums["C_photo_breaker"] = render_all("C_photo_breaker")
GPB.BREAK_COLOUR_ONLY["on"] = True
MT._slots_changed(sc, t)
nums["D_photo_breaker_colour_only"] = render_all("D_photo_breaker_colour")
GPB.BREAK_COLOUR_ONLY["on"] = False
for k in ("B0_photo_plain_metal_linked", "B_photo_plain", "C_photo_breaker", "D_photo_breaker_colour_only"):
    nums[k + "_x_app"] = {v: round(nums[k][v] / nums["A_app_looks"][v], 2) for v in VIEWS}
with open(os.path.join(OUT, "numbers.json"), "w") as fh:
    json.dump(nums, fh, indent=1)
print(json.dumps(nums, indent=1))
