"""Study 0599 prototype: the dressed realistic figure through the app's OWN pack route (task 0362).

  HBM=<working files> python pack_path.py <out dir> [--quick]

What it does, on today's app with the test pack (made at run time, as the tests do):
1. takes the pack's figure for ``person:WORKSHOP`` and gives it the prototype's mesh - the scanned body fitted to the
   rig, generic face, coverall + vest + boots + gloves + glasses, once bare-headed and once with the hard hat - built
   at REST_HEIGHT in the rest pose, one vertex group per bone, Basis + the six finger shape keys (flat copies here:
   the scan's fingers are not rigged in this prototype);
2. asks the app's own contract check (``assets_scene.check_person``) what it says to each;
3. adds people the app's way (``people.add_person``, a path, a Walk action), builds the animation with the app's own
   Build and renders three moments.
Numbers go to <out>/pack_path.json.
"""
import json
import math
import os
import sys
import time

import bpy
import addon_utils  # noqa: E402  (Blender as a module: after bpy)
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
import figures as F  # noqa: E402
import ppe  # noqa: E402
from fresing_render.blender import animation, assets, assets_scene, people, person_rig  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402
from fresing_render.core import props_detail as P  # noqa: E402
from fresing_render.pccheck import assets_test_pack as tp  # noqa: E402

OUT = sys.argv[1]
QUICK = "--quick" in sys.argv
os.makedirs(OUT, exist_ok=True)
NUM = {}


def joined(items):
    """The figure at REST_HEIGHT with its kit as ONE mesh part (what a pack figure is)."""
    figure = F.realistic(height=P.REST_HEIGHT, face="generic")
    skin, kit, info = F.dressed(figure, "SITE", items=items)
    n = len(skin["verts"])
    part = dict(verts=np.concatenate([skin["verts"], kit["verts"]]),
                faces=list(skin["faces"]) + [tuple(i + n for i in f) for f in kit["faces"]],
                fmat=list(skin["fmat"]) + list(kit["fmat"]), W=np.concatenate([skin["W"], kit["W"]]),
                smooth=list(skin["smooth"]) + list(kit["smooth"]))
    return part, info


