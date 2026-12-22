"""Study 0806: from which distance do ours stop looking real? One animal at several distances through a 35 mm lens on a 1920
wide picture – every picture is the same crop round the animal, at its real size. ``distance.py <out> gull|far|cow|silver``"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
import cow, fish, gull, life  # noqa: E402,E401

out, kind = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils  # noqa: E402
addon_utils.enable("cycles", default_set=True)
sc = bpy.context.scene
if kind == "cow":
    rest = cow.build(bpy, voxel=0.028)
    shape = life.cow_poses(cow, rest)[10]
    mat, size, dist = life.material(bpy, "Cow", coat=True, rough=0.8), 2.6, (4, 8, 15, 25)
elif kind == "silver":
    shape = life.fish_poses(fish, "silver")[3]
    mat, size, dist = life.material(bpy, "Fish", rough=0.32), 0.34, (0.7, 1.5, 3, 6)
elif kind == "far":
    shape = (*gull.lite(gull.flap(0.1)), None)
    mat, size, dist = life.material(bpy, "Gull"), 1.6, (15, 30, 60, 120)
else:
    shape = life.gull_poses(gull)[2 if kind == "gull" else 77]
    mat, size, dist = life.material(bpy, "Gull"), 1.6 if kind == "gull" else 0.75, (4, 8, 15, 30)
ob = life.shapes(bpy, sc, "S", [shape], mat).objects[0]
sc.collection.objects.link(ob)
P = np.asarray(shape[0])
mid = Vector((P.min(0) + P.max(0)) / 2)
low = float(P[:, 2].min())
if kind in ("cow", "stand"):
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, low))
    g = bpy.data.materials.new("ground")
    g.use_nodes = True
    g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.10, .15, .045, 1) if kind == "cow" else (.25, .25, .24, 1)
    bpy.context.object.data.materials.append(g)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.04, .14, .17, 1) if kind == "silver" else (.42, .56, .75, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.rotation_euler = 3.0, 0.01, (0.75, 0.25, 0.6)
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens, cam.data.clip_start = 35, 0.05
r = sc.render
r.engine, r.threads_mode, r.threads = "CYCLES", "FIXED", 2
sc.cycles.samples, sc.cycles.use_denoising = 48, True
sc.view_settings.view_transform = "AgX"
r.resolution_x, r.resolution_y = 1920, 1080
for d in dist:
    if os.path.isfile(os.path.join(out, f"{kind}_{d:g}m.png")):
        continue
    e = mid + Vector((0.62, -0.75, 0.02 if kind in ("cow", "stand") else 0.22)).normalized() * d
    cam.location, cam.rotation_euler = e, (mid - e).to_track_quat("-Z", "Y").to_euler()
    px = size * 1.15 / d * 35 / 36 * 1920
    hw, hh = min(0.5, px / 1920 / 2), min(0.5, px * 0.7 / 1080 / 2)
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .5 - hw, .5 + hw, .5 - hh, .5 + hh
    r.filepath = os.path.join(out, f"{kind}_{d:g}m.png")
    bpy.ops.render.render(write_still=True)
    print(kind, d, "m:", round(px / 1.15), "px long")
