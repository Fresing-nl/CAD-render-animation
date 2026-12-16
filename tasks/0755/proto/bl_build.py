"""Study 0755 prototype: generated buildings into Blender 5.2.3 (as a Python module), with TODAY's workshop looks
(task 0621, ``blender/maker_looks.material``) where one fits, and this study's own stand-ins where the app has none yet
(roof tiles, slate, thatch, render, stone, timber window frames, plaster, a wooden floor, furniture, the product) – the
stand-ins are named "stand-in …" so a picture never passes one off as an app look.

    import bl_build as BB
    BB.reset(); ob = BB.add(part, "name"); BB.setup(w, h, samples); BB.cam(at, look, lens); BB.render(path)
"""

from __future__ import annotations

import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

from fresing_render.core import workshop_looks as WL  # noqa: E402
from fresing_render.blender import maker_looks as ML  # noqa: E402

# ------------------------------------------------------------------------------------------------ stand-in looks


def _srgb(c):
    return tuple(ML.lin(c))


STAND = {
    # roofs: (base sRGB, variation, rows height m, tile width m, kind)
    "tiles_clay red": ((0.55, 0.22, 0.13), "tiles"), "tiles_clay dark": ((0.20, 0.17, 0.16), "tiles"),
    "tiles_concrete dark": ((0.16, 0.16, 0.17), "tiles"), "slate": ((0.18, 0.19, 0.22), "slate"),
    "thatch": ((0.40, 0.33, 0.20), "thatch"),
    "render white": ((0.86, 0.85, 0.80), "render"), "stone": ((0.55, 0.52, 0.47), "stone"),
    "plaster": ((0.90, 0.89, 0.86), "plain"), "oak_floor": ((0.52, 0.36, 0.22), "boards"),
    "frame_timber white": ((0.92, 0.92, 0.90), "paint"), "frame_timber cream": ((0.88, 0.84, 0.72), "paint"),
    "sill_inside": ((0.92, 0.92, 0.90), "paint"), "door_frame": ((0.95, 0.95, 0.94), "paint"),
    # furniture (made by code)
    "fabric_grey": ((0.30, 0.31, 0.33), "fabric"), "fabric_light": ((0.55, 0.55, 0.53), "fabric"),
    "oak": ((0.55, 0.40, 0.25), "wood"), "linen": ((0.85, 0.84, 0.80), "fabric"), "white": ((0.90, 0.90, 0.89), "paint"),
    "black": ((0.05, 0.05, 0.05), "paint"), "worktop": ((0.20, 0.20, 0.21), "stone_fine"),
    "screen": ((0.02, 0.02, 0.025), "glossy"), "pot": ((0.55, 0.30, 0.20), "paint"),
    "leaves": ((0.10, 0.25, 0.08), "fabric"), "ceramic": ((0.93, 0.93, 0.92), "glossy"),
    # the invented product
    "room_dark": ((0.10, 0.09, 0.08), "plain"),
    "body": ((0.88, 0.88, 0.86), "plastic"), "grille": ((0.12, 0.12, 0.13), "plastic"),
    "foot": ((0.15, 0.15, 0.15), "plastic"), "light": ((0.45, 0.75, 1.0), "glow"),
}
_MATS = {}


