"""Task 0480f: what Build of an "Explode to view" step costs on big models (Blender as a Python module, no window).

    ~/venv/bin/python tasks/0480f/measure.py <model.step | project.blend> [--label Stress] [--json out.json]

A STEP is imported at Draft and kept as <model>.blend next to it (the next run opens that). Then two views – the whole
model (the guessed kind) and one sub-assembly of about 300 parts (as ``tasks/0480c/measure.py`` picks it) – each played
by an animation of one step 0 → 100 % over 2 s, and the same animation with a plain camera step instead (Blender's own
cost of a Build of that length, the baseline). Numbers: Build in all, the step's own share (``animation.XVIEW_STATS``),
the pieces keyed, and every object that got keys (only the view's pieces may).
"""
import json
import os
import sys
import time

import bpy  # noqa: I001
import addon_utils

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402

args = sys.argv[1:]
path = args[0]
label = args[args.index("--label") + 1] if "--label" in args else os.path.basename(path)
out_json = args[args.index("--json") + 1] if "--json" in args else None
RES = {"label": label}


def t():
    return time.perf_counter()


addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation, build, xviews  # noqa: E402

blend = os.path.splitext(path)[0] + ".blend"
if path.endswith(".blend") or os.path.exists(blend):
    bpy.ops.wm.open_mainfile(filepath=blend if not path.endswith(".blend") else path)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = os.path.dirname(os.path.abspath(path))
    t0 = t()
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    RES["import_s"] = round(t() - t0, 1)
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
subs = [o for o in mdl.by_uid.values() if o.get(build.PROP_KIND) == "assembly" and o is not top]
best = min(subs, key=lambda o: abs(count(o) - 300)) if subs else top
RES["sub"] = {"name": best.get(build.PROP_NAME), "parts": count(best)}


def new_view(name, target=""):
    v = sc.fresing.exploded_views.add()
    v.name = name
    v.target = target
    v.kind = xviews.guess_kind(sc, target)
    return v


def keyed():
    return sum(1 for o in sc.objects if o.animation_data is not None and o.animation_data.action is not None)


def build_of(kind, view=""):
    a = sc.fresing.animations.add()
    a.name = f"m {kind} {view}"
    a.tail = 0.0
    b = a.blocks.add()
    b.kind, b.start, b.duration = kind, 0.0, 2.0
    if kind == "XVIEW":
        b.xview = view
    else:
        b.camera_mode = "ORBIT"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    animation.XVIEW_STATS.clear()
    t0 = t()
    res = animation.bake(sc, a)
    s = t() - t0
    out = {"build_s": round(s, 2), "keyed_objects": keyed(), "warnings": res["warnings"][:3]}
    if kind == "XVIEW":
        out["pieces"] = animation.XVIEW_STATS.get("pieces")
        out["step_s"] = round(animation.XVIEW_STATS.get("seconds", 0.0), 3)
    t0 = t()
    animation.clear_keys(sc)
    out["clear_s"] = round(t() - t0, 2)
    return out


RES["camera_only"] = build_of("CAMERA")
for key, target in (("whole", ""), ("sub_view", xviews.uid_of(best))):
    v = new_view(f"View {key}", target)
    RES[key] = {"kind": v.kind, **build_of("XVIEW", v.name)}
print(json.dumps(RES, indent=1))
if out_json:
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(RES, fh, indent=1)
