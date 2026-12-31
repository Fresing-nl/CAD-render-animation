"""Pictures of task 0825c, round 2: today's (Normal) form and the Close-up form of one thing, from the same place.

    ~/venv/bin/python tasks/0825/c/make_close.py <out dir> <item> <view> [--old] [--grey] [--how New|Nearly_new|Used|Worn] [--size 1000x750] [--samples 48]

Items and views: the lists at the bottom. ``--old``: today's form; ``--grey``: one mid grey, a low sun from the side."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_NO_USAGE", "1")

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()

from fresing_render.blender import gear_close_looks as BC, gear_looks  # noqa: E402
from fresing_render.core import gear_close_beams as GC, lifting_shapes as SH  # noqa: E402


HOW = "Worn"


def opt(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def at(x=0.0, y=0.0, z=0.0, turn=0.0):
    return SH.rot((0, 0, 1), turn, (x, y, z))


def world(sc, grey):
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    if grey:
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.5, 0.5, 0.5, 1), 0.28
    else:                                                            # a sky with something in it for the metal to show
        c = nt.nodes.new("ShaderNodeTexCoord")
        s = nt.nodes.new("ShaderNodeSeparateXYZ")
        r = nt.nodes.new("ShaderNodeValToRGB")
        nt.links.new(c.outputs["Generated"], s.inputs[0])
        nt.links.new(s.outputs[2], r.inputs[0])
        e = r.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0.10, 0.09, 0.08, 1)
        e[1].position, e[1].color = 1.0, (0.55, 0.66, 0.85, 1)
        for p, q in ((0.40, (0.16, 0.155, 0.15, 1)), (0.50, (0.30, 0.30, 0.29, 1)), (0.56, (0.72, 0.74, 0.76, 1))):
            e.new(p).color = q
        nt.links.new(r.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 0.6
    sc.world = w


def scene(grey, size, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = samples, True, "CPU"
    sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold, sc.cycles.adaptive_min_samples = True, 0.03, 6
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 4, 2, 3
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.threads_mode, sc.render.threads = "FIXED", int(opt("--threads", 4))
    sc.view_settings.view_transform = "AgX"
    world(sc, grey)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = (4.2, 0.02) if grey else (3.0, 0.05)
    sun.rotation_euler = (math.radians(68 if grey else 46), 0, math.radians(-38 if grey else -32))
    sc.collection.objects.link(sun)
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    f = bpy.data.materials.new("floor")
    f.use_nodes = True
    b = f.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.23, 0.225, 0.22, 1), 0.85
    nt = f.node_tree                                                 # brushed concrete with stains
    c = nt.nodes.new("ShaderNodeTexCoord")
    for scale, detail, lo, hi, prev in ((0.7, 9.0, 0.86, 1.12, None), (45.0, 9.0, 0.88, 1.10, 1)):
        n, m = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(c.outputs["Object"], n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        nt.links.new(n.outputs["Fac"], m.inputs["Value"])
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = 0.35, 0.65
        m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = lo, hi
        x = nt.nodes.new("ShaderNodeVectorMath")
        x.operation = "SCALE"
        if prev is None:
            x.inputs[0].default_value = (0.20, 0.195, 0.185)
        else:
            nt.links.new(last.outputs[0], x.inputs[0])
        nt.links.new(m.outputs[0], x.inputs["Scale"])
        last = x
    nt.links.new(last.outputs[0], b.inputs["Base Color"])
    me.materials.append(f)
    if not grey:                                                     # a big soft window behind the camera, for the metal to show
        for loc, e, sz in (((-3.0, -4.0, 4.0), 70.0, 2.2), ((4.0, 2.5, 3.0), 60.0, 1.6)):
            a = bpy.data.objects.new("area", bpy.data.lights.new("area", "AREA"))
            a.data.energy, a.data.size = e, sz
            a.matrix_world = Matrix.Translation(loc) @ (Vector((0, 0, 1.6)) - Vector(loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
            sc.collection.objects.link(a)
    sc.collection.objects.link(bpy.data.objects.new("floor", me))
    sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.camera.data.clip_start = 0.005
    sc.collection.objects.link(sc.camera)
    return sc


def put(sc, name, old, new, M=None, kind="spreader"):
    M = np.eye(4) if M is None else M
    if "--old" in sys.argv:
        m = old()
        m.far = None
        me = gear_looks.mesh(name, m, M, kind)
    else:
        me = BC.mesh(name, new(), M)
    ob = bpy.data.objects.new(name, me)
    BC.set_wear(ob, HOW)
    sc.collection.objects.link(ob)
    return ob


BEAM = ([[-2, 0], [2, 0]], 10.0, [[-0.8, 0], [0.8, 0]])
FRAME = ([[-2.0, -1.0], [2.0, -1.0], [2.0, 1.0], [-2.0, 1.0]], 20.0, [[-1.0, 0], [1.0, 0]])


def beam(sc):
    put(sc, "beam", lambda: SH.spreader(*BEAM), lambda: GC.spreader(*BEAM), at(0, 0, 1.5))


def frame(sc):
    put(sc, "frame", lambda: SH.spreader(*FRAME), lambda: GC.spreader(*FRAME), at(0, 0, 1.5))


def hung(kind, wll, head):
    """A hoist hanging in a ring at 2 m, its load chain, its bottom hook, its hand chain."""
    from fresing_render.core import gear_beams as GB

    def make(sc):
        z = 2.0
        old = "--old" in sys.argv
        q = wll / GB.falls_of(wll, kind)
        d = 0.0062 * q ** 0.44
        mk = "spreader"
        ob = put(sc, "hoist", lambda: SH.hoist(head, wll, kind), lambda: GC.hoist(head, wll, kind), at(0, 0, z), mk)
        p = GB.hoist(head, wll, kind, 2).points
        end = z + p["out"][2] - 0.55
        r = GB.hook_size(wll)
        runs = [((0, 0, z + p["out"][2] + 0.05), (0, 0, end), d)]
        if "hand" in p:
            x, y, zh = p["hand"]
            g = p["grip"][0]
            runs += [((s * g, y, z + zh - 0.02), (s * g, y, 0.35), 0.0045) for s in (-1, 1)]
        for i, (a, b, dd) in enumerate(runs):
            if old:
                ms = [SH.chain_link(dd).moved(M) for M in SH.chain_along(a, b, dd)]
                m = SH.join(*ms)
                put(sc, f"chain{i}", lambda: m, None, None, "chain")
            else:
                put(sc, f"chain{i}", None, lambda: GC.chain((a, b), dd))
        put(sc, "hook", lambda: SH.hook(r, True, "eye_latch"), lambda: GC.done(GC.hook_pieces(r), {}), at(0, 0, end - 3.6 * r))
        return ob
    return make


def clamp(sc):
    """Under the flange of a grey beam, a ring in its bar."""
    b, t = 0.20, 0.015
    put(sc, "clamp", lambda: SH.beam_clamp(b, t, 3.0), lambda: GC.beam_clamp(b, t, 3.0), at(0, 0, 1.6, math.pi))
    from fresing_render.core import gear_beams as GB
    s = GB.Section(h=0.20, b=b, tw=0.009, tf=t, r=0.018) if hasattr(GB, "Section") else None
    me = BC.mesh("girder", GC.done([GC.h_beam(s, 1.2)], {}), at(0, 0, 1.6 + 0.10), (0.52, 0.54, 0.55))
    ob = bpy.data.objects.new("girder", me)
    BC.set_wear(ob, HOW)
    sc.collection.objects.link(ob)


def hook_block(sc):
    put(sc, "block", lambda: SH.crane_hook_block(20.0, 2), lambda: GC.crane_hook_block(20.0, 2), at(0, 0, 1.2))


# item: (what is put there, {view: (eye, looks at, lens)})
ITEMS = {
    "beam": (beam, {"1m": ((2.50, -0.80, 1.86), (1.90, 0, 1.47), 42), "3m": ((2.6, -2.7, 2.1), (0.95, 0, 1.45), 35),
                    "eye": ((1.05, -0.62, 1.95), (0.80, 0, 1.62), 40), "near": ((1.10, -0.36, 1.82), (0.82, 0, 1.655), 40), "plate": ((-0.02, -0.75, 1.60), (0.06, 0, 1.50), 40)}),
    "chain": (hung("chain_hoist", 3.0, 0.5), {"1m": ((0.55, -0.85, 1.75), (0.07, 0, 1.70), 50), "near": ((-0.30, -0.52, 1.66), (0.02, -0.03, 1.62), 45), "3m": ((1.5, -2.5, 1.8), (0.08, 0, 1.55), 95)}),
    "lever": (hung("lever_hoist", 1.5, 0.38), {"1m": ((-0.45, -0.90, 1.80), (0, -0.03, 1.70), 50), "near": ((0.30, -0.45, 1.86), (0.0, -0.05, 1.80), 45), "3m": ((-1.3, -2.6, 1.8), (0, 0, 1.60), 110)}),
    "clamp": (clamp, {"1m": ((0.75, -0.62, 1.52), (0, -0.01, 1.56), 62), "near": ((0.40, -0.42, 1.50), (0, -0.07, 1.55), 50), "3m": ((2.2, -2.0, 1.45), (0, 0, 1.57), 150)}),
    "block": (hook_block, {"1m": ((0.55, -0.95, 1.65), (0, 0, 1.44), 50), "near": ((0.24, -0.50, 1.66), (0, 0, 1.60), 40), "bowl": ((0.20, -0.45, 1.36), (0, 0, 1.27), 40), "3m": ((1.5, -2.6, 1.75), (0, 0, 1.44), 120)}),
    "frame": (frame, {"near": ((1.40, -0.45, 1.74), (1.02, -0.88, 1.50), 35), "1m": ((2.85, -1.75, 1.95), (2.0, -0.95, 1.48), 35), "3m": ((4.2, -3.1, 2.7), (0.9, 0, 1.35), 35)}),
}


def main():
    out, item, view = sys.argv[1:4]
    size = tuple(int(x) for x in opt("--size", "1000x750").split("x"))
    grey = "--grey" in sys.argv
    global HOW
    HOW = opt("--how", "Worn").replace("_", " ")
    sc = scene(grey, size, int(opt("--samples", 48)))
    make, views = ITEMS[item]
    make(sc)
    if grey:
        g = bpy.data.materials.new("grey")
        g.use_nodes = True
        b = g.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.35, 0.35, 0.35, 1), 0.7
        bpy.context.view_layer.material_override = g
    eye, to, lens = views[view]
    cam = sc.camera
    cam.data.lens = lens
    cam.matrix_world = Matrix.Translation(eye) @ (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector(to) - Vector(eye)).length * 0.97
    cam.data.dof.aperture_fstop = 8.0
    os.makedirs(out, exist_ok=True)
    name = f"{item}_{view}{'_grey' if grey else ''}{'_old' if '--old' in sys.argv else ''}{'_' + HOW.replace(' ', '') if '--how' in sys.argv else ''}"
    sc.render.filepath = os.path.join(os.path.abspath(out), name + ".png")
    bpy.ops.render.render(write_still=True)
    print(name, sum(len(o.data.polygons) for o in sc.objects if o.type == "MESH" and o.name != "floor"), flush=True)


main()
