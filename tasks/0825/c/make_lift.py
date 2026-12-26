"""Task 0825c: a spreader beam and a lifting frame on a real lift – pictures at eye height and close by, and the times.

    ~/venv/bin/python tasks/0825/c/make_lift.py <out dir> beam|frame [--root <another checkout>] [--time] [--quick] [--close]
        [--only eye|3m|close] [--how New,Used,Worn]

``--time``: no pictures; ms to hang the load (best of 8, this thread's processor time) and for one step of a drag, triangles."""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
ROOT = os.path.abspath(ARGS[ARGS.index("--root") + 1] if "--root" in ARGS else os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
import test_lifting_rigging as R  # noqa: E402

LIFTS = {"beam": ("AT-40", (4.4, 1.7, 1.5), 6.0, [(-2.0, 0.0), (2.0, 0.0)], "builtin:SB-10", 6.0),
         "frame": ("AT-100", (6.06, 2.44, 2.59), 12.0, [(x, y) for x in (-2.9265, 2.9265) for y in (-1.1295, 1.1295)], "builtin:LF-20", 8.0)}


def make(what):
    crane, size, mass, at, spreader, out = LIFTS[what]
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    BL, RG, _RP = R._mods()
    sc = R._new(None)
    c = BL.place(bpy.context, os.path.join(R.DATA, "lifting", crane), (0.0, 0.0, 0.0), 0.0)
    BL.apply_pose(sc, c, "Set up")
    ld = BL.new_box(sc, size, mass, location=(0.0, -out, 0.0))
    BL._update()
    for a, b in at:
        RG.add_point(sc, ld, ld.box, (a, b - out, size[2]))
    ld.spreader, ld.leg_length = spreader, 1.5
    from fresing_render.core import lifting_gear as G
    ld.sling = G.sling_for(mass * 1300.0 / 2, len(at), "chain").path
    p = BL.above_load(sc, ld, rigging=True, crane=c)
    p[2] += 0.3
    a = BL.hook_to(sc, c, p, ld)
    assert a.ok, a.reason
    RG.hang(sc, c, ld)
    bpy.context.view_layer.update()
    return sc, c, ld, BL, RG


def close_up():
    """The spreader in its Close-up form (``core/gear_close_beams``), until task 0918's switch shows it."""
    from fresing_render.blender import gear_close_looks as gear_close, gear_looks
    from fresing_render.core import gear_close_beams as GC, lifting_shapes as SH
    made, mesh = SH.spreader, gear_looks.mesh

    def spreader(bottom, wll_t=10.0, top=None, padeye_t=None, lv=1, rated=True):
        m = made(bottom, wll_t, top, padeye_t, lv, rated)
        m.close = (bottom, wll_t, top, padeye_t, rated)
        return m

    def mesh_(name, m, M, kind):
        return gear_close.mesh(name, GC.spreader(*m.close), M) if hasattr(m, "close") else mesh(name, m, M, kind)
    SH.spreader, gear_looks.mesh = spreader, mesh_


def times(sc, c, ld, BL, RG):
    RG.hang(sc, c, ld)
    took = []
    for _ in range(8):
        t0 = time.thread_time()
        RG.hang(sc, c, ld)
        took.append(time.thread_time() - t0)
    bpy.context.view_layer.update()
    from fresing_render.blender import joints
    j = joints.find(sc, BL.prefix(c) + "Slew")
    v, step = joints.get_value(j), []
    for i in range(40):
        t0 = time.perf_counter()
        joints.set_value(j, v + 0.002 * (i + 1))
        bpy.context.view_layer.update()
        step.append(time.perf_counter() - t0)
    gear = [r.obj for r in ld.rig_objects if r.obj is not None and r.obj.type == "MESH"]
    n = [(o.name, len(o.data.polygons), sum(1 for d in o.data.attributes["fr_lod"].data if d.value == 1) if "fr_lod" in o.data.attributes else 0)
         for o in gear if "spreader" in o.name.lower()]
    print(f"hang {min(took) * 1000:.0f} ms, drag step {sorted(step)[20] * 1000:.1f} ms (median of 40), spreader (all, near) {n}", flush=True)


def main():
    out, what = os.path.abspath(ARGS[0]), ARGS[1]
    if "--close" in ARGS:
        close_up()
    sc, c, ld, BL, RG = make(what)
    if "--time" in ARGS:
        return times(sc, c, ld, BL, RG)
    os.makedirs(out, exist_ok=True)
    sc.render.engine = "CYCLES"
    quick = "--quick" in ARGS
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = (12 if quick else 32 if "--close" in ARGS else 64), True, "CPU"
    w = sc.world or bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.72, 0.80, 0.92, 1), 0.5
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.3, 0.05
    sun.rotation_euler = (math.radians(42), math.radians(10), math.radians(-28))
    sc.collection.objects.link(sun)
    paint = bpy.data.materials.new("load")
    paint.use_nodes = True
    paint.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.13, 0.24, 1)
    paint.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45
    ld.box.data.materials.clear()
    ld.box.data.materials.append(paint)
    for q in ld.box.material_slots:
        q.link = "OBJECT"
        q.material = paint
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_start, cam.data.clip_end = 0.02, 2000
    sc.collection.objects.link(cam)
    sc.camera = cam
    sp = next(r.obj for r in ld.rig_objects if r.obj is not None and r.obj.name.startswith("FR spreader"))
    P = [sp.matrix_world @ v.co for v in sp.data.vertices]
    lo, hi = (Vector([f(p[k] for p in P) for k in range(3)]) for f in (min, max))
    mid = (lo + hi) / 2
    size = (640, 480) if quick else (1600, 1200) if "--close" in ARGS else (1100, 825)
    shots = {"eye": (Vector((mid.x + 3.0, mid.y - 6.0, 1.7)), mid + Vector((0.1, 0, -0.35)), 32),
             "3m": (Vector((hi.x + 0.9, lo.y - 2.4, mid.z + 0.7)), Vector((hi.x - 0.9, lo.y, mid.z)), 32),
             "close": (Vector((hi.x + 0.35, lo.y - 0.75, mid.z + 0.25)), Vector((hi.x - 0.15, lo.y, mid.z - 0.05)), 35)}
    hows = ARGS[ARGS.index("--how") + 1].split(",") if "--how" in ARGS else [""]
    if "--only" in ARGS:
        shots = {k: v for k, v in shots.items() if k == ARGS[ARGS.index("--only") + 1]}
    for how, name in ((h, n) for h in hows for n in shots):
        eye, at, lens = shots[name]
        if how:
            from fresing_render.blender import gear_close_looks as BC
            for ob in sc.objects:
                if ob.type == "MESH" and BC.WEAR in ob.data.attributes:
                    BC.set_wear(ob, how)
        cam.matrix_world = Matrix.Translation(eye) @ (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        cam.data.lens = lens
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *size, 100
        sc.render.filepath = os.path.join(out, f"{'scene_' if '--close' in ARGS else ''}{what}_{name}{'_' + how if how else ''}.png")
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)


main()