def _stand_in(key, colour=None, recipe=None):
    name = f"stand-in {key}"
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    base, rec = STAND.get(key, ((0.6, 0.6, 0.6), "plain"))
    if colour is not None:
        base = colour
    rec = recipe or rec
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    out = N("ShaderNodeOutputMaterial")
    bs = N("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs[0], out.inputs[0])
    col = _srgb(base)
    bs.inputs["Base Color"].default_value = (*col, 1)
    bs.inputs["Roughness"].default_value = 0.6
    tc = N("ShaderNodeTexCoord")
    if rec in ("tiles", "slate", "boards", "stone"):
        br = N("ShaderNodeTexBrick")
        nt.links.new(tc.outputs["UV"], br.inputs["Vector"])
        dark = tuple(c * 0.55 for c in col)
        br.inputs["Color1"].default_value = (*col, 1)
        br.inputs["Color2"].default_value = (*tuple(c * 0.8 for c in col), 1)
        br.inputs["Mortar"].default_value = (*dark, 1)
        bw, rh, mort = {"tiles": (0.30, 0.33, 0.012), "slate": (0.30, 0.25, 0.006), "boards": (1.6, 0.14, 0.003),
                        "stone": (0.45, 0.25, 0.015)}[rec]
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value = bw
        br.inputs["Row Height"].default_value = rh
        br.inputs["Mortar Size"].default_value = mort
        br.inputs["Bias"].default_value = 0.0
        nt.links.new(br.outputs["Color"], bs.inputs["Base Color"])
        bump = N("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.4
        nt.links.new(br.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs[0], bs.inputs["Normal"])
        bs.inputs["Roughness"].default_value = {"tiles": 0.8, "slate": 0.55, "boards": 0.45, "stone": 0.8}[rec]
    elif rec in ("render", "thatch", "fabric", "wood", "stone_fine"):
        nz = N("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = {"render": 6.0, "thatch": 40.0, "fabric": 80.0, "wood": 12.0,
                                            "stone_fine": 30.0}[rec]
        nt.links.new(tc.outputs["UV"], nz.inputs["Vector"])
        mix = N("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["Factor"].default_value = 0.0
        nt.links.new(nz.outputs["Fac"], mix.inputs["Factor"])
        mix.inputs[6].default_value = (*tuple(c * 0.85 for c in col), 1)
        mix.inputs[7].default_value = (*tuple(min(1, c * 1.1) for c in col), 1)
        nt.links.new(mix.outputs[2], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = {"render": 0.85, "thatch": 0.95, "fabric": 0.9, "wood": 0.5,
                                                "stone_fine": 0.3}[rec]
    elif rec == "glossy":
        bs.inputs["Roughness"].default_value = 0.12
    elif rec == "plastic":
        bs.inputs["Roughness"].default_value = 0.35
    elif rec == "paint":
        bs.inputs["Roughness"].default_value = 0.4
    elif rec == "glow":
        bs.inputs["Emission Color"].default_value = (*col, 1)
        bs.inputs["Emission Strength"].default_value = 4.0
    m.diffuse_color = (*col, 1)
    m["fr_stand_in"] = True
    return m


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def material(kind, m):
    key = (kind, m)
    if key in _MATS and _MATS[key].name in bpy.data.materials:
        return _MATS[key]
    mat = None
    if kind in ("furniture", "product", "ceiling", "tread") or m in STAND and kind not in ("roof_out",) or \
            kind == "roof_out" and m in STAND:
        mat = _stand_in(m or kind)
    elif kind == "leaf":
        mat = _stand_in(f"door {m}", colour=_hex(m) if m.startswith("#") else (0.3, 0.3, 0.3), recipe="paint")
    elif kind == "frame":
        mat = _stand_in(m) if m in STAND else ML.material(WL.resolve("frame", ""))
    else:
        lid, _c = WL.parse(m)
        if lid and lid not in WL.LOOK:
            mat = _stand_in(m)
        else:
            try:
                mat = ML.material(WL.resolve(kind, m if lid else ""))
            except KeyError:
                mat = _stand_in(kind)
    _MATS[key] = mat
    return mat


# ------------------------------------------------------------------------------------------------ meshes

def mesh_of(part, name):
    """A part into a mesh with foreach_set (as maker_workshop.write_mesh), one slot per (kind, choice)."""
    V = np.asarray(part.V, np.float32).reshape(-1, 3)
    N = np.asarray(part.N, np.int32)
    me = bpy.data.meshes.new(name)
    n = len(V)
    me.vertices.add(n)
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(n)
    me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
    me.polygons.add(len(N))
    starts = np.zeros(len(N), np.int32)
    if len(N):
        starts[1:] = np.cumsum(N)[:-1]
    me.polygons.foreach_set("loop_start", starts)
    uv = me.uv_layers.new(name="metres")
    uv.data.foreach_set("uv", np.asarray(part.UV, np.float32).ravel())
    pairs = list(zip(part.K, part.M))
    slots = list(dict.fromkeys(pairs))
    for kind, m in slots:
        me.materials.append(material(kind, m))
    idx = {p: i for i, p in enumerate(slots)}
    me.polygons.foreach_set("material_index", np.fromiter((idx[p] for p in pairs), np.int32, len(pairs)))
    me.update()
    return me


def add(part, name, col=None):
    me = mesh_of(part, name)
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()


def ground(size=400.0, colour=(0.26, 0.31, 0.12), z=0.0, name="ground", at=(0, 0)):
    me = bpy.data.meshes.new(name)
    s = size / 2
    cx, cy = at
    me.from_pydata([(cx - s, cy - s, z), (cx + s, cy - s, z), (cx + s, cy + s, z), (cx - s, cy + s, z)], [],
                   [(0, 1, 2, 3)])
    me.materials.append(_stand_in(name, colour=colour, recipe="fabric"))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def slab(x0, y0, x1, y1, z, colour, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.materials.append(_stand_in(name, colour=colour, recipe="stone_fine"))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def setup(w=1280, h=720, samples=48, sun=(38.0, 205.0), sky=0.5):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.adaptive_threshold = 0.03
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 16
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    world = sc.world or bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    skyn = nt.nodes.new("ShaderNodeTexSky")
    for kind in ("MULTIPLE_SCATTERING", "NISHITA"):
        try:
            skyn.sky_type = kind
            break
        except TypeError:
            continue
    if hasattr(skyn, "sun_disc"):
        skyn.sun_disc = False
    skyn.sun_elevation = math.radians(sun[0])
    skyn.sun_rotation = math.radians(sun[1])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = sky
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(skyn.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    import mathutils
    sun_ob = bpy.data.objects.get("sun") or bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    if sun_ob.name not in sc.collection.objects:
        sc.collection.objects.link(sun_ob)
    sun_ob.data.energy = 4.0
    sun_ob.data.angle = math.radians(1.0)
    el, az = math.radians(sun[0]), math.radians(sun[1])
    d = mathutils.Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)))
    sun_ob.rotation_mode = "QUATERNION"
    sun_ob.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
    return sc


def cam(at, look, lens=35.0, name="cam"):
    import mathutils
    c = bpy.data.objects.get(name)
    if c is None:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(c)
    c.data.lens = lens
    c.data.clip_start = 0.05
    c.data.clip_end = 5000
    c.location = at
    c.rotation_mode = "QUATERNION"
    c.rotation_quaternion = (mathutils.Vector(look) - mathutils.Vector(at)).to_track_quat("-Z", "Y")
    bpy.context.scene.camera = c
    return c


def render(path):
    t0 = time.perf_counter()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t0
