"""Prep 0553c: what Alt+click "Pick from list" costs – Blender as a Python module (no window), the prototype on the
branch ``prep/0553c-pick-from-list`` (``blender/pick_list.py``).

    ~/venv/bin/python tasks/0553c_prep/measure_list.py <model.step | saved.blend> <out.json> [draft|normal]

For deep parts of the model (the deepest chains, 8 of them), a ray from 3 m outside the part's centre through it
(from +x, +y and from above): the opening (``ray`` = every part on the ray front to back through the hover box index;
``rows`` = the chain, the owners of the parts behind), then a hover on each row (``members`` = the row's parts from the
cached part tree, ``show`` = 0476a's ``part_show.show`` making its arrays – the graphics-card batches come at the first
draw and are not in it), and a pick of level 1 and of the first part behind. For comparison the study's "N below"
counts (``Tree.descendants`` per chain node, as the study's prototype) and ONE count of every node's parts per tree.
"""
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

SRC, OUT = sys.argv[1], sys.argv[2]
QUALITY = sys.argv[3] if len(sys.argv) > 3 else "draft"
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import build, hover, logic, pick_list, workspaces  # noqa: E402

if os.environ.get("MEASURE_NO_KEEP"):            # "before": the box index dropped at every update, as on main
    hover.selection_only = lambda _dg: False

t0 = time.perf_counter()
if SRC.endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=SRC)
else:
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    print(bpy.ops.fresing.import_step(filepath=SRC, quality=QUALITY), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
scene = bpy.context.scene
ctx = bpy.context
ctx.view_layer.update()
out = {"source": os.path.basename(SRC), "objects": len(scene.objects), "load_s": round(time.perf_counter() - t0, 1)}
print(out, flush=True)


def ms(t):
    return round((time.perf_counter() - t) * 1000, 2)


def med(xs):
    xs = [x for x in xs if x is not None]
    return (round(statistics.median(xs), 2), round(max(xs), 2)) if xs else None


logic.drop_tree_cache()
t = time.perf_counter()
tree = logic.cached_tree(scene)
out["tree_ms"] = ms(t)
dg = ctx.evaluated_depsgraph_get()
t = time.perf_counter()
hover.box_index(scene, dg, build_now=True)
out["box_index_ms"] = ms(t)

# one count per tree: the parts under every node (leaves), one post-order pass
t = time.perf_counter()
below = {}
roots = [o for o in scene.objects if build.logical_parent(o) is None]
stack = [(r, False) for r in roots]
while stack:
    node, done = stack.pop()
    kids = tree.kids.get(node.name, ())
    if done:
        below[node.name] = sum(below.get(k.name, 0) or 1 for k in kids) if kids else 0
        continue
    stack.append((node, True))
    stack.extend((k, False) for k in kids)
out["count_once_per_tree_ms"] = ms(t)

parts = [o for o in scene.objects if o.type == "MESH" and o.get(build.PROP_KIND) == "part" and o.visible_get()]
parts.sort(key=lambda o: -len(logic.chain_of(o, tree)))
picked = []
seen = set()
for p in parts:
    top = logic.chain_of(p, tree)[1].name if len(logic.chain_of(p, tree)) > 1 else ""
    if top in seen:
        continue
    seen.add(top)
    picked.append(p)
    if len(picked) >= 8:
        break
if len(picked) < 8:
    picked += [p for p in parts[:200:25] if p not in picked][:8 - len(picked)]

rows_out = []
opens, hovers, picks, nbelow = [], {}, {"level1": [], "behind": []}, []
for p in picked:
    c = p.matrix_world @ (sum((Vector(v) for v in p.bound_box), Vector()) / 8)
    for d in (Vector((-1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, -1))):
        o = c - d * 3.0
        times = {}
        t = time.perf_counter()
        got = pick_list.gather(ctx, o, d, times)
        total = ms(t)
        if got is None:
            continue
        front, chain, behind, rows = got
        opens.append((total, times["ray_ms"], times["rows_ms"], len(behind), times["depsgraph_ms"],
                      times["index_built"]))
        pick_list._S.update(on=True, rows=rows, chain=[n.name for n in chain], behind=[b.name for b in behind],
                            part=front.name)
        # the study's per-opening counts
        t = time.perf_counter()
        _ = {n.name: len(tree.descendants(n)) for n in chain[:-1]}
        nbelow.append(ms(t))
        rec = {"part": p.name, "front": front.name, "depth": len(chain), "behind": len(behind), "open_ms": total,
               "ray_ms": round(times["ray_ms"], 2), "rows_ms": round(times["rows_ms"], 2), "hover": []}
        for i, r in enumerate(rows):
            if not r.pickable:
                continue
            h = pick_list.show_row(i)
            key = ("top" if r.kind == "level" and r.depth == 0 else
                   "part" if r.kind == "level" and r.depth == len(chain) - 1 else
                   f"L{r.depth}" if r.kind == "level" else "behind")
            hovers.setdefault(key, []).append((h.get("members_ms", 0) + h["show_ms"], h["parts"]))
            rec["hover"].append((key, round(h.get("members_ms", 0), 2), round(h["show_ms"], 2), h["parts"]))
        lvl1 = next(i for i, r in enumerate(rows) if r.kind == "level" and r.depth == min(1, len(chain) - 1))
        t = time.perf_counter()
        n1 = pick_list.pick_row(ctx, lvl1)
        picks["level1"].append((ms(t), n1))
        beh = next((i for i, r in enumerate(rows) if r.kind == "behind"), None)
        if beh is not None:
            t = time.perf_counter()
            pick_list.pick_row(ctx, beh)
            picks["behind"].append((ms(t), 1))
        pick_list.close()
        rows_out.append(rec)

out["opens"] = len(opens)
out["open_ms"] = med([x[0] for x in opens])
out["ray_ms"] = med([x[1] for x in opens])
out["rows_ms"] = med([x[2] for x in opens])
out["behind_found"] = med([x[3] for x in opens])
out["depsgraph_ms"] = med([x[4] for x in opens])
out["index_rebuilt"] = sum(x[5] for x in opens)
out["study_n_below_per_open_ms"] = med(nbelow)
out["hover_ms"] = {k: {"ms": med([x[0] for x in v]), "parts": med([x[1] for x in v])} for k, v in hovers.items()}
out["pick_ms"] = {k: {"ms": med([x[0] for x in v]), "selected": med([x[1] for x in v])} for k, v in picks.items()}
out["rows"] = rows_out
with open(OUT, "w") as f:
    json.dump(out, f, indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
