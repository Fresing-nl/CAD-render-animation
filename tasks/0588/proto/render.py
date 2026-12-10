"""Task 0588: render one solver's last frame – the box and the strap (6 mm thick, a 2 t web sling's green) – 2560 px.
Real Blender 5.2.3, Cycles CPU:
    blender -b --factory-startup --python render.py -- out_<case>.npz <edge_r> <out.png> [wide]
"""
import sys
import numpy as np
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
npz, edge_r, out = argv[0], float(argv[1]), argv[2]
wide = len(argv) > 3 and argv[3] == "wide"
d = np.load(npz)
x, tris = d["x"], d["tris"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"
scn.cycles.samples = 48
scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 2560, 1440
scn.render.image_settings.file_format = "PNG"
scn.view_settings.view_transform = "AgX"
scn.view_settings.look = "AgX - Medium High Contrast"

def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

# box with a rounded edge (bevel), steel painted grey
hx, hy, hz = 0.30, 0.30, 0.40
me = bpy.data.meshes.new("box")
V = [[sx * hx, sy * hy, sz * hz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
me.from_pydata(V, [], F)
box = bpy.data.objects.new("box", me); scn.collection.objects.link(box)
box.location = (-hx, 0, -hz)
if edge_r > 0:
    bv = box.modifiers.new("b", "BEVEL"); bv.width = edge_r; bv.segments = 12
box.data.materials.append(mat("steel", (0.30, 0.33, 0.36), 0.45, 0.6))
# strap: the solver's middle surface, made 6 mm thick round it
sm = bpy.data.meshes.new("strap")
sm.from_pydata(x.tolist(), [], tris.tolist())
for p in sm.polygons:
    p.use_smooth = True
strap = bpy.data.objects.new("strap", sm); scn.collection.objects.link(strap)
so = strap.modifiers.new("s", "SOLIDIFY"); so.thickness = 0.006; so.offset = 0.0
strap.data.materials.append(mat("web_green", (0.05, 0.35, 0.08), 0.8))
# floor far below, world light, two area lights
world = bpy.data.worlds.new("w"); scn.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.58, 0.62, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.25
for loc, power, size in (((0.8, -0.9, 1.0), 45, 0.6), ((-0.6, 0.8, 0.6), 15, 0.8)):
    ld = bpy.data.lights.new("l", "AREA"); ld.energy = power; ld.size = size
    lo = bpy.data.objects.new("l", ld); scn.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.cameras.new("c")
co = bpy.data.objects.new("c", cam); scn.collection.objects.link(co); scn.camera = co
if wide:
    cam.lens = 35; eye = Vector((1.15, -1.25, 0.55)); look = Vector((-0.12, 0.0, -0.25))
else:
    cam.lens = 100; eye = Vector((0.42, -0.50, 0.30)); look = Vector((0.0, 0.0, -0.01))
co.location = eye
co.rotation_euler = (look - eye).to_track_quat("-Z", "Y").to_euler()
scn.render.filepath = out
bpy.ops.render.render(write_still=True)
