"""Task 0686: where a library crane's place goes – the whole-model passes, counted and timed.

    ~/venv/bin/python tasks/0686/probe_place.py <model.step | project.blend | -> <out.json> [quality] [--prof <file>]

Blender as a Python module. Imports the model (or opens the project), places one AT-100 from the library beside it
(``lifting.place``, what Equipment's Place button calls) and reports, per function of task 0686's area, how many calls
there were, their seconds, how many objects each read (``scene.objects`` walks), and the callers of each whole-model CAD
pose. ``-`` = an empty project (the crane alone).

``--scoped``: the calls of the crane's place hand down the crane's own objects, as task 0687 will make them (the
callers are wrapped here, their files are not changed): ``lock_all`` / ``apply_rules`` / ``refresh_group_materials``
get the crane's ``subtree``, ``update_bounds`` its root, ``sheet.make_joints``' batch the crane's objects and its
``refresh_couplings`` the crane's joints, ``make_poses``' ``save_pose`` the crane's joints without free moves.
"""
import cProfile
import collections
import functools
import json
import os
import pstats
import sys
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")

import fresing_render  # noqa: E402

args = sys.argv[1:]
src, out = args[0], args[1]
quality = args[2] if len(args) > 2 and not args[2].startswith("--") else "normal"
prof_path = args[args.index("--prof") + 1] if "--prof" in args else ""

if src.endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=src)
    fresing_render.register()
else:
    bpy.ops.wm.read_homefile(use_empty=True)
    fresing_render.register()
from fresing_render.blender import (build, import_settings, joints, lifting, logic, states,  # noqa: E402
                                    workspaces)

sc = bpy.context.scene
workspaces.use_all(sc)
sc.fresing.out_folder = "/tmp/fr0686_out"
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

STATS = collections.defaultdict(lambda: {"n": 0, "s": 0.0, "callers": collections.Counter()})


def wrap(mod, name, ctx=False):
    real = getattr(mod, name)
    key = f"{mod.__name__.rsplit('.', 1)[-1]}.{name}"

    def caller():
        st = traceback.extract_stack(limit=6)[:-2]
        fr = [f for f in st if "contextlib" not in f.filename and f.name not in ("run", "inner")]
        return " < ".join(f"{os.path.basename(f.filename)[:-3]}.{f.name}:{f.lineno}" for f in fr[-3:][::-1])
    if ctx:
        import contextlib

        @contextlib.contextmanager
        def w(*a, **k):
            STATS[key]["n"] += 1
            STATS[key]["callers"][caller()] += 1
            t = time.time()
            with real(*a, **k) as v:
                yield v
            STATS[key]["s"] += time.time() - t
    else:
        @functools.wraps(real)
        def w(*a, **k):
            STATS[key]["n"] += 1
            STATS[key]["callers"][caller()] += 1
            t = time.time()
            try:
                return real(*a, **k)
            finally:
                STATS[key]["s"] += time.time() - t
    setattr(mod, name, w)


for name in ("_whole_cad_pose",):
    wrap(joints, name, ctx=True)
for name in ("free_moves", "apply_free_moves", "refresh_couplings", "_update"):
    wrap(joints, name)
for name in ("apply_rules", "sort_plan", "update_bounds", "lock_all", "refresh_group_materials"):
    wrap(logic, name)
wrap(states, "capture_pose")
wrap(import_settings, "adjust")
real_enter = logic.awake.__enter__


def enter(self):
    k = "logic.awake (whole)" if self.objs is None else "logic.awake (objs)"
    STATS[k]["n"] += 1
    t = time.time()
    try:
        return real_enter(self)
    finally:
        STATS[k]["s"] += time.time() - t


logic.awake.__enter__ = enter
joints.CHAIN_STATS.clear()
joints.BATCH_STATS.clear()

if "--scoped" in args:
    R["scoped"] = True
    import inspect
    from fresing_render.blender import sheet
    CR = {"objs": None, "root": None, "joints": None}
    real_build = build.build

    def built(*a, **k):
        root = real_build(*a, **k)
        CR["root"] = root
        CR["objs"] = logic.subtree(root)
        return root
    build.build = built

    def from_(*names):
        return any(f.function in names for f in inspect.stack()[2:9])

    def scoped(mod, name, add):
        real = getattr(mod, name)

        def w(*a, **k):
            if CR["objs"] is not None:
                add(a, k)
            return real(*a, **k)
        setattr(mod, name, w)

    def _objs(a, k):
        if "objs" not in k and len(a) < 2:
            k["objs"] = logic.subtree(CR["root"])
    scoped(logic, "lock_all", _objs)
    scoped(logic, "apply_rules", _objs)
    scoped(logic, "refresh_group_materials", _objs)
    scoped(logic, "update_bounds", lambda a, k: k.setdefault("roots", [CR["root"]]))
    real_batch = joints._batch

    def batch(scene, objs=None):
        if objs is None and CR["objs"] is not None and from_("make_joints"):
            objs = logic.subtree(CR["root"])
        return real_batch(scene, objs=objs)
    joints._batch = batch
    real_rc = joints.refresh_couplings

    def rc(scene, names=None, update=True):
        if names is None and CR["root"] is not None and from_("make_joints"):
            p = CR["root"].get("fr_lifting", "") or ""
            names = [j.name for j in scene.fresing.joints if p and j.name.startswith(p)]
        return real_rc(scene, names=names, update=update)
    joints.refresh_couplings = rc
    real_sp = states.save_pose

    def sp(scene, name, joints=None, places=True, objs=None):
        if joints is None and from_("make_poses"):
            p = name.split(" · ")[0] + " · "
            joints = [j.name for j in scene.fresing.joints if j.name.startswith(p)]
            places = False
        return real_sp(scene, name, joints=joints, places=places, objs=objs)
    states.save_pose = sp

lib = os.path.join(ROOT, "fresing_render", "data", "lifting", "AT-100")
mn, mx = logic.cached_bounds(sc) if R["parts"] else ((0, 0, 0), (0, 0, 0))
at = (float(mn[0]) + 15.0, float(mn[1]) - 35.0, 0.0)
prof = cProfile.Profile() if prof_path else None
t0 = time.time()
if prof:
    prof.enable()
c = lifting.place(bpy.context, lib, at, 0.0, "Probe")
bpy.context.view_layer.update()
if prof:
    prof.disable()
R["place s"] = round(time.time() - t0, 2)
R["crane joints"] = len(lifting.own_joints(sc, c))
R["calls"] = {k: {"n": v["n"], "s": round(v["s"], 3), "callers": dict(v["callers"].most_common(8))}
              for k, v in sorted(STATS.items(), key=lambda kv: -kv[1]["s"])}
R["chain stats"] = [dict(s) for s in joints.CHAIN_STATS]
R["batch stats"] = [dict(s) for s in joints.BATCH_STATS]
with open(out, "w") as fh:
    json.dump(R, fh, indent=1)
if prof:
    with open(prof_path, "w") as fh:
        p = pstats.Stats(prof, stream=fh)
        p.sort_stats("cumulative").print_stats(60)
print(json.dumps({k: R[k] for k in ("objects", "parts", "place s")}))
for k, v in R["calls"].items():
    print(f"{k:32s} {v['n']:4d} {v['s']:8.3f}")
