"""Task 0674: one import of a STEP file into an empty project, every stage timed, memory sampled per stage.

    taskset -c 0-3 blender -b --python tasks/0674/time_import.py -- <step> <out.json> [normal|draft] [--keep-cache]
        [--hover] [--label <text>] [--dump <objects.json>]

Run in a fresh background Blender with the app (``BLENDER_USER_RESOURCES=~/fr_user``). The number of cores is what the
process may use (``taskset``): the reader then picks its helpers the app's own way (``worker_count``: cores - 1, and
none below 2). Writes one JSON object:

- ``stages``: [(name, start s, end s)] – the reader's stages from its own progress lines (read = parse, transfer,
  structure = names / colours / tree / part keys, mesh, write) and the Blender side by a clock round each function of
  ``finish_import`` (cache read + meshes, objects, sorting, welds, structure, bounds, surroundings …);
- ``memory``: per stage the peak of Blender alone and of Blender + the reader and its helpers (MB, resident, sampled
  every 0.2 s – a page two programs share is counted twice), and the whole import's peak;
- ``reader``: the reader's own ``tree.json`` stats (seconds per stage, helpers, part-seconds);
- ``hover`` (``--hover``): the boxes the first click of Add joint needs (``hover.box_index``) and one ray through them –
  "ready for joints".
Based on 0552's ``prep.py`` and 0366's ``heavy.import_stages``.
"""
import importlib
import json
import os
import shutil
import sys
import threading
import time

import addon_utils
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
step, out_json = os.path.abspath(argv[0]), os.path.abspath(argv[1])
quality = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else "normal"
keep_cache = "--keep-cache" in argv
want_hover = "--hover" in argv
label = argv[argv.index("--label") + 1] if "--label" in argv else ""

mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
P = mod.__name__


def m(name):
    return importlib.import_module(P + "." + name)


build = m("blender.build")
stress = m("pccheck.stress")
runner = m("importer.runner")
ops_import = m("blender.ops_import")

T0 = [time.perf_counter()]
STAGE = ["start"]
STAGES: list = []            # [name, start, end]
SAMPLES: list = []           # (t, stage, own MB, helpers MB, helper count)


def now() -> float:
    return time.perf_counter() - T0[0]


def enter(name: str) -> None:
    t = now()
    if STAGES and STAGES[-1][2] is None:
        STAGES[-1][2] = t
    STAGES.append([name, t, None])
    STAGE[0] = name


def close() -> None:
    if STAGES and STAGES[-1][2] is None:
        STAGES[-1][2] = now()
    STAGE[0] = "-"


stop = threading.Event()


def sampler():
    while not stop.wait(0.2):
        try:
            own, helpers, count = stress.family_memory_mb()
            SAMPLES.append((now(), STAGE[0], own, helpers, count))
        except Exception:  # noqa: BLE001
            pass


# the reader's progress lines -> stage marks (the job reads them in a thread; _drain runs in the main thread)
READER = {"read": "reader: parse", "transfer": "reader: transfer", "structure": "reader: names, tree, part keys",
          "mesh": "reader: meshing", "hidden": "reader: hidden-part grid", "write": "reader: write cache",
          "done": "reader: process ends, cache moved into place"}
import queue  # noqa: E402


def _drain(self):
    """ImportJob._drain with a stage mark for each progress line (same body otherwise)."""
    while True:
        try:
            ev = self.events.get_nowait()
        except queue.Empty:
            return
        st = READER.get(ev.get("stage"))
        if st and STAGE[0] != st:
            enter(st)
        self.pct = ev.get("pct", self.pct)
        self.message = ev.get("msg", self.message)
        if ev.get("stage") == "error":
            self.error = ev.get("msg") or "Import failed"


runner.ImportJob._drain = _drain

# Blender side: a clock round each function finish_import calls (wrapped where finish_import looks them up)
WRAP = (
    ("blender.build", "build", "Blender: cache read + meshes + objects"),
    ("blender.import_settings", "on_import", "Blender: import settings picks"),
    ("blender.logic", "lock_all", "Blender: lock parts"),
    ("blender.logic", "apply_rules", "Blender: sorting rules"),
    ("blender.import_settings", "after_import", "Blender: welds from the file"),
    ("blender.logic", "rebuild_tree", "Blender: structure"),
    ("blender.logic", "update_bounds", "Blender: bounds"),
    ("blender.world", "apply", "Blender: surroundings"),
    ("blender.cameras", "add_camera", "Blender: camera"),
)


NAMES = {w[2] for w in WRAP}


