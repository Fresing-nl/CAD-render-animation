"""Task 0480: what the exploded-views window costs on big models (Blender as a Python module, no window).

    ~/venv/bin/python tasks/0480/measure.py <model.step | project.blend> [--label Heavy] [--json out.json]

A STEP is imported at Draft and kept as <model>.blend next to it (the next run opens that). Then, with the prototype
(``xviews.py``):

* the maps of one operation (uid -> object, one parent -> children pass);
* **Explode** of the whole model (by assembly level: its sub-assemblies apart, the parts of each apart inside it) and of
  one sub-assembly of a few hundred parts (along the stack): the plan, placing the pieces, and Blender's update after it
  (``view_layer.update``: the work Blender does for the moved pieces and everything they carry);
* **one drag step** (``move_piece`` + Blender's update) for a part and for a sub-assembly that carries ~300 parts,
  30 steps each, the median;
* **the slider** 0 -> 50 -> 100 % on the whole-model view;
* today's ``states.explode`` on the same sub-assembly (it builds the whole part tree first).

Drawing is not measured (no window here: the same as every Blender-as-module number of 0468); the drag numbers are the
Python + depsgraph part of a step.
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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fresing_render  # noqa: E402
import xviews  # noqa: E402

args = [a for a in sys.argv[1:]]
path = args[0]
label = args[args.index("--label") + 1] if "--label" in args else os.path.basename(path)
out_json = args[args.index("--json") + 1] if "--json" in args else None
RES = {"label": label}


def t():
    return time.perf_counter()


addon_utils.enable("cycles", default_set=True)
fresing_render.register()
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
xviews.register("fresing_render")
sc = bpy.context.scene
build = sys.modules["fresing_render.blender.build"]
logic = sys.modules["fresing_render.blender.logic"]
states = sys.modules["fresing_render.blender.states"]
parts = [o for o in sc.objects if o.get(build.PROP_KIND) == "part"]
RES["parts"] = len(parts)
RES["objects"] = len(sc.objects)
bpy.context.view_layer.update()

t0 = t()
model = xviews.Model(sc)
RES["maps_s"] = round(t() - t0, 3)
kids_n = {}


def count(ob):
    """Parts under ob (one walk with the maps)."""
    n, stack = 0, [ob]
    while stack:
        o = stack.pop()
        if o.get(build.PROP_KIND) == "part":
            n += 1
        stack.extend(model.kids(o))
    return n


roots = build.model_roots(sc)
top = logic.top_level(roots[0])
subs = [o for o in model.by_uid.values() if o.get(build.PROP_KIND) == "assembly" and o is not top]
best = min(subs, key=lambda o: abs(count(o) - 300)) if subs else top
RES["sub"] = {"name": best.get(build.PROP_NAME), "parts": count(best), "children": len(model.kids(best))}
RES["top_children"] = len(model.kids(top))


def new_view(name, **kw):
    v = sc.fr_xv.views.add()
    v.name = name
    sc.fr_xv.quiet = True
    for k, val in kw.items():
        setattr(v, k, val)
    sc.fr_xv.index = len(sc.fr_xv.views) - 1
    sc.fr_xv.quiet = False
    return v


def explode_numbers(key, **kw):
    new_view(key, **kw)
    xviews.forget()
    t0 = t()
    n = xviews.explode(sc)
    t1 = t()
    bpy.context.view_layer.update()
    t2 = t()
    st = xviews.STATS
    RES[key] = {"pieces": n, "explode_s": round(t1 - t0, 3), "plan_s": round(st.get("plan_s", 0), 3),
                "maps_s": round(st.get("maps_s", 0), 3), "blender_update_s": round(t2 - t1, 3)}


explode_numbers("explode_whole_by_level", kind="LEVELS", spread=0.8)
whole_view = sc.fr_xv.index
for pc in (0.0, 50.0, 100.0):
    t0 = t()
    sc.fr_xv.position = pc
    t1 = t()
    bpy.context.view_layer.update()
    RES[f"slider_{int(pc)}"] = {"set_s": round(t1 - t0, 3), "blender_update_s": round(t() - t1, 3)}
xviews.reset(sc)
bpy.context.view_layer.update()
explode_numbers("explode_sub_stack", target=best.get(build.PROP_UID), kind="STACK", spread=1.0)


def drag(uid, key, n=30):
    ob = model.by_uid[uid]
    ent = (xviews._PLAN.get("plan") or {}).get(ob, (Vector(), ""))[0]
    way = xviews.way_of(ob)[1] or Vector((0, 0, 1))
    steps, ups = [], []
    for i in range(n):
        t0 = t()
        xviews.move_piece(sc, uid, ent + way * (0.002 * (i + 1)), store=False)   # as the drag: the row on release
        t1 = t()
        bpy.context.view_layer.update()
        t2 = t()
        steps.append(t2 - t0)
        ups.append(t2 - t1)
    t0 = t()
    xviews.move_piece(sc, uid, ent + way * (0.002 * n), store=True)             # the release: the row written once
    bpy.context.view_layer.update()
    rel = t() - t0
    RES[key] = {"name": ob.get(build.PROP_NAME), "carries_parts": count(ob), "release_ms": round(1000 * rel, 2),
                "step_ms_median": round(1000 * statistics.median(steps), 2),
                "step_ms_max": round(1000 * max(steps), 2),
                "blender_update_ms_median": round(1000 * statistics.median(ups), 2)}


part_in = next((o for o in model.kids(best) if o.get(build.PROP_KIND) == "part"), None)
if part_in is None:
    stack = [best]
    while stack and part_in is None:
        o = stack.pop()
        if o.get(build.PROP_KIND) == "part":
            part_in = o
        stack.extend(model.kids(o))
drag(part_in.get(build.PROP_UID), "drag_part")
drag(best.get(build.PROP_UID), "drag_subassembly")
# a sub-assembly that carries ~1/3 of the model (the biggest child of the top)
big = max(model.kids(top), key=count)
drag(big.get(build.PROP_UID), "drag_biggest_top_child", n=10)
xviews.reset(sc)
bpy.context.view_layer.update()

# Blender's floor: any scene update (an empty outside the model moved), as 0326 measured it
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

# today's Explode on the same sub-assembly (whole part tree + world bounds per piece)
t0 = t()
n = states.explode(sc, best, 0.5, "RADIAL", "CHILDREN")
t1 = t()
bpy.context.view_layer.update()
RES["today_explode_sub"] = {"pieces": n, "s": round(t1 - t0, 3), "blender_update_s": round(t() - t1, 3)}
t0 = t()
logic.Tree(sc)
RES["today_part_tree_s"] = round(t() - t0, 3)
# bytes: a view with a row for every piece of the whole-model explosion
v = sc.fr_xv.views[whole_view]
RES["json_bytes_per_row"] = round(len(json.dumps([{"uid": o.get(build.PROP_UID), "o": [0.123456, 0.0, 1.5]}
                                                  for o in list(model.by_uid.values())[:1000]])) / 1000, 1)

print("MEASURE", json.dumps(RES, indent=1))
if out_json:
    with open(out_json, "w") as fh:
        json.dump(RES, fh, indent=1)
