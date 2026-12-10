"""Prep 0553bd: what Blender's update after a selection change depends on (the "selection floor").

    ~/venv/bin/python tasks/0553bd_prep/measure_floor.py <saved.blend from measure_select.py>

Median of 7 each: one object's selection toggled; only the active object changed; select_set to the value it has (no
change); the same after half of the parts are hidden by the app's way (``hide_viewport``, "disabled in viewports").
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
from fresing_render.blender import build  # noqa: E402
vl = bpy.context.view_layer
vl.update()
parts = [o for o in bpy.context.scene.objects if o.get(build.PROP_KIND) == "part"]


def med(fn, n=7):
    out = []
    for i in range(n):
        fn(i)
        t = time.perf_counter()
        vl.update()
        out.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(out), 1)


def toggle(i):
    parts[i].select_set(not parts[i].select_get())


def active(i):
    vl.objects.active = parts[100 + i]


def same(i):
    parts[5].select_set(parts[5].select_get())


def nothing(i):
    pass


print("objects", len(bpy.context.scene.objects))
print("toggle one", med(toggle), "active only", med(active), "same value", med(same), "nothing", med(nothing))
for o in parts[: len(parts) // 2]:
    o.hide_viewport = True
vl.update()
parts = parts[len(parts) // 2:]
print("half hidden: toggle one", med(toggle), "active only", med(active))
