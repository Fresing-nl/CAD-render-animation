"""Task 0687: placing and removing a library crane – its time, its scene updates and the whole-model passes.

    ~/venv/bin/python tasks/0687/probe.py <model.step | project.blend | -> <out.json> [--cranes 1|2] [--remove]
                                          [--prof <file> [--prof-only <action word>]] [--quality draft|normal]

Blender as a Python module. Imports the model (or opens the project; ``-`` = an empty project), places one or two
AT-100s from the library beside it (``lifting.place``, what Equipment's Place button calls), then with ``--remove``
takes the last one out again (``lifting.remove``). For each action: the seconds, how many updates of the project's
scene ran (``depsgraph_update_post`` – an update with nothing to do does not count), how many of them listed the scene
itself (new / removed / re-parented objects, or a scene setting), the updates of the crane's own scene while it is
rigged aside (task 0687) and the whole-model passes (``joints._whole_cad_pose``,
``logic.apply_rules`` / ``update_bounds`` / ``lock_all`` / ``awake`` without a scope) – counted in the app's own
statistics where it keeps them, else by wrapping the functions here (nothing of the app is changed).
"""
import collections
import cProfile
import functools
import json
import os
import pstats
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")

import fresing_render  # noqa: E402

args = sys.argv[1:]
src, out = args[0], args[1]


def opt(name, default=""):
    return args[args.index(name) + 1] if name in args else default


quality = opt("--quality", "normal")
cranes = int(opt("--cranes", "1"))
prof_path = opt("--prof")

if src.endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=src)
    fresing_render.register()
else:
    bpy.ops.wm.read_homefile(use_empty=True)
    fresing_render.register()
from fresing_render.blender import build, joints, lifting, logic, workspaces  # noqa: E402

sc = bpy.context.scene
workspaces.use_all(sc)
sc.fresing.out_folder = "/tmp/fr0687_out"
os.makedirs(sc.fresing.out_folder, exist_ok=True)
R = {"source": src, "quality": quality}
if not src.endswith(".blend") and src != "-":
    t0 = time.time()
    assert bpy.ops.fresing.import_step(filepath=os.path.abspath(src), quality=quality) == {"FINISHED"}
    R["import s"] = round(time.time() - t0, 2)
bpy.context.view_layer.update()
R["objects"] = len(sc.objects)
R["parts"] = sum(1 for _ in build.iter_parts(sc))
lifting.forget()

UPD = {"n": 0, "scene": 0, "aside": 0, "where": collections.Counter()}


def on_update(scene, depsgraph):
    import traceback
    if scene.name != sc.name:                # the crane's own scene while it is rigged aside (task 0687)
        UPD["aside"] += 1
        return
    UPD["n"] += 1
    rel = depsgraph.id_type_updated("SCENE")
    if rel:
        UPD["scene"] += 1
    st = [f for f in traceback.extract_stack()[:-1] if "fresing_render" in f.filename and "contextlib" not in f.filename]
    where = " < ".join(f"{os.path.basename(f.filename)[:-3]}.{f.name}" for f in st[-4:][::-1])
    UPD["where"][("R " if rel else "  ") + where] += 1


bpy.app.handlers.depsgraph_update_post.append(on_update)
WHOLE = collections.Counter()


def count(mod, name, whole, ctx=False):
    real = getattr(mod, name)
    key = f"{mod.__name__.rsplit('.', 1)[-1]}.{name}"
    if ctx:
        import contextlib

        @contextlib.contextmanager
        def w(*a, **k):
            if whole(a, k):
                WHOLE[key] += 1
            with real(*a, **k) as v:
                yield v
    else:
        @functools.wraps(real)
        def w(*a, **k):
            if whole(a, k):
                WHOLE[key] += 1
            return real(*a, **k)
    setattr(mod, name, w)


def no_scope(name, pos):
    return lambda a, k: k.get(name) is None and len(a) <= pos


count(joints, "_whole_cad_pose", lambda a, k: True, ctx=True)
count(joints, "free_moves", no_scope("objs", 1))
count(logic, "apply_rules", no_scope("objs", 1))
count(logic, "lock_all", no_scope("objs", 1))
count(logic, "update_bounds", no_scope("roots", 1))
count(joints, "refresh_couplings", no_scope("names", 1))
real_enter = logic.awake.__enter__


def enter(self):
    if getattr(self, "objs", None) is None:
        WHOLE["logic.awake"] += 1
    return real_enter(self)


logic.awake.__enter__ = enter
lib = os.path.join(ROOT, "fresing_render", "data", "lifting", "AT-100")
mn, mx = logic.cached_bounds(sc) if R["parts"] else ((0, 0, 0), (0, 0, 0))
prof = cProfile.Profile() if prof_path else None
R["actions"] = []


def action(label, fn):
    UPD.update(n=0, scene=0, aside=0, where=collections.Counter())
    WHOLE.clear()
    on = prof and (not opt("--prof-only") or opt("--prof-only") in label)
    if on:
        prof.enable()
    t0 = time.time()
    got = fn()
    bpy.context.view_layer.update()
    s = time.time() - t0
    if on:
        prof.disable()
    R["actions"].append({"action": label, "s": round(s, 2), "updates": UPD["n"], "relations": UPD["scene"],
                         "aside updates": UPD["aside"],
                         "whole passes": dict(WHOLE),
                         "where": dict(UPD["where"].most_common())})
    print(json.dumps({k: v for k, v in R["actions"][-1].items() if k != "where"}))
    if "--where" in args:
        for k, v in R["actions"][-1]["where"].items():
            print(f"   {v:3d} {k}")
    return got


placed = []
for i in range(cranes):
    at = (float(mn[0]) + 15.0 + 30.0 * i, float(mn[1]) - 35.0, 0.0)
    placed.append(action(f"place crane {i + 1}", lambda at=at: lifting.place(bpy.context, lib, at, 0.0, "Probe")))
R["crane joints"] = len(lifting.own_joints(sc, placed[-1]))
if "--remove" in args:
    action("remove a crane", lambda: lifting.remove(sc, placed[-1]))
R["objects after"] = len(sc.objects)
with open(out, "w") as fh:
    json.dump(R, fh, indent=1)
if prof:
    with open(prof_path, "w") as fh:
        p = pstats.Stats(prof, stream=fh)
        p.sort_stats("cumulative").print_stats(80)
        p.print_callers("method 'update'")
print(json.dumps({k: R[k] for k in ("objects", "parts")}))
