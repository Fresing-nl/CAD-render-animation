"""Recheck cost.py's saved projects, reversing the order on the second pass. Run paired.py WORK."""
from pathlib import Path
import statistics
import sys
import time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import fresing_render
from fresing_render.blender import build

work = Path(sys.argv[1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
samples = {"without": [], "with": []}
for label in ("without", "with", "with", "without"):
    bpy.ops.wm.open_mainfile(filepath=str(work/(label+".blend")))
    sc = bpy.context.scene
    assert len(list(build.iter_parts(sc))) == 11228
    assert any(o.get("fr_life") == "display" for o in sc.objects) == (label == "with")
    for start in (1, 35, 83):
        sc.frame_set(start)
        before = time.perf_counter()
        for f in range(start+1, start+17):
            sc.frame_set(f)
        step = 1000*(time.perf_counter()-before)/16
        before = time.perf_counter()
        bpy.ops.render.render()
        still = time.perf_counter()-before
        print("sample", label, f, step, still, flush=True)
        if start != 1:
            samples[label].append((step, still))
for label, pairs in samples.items():
    print(label, "median ms/frame, s/still", *map(statistics.median, zip(*pairs)))
