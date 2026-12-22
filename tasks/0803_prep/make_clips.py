"""Prep 0803: renders one half of a clip. Run on the branch prep/0803-loads-that-swing:

    ~/venv/bin/python tasks/0803_prep/make_clips.py workshop|mobile|ship NONE|CALM|LIVELY <out folder> [first last [step]]
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402

what, style, out = sys.argv[1:4]
span = [int(x) for x in sys.argv[4:7]]
W, H = 400, 540


def paint(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def box(sc, name, size, at, mat, parent=None):
    s = np.array(size) / 2
    v = [(x * s[0], y * s[1], z * s[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    put(ob, Matrix.Translation(at), parent)
    return ob


def put(ob, world, parent):
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    ob.matrix_basis = world


def rod(sc, a, b, r, mat, parent):
    a, b = Vector(a), Vector(b)
    n = 10
    v = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for z in (0, (b - a).length)
         for k in range(n)]
    me = bpy.data.meshes.new("sling")
    me.from_pydata(v, [], [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)])
    me.materials.append(mat)
    ob = bpy.data.objects.new("sling", me)
    sc.collection.objects.link(ob)
    put(ob, Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(), parent)


def crate(sc, hook, size, drop, parent):
    """An invented machine base in four slings under the hook's seat."""
    c = Vector(hook) - Vector((0, 0, drop + size[2] / 2))
    box(sc, "Load", size, c, paint("load", (0.02, 0.16, 0.30), 0.4), parent)
    box(sc, "Load top", (size[0] * 0.45, size[1] * 0.6, size[2] * 0.35), c + Vector((0, 0, size[2] * 0.67)),
        paint("load2", (0.55, 0.56, 0.58), 0.35, 0.6), parent)
    y = paint("sling", (0.75, 0.42, 0.02), 0.8)
    for x in (-0.46, 0.46):
        for z in (-0.46, 0.46):
            rod(sc, c + Vector((x * size[0], z * size[1], size[2] / 2)), hook, 0.02, y, parent)


