"""P0624 prototype pictures + numbers: study 0571's two-room workshop with the hall's roof as a saw-tooth on trusses,
the shop's flat roof on rafters, a mezzanine with its stair in the shop, walkways and a hatched zone; the app's own
looks (0621). Cycles on the processor. Run from the repository folder on branch prep/0624-mezzanine-roofs:

    PYTHONPATH=. ~/venv/bin/python tasks/0624_prep/proto_render.py tasks/0624_prep/img [samples]
"""
import json
import math
import sys
import time

import bpy
from mathutils import Vector

import fresing_render
fresing_render.register()
from fresing_render.blender import maker_workshop as MW, workspaces  # noqa: E402
from fresing_render.core import workshop as W, workshop_mezz as MZ  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else "tasks/0624_prep/img"
samples = int(sys.argv[2]) if len(sys.argv) > 2 else 24
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
nums = {}

ws = W.example()
hall, shop = ws.room("hall"), ws.room("shop")
hall.roof, hall.pitch, hall.steel, hall.teeth, hall.lamps = "sawtooth", 22.0, "trusses", 3, "highbay"
shop.steel, shop.lamps = "rafters", "line"
ws.mezzanines.append(MZ.along_wall(ws, "shop", "back", 5.0, 3.2))
ws.markings += [{"id": "k1", "kind": "walkway", "points": [[1.0, 4.5], [24.5, 4.5]], "width": 1.2},
                {"id": "k2", "kind": "hatch", "points": [[16, 9], [22, 9], [22, 15], [16, 15]], "line": 0.12},
                {"id": "k3", "kind": "walkway", "points": [[27.0, 2.0], [38.5, 2.0]], "width": 1.0}]
t = time.perf_counter()
MW.new_from(sc, ws)
nums["build_s"] = round(time.perf_counter() - t, 3)
objs = MW.objects(sc)
nums["objects"] = len(objs)
nums["triangles"] = {n: sum(len(p.vertices) - 2 for p in ob.data.polygons) for n, ob in objs.items()
                     if n.split()[0] in ("steel", "mezzanine", "markings", "roof", "trim")}


def change(label, edit, **which):
    t = time.perf_counter()
    MW._change(sc, edit, **which)
    nums[label] = {"s": round(time.perf_counter() - t, 4), "rebuilt": MW.TIMES.get("rebuilt")}


def deck(w):
    w.mezzanines[0]["deck"] = 3.4
change("mezzanine_deck_change", deck, mezzanine="m1")
def turn_stair(w):
    w.mezzanines[0]["stairs"][0]["run"] = "right"
change("stair_turned", turn_stair, mezzanine="m1")
def walk(w):
    w.markings[0]["points"][1] = [25.0, 4.5]
change("marking_change", walk, marking="k1")
def eaves(w):
    w.room("hall").eaves = 9.5
change("hall_eaves_change", eaves, room="hall")
def back(w):
    w.room("hall").eaves = 9.0
change("hall_eaves_back", back, room="hall")

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4.0
sun.rotation_euler = (math.radians(55), 0.0, math.radians(-35))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1.0)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
sc.world = w
ground = bpy.data.objects.new("ground", bpy.data.meshes.new("ground"))
ground.data.from_pydata([(-80, -80, -0.21), (120, -80, -0.21), (120, 100, -0.21), (-80, 100, -0.21)], [], [(0, 1, 2, 3)])
sc.collection.objects.link(ground)
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.transparent_max_bounces = 32
sc.render.resolution_x, sc.render.resolution_y = 960, 540
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
times = {}


def shot(name, eye, at, lens):
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.render.filepath = f"{out}/{name}.png"  # the repository keeps them as .jpg (quality 85)
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    times[name] = round(time.perf_counter() - t, 1)
    print(name, times[name], "s", flush=True)


shot("outside_sawtooth", (-22.0, -30.0, 18.0), (16.0, 11.0, 6.0), 24)
shot("outside_glazing", (-20.0, 45.0, 16.0), (14.0, 10.0, 7.0), 26)
shot("inside_hall_trusses", (2.0, 1.5, 2.0), (16.0, 14.0, 7.0), 16)
shot("inside_shop_mezzanine", (38.5, 20.5, 2.2), (29.0, 9.0, 2.2), 16)
nums["render_s"] = times
nums["samples"] = samples
json.dump(nums, open(f"{out}/../numbers.json", "w"), indent=1)
print(json.dumps(nums, indent=1))
