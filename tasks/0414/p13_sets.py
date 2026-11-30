"""0414 point 13: the learning sets `sequence` (model small at the start?) and `night` (a floodlit spot in frame?).

Run from a checkout of the tag:  ~/venv/bin/python <this file> <out folder>
Builds only the two sets, Go to each stop, renders a small Cycles picture and prints numbers:
- sequence: the share of the picture's height / width the visible parts span at the step's first frame;
- night: mean brightness, the share of pixels brighter than 0.25 / 0.5 (a lit spot shows as bright pixels).
"""
import os
import sys

import numpy as np

import bpy
import addon_utils

import fresing_render
from fresing_render.blender import tour
from bpy_extras.object_utils import world_to_camera_view

out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/tmp/p13")
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
folder = os.path.join(out, "tour")
tour.build_all(folder, "9.9.9", only=("weather", "sequence"))


def render(scene, name, w=480, h=270):
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.device = "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format = "PNG"
    r.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    px = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], 4)[..., :3]
    lum = px @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return lum


def span(scene):
    cam = scene.camera
    xs, ys = [], []
    for ob in scene.objects:
        if ob.type != "MESH" or ob.hide_render or not ob.visible_get():
            continue
        if ob.get("fr_weather") or ob.name.startswith("FR "):
            continue
        for c in ob.bound_box:
            p = world_to_camera_view(scene, cam, ob.matrix_world @ __import__("mathutils").Vector(c))
            if p.z > 0:
                xs.append(p.x)
                ys.append(p.y)
    if not xs:
        return None
    return (max(min(max(xs), 1), 0) - max(min(min(xs), 1), 0), max(min(max(ys), 1), 0) - max(min(min(ys), 1), 0))


for sid in ("sequence", "night"):
    st = next(s for s in tour.STOPS if s.id == sid)
    tour.open_set(folder, "9.9.9", st.set)
    sc = bpy.context.scene
    problems = tour.apply(st, sc)
    print(f"[{sid}] set {st.set} apply problems: {problems}")
    if sid == "sequence":
        a = sc.fresing.animations[sc.fresing.animations_index] if len(sc.fresing.animations) else None
        print(f"[{sid}] frame {sc.frame_current} start {sc.frame_start} end {sc.frame_end} camera {sc.camera and sc.camera.name}")
        for f in (sc.frame_start, (sc.frame_start + sc.frame_end) // 2, sc.frame_end):
            sc.frame_set(f)
            print(f"[{sid}] frame {f}: parts span (w, h) of the picture = {span(sc)}")
        sc.frame_set(sc.frame_start)
        lum = render(sc, "sequence_start")
        print(f"[{sid}] rendered start frame mean {lum.mean():.3f}")
    else:
        lum = render(sc, "night")
        print(f"[{sid}] mean {lum.mean():.4f}  >0.25: {(lum > 0.25).mean() * 100:.2f} %  >0.5: {(lum > 0.5).mean() * 100:.2f} %"
              f"  max {lum.max():.2f}  p99 {np.percentile(lum, 99):.3f}")
fresing_render.unregister()
