"""Small independent Cycles controls, including deliberate unsafe joins. No project loaded."""
import itertools
from pathlib import Path
import sys

import bpy
import addon_utils
import numpy as np
from PIL import Image
from mathutils import Vector


def link(name, data, location):
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = location
    return ob


def material(look):
    mat = bpy.data.materials.new(look)
    mat.use_nodes = True
    tree = mat.node_tree
    nodes = tree.nodes
    surface = nodes.get("Material Output").inputs["Surface"]
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    tree.links.new(diffuse.outputs[0], surface)
    if look in ("random", "object", "flat"):
        emit = nodes.new("ShaderNodeEmission")
        tree.links.new(emit.outputs[0], surface)
        if look == "random":
            tree.links.new(nodes.new("ShaderNodeObjectInfo").outputs["Random"], emit.inputs[0])
        if look == "object":
            tree.links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"], emit.inputs[0])
    if look == "bevel":
        bevel = nodes.new("ShaderNodeBevel")
        bevel.inputs["Radius"].default_value = .018
        bevel.samples = 16
        tree.links.new(bevel.outputs["Normal"], diffuse.inputs["Normal"])
    return mat


def render(folder, look, mode, seed=0, denoise=False, count=100):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_percentage = 100
    r.resolution_x, r.resolution_y = (96, 54) if count > 100 else (320, 180)
    r.threads_mode, r.threads = "FIXED", 2
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    sc.cycles.use_denoising = denoise
    sc.cycles.samples = 1 if count > 100 else 4
    sc.cycles.seed = seed
    sc.cycles.use_animated_seed = False
    sc.cycles.max_bounces = 0 if look == "direct" else 3
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (.18, .18, .18)
    cam = link("Camera", bpy.data.cameras.new("Camera"),
               (24, -67, 52) if count > 100 else (.38, -1.32, 1.05))
    cam.data.lens = 25 if count > 100 else 50
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = link("Sun", bpy.data.lights.new("Sun", "SUN"), (1, 1, 1))
    sun.data.energy = 3
    sun.rotation_euler = (.55, .28, 0)
    mat = material(look)
    size = int(np.ceil(np.sqrt(count)))
    pitch = .07 if look == "bevel" else .1
    coords = [Vector(((i % size-size/2)*pitch, (i//size-size/2)*pitch, .1*(i % 3))) for i in range(count)]
    verts = [Vector(v) for v in itertools.product((-.035, .035), repeat=3)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

    def mesh_at(points):
        mesh = bpy.data.meshes.new("Box")
        mesh.from_pydata([v+p for p in points for v in verts], [],
                         [tuple(8*i+k for k in f) for i in range(len(points)) for f in faces])
        mesh.materials.append(mat)
        return mesh

    zero = Vector((0, 0, 0))
    shared = mesh_at([zero])
    if mode == "blocks":
        for i in range(0, count, 100):
            link(f"P{i}", mesh_at(coords[i:i+100]), zero)
    else:
        for i in (reversed(range(count)) if mode == "reverse" else range(count)):
            if mode == "baked":
                link(f"P{i}", mesh_at([coords[i]]), zero)
            else:
                link(f"P{i}", shared, coords[i])
    r.filepath = str(folder / f"{count}-{look}-{mode}-{seed}-{int(denoise)}.png")
    bpy.ops.render.render(write_still=True)
    with Image.open(r.filepath) as im:
        return np.asarray(im, dtype=int)


def diff(a, b):
    d = abs(a-b)
    return int(d.max()), int(d.any(axis=2).sum())


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve() / "optics"
    folder.mkdir(exist_ok=True)
    for look in ("diffuse", "flat", "direct", "bevel", "random", "object"):
        base = render(folder, look, "plain")
        grouped = render(folder, look, "blocks")
        baked = render(folder, look, "baked")
        print("control", look, "join", diff(base, grouped), "bake", diff(base, baked),
              "baked to blocks", diff(baked, grouped), flush=True)
        if look == "diffuse":
            for mode in ("repeat", "reverse"):
                print("control", mode, diff(base, render(folder, look, mode)), flush=True)
            print("control seed", diff(base, render(folder, look, "plain", seed=1)), flush=True)
            print("control denoise", diff(render(folder, look, "plain", denoise=True),
                                          render(folder, look, "blocks", denoise=True)), flush=True)
    print("control wide", diff(render(folder, "diffuse", "plain", count=25000),
                               render(folder, "diffuse", "blocks", count=25000)), flush=True)