def camera(sc, eye, to, lens):
    cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
    sc.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_end = 5000
    cam.matrix_world = Matrix.Translation(eye) @ (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.camera = cam


def daylight(sc, sky=(0.45, 0.62, 0.85), strength=0.8):
    w = bpy.data.worlds.new("Clip")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*sky, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = strength
    sc.world = w
    s = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    s.data.energy, s.data.angle = 3.0, 0.05
    s.rotation_euler = (0.7, 0.25, 0.6)
    sc.collection.objects.link(s)


def workshop(sc):
    from fresing_render.blender import joints, workshop_crane as WC
    from clip_scenes import anim, step
    root = WC.make(sc, WC.core.Crane(name="Crane", span=10, length=16, rail_z=6.5, capacity_t=10, girders=2,
                                     supports="HALL"))
    bpy.context.view_layer.update()
    names = {k: WC.joint(sc, root, k).name for k in ("bridge", "trolley", "hoist")}
    J = sc.fresing.joints
    joints.set_value(J[names["hoist"]], 1.6)
    joints.set_value(J[names["bridge"]], 1.0)
    bpy.context.view_layer.update()
    crate(sc, WC.hook_point(sc, root), (2.2, 1.4, 1.0), 1.1, J[names["hoist"]].motion)
    a = anim(sc, "25")
    step(a, J[names["bridge"]], 0.5, 3.5, 7.5)
    step(a, J[names["bridge"]], 11.9, 0.1, 7.5)
    J[names["hoist"]].swing = style
    box(sc, "Floor", (60, 60, 0.1), (8, 0, -0.05), paint("floor", (0.33, 0.33, 0.32), 0.5))
    box(sc, "Wall", (60, 0.2, 14), (8, 8, 7), paint("wall", (0.62, 0.64, 0.65), 0.9))
    daylight(sc)
    camera(sc, (8.6, -15.0, 2.6), (8.6, 0, 4.4), 62)
    return a


def mobile(sc):
    from fresing_render.blender import lifting
    import clip_scenes
    c, ld, a, _name = clip_scenes.mobile(sc, style, slew=70.0, seconds=4.5, rest=7.0)
    a.fps = "25"
    box(sc, "Floor", (300, 300, 0.1), (0, 0, -0.06), paint("floor", (0.16, 0.16, 0.15), 0.9))
    daylight(sc)
    hook = lifting.hook_world(sc, c)
    R = Matrix.Rotation(math.radians(70), 4, "Z")
    end = R @ Vector(hook)
    away = Vector((end.x, end.y, 0)).normalized()
    camera(sc, end + away * 20 + Vector((0, 0, 2.2 - end.z)), Vector((end.x, end.y, 4.2)), 66)
    return a


def ship(sc):
    raise SystemExit("ship() is set up from the demo project below")


def ship_scene():
    from fresing_render.blender import joints
    from clip_scenes import anim, step
    path = next(os.path.join(d, f) for d, _s, fs in os.walk(os.environ.get("FRESING_DEMO_MADE", "/tmp/demo"))
                for f in fs if f.endswith(".blend"))
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    from fresing_render.blender import animation, demo, vessel_motion
    animation.clear_keys(sc, forget=True)
    s = sc.fresing
    J = s.joints
    s.sea_state = "ROUGH"
    hook = next(j for j in J if j.name.endswith("Hook lower"))
    joints.set_value(joints.find(sc, demo.SLEW), math.radians(90))
    joints.set_value(joints.find(sc, demo.CRANE_TRAVEL), 7.0)
    bpy.context.view_layer.update()
    print("vessel motion", vessel_motion.words(sc), vessel_motion.peaks(sc), "sea", s.world.sea_state
          if hasattr(s, "world") else "")
    with vessel_motion.at_rest(sc):
        bpy.context.view_layer.update()
        h = hook.motion.matrix_world.translation.copy()
        print("hook at", h)
        crate(sc, h + Vector((0, 0, -0.9)), (3.0, 2.2, 1.6), 1.6, hook.motion)
    hook.swing, hook.swing_top = style, 1.8
    a = anim(sc, "25")
    step(a, joints.find(sc, demo.CRANE_TRAVEL), 11.9, 0.1, 7.0)
    camera(sc, h + Vector((30, 5, 1.5)), h + Vector((0, -1.0, 2.6)), 62)
    return sc, a


bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation, swing  # noqa: E402

if what == "ship":
    sc, a = ship_scene()
else:
    sc = bpy.context.scene
    a = {"workshop": workshop, "mobile": mobile}[what](sc)
cam = sc.camera
res = animation.bake(sc, a)
sc.camera = cam
print("frames", res["frames"], "warnings", res["warnings"])
for r in swing.LAST:
    print(f"{r['joint']}: largest angle {math.degrees(r['angle'].max()):.2f} deg, rope to CoG {r['length'].min():.2f}-"
          f"{r['length'].max():.2f} m, keys {r['keys']}, gaps {r['gaps']}")
r = sc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
r.use_persistent_data = True
sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", 6, True
sc.cycles.max_bounces = 3
sc.cycles.use_adaptive_sampling = False
sc.view_settings.view_transform = "AgX"
r.use_motion_blur = False
r.use_compositing = r.use_sequencer = False
r.image_settings.media_type = "IMAGE"
r.image_settings.file_format = "PNG"
import time  # noqa: E402
first, last, by = (span + [1, res["frames"], 1][len(span):]) if span else (1, res["frames"], 1)
os.makedirs(out, exist_ok=True)
for f in range(first, min(last, res["frames"]) + 1, by):
    p = os.path.join(out, f"{f:04d}.png")
    if os.path.exists(p):
        continue
    t = time.time()
    sc.frame_set(f)
    r.filepath = p
    bpy.ops.render.render(write_still=True)
    print("frame", f, f"{time.time() - t:.2f} s", flush=True)
