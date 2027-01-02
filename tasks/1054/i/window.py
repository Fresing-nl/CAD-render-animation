"""Diagnostic only. Run in a new factory window with the extension enabled, --python window.py -- /tmp/output.json.
Set FRESING_PCCHECK_STRESS_SMALL=1 for the two streets. Measures a forced backup separately after the view returns.
"""
import importlib
import os
import runpy
import sys
import tempfile
import time
from pathlib import Path

import bpy

root = Path(__file__).resolve().parents[3]
package = next(k.rsplit(".", 2)[0] for k in sys.modules if k.endswith("fresing_render.blender.make_place"))
stress = importlib.import_module(package + ".pccheck.stress")
clock, memory = time.perf_counter, stress.current_memory_mb
records = []


def measure(label, function, *args, **kw):
    before, start = memory(), clock()
    try:
        return function(*args, **kw)
    finally:
        rows = [label, round(clock() - start, 4), round(before, 1), round(memory(), 1)]
        print(rows, flush=True)
        records.append(rows)


def wrap(module, name):
    function = getattr(module, name)
    setattr(module, name, lambda *a, **kw: measure(name, function, *a, **kw))


def mod(name):
    return importlib.import_module(package + ".blender." + name)


mp = mod("make_place")
for module, name in [(mp, "_switch"), (mp, "_stamp"), (mp.place_changes, "bounds"), (mod("place_far"), "put"),
                     (mod("ops_panels"), "undo_step"), (mod("maker_terrain"), "take_the_floor")]:
    wrap(module, name)

# Boundaries in _after are yielded before any other timer can run.
after = mp._after


def stages(scene, job):
    steps = after(scene, job)
    for i in range(10):
        try:
            yield measure("after " + str(i), next, steps)
        except StopIteration:
            break


mp._after = stages
child = runpy.run_path(str(root / "fresing_render/pccheck/town_child.py"))
globals_used = child["tick"].__globals__
finish = child["finish"]


def report(result):
    if not result.get("error"):
        scene = bpy.context.scene
        deps = bpy.context.evaluated_depsgraph_get()
        index = measure("first pick boxes", mod("hover").box_index, scene, deps, build_now=True)
        result["has_index"] = index is not None
        measure("part tree", mod("logic").cached_tree, scene)
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "Town.blend")
            measure("backup", mod("backups").write_copy, target)
            result["file_mb"] = round(os.stat(target).st_size / 1e6, 2)
        result["timings"] = records
    finish(result)


globals_used["finish"] = report
