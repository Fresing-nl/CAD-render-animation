"""Study 0808: the built swashplate film on the app's 3D page. python page.py <folder>"""
import sys

from app import *  # noqa: F401,F403
from app import Path, animation, math, swashplate
from fresing_render.blender import web3d

sc, w, links = swashplate()
a = sc.fresing.animations.add()
a.name = "Page"
for kind, joint, start, dur, v in (("MOTOR", "Rotor", 0, 2.4, 0), ("JOINT", "Height", .2, .9, .036), ("JOINT", "Tilt X", 1.2, .9, 10)):
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = kind, joint, start, dur
    if kind == "MOTOR":
        b.speed_rpm = 30
    elif joint == "Height":
        b.to_dist = v
    else:
        b.to_angle = math.radians(v)
animation.bake(sc, a)
w.keys(sc.frame_end)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
job = web3d.Job(sc, str(out / "swash.glb"), animation=True, light="LIVE", compress=False)
print(job.run())
print(sorted(p.name for p in out.iterdir()))
# the page's model read back: every part's box corners at the same moments (the parts are matched at the first frame)
import numpy as np  # noqa: E402
from app import Vector, bpy, build  # noqa: E402


def centres(obs, f):
    sc_ = bpy.context.scene
    sc_.frame_set(int(f), subframe=f - int(f))
    r = []
    for o in obs:
        c = np.empty(3 * len(o.data.vertices))
        o.data.vertices.foreach_get("co", c)
        c = c.reshape(-1, 3)
        used = np.empty(len(o.data.loops), int)                      # points no face uses are not on the page
        o.data.loops.foreach_get("vertex_index", used)
        c = c[np.unique(used)]
        M = np.array(o.matrix_world)
        c = c @ M[:3, :3].T + M[:3, 3]
        r.append(np.concatenate([c.min(0), c.max(0)]))
    return np.array(r)


fr = list(range(1, sc.frame_end, 5))
mine = list(build.iter_parts(sc))
print('PAGE order', [o[build.PROP_NAME] for o in mine])
A = [centres(mine, f) for f in fr]
TRUE = {}
for f in fr:
    sc.frame_set(f)
    TRUE[f] = {n: math.degrees(math.atan2(o.matrix_world[1][0], o.matrix_world[0][0])) for n, o in (("hub", mine[4]), ("blade", mine[5]))}
print("PAGE rotor empties", [(fc.data_path, len(fc.keyframe_points)) for fc in animation._channelbag(sc.fresing.joints["Rotor"].motion, "OBJECT").fcurves])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 25
bpy.ops.import_scene.gltf(filepath=str(out / "swash.glb"))
theirs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
best = None
for shift in (0, -1, 1):
    B = [centres(theirs, f + shift) for f in fr[1:]]
    d = [np.abs(a[:, None] - b[None]).max(2).min(1).max() * 1e3 for a, b in zip(A[1:], B)]
    best = min(best or 9e9, max(d))
print("PAGE parts", len(mine), len(theirs), "worst box corner mm", round(best, 3))
for shift in (0, -1, 1):
    B = [centres(theirs, f + shift) for f in fr[1:]]
    e = np.array([np.abs(a[:, None] - b[None]).max(2).min(1) * 1e3 for a, b in zip(A[1:], B)])
    print("PAGE shift", shift, "per frame", e.max(1).round(2)[:12], "per part", e.max(0).round(2))
B1 = centres(theirs, 0)
hub = theirs[int(np.abs(A[0][4][None] - B1).max(1).argmin())]
blade = theirs[int(np.abs(A[0][5][None] - B1).max(1).argmin())]
s2 = bpy.context.scene
s2.frame_set(0)
h0, b0 = hub.matrix_world.copy(), blade.matrix_world.copy()
for f in fr[1:]:
    s2.frame_set(f - 1)
    dh, db = hub.matrix_world @ h0.inverted(), blade.matrix_world @ b0.inverted()
    print("PAGE", f, "hub %.3f true %.3f" % (math.degrees(math.atan2(dh[1][0], dh[0][0])) % 360, (TRUE[f]["hub"] - TRUE[1]["hub"]) % 360),
          "box", (centres([hub], f - 1)[0] - A[fr.index(f)][4]).round(4) * 1e3)
print("PAGE verts", len(hub.data.vertices), "tris", len(hub.data.polygons))
# a browser turns between two keys the round way (slerp), Blender's curves the straight way: the hub's keys read as a browser does
from mathutils import Quaternion  # noqa: E402
who = hub
while who.animation_data is None or who.animation_data.action is None:
    who = who.parent
act = who.animation_data
fc = [c for c in next(b for lay in act.action.layers for st in lay.strips for b in st.channelbags if b.slot == act.action_slot).fcurves if c.data_path == "rotation_quaternion"]
fc.sort(key=lambda c: c.array_index)
ts = [k.co[0] for k in fc[0].keyframe_points]
qs = [Quaternion([c.keyframe_points[i].co[1] for c in fc]).normalized() for i in range(len(ts))]
at_ = lambda t: next((qs[i].slerp(qs[i + 1], (t - ts[i]) / (ts[i + 1] - ts[i])) for i in range(len(ts) - 1) if ts[i] <= t <= ts[i + 1]), qs[-1])  # noqa: E731
turn = lambda d: abs((d + 180) % 360 - 180)                                 # noqa: E731
wst = max(abs(turn(math.degrees((at_(f - 1) @ at_(0).inverted()).angle)) - turn(TRUE[f]["hub"] - TRUE[1]["hub"])) for f in fr)
print("PAGE hub read as a browser does: worst %.4f deg, keys %d" % (wst, len(ts)))