def give(ob, part, info):
    """The pack figure's object gets the part as its mesh (keeping the pack's own marks on the datablock)."""
    old = ob.data
    me = F.mesh_from(old.name + " 0599", part, info["colours"], info["scheme"])
    for k in old.keys():
        me[k] = old[k]
    if ob.data.shape_keys is not None:
        ob.shape_key_clear()
    ob.data = me
    for g in list(ob.vertex_groups):
        ob.vertex_groups.remove(g)
    F._groups(ob, part["W"])
    ob.shape_key_add(name="Basis", from_mix=False)
    for name in person_rig.FINGER_KEYS:
        ob.shape_key_add(name=name, from_mix=False)
    return me


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = os.path.join(OUT, "packs", "1.0.0", ap.FOLDER)
    if not os.path.isdir(folder):
        tp.make(folder, "1.0.0")
    os.environ[ap.ENV] = folder
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assets.forget()
    assets_scene.forget()
    assets.registry()
    crane = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=crane, quality="draft") == {"FINISHED"}
    people.forget()
    sc = bpy.context.scene
    NUM["project_source"] = assets.source(sc)
    fig = assets_scene.person_figure(None, "WORKSHOP")
    assert fig is not None, "the test pack's figure"
    NUM["test_pack_figure"] = dict(check=assets_scene.check_person(fig), triangles=sum(len(p.vertices) - 2 for p in fig.data.polygons))
    variants = (("bare head", ("coverall", "vest", "boots", "gloves", "glasses")),
                ("hard hat", ("coverall", "vest", "boots", "gloves", "glasses", "hat")))
    for tag, items in variants:
        part, info = joined(items)
        t = time.perf_counter()
        give(fig, part, info)
        z = part["verts"][:, 2]
        NUM[tag] = dict(check=assets_scene.check_person(fig), top_m=round(float(z.max()), 4), floor_m=round(float(z.min()), 4),
                        rest_height_m=P.REST_HEIGHT, over_rest_mm=round((float(z.max()) - P.REST_HEIGHT) * 1000, 1),
                        triangles=ppe.triangles(part["faces"]), points=len(part["verts"]),
                        give_s=round(time.perf_counter() - t, 2))
        print("CHECK", tag, NUM[tag], flush=True)
    # the hard-hat figure stays in the pack's place if the app takes it, else the bare-headed one
    if NUM["hard hat"]["check"]:
        part, info = joined(variants[0][1])
        give(fig, part, info)
        NUM["used"] = "bare head"
    else:
        NUM["used"] = "hard hat"
    # people the app's way: two pack people (1.65 and 1.85) and today's own person (an outfit the pack has not)
    z0 = 0.0
    rows = []
    # beside the machine, clear of it: the walk paths' own check wants 0.25 m on each side
    box = [ob.matrix_world @ __import__("mathutils").Vector(c) for ob in sc.objects if ob.type == "MESH"
           for c in ob.bound_box]
    x0 = max(v.x for v in box) + 1.2
    NUM["machine_box"] = [round(min(v.x for v in box), 2), round(max(v.x for v in box), 2),
                          round(min(v.y for v in box), 2), round(max(v.y for v in box), 2)]
    for i, (name, h, outfit) in enumerate((("Anna", "1.65", "WORKSHOP"), ("Ben", "1.85", "WORKSHOP"),
                                           ("Cas", "1.75", "OFFSHORE"))):
        x = x0 + i * 1.1
        ob = people.add_person(sc, (x, 3.0, z0), name, heading=math.pi, height=h, outfit=outfit)
        people.set_path(sc, ob, [(x, -2.5, z0)])
        people._act(ob.fresing_person, "WALK", place="END", gait="WALK")
        co = np.array([v.co[:] for v in ob.data.vertices])
        rows.append(dict(name=name, asked_height=float(h), outfit=outfit, from_pack=bool(ob.data.get(assets_scene.SRC)),
                         src=str(ob.data.get(assets_scene.SRC, "")), top_m=round(float(co[:, 2].max()), 4),
                         floor_m=round(float(co[:, 2].min()), 4), has_rig=person_rig.rig_of(ob) is not None))
    NUM["people"] = rows
    people.rest_state(sc)
    people.forget()
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "People", "25", 0.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    pl = people.plan(sc, flat=True)
    t = time.perf_counter()
    info = animation.bake(sc, a)
    NUM["build"] = dict(seconds=round(time.perf_counter() - t, 2), plan_warnings=list(pl.warnings),
                        build_warnings=[str(w) for w in (info.get("warnings") or [])], length_s=round(float(pl.length), 2),
                        frames=int(sc.frame_end))
    print("BUILD", NUM["build"], flush=True)
    # three moments
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 12 if QUICK else 64
    sc.cycles.use_denoising = True
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sun = bpy.data.objects.new("sun 0599", bpy.data.lights.new("sun 0599", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(4, 0, -0.002))
    bpy.context.active_object.data.materials.append(F.simple_mat("floor", (0.55, 0.55, 0.53), 0.8))
    cam = bpy.data.objects.new("cam 0599", bpy.data.cameras.new("cam 0599"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 40
    from mathutils import Vector
    eye, target = Vector((x0 + 5.6, -5.4, 1.7)), Vector((x0 + 1.1, 0.2, 0.95))
    cam.location = eye
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (target - eye).to_track_quat("-Z", "Y")
    w, h = (640, 360) if QUICK else (1920, 1080)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    for share in (0.15, 0.5, 0.85):
        f = int(1 + share * (sc.frame_end - 1))
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f"pack_walk_{int(share * 100):02d}.png")
        t = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("RENDER", sc.render.filepath, round(time.perf_counter() - t, 1), flush=True)
    with open(os.path.join(OUT, "pack_path.json"), "w") as fjson:
        json.dump(NUM, fjson, indent=1)
    print(json.dumps(NUM, indent=1))


main()
