"""Prep 0553bd: ``pick.click``'s own work at levels part / 1 / top with the prototype's kept member lists and selection
by difference (run on the prep branch and on main to compare). Blender as a module; median / max ms of 10 parts.

    ~/venv/bin/python tasks/0553bd_prep/measure_click.py <saved.blend>
"""
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import bpy  # noqa: E402
import fresing_render  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
from fresing_render.blender import build, logic, pick, prefs  # noqa: E402
if prefs.get() is None:
    bpy.context.preferences.addons.new().module = prefs.ADDON_ID
ctx = bpy.context
ctx.view_layer.update()
tree = logic.cached_tree(ctx.scene)
parts = [o for o in ctx.scene.objects if o.get(build.PROP_KIND) == "part"]
parts.sort(key=lambda o: -len(logic.chain_of(o, tree)))
sample = parts[:5] + parts[len(parts) // 2: len(parts) // 2 + 5]
for ident in ("PART", "L1", "TOP"):
    try:
        prefs.get().pick_level = ident
    except AttributeError:
        ctx.scene.fresing.pick_mode = "PART" if ident == "PART" else "SUBASSEMBLY"
        if ident == "TOP":
            continue
    ts, sel = [], []
    for k, p in enumerate(sample + sample):           # the second round: member lists kept
        times = {}
        t = time.perf_counter()
        pick.click(ctx, p, 10 * k, 10 * k, times=times)
        ts.append((time.perf_counter() - t) * 1000)
        sel.append(times.get("selected", 0))
        ctx.view_layer.update()
    half = len(sample)
    print(ident, "first round", round(statistics.median(ts[:half]), 1), round(max(ts[:half]), 1),
          "| kept", round(statistics.median(ts[half:]), 1), round(max(ts[half:]), 1), "| selected max", max(sel),
          flush=True)
