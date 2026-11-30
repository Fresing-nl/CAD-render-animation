"""0430 point 1 (0414 point 1): what the Web 3D panel costs after a click, a selection change and a frame change on the
small demo (870 parts). Draws the panel's body with a do-nothing layout (all folds open) and times it, and times the two
estimates alone.

    PYTHONPATH=. ~/venv/bin/python tasks/0430/p1_clicks.py <demo folder made by tests/demo_made.py>
"""
import glob
import os
import sys
import time

import bpy
import addon_utils

import fresing_render
from fresing_render.blender import build, ui, ui_web3d, web3d


class _Any:
    """A layout that takes every call."""
    def __getattr__(self, name):
        if name == "panel":
            return lambda *a, **k: (_Any(), _Any())
        return lambda *a, **k: _Any()

    def __setattr__(self, name, value):
        pass


folder = sys.argv[1]
blend = sorted(glob.glob(os.path.join(folder, "**", "*.blend"), recursive=True), key=os.path.getsize)[-1]
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
w = web3d.settings(sc)
w.light = os.environ.get("P1_LIGHT", "SOFT")
ui._OPEN_FOLDS = True
parts = list(build.iter_parts(sc))
print(f"[p1] {os.path.basename(blend)}: scene {sc.name}, {len(parts)} parts, light {w.light}")


def draw():
    ui_web3d.FRESING_PT_web3d.draw(type("P", (), {"layout": _Any()})(), bpy.context)


def timed(f):
    t0 = time.perf_counter()
    f()
    return (time.perf_counter() - t0) * 1000


draw()
print(f"[p1] marine estimate: {web3d.marine_estimate(sc) and web3d.marine_estimate(sc)['NORMAL']}")
for what, f in (("panel", draw), ("marine", lambda: web3d.marine_estimate(sc)),
                ("light", lambda: web3d.light_estimate(sc))):
    times = []
    for k in range(10):
        parts[k % len(parts)].select_set(k % 2 == 0)
        bpy.context.view_layer.update()
        times.append(timed(f))
    ft = []
    for fr in range(2, 10):
        sc.frame_set(fr + (0 if what == "panel" else 20 if what == "marine" else 40))
        ft.append(timed(f))
    same = timed(f)
    med = lambda t: sorted(t)[len(t) // 2]
    print(f"[p1] {what}: after a selection change median {med(times):.1f} ms (max {max(times):.1f}), "
          f"after a frame change median {med(ft):.1f} ms (max {max(ft):.1f}), unchanged {same:.2f} ms")

if os.environ.get("P1_PROFILE"):
    import cProfile
    import pstats
    pr = cProfile.Profile()
    for k in range(5):
        if os.environ.get("P1_PROFILE") == "frame":
            sc.frame_set(60 + k)
        else:
            parts[k].select_set(k % 2 == 1)
            bpy.context.view_layer.update()
        pr.enable()
        draw()
        pr.disable()
    pstats.Stats(pr).sort_stats("cumulative").print_stats(25)
