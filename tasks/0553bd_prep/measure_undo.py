"""Prep 0553bd: the cost of the undo step a click pushes (``fresing.click_pick`` has bl_options UNDO), real Blender.

    xvfb-run -a blender <saved.blend> --python tasks/0553bd_prep/measure_undo.py

Blender as a Python module has no undo stack, so this runs in the real app (factory settings, no Fresing add-on: the
memfile step is Blender's own). Median of 7: ``ed.undo_push`` after one object's selection toggled, and after a level of
~3,700 objects was selected; then quits.
"""
import statistics
import time

import bpy


def run():
    vl = bpy.context.view_layer
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    out = {}
    for name, n in (("one", 1), ("level", 3700)):
        ts = []
        for i in range(7):
            for o in obs[i * 10: i * 10 + n]:
                o.select_set(not o.select_get())
            vl.update()
            t = time.perf_counter()
            bpy.ops.ed.undo_push(message="click")
            ts.append((time.perf_counter() - t) * 1000)
        out[name] = round(statistics.median(ts), 1)
    print("UNDO_PUSH_MS", len(bpy.context.scene.objects), out, flush=True)
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(run, first_interval=2.0)
