"""1034a - the photographer: a place to stand, daylight, a camera with a real lens.

Skies and grounds come from Poly Haven (CC0, https://polyhaven.com/license), fetched once into ~/.cache/close_things; they are only
round the things in the pictures, never in the things. Nothing of them is in the repository.
"""
import json
import math
import os
import subprocess

import bpy
import numpy as np
from mathutils import Vector

import kit as K
import looks as L

CACHE = os.path.expanduser("~/.cache/close_things")


def fetch(url, name):
    f = os.path.join(CACHE, name)
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run(["curl", "-sfL", "-m", "120", "-A", "render-script/1.0", "-o", f + ".part", url], check=True)
        os.replace(f + ".part", f)
    return f


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K.FONTS.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.denoiser = 96, True, "OPENIMAGEDENOISE"
    c.use_adaptive_sampling, c.adaptive_threshold = True, .02
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 7, 2, 4, 7
    c.sample_clamp_indirect = 6
    c.caustics_reflective = c.caustics_refractive = False
    c.blur_glossy = .6
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.use_persistent_data = True
    return sc


def sky(name, strength=1., turn=0, res="2k", seen=True, plain=(.75, .76, .78)):
    """A photographed sky all round (Poly Haven); seen = the camera sees it too, else a plain tone."""
    f = fetch(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/{res}/{name}_{res}.hdr", f"{name}_{res}.hdr")
    w = bpy.data.worlds.new(name)
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    e = t.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(f)
    m = t.nodes.new("ShaderNodeMapping")
    m.inputs["Rotation"].default_value[2] = math.radians(turn)
    c = t.nodes.new("ShaderNodeTexCoord")
    b = t.nodes.new("ShaderNodeBackground")
    b.inputs[1].default_value = strength
    o = t.nodes.new("ShaderNodeOutputWorld")
    t.links.new(c.outputs["Generated"], m.inputs[0]), t.links.new(m.outputs[0], e.inputs[0]), t.links.new(e.outputs[0], b.inputs[0])
    if seen:
        t.links.new(b.outputs[0], o.inputs[0])
    else:
        p = t.nodes.new("ShaderNodeLightPath")
        q = t.nodes.new("ShaderNodeBackground")
        q.inputs[0].default_value = (*plain, 1)
        x = t.nodes.new("ShaderNodeMixShader")
        t.links.new(p.outputs["Is Camera Ray"], x.inputs[0]), t.links.new(b.outputs[0], x.inputs[1]), t.links.new(q.outputs[0], x.inputs[2])
        t.links.new(x.outputs[0], o.inputs[0])
    return w


def ground_look(name, size, res="2k", tint=None, rough=0., bump=.6):
    """A photographed ground (Poly Haven), ``size`` metres to a repeat, on the shape's UV or its place in the world."""
    j = fetch(f"https://api.polyhaven.com/files/{name}", f"{name}.json")
    d = json.load(open(j))
    b = L.B(name)
    c = b.n("TexCoord")
    v = b.vec("SCALE", c.outputs["Object"], 1. / size)
    got = {}
    for k, keys in dict(col=("Diffuse", "diffuse", "Color"), rough=("Rough",), nor=("nor_gl",), disp=("Displacement",)).items():
        key = next((q for q in keys if q in d), None)
        if not key:
            continue
        r = d[key].get(res) or d[key]["1k"]
        u = (r.get("jpg") or r.get("png"))["url"]
        im = b.n("TexImage")
        im.image = bpy.data.images.load(fetch(u, u.split("/")[-1]))
        im.projection, im.projection_blend = "BOX", .1
        if k != "col":
            im.image.colorspace_settings.name = "Non-Color"
        b.t.links.new(v, im.inputs[0])
        got[k] = im.outputs[0]
    col = got["col"]
    if tint:
        col = b.mix(1., col, tint, "MULTIPLY")
    return b.out(color=col, rough=b.add(got.get("rough", .7), rough), normal=b.bump(got["disp"], bump * size * 12) if "disp" in got else None)


def flat(mat, w, h, at=(0, 0, 0), turn=0, wall=False, name="ground"):
    """A flat piece of ground or wall (metres)."""
    me = bpy.data.meshes.new(name)
    v = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    if wall:
        v = [(x, 0, y + h / 2) for x, y, _ in v]
    me.from_pydata(v, [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler[2] = at, math.radians(turn)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def lamp(at, to, power, size=1., colour=(1, 1, 1), kind="AREA", size_y=None):
    li = bpy.data.lights.new("lamp", kind)
    li.energy, li.color = power, colour
    if kind == "AREA":
        li.size = size
        if size_y:
            li.shape, li.size_y = "RECTANGLE", size_y
    elif kind == "SUN":
        li.angle = math.radians(size)
    ob = bpy.data.objects.new("lamp", li)
    ob.location = at
    ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def camera(at, to, lens=50., stop=None, focus=None, roll=0, shift=(0, 0)):
    """A 36 mm camera at a place (m), looking at a place; stop = f-number, focus = the sharp point."""
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.location = at
    q = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler()
    if roll:
        cam.rotation_euler.rotate_axis("Z", math.radians(roll))
    c = cam.data
    c.lens, c.clip_start, c.shift_x, c.shift_y = lens, .005, *shift
    c.dof.use_dof = bool(stop)
    if stop:
        c.dof.aperture_fstop = stop
        c.dof.focus_distance = (Vector(focus or to) - Vector(at)).length
        c.dof.aperture_blades = 7
    return cam


def grey(on=True):
    """The shape alone: one plain grey for all."""
    vl = bpy.context.view_layer
    if not on:
        vl.material_override = None
        return
    m = bpy.data.materials.get("grey") or bpy.data.materials.new("grey")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.38, .38, .38, 1), .55
    vl.material_override = m


def shoot(path, w=1600, h=1067, samples=96, exposure=0., look=None):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.cycles.samples = samples
    sc.view_settings.exposure = exposure
    if look:
        sc.view_settings.look = look
    sc.render.image_settings.file_format = "JPEG" if path.endswith("jpg") else "PNG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    return path


def box_of(root):
    """The thing's outer box in metres."""
    bpy.context.view_layer.update()
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for ob in root.children_recursive:
        if ob.type == "MESH" and len(ob.data.vertices):
            v = np.empty(len(ob.data.vertices) * 3)
            ob.data.vertices.foreach_get("co", v)
            m = np.array(ob.matrix_world)
            v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
            lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
    return lo, hi
