"""Cycles pictures of the parts: ~/venv/bin/python tasks/0827/proto/render_parts.py <shapes.blend> <out dir> <width> <samples> [names]"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", ".."), HERE]
import bpy
import fresing_render
fresing_render.register()
from mathutils import Vector
src, out, W, SPP = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
bpy.ops.wm.open_mainfile(filepath=src)
import lib
sc = bpy.context.scene
want = sys.argv[5].split(",") if len(sys.argv) > 5 else None
roots = sorted((o for o in bpy.data.objects if lib.TAG in o), key=lambda o: o.matrix_world.translation.x)
names = ["wheel_solid", "wheel_truck", "pipe", "rail", "gears"]
# (stand-up turn of the root, view direction, zoom)
VIEW = {"wheel_solid": ("lie", (0.55, -1, 0.42), 1.0), "wheel_truck": ("lie", (0.6, -1, 0.35), 1.0), "pipe": ("", (0.35, -1, 0.35), 1.0),
        "rail": ("", (-0.55, -1, 0.42), 0.9), "gears": ("lie", (0.32, -1, 0.42), 1.0)}
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = SPP, True, 6
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, int(W * 0.68), 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes["Background"]
sky = nt.nodes.new("ShaderNodeTexGradient"); co = nt.nodes.new("ShaderNodeTexCoord"); ra = nt.nodes.new("ShaderNodeValToRGB"); mp = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(co.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[2], ra.inputs[0]); nt.links.new(ra.outputs[0], bg.inputs[0])
ra.color_ramp.elements[0].color = (0.22, 0.23, 0.24, 1); ra.color_ramp.elements[1].color = (0.95, 0.97, 1, 1); bg.inputs[1].default_value = 0.55
fl = bpy.data.materials.new("floor"); fl.use_nodes = True
b = fl.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.42, 0.43, 0.44, 1); b.inputs["Roughness"].default_value = 0.55
bpy.ops.mesh.primitive_plane_add(size=400); floor = bpy.context.object; floor.data.materials.append(fl)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
lights = []
for i in range(3):
    l = bpy.data.objects.new(f"l{i}", bpy.data.lights.new(f"l{i}", "AREA")); sc.collection.objects.link(l); lights.append(l)
def aim(o, at): o.rotation_euler = (at - o.location).to_track_quat("-Z", "Y").to_euler()
for n, r in zip(names, roots):
    if want and n not in want: continue
    for q in roots:
        for c in q.users_collection: c.hide_render = q is not r
    turn, d, zoom = VIEW[n]
    if turn: r.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(v) for o in lib.objects(r).values() if o.type == "MESH" for v in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    mid, size = (lo + hi) / 2, (hi - lo).length
    floor.location.z = lo.z
    d = Vector(d).normalized()
    cam.location = mid + d * size * 2.0 / zoom; aim(cam, mid); cam.data.clip_end = 1000
    for l, (v, e, sz) in zip(lights, (((-0.9, -0.8, 1.3), 34, 0.9), ((1.3, -0.3, 0.7), 12, 1.2), ((0.3, 1.2, 1.0), 26, 0.7))):
        l.location = mid + Vector(v) * size * 1.5; aim(l, mid); l.data.energy = e * size * size; l.data.size = sz * size
    sc.render.filepath = os.path.join(out, n + ".png"); bpy.ops.render.render(write_still=True)
