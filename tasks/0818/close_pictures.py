"""Close-up pictures of a plant (task 0818c, round 2): today's near form or the close-up one, at eye height (1.7 m).

    ~/venv/bin/python tasks/0818/close_pictures.py <plant> <out.png> --form close|near --at 2|5|15|sun|leaves [--grey] [--width 1600]

``2 | 5 | 15`` = m from the trunk · ``sun`` = the sun behind the leaves · ``leaves`` = 2 m from the lowest leaves (as from a lift) ·
``scene`` = all five kinds standing together in one garden, today's grass between them ·
``--grey`` = one mid-grey, the sun low from the side: is it shape, or only colour?"""
import argparse
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("plant")
ap.add_argument("out")
ap.add_argument("--form", default="close")
ap.add_argument("--at", default="5")
ap.add_argument("--grey", action="store_true")
ap.add_argument("--width", type=int, default=1600)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--shape", type=int, default=0)
a = ap.parse_args()
import fresing_render  # noqa: E402
fresing_render.register()
from fresing_render.blender import maker_scatter as MS, plant_close as BC, props_scale  # noqa: E402
from fresing_render.core import plant_close as C, plant_sets, plant_ways  # noqa: E402

sc = bpy.context.scene
for o in list(sc.objects):
    bpy.data.objects.remove(o)


def ground(x, y):
    p = np.column_stack([np.ravel(x), np.ravel(y), np.zeros(np.size(x))])
    h = 0.16 * C.fbm(p / 5.0, 3, 3) + 0.018 * C.fbm(p / 0.35, 4, 3) - 0.16 * C.fbm(np.zeros((1, 3)), 3, 3) - 0.018 * C.fbm(np.zeros((1, 3)), 4, 3)
    return h.reshape(np.shape(x))


def add(name, data):
    o = bpy.data.objects.new(name, data)
    sc.collection.objects.link(o)
    return o


def form(plant, shape, on=ground):
    return BC.mesh(plant, shape, on) if a.form == "close" else MS.mesh_from("tree", plant_sets.shape(plant, shape, "DETAILED"))


