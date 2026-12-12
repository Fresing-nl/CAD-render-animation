"""P0622 prototype pictures: the example workshop (core.workshop.example) with its doors half open, from outside and
inside (Cycles on the processor, plain stand-in colours until 0621's looks). Run from the repository folder on the
prep branch prep/0622-doors-that-open:

    PYTHONPATH=. ~/venv/bin/python tasks/0622_prep/proto_render.py tasks/0622_prep/img
"""
import math
import sys
import time

import bpy
from mathutils import Vector

import fresing_render
fresing_render.register()
from fresing_render.blender import joints, maker_doors as MD, maker_workshop as MW, workspaces  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

out = sys.argv[-1]
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
MD.register()


def _plain(name, rgb, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


PICTURE = {"leaf": _plain("pic leaf", (0.09, 0.18, 0.32), 0.45, 0.3), "hardware": _plain("pic hw", (0.08, 0.08, 0.08), 0.4, 0.6),
           "frame": _plain("pic frame", (0.35, 0.36, 0.38), 0.4, 0.6), "floor": _plain("pic floor", (0.32, 0.32, 0.3), 0.7)}
MW.LOOKS.append(lambda kind, choice: PICTURE.get(kind))          # only for these pictures: the doors stand out
MW.new_from(sc, W.example())
for oid, v in (("o1", 2.6), ("o2", math.radians(75)), ("o3", 2.4), ("o15", math.radians(60)), ("o14", 4.35),
               ("o4", math.radians(40)), ("o10", math.radians(90))):
    joints.set_value(MD.joint(sc, oid), v)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4.0
sun.rotation_euler = (math.radians(58), 0.0, math.radians(-25))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1.0)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sc.world = w
ground = bpy.data.objects.new("ground", bpy.data.meshes.new("ground"))
ground.data.from_pydata([(-60, -60, -0.21), (100, -60, -0.21), (100, 80, -0.21), (-60, 80, -0.21)], [], [(0, 1, 2, 3)])
sc.collection.objects.link(ground)
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 24
sc.render.resolution_x, sc.render.resolution_y = 960, 540
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam


def shot(name, eye, at, lens):
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.render.filepath = f"{out}/{name}.png"
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(name, round(time.perf_counter() - t, 1), "s")


shot("outside", (13.5, -13.0, 3.2), (14.5, 1.0, 2.6), 22)
roof = [ob for n, ob in MW.objects(sc).items() if n.startswith(("roof ", "trim ", "lamps "))]
for ob in roof:
    ob.hide_render = True                                         # cut away: see the sectional door on its track
shot("inside", (31.0, 10.0, 6.8), (37.5, 0.5, 3.0), 22)
# the roller door o1 from the room, close: its curtain leaves the guides and winds onto the roll
from fresing_render.core import workshop_doors as D  # noqa: E402
from mathutils import Matrix  # noqa: E402
spec = W.opening_spec(MW.get(sc), "o1")
c = D.coil(spec)
F = Matrix(D.frame(spec))
y = spec["thickness"] / 2 + D.TRACK_GAP + c["axle_y"]
shot("roll", F @ Vector((-3.2, 5.5, 3.4)), F @ Vector((-0.6, y, c["axle_z"] - 0.6)), 30)
