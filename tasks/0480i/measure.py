"""Task 0480i: what the realistic take-apart costs on big models (Blender as a Python module, no window).

    ~/venv/bin/python tasks/0480i/measure.py <model.step | project.blend> [--label Stress] [--targets "A;B"]
                                             [--sizes 100,300,1000] [--skip "A;B"] [--whole] [--helpers N]
                                             [--json out.json]

A STEP is imported at Draft and kept as <model>.blend next to it (the next run opens that). Then, with the app's own
``blender/freeways.py`` (as Explode does it in the background: worked out at once, helpers when worth them):

* for each target – named with ``--targets`` (``fr_name``s, ``;`` between them), else the sub-assemblies whose part
  count is nearest each of ``--sizes`` (never one inside a sub-assembly named in ``--skip``) – a view of kind
  Realistic take-apart and Explode: the time (reading the meshes, the ray tests), the pieces, how many leave, how
  many stay, the rounds, the helpers that worked, the ray tests, the triangles, and this process's memory (now and
  its peak) before and after;
* ``--whole``: the same for the whole model.

Nothing of a model is written into the repository: the numbers only.
"""
import json
import os
import resource
import sys
import time

import bpy  # noqa: I001
import addon_utils

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402

args = sys.argv[1:]
path = args[0]


def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default


label = opt("--label", os.path.basename(path))
out_json = opt("--json")
if opt("--helpers") is not None:
    os.environ["FRESING_FREEWAYS_HELPERS"] = opt("--helpers")
RES = {"label": label, "targets": []}


def rss_mb() -> float:
    with open("/proc/self/statm") as f:
        return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e6


def peak_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e3


addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import build, freeways, xviews  # noqa: E402

blend = os.path.splitext(path)[0] + ".blend"
if path.endswith(".blend") or os.path.exists(blend):
    t0 = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=blend if not path.endswith(".blend") else path)
    RES["open_s"] = round(time.perf_counter() - t0, 1)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = os.path.dirname(os.path.abspath(path))
    t0 = time.perf_counter()
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    RES["import_s"] = round(time.perf_counter() - t0, 1)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
sc = bpy.context.scene
RES["parts"] = sum(1 for o in sc.objects if o.get(build.PROP_KIND) == "part")
RES["objects"] = len(sc.objects)
bpy.context.view_layer.update()
mdl = xviews.model(sc)


def count(ob):
    n, stack = 0, [ob]
    while stack:
        o = stack.pop()
        if o.get(build.PROP_KIND) == "part":
            n += 1
        stack.extend(mdl.kids(o))
    return n


top = mdl.whole(sc)
SKIP = set(opt("--skip", "").split(";")) - {""}


def skipped(ob):
    while ob is not None:
        if ob.get(build.PROP_NAME) in SKIP:
            return True
        ob = build.logical_parent(ob)
    return False


subs = [o for o in mdl.by_uid.values() if o.get(build.PROP_KIND) == "assembly" and o is not top and not skipped(o)]
targets = []
if opt("--targets"):
    for name in opt("--targets").split(";"):
        targets.append(next(o for o in subs if o.get(build.PROP_NAME) == name))
else:
    counted = [(o, count(o)) for o in subs]
    for size in [int(x) for x in opt("--sizes", "100,300,1000").split(",")]:
        o, _n = min(counted, key=lambda c: abs(c[1] - size))
        if o not in targets:
            targets.append(o)
if "--whole" in args:
    targets.append(None)


def take_apart(target):
    v = sc.fresing.exploded_views.add()
    v.name = "Measure"
    v.target = xviews.uid_of(target) if target is not None else ""
    v.kind = "REALISTIC"
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    freeways.forget()
    m0, p0 = rss_mb(), peak_mb()
    t0 = time.perf_counter()
    n = xviews.explode(sc, v)
    t1 = time.perf_counter()
    bpy.context.view_layer.update()
    st = dict(freeways.STATS)
    row = {"target": target.get(build.PROP_NAME) if target is not None else "(whole model)",
           "parts": count(target) if target is not None else RES["parts"], "placed": n,
           "explode_s": round(t1 - t0, 2), "read_s": round(st.get("read_s", 0), 2),
           "solve_s": round(st.get("solve_s", 0), 2), "blender_update_s": round(time.perf_counter() - t1, 2),
           "pieces": st.get("pieces"), "out": st.get("out"), "stays": st.get("stays"), "rounds": st.get("rounds"),
           "helpers": st.get("helpers"), "jobs_by_helpers": st.get("by_helpers"), "ray_tests": st.get("tests"),
           "triangles": st.get("triangles"), "rss_before_mb": round(m0), "rss_after_mb": round(rss_mb()),
           "peak_before_mb": round(p0), "peak_after_mb": round(peak_mb())}
    RES["targets"].append(row)
    print(json.dumps(row), flush=True)
    xviews.reset(sc)
    sc.fresing.exploded_views.remove(len(sc.fresing.exploded_views) - 1)
    freeways.forget()


for tg in targets:
    take_apart(tg)
if out_json:
    with open(out_json, "w") as f:
        json.dump(RES, f, indent=1)
print("RESULT", json.dumps({k: v for k, v in RES.items() if k != "targets"}))
