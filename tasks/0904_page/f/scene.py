"""Task 0904f: the scenes of the owner's page, made without the app's window (bpy as a module). Used by make_pictures.py.
Everything here is made up."""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
import fresing_render  # noqa: E402
from fresing_render.blender import rail_beside as RB  # noqa: E402
from fresing_render.blender import rails  # noqa: E402
from fresing_render.core import rail_make as M  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_track as RT  # noqa: E402
from fresing_render.core import rail_wire as W  # noqa: E402

_ON = []


def _no_black_turnouts():
    """In a turnout the beds of two tracks lie at one height and render black (0904b's, 0904d draws turnouts anew): here the second
    track's lies 4 mm lower."""
    was = RT._strip

    def strip(cell, way, m, y, z, mat, *more):
        ids = [i for i in way.w.tracks if "/" not in i] if hasattr(way, "w") else ORDER
        if mat in ("bed", "paving") and way.t.id in ids:
            z = np.asarray(z) - 0.004 * ids.index(way.t.id)
        return was(cell, way, m, y, z, mat, *more)
    RT._strip = strip


ORDER = [f"t{i}" for i in range(1, 40)]


def fresh(low=-0.62, sun=(38, 215), grass=True):
    """An empty scene with a sky and a plain."""
    if not _ON:
        fresing_render.register()
        _no_black_turnouts()
        _ON.append(1)
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    w = sc.world = bpy.data.worlds.new("sky")
    w.use_nodes = True
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = t
            break
        except TypeError:
            pass
    sky.sun_elevation, sky.sun_rotation = math.radians(sun[0]), math.radians(sun[1])
    sky.sun_disc = False
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.17
    la = bpy.data.lights.new("sun", "SUN")
    la.color = (1.0, 0.95, 0.87)
    la.energy, la.angle = 5.0, math.radians(0.6)
    ob = bpy.data.objects.new("sun", la)
    e, r = math.radians(sun[0]), math.radians(sun[1])
    d = Vector((math.sin(r) * math.cos(e), -math.cos(r) * math.cos(e), math.sin(e))) * -1
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(ob)
    me = bpy.data.meshes.new("ground")
    s = 6000
    me.from_pydata([(-s, -s, low), (s, -s, low), (s, s, low), (-s, s, low)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("ground", me)
    sc.collection.objects.link(g)
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    n = m.node_tree
    b = n.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95
    mix = None
    geo = n.nodes.new("ShaderNodeNewGeometry")
    for scale, a, c in ((0.05, (0.060, 0.088, 0.030, 1), (0.120, 0.130, 0.055, 1)), (3.0, (0.75, 0.75, 0.75, 1), (1.25, 1.25, 1.2, 1)), (40.0, (0.5, 0.5, 0.5, 1), (1.5, 1.5, 1.4, 1))):
        t = n.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = scale, 6.0
        n.links.new(geo.outputs["Position"], t.inputs["Vector"])
        q = n.nodes.new("ShaderNodeValToRGB")
        q.color_ramp.elements[0].position, q.color_ramp.elements[1].position = 0.35, 0.65
        q.color_ramp.elements[0].color, q.color_ramp.elements[1].color = a, c
        n.links.new(t.outputs[0], q.inputs[0])
        if mix is None:
            mix = q.outputs[0]
        else:
            v = n.nodes.new("ShaderNodeVectorMath")
            v.operation = "MULTIPLY"
            n.links.new(mix, v.inputs[0])
            n.links.new(q.outputs[0], v.inputs[1])
            mix = v.outputs[0]
    n.links.new(mix, b.inputs["Base Color"])
    me.materials.append(m)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.0
    return sc


def look(sc, at, to, lens=35.0):
    c = bpy.data.objects.get("eye") or bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    if c.name not in sc.collection.objects:
        sc.collection.objects.link(c)
    c.location = at
    c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens, c.data.clip_end, c.data.clip_start = lens, 20000, 0.05
    sc.camera = c


def shoot(sc, path, wide=1200, high=750, samples=48, grey=False):
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling = samples, True, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = wide, high, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    r.filepath = str(path)
    rails.sync_for_render(sc)
    vl = sc.view_layers[0]
    vl.material_override = None
    if grey:
        m = bpy.data.materials.get("grey") or bpy.data.materials.new("grey")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.35, 0.35, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
        vl.material_override = m
    bpy.ops.render.render(write_still=True)
    vl.material_override = None


def double(country="NL", use="main", long=900.0, bend=0.0, **kw):
    """Two tracks 4 m apart, along x."""
    pts = ((-0.4 * long, 0.0), (0.1 * long, 0.0), (0.6 * long, bend)) if bend else ((-0.4 * long, 0.0), (0.6 * long, 0.0))
    return N.Net(country, (N.Track("t1", pts, use=use, **kw), N.Track("t2", (), beside=("t1", 4.0), use=use, **kw)))
