"""PYTHONPATH=. ~/venv/bin/python tasks/1050/b/compare.py OUT
After bench.py OUT town 0, town 10000 and away 10000. Alternate the order on a busy machine.
"""
import statistics
import sys
import time
from pathlib import Path

import bpy
import addon_utils

import fresing_render


def measure(folder, case):
    # Start each open with the same project in memory.
    bpy.ops.wm.open_mainfile(filepath=str(folder / "machine.blend"))
    start = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=str(folder / f"{case}.blend"))
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    opened = time.perf_counter()-start
    if case == "away10000":
        return (opened,)
    start = time.perf_counter()
    for i in range(1, 26):
        scene.frame_set(i)
    play = 1000*(time.perf_counter()-start)/25
    scene.frame_set(1)
    scene.render.filepath = str(folder / f"compare-{case}.jpg")
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return opened, play, time.perf_counter()-start


def compare(folder):
    cases = ["town0", "away10000", "town10000"]
    results = {case: [] for case in cases}
    for order in (cases, cases[::-1], cases):
        for case in order:
            row = measure(folder, case)
            print("MEASURE", case, *row, flush=True)
            results[case].append(row)
    for case, rows in results.items():
        print("MEDIAN", case, *map(statistics.median, zip(*rows)), flush=True)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    compare(Path(sys.argv[1]).resolve())
    fresing_render.unregister()
