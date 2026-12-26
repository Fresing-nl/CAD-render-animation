"""Task 0480c: what the Exploded views window costs on big models (Blender as a Python module, no window).

    ~/venv/bin/python tasks/0480c/measure.py <model.step | project.blend> [--label Stress] [--json out.json]

A STEP is imported at Draft and kept as <model>.blend next to it (the next run opens that). Then, with the app's own
``blender/xviews.py``:

* **Explode** of the whole model (the guessed kind) and of one sub-assembly of about 300 parts: the plan, placing the
  pieces, and Blender's update after it (``view_layer.update``);
* **one drag step** as ``fresing.xv_drag`` does it (``move_piece`` without writing the row, then Blender's update) for a
  part and for a sub-assembly that carries ~300 parts, 30 steps, the median; **the release** (the row written once);
  on a model above ``xviews.BIG`` the drag moves only the drawn stand-in: then a step is the matrix worked out alone;
* **the slider** 50 % and 100 % on the whole-model view (on a big model the stand-in first, the pieces after it stood
  still: ``show`` is what follows);
* **Delete** of the view (every piece back);
* Blender's floor: any scene update (an empty outside the model moved).

Drawing is not measured (no window: the same as every Blender-as-module number of 0468).
"""
import json
import os
import statistics
import sys
import time

import bpy  # noqa: I001
import addon_utils
from mathutils import Vector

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
from fresing_render.blender import build, logic, xviews  # noqa: E402

blend = os.path.splitext(path)[0] + ".blend"
if path.endswith(".blend") or os.path.exists(blend):
    t0 = t()
    bpy.ops.wm.open_mainfile(filepath=blend if not path.endswith(".blend") else path)
    RES["open_s"] = round(t() - t0, 1)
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
RES["big"] = xviews.big(sc)
bpy.context.view_layer.update()

t0 = t()
mdl = xviews.model(sc)
RES["maps_s"] = round(t() - t0, 3)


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
RES["sub"] = {"name": best.get(build.PROP_NAME), "parts": count(best), "children": len(mdl.kids(best))}


def new_view(name, target=""):
    v = sc.fresing.exploded_views.add()
    v.name = name
    v.target = target
    v.kind = xviews.guess_kind(sc, target)
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    return v


def explode_numbers(key, target=""):
    v = new_view(key, target)
    xviews.forget()
    t0 = t()
    n = xviews.explode(sc, v)
    t1 = t()
    bpy.context.view_layer.update()
    t2 = t()
    st = xviews.STATS
    RES[key] = {"kind": v.kind, "pieces": n, "explode_s": round(t1 - t0, 3), "plan_s": round(st.get("plan_s", 0), 3),
                "maps_s": round(st.get("maps_s", 0), 3), "blender_update_s": round(t2 - t1, 3)}
    return v


whole = explode_numbers("explode_whole")
for pc in (50.0, 100.0):
    t0 = t()
    xviews.show(sc, pc / 100.0)
    t1 = t()
    bpy.context.view_layer.update()
    RES[f"slider_{int(pc)}"] = {"show_s": round(t1 - t0, 3), "blender_update_s": round(t() - t1, 3)}


def drag(ob, key, n=30):
    uid = xviews.uid_of(ob)
    ent = Vector(xviews.plan(sc).get(uid, (Vector(), ""))[0])
    way = xviews.way_of(ob)[1] or Vector((0, 0, 1))
    big = xviews.big(sc)
    steps, ups = [], []
    for i in range(n):
        off = ent + way * (0.002 * (i + 1))
        t0 = t()
        if not big:                                    # as the operator: the stand-in alone on a big model
            xviews.move_piece(sc, uid, off, store=False)
        xviews.world_at(ob, off, 1.0)
        t1 = t()
        if not big:
            bpy.context.view_layer.update()
        t2 = t()
        steps.append(t2 - t0)
        ups.append(t2 - t1)
    t0 = t()
    xviews.move_piece(sc, uid, ent + way * (0.002 * n), store=True)
    bpy.context.view_layer.update()
    rel = t() - t0
    RES[key] = {"name": ob.get(build.PROP_NAME), "carries_parts": count(ob), "release_ms": round(1000 * rel, 2),
                "step_ms_median": round(1000 * statistics.median(steps), 2),
                "step_ms_max": round(1000 * max(steps), 2),
                "blender_update_ms_median": round(1000 * statistics.median(ups), 2)}


planned = [mdl.by_uid[u] for u in (xviews.plan(sc) or {}) if u in mdl.by_uid]
parts_p = [o for o in planned if o.get(build.PROP_KIND) == "part"]
subs_p = [o for o in planned if o.get(build.PROP_KIND) == "assembly"]
if parts_p:
    drag(parts_p[0], "drag_part")
if subs_p:
    drag(max(subs_p, key=count), "drag_subassembly")
sub = explode_numbers("explode_sub", best.get(build.PROP_UID))
t0 = t()
while sc.fresing.exploded_views:
    sc.fresing.exploded_views.remove(0)
xviews.forget()
xviews.show(sc, 1.0)
bpy.context.view_layer.update()
RES["delete_views_s"] = round(t() - t0, 3)
RES["touched_after_delete"] = len(xviews._S["touched"])

emp = bpy.data.objects.new("xv floor probe", None)
sc.collection.objects.link(emp)
bpy.context.view_layer.update()
ups = []
for i in range(20):
    emp.location.x = 0.001 * i
    t0 = t()
    bpy.context.view_layer.update()
    ups.append(t() - t0)
RES["floor_update_ms_median"] = round(1000 * statistics.median(ups), 2)
bpy.data.objects.remove(emp)

print("MEASURE", json.dumps(RES, indent=1))
if out_json:
    with open(out_json, "w") as fh:
        json.dump(RES, fh, indent=1)
