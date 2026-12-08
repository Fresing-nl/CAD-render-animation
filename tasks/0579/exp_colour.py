"""Task 0579 step 3: a screen under the app's AgX view looks washed out – does a saturation / level boost in the
screen's material bring the video's own colours back? Flat screen seen straight on, black world, Cycles CPU.

    ~/venv/bin/python tasks/0579/exp_colour.py <out dir>
"""
import json
import os
import subprocess
import sys

import bpy
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[-1]
os.makedirs(OUT, exist_ok=True)
VID = os.path.join(HERE, "hmi_720p25.mp4")
SPOTS = {"amber HOLD": (240, 245), "background": (300, 330), "green bar": (300, 150), "blue gauge": (113, 196)}


def render(view, strength, sat, gamma, name, look="None"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 8
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = 640, 360
    sc.view_settings.view_transform = view
    if look != "None":
        sc.view_settings.look = look
    me = bpy.data.meshes.new("s")
    me.from_pydata([(-.8, -.45, 0), (.8, -.45, 0), (.8, .45, 0), (-.8, .45, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    ob = bpy.data.objects.new("s", me)
    sc.collection.objects.link(ob)
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    t = N.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(VID)
    t.image.source = "MOVIE"
    t.image_user.frame_duration = t.image.frame_duration
    hs = N.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value = sat
    g = N.new("ShaderNodeGamma")
    g.inputs["Gamma"].default_value = gamma
    L.new(t.outputs[0], hs.inputs["Color"])
    L.new(hs.outputs[0], g.inputs["Color"])
    L.new(g.outputs[0], em.inputs["Color"])
    L.new(em.outputs[0], out.inputs[0])
    me.materials.append(m)
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0, 0, 0)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.6
    cam.location = (0, 0, 3)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.frame_set(76)
    p = os.path.join(OUT, name + ".png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    return np.asarray(Image.open(p).convert("RGB")).astype(int)


def spots(a):
    return {k: a[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3).mean(0).round().astype(int).tolist()
            for k, (y, x) in SPOTS.items()}


src_p = os.path.join(OUT, "src75.png")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", VID, "-vf", "select=eq(n\\,75)", "-vframes", "1", src_p],
               check=True)
src = spots(np.asarray(Image.open(src_p).convert("RGB").resize((640, 360))).astype(int))
res = {"video": src}
for name, args in {"Standard 1": ("Standard", 1, 1, 1), "AgX 1": ("AgX", 1, 1, 1), "AgX 2.5": ("AgX", 2.5, 1, 1),
                   "AgX 2.5 sat 1.6": ("AgX", 2.5, 1.6, 1), "AgX 2.5 sat 1.6 gamma 1.3": ("AgX", 2.5, 1.6, 1.3),
                   "AgX 1.6 sat 1.8 gamma 1.2": ("AgX", 1.6, 1.8, 1.2), "AgX 2.5 sat 2.2 gamma 1.4": ("AgX", 2.5, 2.2, 1.4),
                   "AgX Punchy 1": ("AgX", 1, 1, 1, "AgX_punchy_1", "AgX - Punchy"),
                   "AgX Punchy 1.6": ("AgX", 1.6, 1, 1, "AgX_punchy_16", "AgX - Punchy")}.items():
    a = spots(render(*args[:4], name.replace(" ", "_"), *args[5:]))
    err = float(np.mean([np.abs(np.array(a[k]) - np.array(src[k])).mean() for k in src]))
    res[name] = {"spots": a, "mean_error": round(err, 1)}
    print("COLOUR", name, a, round(err, 1), flush=True)
json.dump(res, open(os.path.join(HERE, "results", "colour_agx.json"), "w"), indent=1)
