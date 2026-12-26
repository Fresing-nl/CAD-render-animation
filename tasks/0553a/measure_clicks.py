"""Task 0553a: the click's work on a big model, Blender as a Python module (no window).

    ~/venv/bin/python tasks/0553a/measure_clicks.py <model.step> <out.json> [draft|normal] [profile]

Imports the model as the PC check does (``ctx.fresh``'s way), then for ~30 parts – the deepest chains first, then
spread over the model – aims a ray from outside the model at the part (``hover.cast``, the ray ``hover.pick`` casts
after it has turned the pointer into a ray) and clicks the front part it finds with ``pick.click`` at the start
levels part / 1 / top and again (one level deeper). Times: the ray, the click's work (chain, selection, 2 Structure
following), Blender's update after the selection changed (what the next redraw pays), and the first click after the
part tree was dropped. ``profile``: cProfile of 20 rays (hover.cast) and of one top-level click.
"""
import cProfile
import io
import json
import os
import pstats
import random
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

STEP, OUT = sys.argv[1], sys.argv[2]
QUALITY = sys.argv[3] if len(sys.argv) > 3 else "draft"
PROFILE = "profile" in sys.argv[4:]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import build, hover, logic, pick, workspaces  # noqa: E402

t0 = time.perf_counter()
bpy.ops.wm.read_homefile(use_empty=True)
workspaces.use_all(bpy.context.scene)
res = bpy.ops.fresing.import_step(filepath=STEP, quality=QUALITY)
scene = bpy.context.scene
t_import = time.perf_counter() - t0
print("import", res, f"{t_import:.1f} s", flush=True)
vl = bpy.context.view_layer
vl.update()
parts = [o for o in scene.objects if o.get(build.PROP_KIND) == "part" and o.visible_get()]
out = {"model": os.path.basename(STEP), "quality": QUALITY, "objects": len(scene.objects), "parts": len(parts),
       "import_s": round(t_import, 1)}

t0 = time.perf_counter()
logic.drop_tree_cache()
tree = logic.cached_tree(scene)
out["tree_s"] = round(time.perf_counter() - t0, 3)
t0 = time.perf_counter()
chains = {o.name: len(logic.chain_of(o, tree)) for o in parts}
out["chains_all_ms_per_part"] = round((time.perf_counter() - t0) * 1000 / max(1, len(parts)), 4)
out["chain_len_max"] = max(chains.values())
lo = Vector((min(o.matrix_world.translation.x for o in parts), min(o.matrix_world.translation.y for o in parts),
             min(o.matrix_world.translation.z for o in parts)))
hi = Vector((max(o.matrix_world.translation.x for o in parts), max(o.matrix_world.translation.y for o in parts),
             max(o.matrix_world.translation.z for o in parts)))
reach = (hi - lo).length + 50.0
rnd = random.Random(553)
deep = sorted(parts, key=lambda o: -chains[o.name])[:15]
spread = rnd.sample(parts, min(40, len(parts)))
dg = bpy.context.evaluated_depsgraph_get()
DIRS = [Vector(d).normalized() for d in ((0, 1, -0.5), (1, 0, -0.5), (0, -1, -0.5), (-1, 0, -0.5), (0.3, 0.4, -1))]


def mid(o):
    return sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8


def aim(o):
    """A ray from outside the model through the part's middle: the front part it hits (maybe another one)."""
    m = mid(o)
    for d in DIRS:
        t = time.perf_counter()
        hit = hover.cast(scene, dg, m - d * reach, d)
        ms = (time.perf_counter() - t) * 1000
        if hit[0] is not None and hit[1] >= 0:
            return hit[0], ms
    return None, ms


def level_is(lv):
    logic.pick_level = (lambda s=None, _l=lv: _l)


real_level = logic.pick_level
rows = []
targets = []
for o in deep + spread:
    p, ms = aim(o)
    if p is not None and p.name not in {t[0].name for t in targets}:
        targets.append((p, ms))
    if len(targets) >= 30:
        break
for p, ray_ms in targets:
    row = {"part": p.name, "chain": len(logic.chain_of(p)), "ray_ms": round(ray_ms, 2)}
    for lv in ("part", 1, "top"):
        level_is(lv)
        pick.forget()
        for k, tag in ((0, "first"), (1, "again")):
            if lv == "part" and k == 1:
                continue
            times = {}
            t = time.perf_counter()
            node = pick.click(bpy.context, p, 500, 400, times=times)
            click_ms = (time.perf_counter() - t) * 1000
            t = time.perf_counter()
            vl.update()
            upd_ms = (time.perf_counter() - t) * 1000
            row[f"{lv}_{tag}"] = {"ms": round(click_ms, 2), "update_ms": round(upd_ms, 1), "selected": times["selected"],
                                  "select_ms": round(times.get("select_ms", 0), 2),
                                  "list_ms": round(times.get("list_ms", 0), 2), "node": node.name}
    rows.append(row)
    print(row["part"], row["chain"], row["ray_ms"], {k: (v["ms"], v["update_ms"], v["selected"])
                                                   for k, v in row.items() if isinstance(v, dict)}, flush=True)
logic.pick_level = real_level

# the first click after the part tree was dropped (a model change, an undo)
p = targets[0][0]
level_is(1)
logic.drop_tree_cache()
pick.forget()
t = time.perf_counter()
pick.click(bpy.context, p, 500, 400)
out["cold_click_level1_ms"] = round((time.perf_counter() - t) * 1000, 1)
logic.pick_level = real_level


def med(xs):
    xs = sorted(xs)
    return round(xs[len(xs) // 2], 2) if xs else None


summary = {"ray_ms_median": med([r["ray_ms"] for r in rows]), "ray_ms_max": max(r["ray_ms"] for r in rows)}
for key in ("part_first", "1_first", "1_again", "top_first", "top_again"):
    summary[key] = {"ms_median": med([r[key]["ms"] for r in rows]), "ms_max": max(r[key]["ms"] for r in rows),
                    "update_ms_median": med([r[key]["update_ms"] for r in rows]),
                    "selected_median": med([r[key]["selected"] for r in rows])}
out["summary"] = summary
out["rows"] = rows

if PROFILE:
    pr = cProfile.Profile()
    pr.enable()
    for p, _ms in targets[:20]:
        aim(p)
    pr.disable()
    s = io.StringIO()
    pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(25)
    out["profile_rays"] = s.getvalue()
    level_is("top")
    pick.forget()
    pr = cProfile.Profile()
    pr.enable()
    pick.click(bpy.context, targets[0][0], 500, 400)
    vl.update()
    pr.disable()
    s = io.StringIO()
    pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(20)
    out["profile_top_click"] = s.getvalue()
    logic.pick_level = real_level

json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps(out["summary"], indent=1))