tree = None if a.at == "scene" else add("tree", BC.mesh(a.plant, a.shape, ground) if a.form == "close" else MS.mesh_from("tree", plant_sets.shape(a.plant, a.shape, "DETAILED")))
V = plant_sets.shape(a.plant, a.shape, "DETAILED").verts()
g = np.concatenate([-np.geomspace(300, 8, 40), np.linspace(-7.9, 7.9, 260), np.geomspace(8, 300, 40)])
X, Y = np.meshgrid(g, g, indexing="ij")
Z = ground(X, Y)
k = len(g)
i, j = np.meshgrid(np.arange(k - 1), np.arange(k - 1), indexing="ij")
F = np.stack([i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1], 2).reshape(-1, 4)
me = bpy.data.meshes.new("ground")
me.from_pydata(np.stack([X, Y, Z], 2).reshape(-1, 3).tolist(), [], F.tolist())
me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
soil = bpy.data.materials.new("soil")
T = MS._Tree(soil.node_tree)
b = soil.node_tree.nodes["Principled BSDF"]
at = T.n("ShaderNodeTexCoord").outputs["Object"]
n1, n2 = BC._noise(T, at, 1.3, detail=6.0), BC._noise(T, at, 45.0, detail=8.0, rough=0.75)
c = MS._mix_colour(T, BC._ramp(T, n1, 0.35, 0.65), (0.235, 0.175, 0.115), (0.33, 0.265, 0.185))
c = MS._mix_colour(T, BC._ramp(T, n2, 0.35, 0.7, 0.0, 0.6), c, (0.13, 0.095, 0.062))
T.L.new(c, b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.95
BC._bump(T, b, n2, 0.02, 0.8)
me.materials.append(soil)
add("ground", me)

world = bpy.data.worlds.new("sky")
sc.world = world
bg = world.node_tree.nodes["Background"]
sky = world.node_tree.nodes.new("ShaderNodeTexGradient")
geo = world.node_tree.nodes.new("ShaderNodeTexCoord")
sep, ramp = world.node_tree.nodes.new("ShaderNodeSeparateXYZ"), world.node_tree.nodes.new("ShaderNodeValToRGB")
world.node_tree.nodes.remove(sky)
L = world.node_tree.links
L.new(geo.outputs["Generated"], sep.inputs[0])
L.new(sep.outputs[2], ramp.inputs[0])
ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.72, 0.80, 0.88, 1), (0.16, 0.33, 0.66, 1)
L.new(ramp.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = 0.75 if not a.grey else 0.35
sun = add("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 4.6, 0.0093, (1.0, 0.94, 0.85)

n = plant_ways.numbers(plant_sets.plants()[a.plant].way, plant_sets.plants()[a.plant].grow)
near = getattr(n, "fin_out", 0.0) * 0.55 if getattr(n, "fins", 0) else n.trunk
turn = Vector((-math.sin(0.5), -math.cos(0.5), 0.0))              # from the trunk to the camera
right = Vector((-turn.y, turn.x, 0.0))
lens, look = 28.0, None
if a.at == "scene":
    for plant, shape, x, y in (("river_red_gum", 0, 4.6, 5.6), ("coconut_palm", 0, -3.4, 4.6), ("coconut_palm", 2, -7.5, 9.5), ("date_palm", 1, 1.0, 12.0),
                               ("umbrella_acacia", 1, -13.5, 22.0), ("kapok", 1, 11.0, 24.0), ("river_red_gum", 2, -3.0, 34.0), ("umbrella_acacia", 3, 24.0, 38.0),
                               ("date_palm", 3, -24.0, 36.0), ("coconut_palm", 3, 4.5, 40.0)):
        z0 = float(ground(np.array([x]), np.array([y]))[0])
        o = add(plant, form(plant, shape, lambda u, v, x=x, y=y, z0=z0: ground(np.asarray(u) + x, np.asarray(v) + y) - z0))
        o.location = (x, y, z0)
    rng = np.random.default_rng(4)
    tufts = [MS.mesh_from("grass", plant_sets.shape("cogon", s, "DETAILED")) for s in range(4)]
    xy = np.column_stack([rng.uniform(-45, 45, 9000), rng.uniform(3, 80, 9000)])
    xy = xy[(C.noise(np.column_stack([xy / 5.0, np.zeros(len(xy))]), 8) > -0.15) & (np.abs(xy[:, 0] - 0.4 - 0.05 * xy[:, 1]) > 1.6)]
    for q, h in zip(xy, ground(xy[:, 0], xy[:, 1])):
        o = add("grass", tufts[rng.integers(4)])
        o.location, o.rotation_euler.z, o.scale = (q[0], q[1], h), rng.uniform(0, 6.28), (rng.uniform(0.5, 1.2),) * 3
    man = add("person", props_scale.make_mesh("PERSON", "person"))
    man.location = (0.9, 8.0, float(ground(np.array([0.9]), np.array([8.0]))[0]))
    man.rotation_euler.z = 2.6
    eye, look, lens = Vector((0, 0, 1.7 + float(ground(np.zeros(1), np.zeros(1))[0]))), Vector((0.3, 10.0, 3.9)), 22.0
    light = Vector((-0.9, -0.35, 0.80))
elif a.at in ("2", "5", "15"):
    d = float(a.at)
    eye = turn * (d + near)
    top = {2.0: 0.95, 5.0: 2.4, 15.0: 5.2}[d]
    look = Vector((0, 0, top))
    lens = {2.0: 28.0, 5.0: 24.0, 15.0: 24.0}[d]
    light = (-turn * -0.55 - right * 0.95 + Vector((0, 0, 0.85))) if not a.grey else (turn * 0.35 - right * 1.0 + Vector((0, 0, 0.32)))
else:                                                             # by the lowest leaves on the camera's side
    names = plant_sets.shape(a.plant, a.shape, "DETAILED")
    leafs = names.verts()[np.unique(np.concatenate([f.ravel() for f in names.of(n.mat)]))]
    side = leafs @ np.array(turn)
    pick = leafs[(side > 0.35 * side.max())]
    low = pick[np.argsort(pick[:, 2])[:max(len(pick) // 12, 10)]]
    spot = Vector(np.median(low, 0))
    if a.at == "leaves":
        eye = spot + turn * 2.0 + Vector((0, 0, -0.25))
        look, lens = spot + Vector((0, 0, 0.25)), 35.0
        light = turn * 0.6 - right * 0.8 + Vector((0, 0, 0.9))
    else:                                                         # looking up through them into the light
        eye = Vector((spot.x, spot.y, 0)) + turn * 1.2 + Vector((0, 0, 1.7)) if spot.z > 4.0 else spot + turn * 2.0
        eye = spot + turn * 1.6 + Vector((0, 0, -1.1))
        look, lens = spot + Vector((0, 0, 0.5)), 35.0
        w = (look - eye).normalized()
        light = w + right * 0.28 + Vector((0, 0, 0.35))
sun.rotation_euler = light.to_track_quat("Z", "Y").to_euler()
if a.at in ("5", "15"):
    man = add("person", props_scale.make_mesh("PERSON", "person"))
    man.location = right * (1.15 if a.at == "5" else 2.2) + turn * near * 1.1
    man.location.z = float(ground(np.array([man.location.x]), np.array([man.location.y]))[0])
    man.rotation_euler.z = 0.6
cam = add("cam", bpy.data.cameras.new("cam"))
if a.at in ("2", "5", "15"):
    eye.z = 1.7 + float(ground(np.array([eye.x]), np.array([eye.y]))[0])
cam.location = eye
cam.rotation_euler = (look - eye).to_track_quat("-Z", "Y").to_euler()
cam.data.lens, cam.data.clip_start, cam.data.clip_end, sc.camera = lens, 0.05, 2000.0, cam
if a.at in ("leaves", "sun"):
    cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, (look - eye).length, 5.6
sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", a.samples, True
sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = a.width, int(a.width * (0.5625 if a.at == "scene" else 0.72)), 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.75 if a.at == "sun" else 0.35 if not a.grey else 0.5
if a.grey:
    m = bpy.data.materials.new("grey")
    m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.32, 0.32, 0.32, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    sc.view_layers[0].material_override = m
sc.render.filepath = os.path.abspath(a.out)
bpy.ops.render.render(write_still=True)
sys.stdout.flush()
os._exit(0)
