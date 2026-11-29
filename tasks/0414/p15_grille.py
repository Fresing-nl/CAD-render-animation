"""0414 point 15 (0270/0274, guide "The see-through finishes show the part's back face through the holes"): a plate of
1 mm and one of 20 mm with the finish "Plastic grille, fine holes", seen at 40° in front of a red wall. Through a real
grille you see the wall; through the thick one the app shows its own back face (grey) where the holes do not line up.
Prints the share of red seen inside each plate's outline.

    cd <checkout of the tag> && PYTHONPATH=. ~/venv/bin/python <this file> <scratch folder>
"""
import math
import os
import sys

import numpy as np

import bpy
import addon_utils
from mathutils import Matrix, Vector

import fresing_render
from fresing_render.blender import materials

out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/tmp/p15")
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene


def box(name, size, at):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = (s / 2 for s in size)
    v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    me.update()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = at
    return ob


mm = 0.001
thin = box("thin plate", (40 * mm, 1 * mm, 40 * mm), (-25 * mm, 0, 0))
thick = box("thick plate", (40 * mm, 20 * mm, 40 * mm), (25 * mm, 0, 0))
mat = materials.ensure_material("Grille", "grille", "RAL 7016", 0.0)
for ob in (thin, thick):
    materials.assign(ob, mat)
wall = box("red wall", (400 * mm, 1 * mm, 400 * mm), (0, 150 * mm, 0))
red = bpy.data.materials.new("red")
red.use_nodes = True
nt = red.node_tree
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (1, 0, 0, 1)
em.inputs["Strength"].default_value = 2.0
nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
wall.data.materials.append(red)
light = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
light.data.energy = 3.0
light.rotation_euler = (math.radians(-50), 0, math.radians(20))
sc.collection.objects.link(light)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
d = 0.22
a = math.radians(40)                                  # 40° off square to the plates, from the front (-Y)
cam.location = (d * math.sin(a), -d * math.cos(a), 0.0)
cam.rotation_euler = (math.radians(90), 0, a)
cam.data.lens = 50
r = sc.render
r.engine = "CYCLES"
sc.cycles.samples = 32
sc.cycles.transparent_max_bounces = 32
r.resolution_x, r.resolution_y = 720, 400
r.filepath = os.path.join(out, "grille.png")
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(r.filepath)
px = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
for ob in (thin, thick):
    pts = [world_to_camera_view(sc, cam, ob.matrix_world @ Vector((x * 0.012, -ob.dimensions.y / 2, z * 0.012)))
           for x in (-1, 1) for z in (-1, 1)]                       # the middle of the plate's front face
    xs = [int(p.x * r.resolution_x) for p in pts]
    ys = [int((1 - p.y) * r.resolution_y) for p in pts]
    patch = px[min(ys):max(ys), min(xs):max(xs)]
    redness = (patch[..., 0] > 0.3) & (patch[..., 0] > 2.5 * patch[..., 1])
    print(f"[p15] {ob.name}: red (the wall behind) in {redness.mean() * 100:.0f} % of the plate's middle "
          f"({patch.shape[1]} x {patch.shape[0]} px)")
fresing_render.unregister()
