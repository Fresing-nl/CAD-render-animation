"""Study 0601, item 6 – what a drop, a pose-to-pose Build and a scrub cost on a big model. NOT app code.

    ~/venv/bin/python tasks/0601/measure_big.py <project.blend> <out.json>

Blender as a Python module (no window, no graphics card) on the web machine. The project has two joints
("J1 rotate", "J2 slide"), poses "A" "B" "C" and a camera (made by the study's set-up script from the public
stress model / the ship test models of study 0465 – the ship maker is not on main)."""
import importlib.util
import json
import os
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation as A, joints as J  # noqa: E402

spec = importlib.util.spec_from_file_location("keystates0601", os.path.join(REPO, "tasks/0601/keystates.py"))
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)

OUT = {}


def ms(fn, n=1):
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(ts), 2)


def rss():
    with open("/proc/self/status") as fh:
        for line in fh:
            if line.startswith("VmRSS"):
                return round(int(line.split()[1]) / 2 ** 20, 2)


t0 = time.perf_counter()
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
scene = bpy.context.scene
s = scene.fresing
vl = bpy.context.view_layer
vl.update()
OUT["open_s"] = round(time.perf_counter() - t0, 1)
OUT["objects"] = len(scene.objects)
OUT["poses"] = [p.name for p in s.poses]
OUT["joints"] = [j.name for j in s.joints]


def upd():
    vl.update()


# 0. the floor: a scene update with nothing changed, and with one object tagged
OUT["update_idle_ms"] = ms(upd, 5)

# 1. today's way: Add step > Go to pose (the operator), pick the pose – with the scene update that follows
bpy.ops.fresing.anim_add()
anim = A.active(scene)
anim.name = "Today"


def today():
    bpy.ops.fresing.block_add(kind="POSE")
    anim.blocks[-1].pose = "B"
    upd()


OUT["today_add_step_ms"] = ms(today, 3)

# 2. one typed field of a step, as the panel writes it (a property with update=), and the same number written
#    straight into the step's stored data (no update callback) – each followed by the scene update
b = anim.blocks[-1]
v = [1.0]


def typed():
    v[0] += 0.1
    b.start = v[0]
    upd()


def stored():
    v[0] += 0.1
    b["start"] = v[0]
    upd()


OUT["write_start_typed_ms"] = ms(typed, 5)
OUT["write_start_stored_ms"] = ms(stored, 5)
t = time.perf_counter()
for i in range(6):
    b.duration = 2.0 + i * 0.1
upd()
OUT["six_typed_writes_one_update_ms"] = round((time.perf_counter() - t) * 1000, 2)

# 3. a drop as the prototype makes it (a new step + its fields + the neighbour's + resolve_times), with the update
bpy.ops.fresing.anim_add()
anim = A.active(scene)
anim.name = "Key states"
drops = []
for name, at in (("B", 2.0), ("C", 5.0), ("A", 8.0)):
    t = time.perf_counter()
    K.drop_key(scene, anim, "POSE", name, at)
    t1 = time.perf_counter()
    upd()
    drops.append((round((t1 - t) * 1000, 2), round((time.perf_counter() - t1) * 1000, 2)))
OUT["drop_ms__write_then_update"] = drops

# 4. Build: first, again unchanged, again after one more drop
def build():
    return A.bake(scene, anim)


t = time.perf_counter(); info = build(); OUT["build_first_s"] = round(time.perf_counter() - t, 2)
OUT["build_frames"] = info.get("frames")
t = time.perf_counter(); build(); OUT["build_again_s"] = round(time.perf_counter() - t, 2)
K.drop_key(scene, anim, "POSE", "B", 6.5)
t = time.perf_counter(); build(); OUT["build_after_one_more_drop_s"] = round(time.perf_counter() - t, 2)

# the joints are on their poses at the key times
fps = scene.render.fps
check = []
for at, name in ((2.0, "B"), (5.0, "C"), (6.5, "B"), (8.0, "A")):
    scene.frame_set(int(round(at * fps)) + scene.frame_start)
    vl.update()
    want = K._values(scene, next(x for x in anim.blocks if abs(K.end_of(x) - at) < 1e-3))
    check.append(max(abs(J.get_value(j) - want[j.name]) for j in s.joints if j.name in want))
OUT["max_error_at_keys"] = round(max(check), 6)

# 5. a playhead move on the built animation (what a scrub costs today, after Build)
fr = [scene.frame_start]


def scrub_built():
    fr[0] += 7
    scene.frame_set(fr[0])


OUT["scrub_built_ms"] = ms(scrub_built, 8)

# 6. how a Build grows with the number of key states: 1, 2, 4, 8 poses
grow = {}
for n in (1, 2, 4, 8):
    bpy.ops.fresing.anim_add()
    a2 = A.active(scene)
    for i in range(n):
        K.drop_key(scene, a2, "POSE", "BCA"[i % 3], 2.0 * (i + 1))
    t = time.perf_counter()
    A.bake(scene, a2)
    grow[n] = round(time.perf_counter() - t, 2)
    A.clear_keys(scene)
OUT["build_s_by_number_of_keys"] = grow

# 7. a scrub WITHOUT a Build: the joints set straight from the key states (prototype), with the scene update
s.animations_index = [x.name for x in s.animations].index("Key states")
anim = A.active(scene)
A.clear_keys(scene)
tt = [0.0]


def scrub_live():
    tt[0] += 0.37
    K.scrub(scene, anim, tt[0] % 8.0)
    upd()


OUT["scrub_without_build_ms"] = ms(scrub_live, 8)
OUT["rss_gb"] = rss()
json.dump(OUT, open(sys.argv[2], "w"), indent=1)
print(json.dumps(OUT, indent=1))
