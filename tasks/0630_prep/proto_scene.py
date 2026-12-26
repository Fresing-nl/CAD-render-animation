"""Prep 0630: the prototype's scene – three buildings of one workshop on a hilly terrain, aprons, an asphalt yard;
times of the build and of changes; one picture. Run on the prep branch with the venv's bpy:
    ~/venv/bin/python tasks/0630_prep/proto_scene.py <out dir> [--render]
"""
import json
import math
import os
import sys
import time

import bpy
import fresing_render
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
fresing_render.register()
from fresing_render.blender import maker_site, maker_terrain, maker_workshop as MW, workspaces  # noqa: E402
maker_site.register()
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
N = {}

t0 = time.perf_counter()
t = maker_terrain.make(sc, 160.0, 160.0, 0.5, centre=(25.0, 20.0))
t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=18.0, centre=(13.0, 10.0))
maker_terrain.update(sc)
N["terrain_make_s"] = time.perf_counter() - t0

ws = W.rectangle(26.0, 20.0, 7.0, "pitched", 10.0, name="Hall")
S.add_building(ws, "office", at=(48.0, 8.0), turn=0.0)
S.add_building(ws, "store", at=(18.0, 52.0), turn=25.0)
for b in S.buildings(ws):
    if b.name != "Hall":
        f = S.fit_level(t, b)
        S.set_level(ws, b, f.level)
        N[f"fit_{b.name}"] = f.words
yard = [(-4.0, -16.0), (34.0, -16.0), (34.0, -1.2), (-4.0, -1.2)]
plane = S.fit_yard(t, yard, at=(13.0, -1.2, -S.STEP_DOWN))
S.add_yard(ws, yard, "asphalt", plane)
sc.fresing.maker.detail = "FULL"
t0 = time.perf_counter()
MW.new_from(sc, ws)
N["workshop_build_s"] = time.perf_counter() - t0
N["after_hook"] = dict(maker_site.TIMES)

# a change: the store's level raised 0.5 m (the rooms' parts, its aprons, its stamp)
ws2 = MW.copy(sc)
store = [b for b in S.buildings(ws2) if b.name == "Store"][0]
S.set_level(ws2, store, store.level + 0.5)
names = set()
for rid in store.rooms:
    names |= W.changes(ws2, room=rid, detail=MW.detail(sc))
t0 = time.perf_counter()
MW.rebuild(sc, ws2, names)
N["store_level_change_s"] = time.perf_counter() - t0
N["store_level_hook"] = dict(maker_site.TIMES)

# a change: the store moved 6 m and turned 10°
ws3 = MW.copy(sc)
store = [b for b in S.buildings(ws3) if b.name == "Store"][0]
was = set(W.part_names(ws3, MW.detail(sc)))
S.move_building(ws3, store, 6.0, 0.0, turn=10.0)
names = set()
for n in {w.a for w in ws3.walls if w.id in store.walls}:
    names |= W.changes(ws3, node=n, detail=MW.detail(sc))
t0 = time.perf_counter()
MW.rebuild(sc, ws3, names, was)
N["store_move_s"] = time.perf_counter() - t0
N["store_move_hook"] = dict(maker_site.TIMES)
N["objects"] = len(MW.collection(sc).objects)
N["terrain_points"] = t.points
N["problems"] = S.problems(MW.get(sc))

if "--render" in sys.argv:
    from mathutils import Vector
    maker_terrain.take_the_floor(sc)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.lens = 28
    cam.location = (-38.0, -52.0, 22.0)
    d = Vector((24.0, 18.0, 2.0)) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.world = world
    sc.render.engine = "CYCLES"
    sc.cycles.samples = int(os.environ.get("SAMPLES", "24"))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.filepath = os.path.join(out, "site.png")
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    N["render_s"] = time.perf_counter() - t0
with open(os.path.join(out, "numbers.json"), "w") as f:
    json.dump(N, f, indent=1, default=str)
print(json.dumps(N, indent=1, default=str))
