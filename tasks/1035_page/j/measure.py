"""Measure compact plans in separate processes on Linux, from the checkout.
~/venv/bin/python tasks/1035_page/j/measure.py
"""
import json
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools import make_test_places as made
from fresing_render.core import green_plan, mapdata, place_land, real_place


def measure(which, scene):
    m = made.big("town", 1000, 3) if scene == "town" else made.Map(1)
    if scene == "town":
        m.area(m.box(110, 110, 100, 100), leisure="park")
    else:
        m.area(m.box(0, 0, 1000, 1000), natural="wood")
    data = mapdata.read(json.dumps(m.data()).encode())
    pl = real_place.make(data, made.LAT, made.LON, 1000, step=1., grass=False)
    if scene == "mountain":
        pl.terrain.hills(amp=290, scale=550, keep_flat=0)
    planner = place_land.plan if which == "1020c" else green_plan.plan
    options = {"treeline": 120} if which == "1035j" and scene == "mountain" else {}
    times = []
    for _ in range(6):
        start = time.process_time()
        rows = planner(pl, data, country="NL", **options)
        times.append(time.process_time()-start)
    print(which, scene, round(statistics.median(times[1:]), 4), "CPU s",
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024, "MiB", len(rows), "pieces", flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        for scene in ("wood", "mountain", "town"):
            for which in ("1020c", "1035j"):
                subprocess.run([sys.executable, __file__, which, scene], check=True)
    else:
        measure(*sys.argv[1:])
