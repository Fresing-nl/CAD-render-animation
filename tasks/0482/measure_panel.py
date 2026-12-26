"""Task 0482: one side-panel redraw's whole-model rows, before (today's calls) and after (panel_cache), on a made-up
model of N parts (a root, 100-part sub-assemblies, shared mesh) with a part selected.

    ~/venv/bin/python tasks/0482/measure_panel.py 11000 25000 50000 100000
"""
import os
import sys
import time

import bpy
import addon_utils

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import fresing_render
from fresing_render.blender import build, logic, ops_motion, panel_cache, workspaces


def make(n):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    me = bpy.data.meshes.new("m")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    col = sc.collection
    root = bpy.data.objects.new("Ship", None)
    root[build.PROP_ROOT] = 1
    root[build.PROP_KIND] = "assembly"
    col.objects.link(root)
    asms = []
    for i in range(max(1, n // 100)):
        a = bpy.data.objects.new(f"A{i}", None)
        a[build.PROP_KIND] = "assembly"
        a.parent = root
        col.objects.link(a)
        asms.append(a)
    parts = []
    for i in range(n):
        o = bpy.data.objects.new(f"P{i}", me)
        o[build.PROP_KIND] = "part"
        o.parent = asms[i % len(asms)]
        col.objects.link(o)
        parts.append(o)
    bpy.context.view_layer.update()
    parts[5].select_set(True)
    bpy.context.view_layer.objects.active = parts[5]
    sc.fresing.pick_mode = "SUBASSEMBLY"
    return sc


def t(f, k=3):
    best = 1e9
    for _ in range(k):
        t0 = time.perf_counter()
        f()
        best = min(best, time.perf_counter() - t0)
    return best * 1000


def main(sizes):
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ctx = bpy.context
    for n in sizes:
        sc = make(n)
        logic.cached_tree(sc)
        rows = {}
        rows["9 Explodes: before"] = t(lambda: ops_motion._target_subassembly(ctx))
        rows["10 part count before"] = t(lambda: sum(1 for _ in build.iter_parts(sc)))
        rows["11 roots before"] = t(lambda: build.model_roots(sc))
        rows["11 house walk before"] = t(lambda: [o for o in sc.objects if o.get("fr_house") == "root"])
        rows["11 hidden_in_use (now)"] = t(lambda: workspaces.hidden_in_use(sc))
        rows["key (len data.objects)"] = t(lambda: panel_cache.state_key(sc))
        panel_cache.explodes_target(ctx)
        panel_cache.part_count(sc)
        rows["9 Explodes: after"] = t(lambda: panel_cache.explodes_target(ctx))
        rows["10 part count after"] = t(lambda: panel_cache.part_count(sc))
        rows["11 roots after"] = t(lambda: panel_cache.model_roots(sc))
        print(n, {k: round(v, 2) for k, v in rows.items()}, flush=True)


main([int(a) for a in sys.argv[1:]] or [11000])
