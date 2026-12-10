"""Study 0599 prototype: the numbers and the walk clip (Blender as a Python module, Cycles on the processor).

  HBM=<working files> python measure_ppe.py <out dir> crowd <kind>     40 people: render time and peak memory
  HBM=<working files> python measure_ppe.py <out dir> sizes            triangles, saved MB and build time per person
  HBM=<working files> python measure_ppe.py <out dir> walk [--quick]   frames of the walk clip (0303's gait plan)

``crowd`` is 0303's measurement again (same stage, 960 x 540, 64 samples, 8 x 5 people 1.4 m apart, camera 25 m away),
one kind per process so the peak memory is that kind's own. Kinds: none · today · lowpoly · realistic (0303's three, as
they are made today, no PPE) · today_ppe · lowpoly_ppe · realistic_ppe (the site outfit) · realistic_transfer (the
heaviest outfit: survival suit, harness, life jacket).
"""
import json
import math
import os
import resource
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import figures as F  # noqa: E402
from fresing_render.core import people as PE  # noqa: E402

OUT, WHAT = sys.argv[1], sys.argv[2]
QUICK = "--quick" in sys.argv
os.makedirs(OUT, exist_ok=True)


def stage(samples=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16 if QUICK else samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.62, 0.72, 1)
    bg.inputs[1].default_value = 0.9
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.2
    sun.data.angle = math.radians(3)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=400)
    bpy.context.active_object.data.materials.append(F.simple_mat("floor", (0.55, 0.55, 0.53), 0.8))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 50
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def aim(cam, eye, target):
    from mathutils import Vector
    d = Vector(target) - Vector(eye)
    cam.location = eye
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y")


def render(path, w, h):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t


def tris(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in [ob] + [c for c in ob.children if c.type == "MESH"]:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        n += len(me.loop_triangles)
        ev.to_mesh_clear()
    return n


KINDS = {"today": ("today", None), "lowpoly": ("lowpoly", None), "realistic": ("realistic", None),
         "today_ppe": ("today", "SITE"), "lowpoly_ppe": ("lowpoly", "SITE"), "realistic_ppe": ("realistic", "SITE"),
         "realistic_transfer": ("realistic", "TRANSFER")}
POSES = ("STANDING", "WALKING", "POINTING", "PANEL")


def crowd(kind, n=40):
    sc, cam = stage()
    t0 = time.perf_counter()
    count = 0
    if kind != "none":
        look, outfit = KINDS[kind]
        for i in range(n):
            ob, arm, fg, info = F.person(f"p{i}", look, outfit, seed=i + 1, pose=POSES[i % 4])
            if look == "realistic" and outfit is None:           # 0303's figure, in one cloth colour (timing only)
                cloth = F.simple_mat("crowd cloth", (0.13, 0.17, 0.27), 0.8)
                for j in range(len(ob.data.materials)):
                    ob.data.materials[j] = cloth
            ob.location = ((i % 8 - 3.5) * 1.4, (i // 8) * 1.4, 0.0)
            ob.rotation_euler.z = 0.3 * i
        count = n
    made = time.perf_counter() - t0
    aim(cam, (6.0, -24.0, 6.0), (0.0, 3.0, 0.9))
    render(os.path.join(OUT, f"crowd_{kind}.png"), 64, 36)                  # the first render pays for the kernels
    t = render(os.path.join(OUT, f"crowd_{kind}.png"), 960, 540)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    one = tris(bpy.data.objects["p0"]) if count else 0
    row = dict(people=count, make_s=round(made, 1), render_s=round(t, 1), peak_mb=round(rss), triangles_one=one)
    print("CROWD", kind, row, flush=True)
    with open(os.path.join(OUT, f"crowd_{kind}.json"), "w") as f:
        json.dump(row, f)


def sizes():
    """Per person: triangles as rendered, the saved size (a compressed .blend of the person alone: skin, kit, rig)
    and the time to make it."""
    out = {}
    for look in ("today", "lowpoly", "realistic"):
        for outfit in ((None,) if look != "realistic" else ()) + ("WORKSHOP", "SITE", "OFFSHORE", "HEIGHT", "TRANSFER"):
            stage()
            t = time.perf_counter()
            ob, arm, fg, info = F.person("p", look, outfit)
            made = time.perf_counter() - t
            ids = {ob, ob.data, arm, arm.data}
            for c in ob.children:
                if c.type == "MESH":
                    ids |= {c, c.data}
            path = os.path.join(OUT, "_one.blend")
            bpy.data.libraries.write(path, ids, compress=True)
            key = f"{look}:{outfit or 'no PPE'}"
            out[key] = dict(triangles=tris(ob), kit_triangles=info["kit_triangles"], per_item=info["per_item"],
                            saved_mb=round(os.path.getsize(path) / 1e6, 3), make_s=round(made, 3))
            print("SIZE", key, out[key], flush=True)
            os.remove(path)
    with open(os.path.join(OUT, "sizes.json"), "w") as f:
        json.dump(out, f, indent=1)


def walk():
    """Four people walk the same gait side by side (``core/people``'s plan, 25 fps): today's person, the low-poly
    mannequin and the realistic figure in the site outfit, and the realistic figure in the transfer outfit."""
    sc, cam = stage(24)
    fps = 25
    cast = (("today", "SITE"), ("lowpoly", "SITE"), ("realistic", "SITE"), ("realistic", "TRANSFER"))
    people, specs = [], []
    for i, (look, outfit) in enumerate(cast):
        ob, arm, fg, info = F.person(f"w{i}", look, outfit)
        people.append((ob, arm, fg["fig"]))
        x = (i - 1.5) * 1.1
        specs.append(PE.PersonSpec(f"w{i}", fg["fig"].height, (x, 3.0, 0.0), math.pi, path=((x, -2.5),),
                                   actions=(PE.Action("WALK", "END", gait="WALK"),)))
    pl = PE.plan(specs, [])
    rows = pl.sample(fps)
    n = min(len(r) for r in rows.values())
    aim(cam, (4.6, -5.4, 1.7), (0.0, 0.0, 0.92))
    cam.data.lens = 42
    w, h = (480, 270) if QUICK else (960, 540)
    step = 4 if QUICK else 1
    os.makedirs(os.path.join(OUT, "walk"), exist_ok=True)
    times = []
    for f in range(0, n, step):
        for i, (ob, arm, fig) in enumerate(people):
            root, pose = rows[f"w{i}"][f]
            ob.location = root[:3]
            ob.rotation_euler.z = root[3]
            F.set_pose(arm, fig, pose)
        times.append(render(os.path.join(OUT, "walk", f"{f:04d}.png"), w, h))
    row = dict(frames=len(times), frame_s=round(float(np.mean(times)), 2), fps=fps, size=[w, h], samples=sc.cycles.samples)
    print("WALK", row, flush=True)
    with open(os.path.join(OUT, "walk.json"), "w") as f:
        json.dump(row, f)


if WHAT == "crowd":
    crowd(sys.argv[3])
elif WHAT == "sizes":
    sizes()
elif WHAT == "walk":
    walk()
