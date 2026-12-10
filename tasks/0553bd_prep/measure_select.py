"""Prep 0553bd: where a big level's click time goes, Blender as a Python module (no window).

    ~/venv/bin/python tasks/0553bd_prep/measure_select.py <model.step | saved.blend> <out.json> [draft|normal]

A STEP is imported as the PC check does and saved next to the output (``<out>.blend``) for a second run. Measured for
the nodes of levels 1 / 2 / 3 and top of the model's deepest chains (median / max ms of 5 nodes each):

* ``walk`` – ``Tree.descendants`` (what ``pick.members`` does today) against ``members`` from a member list kept per
  node (one pass over the tree, built once – its cost is ``index_ms``);
* ``select`` – ``select_set(True)`` object by object (0553a's path), ``deselect`` – the earlier selection off, object by
  object, against ``bpy.ops.object.select_all(action='DESELECT')``;
* ``update`` – the depsgraph update the next redraw pays after the selection changed, with the app's
  ``depsgraph_update_post`` handlers and with them taken off for the measurement (Blender's own part);
* ``one`` – the same update when only ONE object's selection changes (the floor of any click).
"""
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

SRC, OUT = sys.argv[1], sys.argv[2]
QUALITY = sys.argv[3] if len(sys.argv) > 3 else "draft"
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import build, logic, pick, workspaces  # noqa: E402

t0 = time.perf_counter()
if SRC.endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=SRC)
else:
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    print(bpy.ops.fresing.import_step(filepath=SRC, quality=QUALITY), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
scene = bpy.context.scene
vl = bpy.context.view_layer
vl.update()
out = {"source": os.path.basename(SRC), "objects": len(scene.objects), "load_s": round(time.perf_counter() - t0, 1)}
print(out, flush=True)


def ms(t):
    return round((time.perf_counter() - t) * 1000, 2)


logic.drop_tree_cache()
t = time.perf_counter()
tree = logic.cached_tree(scene)
out["tree_ms"] = ms(t)

# the member list per node: one post-order pass over the tree (what 0553d keeps beside the cached tree)
t = time.perf_counter()
roots = [o for o in scene.objects if build.logical_parent(o) is None]
index: dict = {}
order = []
stack = list(roots)
while stack:
    n = stack.pop()
    order.append(n)
    stack.extend(tree.children(n))
for n in reversed(order):                      # children before their parent
    lst = [n]
    for c in tree.children(n):
        lst.extend(index[c.name])
    index[n.name] = lst
out["index_ms"] = ms(t)
out["index_entries"] = sum(len(v) for v in index.values())

parts = [o for o in scene.objects if o.get(build.PROP_KIND) == "part"]
parts.sort(key=lambda o: -len(logic.chain_of(o, tree)))
picked = {}
for p in parts:
    ch = logic.chain_of(p, tree)
    for lvl in ("top", 1, 2, 3):
        if lvl != "top" and lvl >= len(ch) - 1:
            continue
        node = logic.node_at(p, lvl, tree)
        lst = picked.setdefault(str(lvl), [])
        if node not in lst and len(lst) < 5:
            lst.append(node)

hand = list(bpy.app.handlers.depsgraph_update_post)


def update(app_handlers: bool) -> float:
    if not app_handlers:
        bpy.app.handlers.depsgraph_update_post.clear()
    t = time.perf_counter()
    vl.update()
    r = ms(t)
    if not app_handlers:
        bpy.app.handlers.depsgraph_update_post.extend(hand)
    return r


rows = {}
for lvl, nodes in picked.items():
    r = {k: [] for k in ("n", "walk", "members", "select", "deselect_loop", "deselect_op", "update_app",
                         "update_blender", "one_app", "one_blender")}
    for node in nodes:
        t = time.perf_counter()
        objs = pick.members(node, tree)
        r["walk"].append(ms(t))
        t = time.perf_counter()
        objs2 = index[node.name]
        r["members"].append(ms(t))
        assert len(objs) == len(objs2)
        r["n"].append(len(objs))
        bpy.ops.object.select_all(action="DESELECT")
        update(True)
        t = time.perf_counter()
        for o in objs2:
            if o.hide_select or not o.visible_get():
                continue
            o.select_set(True)
        r["select"].append(ms(t))
        for key in ("update_app", "update_blender"):
            r[key].append(update(key == "update_app"))
            for o in objs2[:1]:                # change it again so the next update has work
                o.select_set(False)
                o.select_set(True)
        t = time.perf_counter()
        for o in bpy.context.selected_objects:
            o.select_set(False)
        r["deselect_loop"].append(ms(t))
        update(True)
        for o in objs2:
            o.select_set(True)
        update(True)
        t = time.perf_counter()
        bpy.ops.object.select_all(action="DESELECT")
        r["deselect_op"].append(ms(t))
        update(True)
        for key in ("one_app", "one_blender"):
            objs2[-1].select_set(not objs2[-1].select_get())
            r[key].append(update(key == "one_app"))
    rows[lvl] = {k: (round(statistics.median(v), 2), max(v)) for k, v in r.items() if v}
    print(lvl, rows[lvl], flush=True)
out["levels"] = rows
with open(OUT, "w") as f:
    json.dump(out, f, indent=1)
print(json.dumps(out, indent=1))
