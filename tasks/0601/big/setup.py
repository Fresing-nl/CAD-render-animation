"""setup.py <project.blend> <rotate sub-assembly> <slide sub-assembly> [sheet.joints.json "<joint name ending>"]

Opens the project, makes with the app's own functions: joint 1 ROTATE on the first sub-assembly, joint 2 SLIDE on the
second, poses A (CAD pose), B (joint 1 moved), C (both moved), one camera, the animation "T" with one Move joint step
of 2 s (not built). Leaves the model in pose A and saves. Writes <project>.setup.json."""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app
import bpy
from mathutils import Vector
BLEND, ROT, SLI = sys.argv[1], sys.argv[2], sys.argv[3]
SHEET = sys.argv[4] if len(sys.argv) > 5 else ""
ENDING = sys.argv[5] if len(sys.argv) > 5 else ""
app.start()
from fresing_render.blender import animation, build, cameras, joints, logic, states
T = {}
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=BLEND)
T["open_s"] = round(time.time() - t0, 1)
scene = bpy.context.scene
objs = {o.name: o for o in scene.objects}
root = build.model_roots(scene)[0]
tree = logic.Tree(scene)


def parts_of(ob):
    return [d for d in tree.descendants(ob) if d.get(build.PROP_KIND) == "part"]


def box_centre(ob):
    lo, hi = Vector((1e30,) * 3), Vector((-1e30,) * 3)
    for p in parts_of(ob):
        M = p.matrix_world
        for c in p.bound_box:
            w = M @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return (lo + hi) / 2, lo, hi


bpy.context.view_layer.update()
rot, sli = objs[ROT], objs[SLI]
n_rot, n_sli = len(parts_of(rot)), len(parts_of(sli))
c_rot, lo_r, hi_r = box_centre(rot)
c_sli, lo_s, hi_s = box_centre(sli)
origin, direction, axis_from = c_rot, Vector((0, 0, 1)), "world Z through the sub-assembly's box centre"
if SHEET:
    with open(SHEET, encoding="utf-8") as fh:
        sj = next(x for x in json.load(fh)["joints"] if x["name"].endswith(ENDING))
    M = root.matrix_world
    origin = M @ (Vector(sj["axis"]["point"]) / 1000.0)
    direction = (M.to_3x3() @ Vector(sj["axis"]["direction"])).normalized()
    axis_from = f"the maker's joint sheet, joint '{sj['name']}'"
t0 = time.time()
j1 = joints.create(scene, "ROTATE", [rot], origin, direction, name="J1 rotate")
T["joint1_create_s"] = round(time.time() - t0, 2)
n1 = j1.name
t0 = time.time()
j2 = joints.create(scene, "SLIDE", [objs[SLI]], c_sli, Vector((1, 0, 0)), name="J2 slide")
T["joint2_create_s"] = round(time.time() - t0, 2)
n2 = j2.name
bpy.context.view_layer.update()
V1, V2 = math.radians(30.0), 0.5


def J(name):
    return joints.find(scene, name)


states.save_pose(scene, "A")
joints.set_value(J(n1), V1)
bpy.context.view_layer.update()
states.save_pose(scene, "B")
joints.set_value(J(n2), V2)
bpy.context.view_layer.update()
states.save_pose(scene, "C")
t0 = time.time()
cam = cameras.add_camera(scene, "ISO", name="Big view")
T["camera_s"] = round(time.time() - t0, 2)
assert bpy.ops.fresing.anim_add() == {"FINISHED"}
s = scene.fresing
a = s.animations[s.animations_index]
a.name = "T"
assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
a = s.animations["T"]
b = a.blocks[0]
b.joint, b.start, b.duration, b.to_angle = n1, 0.0, 2.0, math.radians(60.0)
t0 = time.time()
states.apply_pose(scene, "A")
bpy.context.view_layer.update()
T["apply_pose_A_s"] = round(time.time() - t0, 2)
t0 = time.time()
bpy.ops.wm.save_mainfile()
T["save_s"] = round(time.time() - t0, 1)
out = {"blend": BLEND, "objects": len(bpy.data.objects), "parts": sum(1 for _ in build.iter_parts(scene)),
       "joints": [{"name": n1, "kind": J(n1).kind, "on": ROT, "parts_moved": n_rot, "axis": axis_from,
                   "origin_m": [round(x, 3) for x in origin], "direction": [round(x, 3) for x in direction],
                   "use_limits": bool(J(n1).use_limits)},
                  {"name": n2, "kind": J(n2).kind, "on": SLI, "parts_moved": n_sli, "axis": "world +X through the box centre",
                   "origin_m": [round(x, 3) for x in c_sli], "direction": [1, 0, 0], "use_limits": bool(J(n2).use_limits)}],
       "poses": {p.name: {v.joint: round(v.value, 4) for v in p.joints} for p in s.poses},
       "camera": cam.name, "animation": {"name": a.name, "fps": a.fps, "steps": [
           {"kind": x.kind, "joint": x.joint, "start": x.start, "duration": x.duration, "to_angle_deg": round(math.degrees(x.to_angle), 1),
            "easing": x.easing, "use_from": bool(x.use_from), "start_rule": x.start_rule} for x in a.blocks]},
       "built": bool(animation.has_keys(scene)), "anim_baked": s.anim_baked,
       "joint_values_at_save": {j.name: round(joints.get_value(j), 4) for j in s.joints},
       "times": T, "file_mb": round(os.path.getsize(BLEND) / 1e6, 1), "rss_gb": app.rss_gb()}
with open(os.path.splitext(BLEND)[0] + ".setup.json", "w") as fh:
    json.dump(out, fh, indent=1)
print(json.dumps(out, indent=1), flush=True)
