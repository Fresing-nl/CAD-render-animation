"""Study 0799, step 5: one outdoor scene of ours rendered as the app makes it today, then with four cheap changes of
the kind the big landscapes use (undergrowth and small trees at the wood's edge, a wider spread of sizes, a colour of
its own per plant, haze with distance). Bpy module; not app code.   looks.py <out folder> [width]"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
os.environ["FRESING_WORKSPACE_START"] = "All functions"
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import fresing_render  # noqa: E402

OUT, W = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 960
os.makedirs(OUT, exist_ok=True)
fresing_render.register()
from fresing_render.blender import maker_scatter as MS, maker_terrain as MT, workspaces  # noqa: E402
import fresing_render.core.scatter as S  # noqa: E402

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MT.forget(), MS.forget()
t = MT.make(sc, 260.0, 260.0, 0.5)
t.hills(amp=9.0, scale=80.0, keep_flat=35.0, centre=(0.0, 0.0))
MT.update(sc)
wood = [(-55, 45, 30), (-15, 75, 30), (30, 85, 30), (75, 60, 32), (95, 100, 34), (-95, 85, 34), (0, 115, 34)]
ids = {k: MS.add_layer(sc, k).id for k in ("broadleaf", "bush", "grass")}
for x, y, r in wood:
    MS.paint(sc, ids["broadleaf"], x, y, r)
for k in range(12):
    MS.paint(sc, ids["bush"], -40 + 7 * k, 33 + 3 * math.sin(k), 4.0)
MS.paint(sc, ids["grass"], 0, -30, 45.0)
MT.update(sc)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.location = (0.0, -45.0, float(t.height(np.array([0.0]), np.array([-45.0]))[0]) + 1.8)
cam.rotation_euler = (math.radians(91), 0, 0)
cam.data.lens, sc.camera = 28.0, cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 4.0, 0.009, (1.0, 0.93, 0.82)
sun.rotation_euler = (math.radians(52), 0, math.radians(-55))
sc.collection.objects.link(sun)
w = sc.world = bpy.data.worlds.new("w")
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.70, 0.95, 1), 0.7
r = sc.render
r.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 48, True
r.resolution_x, r.resolution_y, r.resolution_percentage = W, W * 9 // 16, 100


def render(name):
    t0 = time.time()
    r.filepath, r.image_settings.file_format = os.path.join(OUT, name + ".png"), "PNG"
    bpy.ops.render.render(write_still=True)
    print(name, round(time.time() - t0, 1), "s", flush=True)


render("today")
# 1 undergrowth: bushes under and round the trees; young trees at the edge   2 sizes
for x, y, rad in wood:
    MS.paint(sc, ids["bush"], x, y, rad + 3.0, value=0.45)
young = MS.add_layer(sc, "broadleaf")
for x, y, rad in wood:
    MS.paint(sc, young.id, x, y - 6, rad)
sco = MS.live(sc)
for ly in sco.layers:
    if ly.id == young.id:
        ly.size, ly.seed = (0.18, 0.55), 7
    elif ly.id == ids["broadleaf"]:
        ly.size = (0.6, 1.5)
t.touch()
MT.update(sc)
# 3 a colour of its own per plant
for m in bpy.data.materials:
    if m.use_nodes and any(k in m.name.lower() for k in ("leaf", "grass_blade")):
        nt = m.node_tree
        p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if p is None:
            continue
        inp = p.inputs["Base Color"]
        hsv, info = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeObjectInfo")
        if inp.is_linked:
            nt.links.new(inp.links[0].from_socket, hsv.inputs["Color"])
        else:
            hsv.inputs["Color"].default_value = inp.default_value
        for sock, lo, hi, mul in (("Hue", 0.455, 0.52, 1.0), ("Value", 0.6, 1.5, 7.31), ("Saturation", 0.7, 1.05, 3.7)):
            f, a, b = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange")
            a.operation, a.inputs[1].default_value = "MULTIPLY", mul
            f.operation = "FRACT"
            b.inputs["To Min"].default_value, b.inputs["To Max"].default_value = lo, hi
            nt.links.new(info.outputs["Random"], a.inputs[0])
            nt.links.new(a.outputs[0], f.inputs[0])
            nt.links.new(f.outputs[0], b.inputs["Value"])
            nt.links.new(b.outputs[0], hsv.inputs[sock])
        nt.links.new(hsv.outputs[0], inp)
        print("coloured", m.name)
# 4 haze: far things drift to the sky's colour (each material: mixed by the camera's distance)
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    nt = m.node_tree
    o = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].is_linked), None)
    if o is None:
        continue
    mix, em = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeEmission")
    lp, mr = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMapRange")
    both = nt.nodes.new("ShaderNodeMath")
    em.inputs[0].default_value, em.inputs[1].default_value = (0.55, 0.70, 0.95, 1), 0.7
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 20.0, 420.0
    both.operation = "MULTIPLY"
    nt.links.new(lp.outputs["Ray Length"], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], both.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], both.inputs[1])
    nt.links.new(both.outputs[0], mix.inputs[0])
    nt.links.new(o.inputs[0].links[0].from_socket, mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], o.inputs[0])
render("changed")