def wrap(modname, fn_name, name):
    mm = m(modname)
    real = getattr(mm, fn_name)

    def timed(*a, **k):
        before = STAGE[0]
        enter(name)
        try:
            return real(*a, **k)
        finally:
            enter(before if before in NAMES else "Blender: rest of finish_import")
    setattr(mm, fn_name, timed)


for spec in WRAP:
    wrap(*spec)

bpy.ops.wm.read_homefile(app_template="fresing_render")
m("blender.workspaces").use_all(bpy.context.scene)
out = {"label": label, "step": os.path.basename(step), "step MB": round(os.path.getsize(step) / 1e6, 1),
       "quality": quality, "version": importlib.import_module(P).__version__,
       "cores": len(os.sched_getaffinity(0)), "cpu": ""}
try:
    with open("/proc/cpuinfo") as fh:
        out["cpu"] = next(l.split(":", 1)[1].strip() for l in fh if l.startswith("model name"))
except (OSError, StopIteration):
    pass
if not keep_cache:
    cache = ops_import.cache_root()
    if cache and os.path.isdir(cache):
        shutil.rmtree(cache, ignore_errors=True)
        out["cache cleared"] = True
th = threading.Thread(target=sampler, daemon=True)
th.start()
T0[0] = time.perf_counter()
enter("reader: start (Blender's Python starts the reader)")
res = bpy.ops.fresing.import_step(filepath=step, quality=quality)
close()
out["import s"] = round(now(), 2)
out["result"] = sorted(res)
if want_hover:
    hover = m("blender.hover")
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    enter("joints-ready: click boxes")
    idx = hover.box_index(sc, dg, build_now=True)
    from mathutils import Vector
    mn, mx = m("blender.logic").cached_bounds(sc)
    c = Vector(((mn + mx) / 2).tolist())
    enter("joints-ready: first ray")
    hit = hover.ray(sc, dg, c + Vector((0, -1000, 0)), Vector((0, 1, 0)))
    close()
    out["hover"] = {"boxes s": round(STAGES[-2][2] - STAGES[-2][1], 3), "ray s": round(STAGES[-1][2] - STAGES[-1][1], 4),
                    "hit": bool(hit[0]), "objects": len(idx.objs) if idx is not None else 0}
stop.set()
th.join(2)

out["parts"] = sum(1 for _ in build.iter_parts(bpy.context.scene))
out["objects"] = len(bpy.data.objects)
out["meshes"] = len(bpy.data.meshes)
out["build times"] = dict(build.LAST_TIMES)
roots = [o for o in bpy.context.scene.objects if o.get(build.PROP_ROOT)]
root = max(roots, key=lambda o: o.get(build.PROP_IMPORTED, 0.0)) if roots else None
try:
    out["reader"] = json.loads(root.get("fr_stats", "{}")) if root is not None else {}
except ValueError:
    out["reader"] = {}
# merge consecutive marks of the same name (a wrapped function called twice in a row)
merged: list = []
for name, a, b in STAGES:
    b = a if b is None else b
    if merged and merged[-1][0] == name and abs(merged[-1][2] - a) < 1e-3:
        merged[-1][2] = b
    else:
        merged.append([name, a, b])
out["stages"] = [[n, round(a, 2), round(b, 2), round(b - a, 2)] for n, a, b in merged]
mem: dict = {}
for t, st, own, helpers, count in SAMPLES:
    e = mem.setdefault(st, {"own": 0.0, "total": 0.0, "helpers": 0})
    e["own"] = max(e["own"], own)
    e["total"] = max(e["total"], own + helpers)
    e["helpers"] = max(e["helpers"], count)
out["memory"] = {k: {"own MB": round(v["own"]), "with reader MB": round(v["total"]), "programs": v["helpers"]}
                 for k, v in mem.items()}
out["peak MB"] = round(max((s[2] for s in SAMPLES), default=0))
out["peak MB with reader"] = round(max((s[2] + s[3] for s in SAMPLES), default=0))
if "--dump" in argv:                       # every object as (uid, name, parent's uid, mesh, place): two builds compared
    rows = []
    for ob in bpy.data.objects:
        rows.append([ob.get("fr_uid", ""), ob.name, ob.parent.get("fr_uid", "") if ob.parent else "",
                     ob.data.name if ob.data else "", [round(v, 6) for r in ob.matrix_world for v in r],
                     [s.material.name if s.material else "" for s in ob.material_slots]])
    rows.sort()
    with open(argv[argv.index("--dump") + 1], "w") as fh:
        json.dump(rows, fh)
with open(out_json, "a") as fh:
    fh.write(json.dumps(out) + "\n")
print("T0674", json.dumps({k: out[k] for k in ("label", "import s", "parts", "peak MB with reader")}), flush=True)
