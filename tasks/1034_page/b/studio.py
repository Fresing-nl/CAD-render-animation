"""Run with bpy Python. Usage and regeneration commands in README."""

import os
import sys
from pathlib import Path

import bpy

import make as m
import objects
from make import V, block, mat

HERE = Path(__file__).parent
OUT = Path(os.environ.get("OUTPUT", HERE))
W = int(os.environ.get("WIDTH", 1600))
# target, eye direction, horizontal span for whole or physical stand-off for details
views = {
    "radio": [
        ((24, 60, 78), (-0.49, -1, 0.49), 379),
        ((1, -8, 104), (-0.25, -1, 0.25), 300),
        ((101, -15, 94), (0.54, -1, 0.37), 300),
        ((-46, -16, 100), (-0.68, -1, 0.34), 100),
    ],
    "chair": [
        ((0, 0, 391), (0.57, -1, 0.37), 1520),
        ((166, 106, 439), (0.85, -1, 0.55), 300),
        ((155, 195, 738), (0.6, -1, 0.43), 300),
        ((184, 0, 260), (1, -0.28, 0.14), 100),
    ],
    "grill": [
        ((0, 0, 490), (0.69, -1, 0.36), 1860),
        ((301, 0, 607), (1, -0.38, 0.36), 300),
        ((251, 146, 85), (1, -0.36, 0.37), 300),
        ((140, -117, 858), (0.55, -0.29, 1), 100),
    ],
    "bike": [
        ((0, 0, 574), (-0.22, -1, 0.26), 2220),
        ((-554, -68, 357), (-0.24, -1, 0.23), 300),
        ((326, -76, 946), (-0.6, -1, 0.28), 300),
        ((-379, -207, 1094), (-0.3, -0.48, 1), 100),
    ],
    "bag": [
        ((0, 0, 132), (0.59, -1, 0.49), 691),
        ((215, -18, 204), (0.69, -0.85, 0.94), 300),
        ((-99, -111, 121), (-0.39, -1, 0.45), 300),
        ((96, -72, 177), (0.55, -0.7, 1), 100),
    ],
    "gloves": [
        ((0, 0, 18), (0.05, -0.35, 1), 484),
        ((-84, -68, 20), (0.21, -0.57, 1), 300),
        ((82, 61, 23), (-0.25, -0.2, 1), 300),
        ((-91, -70, 24), (0.47, -0.22, 1), 100),
    ],
}


def build(name, lod=0):
    m.reset(lod)
    if name in ("bag", "gloves"):
        import fabric as builder
    else:
        builder = objects
    getattr(builder, name)()
    bpy.context.view_layer.update()


def lamp(p, target, size, power, col, aspect):
    data = bpy.data.lights.new("Softbox", "AREA")
    data.energy = power
    data.color = col
    data.shape = "RECTANGLE"
    data.size = size
    data.size_y = size * aspect
    o = bpy.data.objects.new("Softbox", data)
    bpy.context.scene.collection.objects.link(o)
    o.location = p
    o.rotation_euler = (V(target) - V(p)).to_track_quat("-Z", "Y").to_euler()


def studio(scale):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.denoising_prefilter = "FAST"
    sc.cycles.samples = int(os.environ.get("SPP", 3 if W == 1600 else 3))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.seed = 1034
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (0.29, 0.34, 0.42)
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.use_persistent_data = True
    sc.render.resolution_percentage = 100
    sc.render.resolution_x = W
    sc.render.resolution_y = round(W * 0.67)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 91
    data = bpy.data.cameras.new("View")
    cam = bpy.data.objects.new("View", data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    data.clip_start = 0.4
    data.clip_end = scale * 100
    for v, width, power, color, aspect in [
        ((-1, -1.2, 1.8), 1.18, 89, (1, 0.85, 0.67), 1.46),
        ((0.43, 1, 1.45), 1.52, 97, (0.78, 0.87, 1), 0.29),
        ((1.2, -0.63, 0.67), 0.36, 26, (1, 0.94, 0.87), 3.7),
    ]:
        lamp(V(v) * scale, (0, 0, scale * 0.32), scale * width, scale**2 * power, color, aspect)
    return sc


def shoot(sc, name, view, close=False, clay=False):
    cam = sc.camera
    t, d, s = view
    d = V(d).normalized()
    cam.data.lens = 55 if close else 64
    dist = s if close else s * cam.data.lens / 36
    cam.location = V(t) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.use_dof = close
    cam.data.dof.focus_distance = dist
    cam.data.dof.aperture_fstop = 14
    sc.view_layers[0].material_override = mat("grey") if clay else None
    path = OUT / (name + ".jpg")
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    if path.stat().st_size >= 300000:
        from PIL import Image

        im = Image.open(path).convert("RGB")
        for quality in (87, 82, 76, 68, 60):
            im.save(path, quality=quality, optimize=True)
            if path.stat().st_size < 300000:
                break


def portraits(name):
    build(name)
    scale = views[name][0][2]
    sc = studio(scale)
    block("Sweep", (0, 0, -10), (scale * 120, scale * 120, 20), "floor")
    if name == "radio":
        block("Console", (0, 68, 38.75), (78, 45, 77.5), "dash", 6)
    for i, label in enumerate(("whole", "detail", "second", "macro", "clay")):
        if label in os.environ.get("SHOTS", "whole detail second macro clay").split():
            shoot(sc, name + "-" + label, views[name][i % 4], i in (1, 2, 3), i == 4)


if __name__ == "__main__":
    for name in sys.argv[1:] or views:
        portraits(name)
