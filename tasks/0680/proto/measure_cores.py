"""Task 0680: what of today's motion models could run at 60 Hz – one moment each, timed on this machine (no Blender).

  ~/venv/bin/python measure_cores.py            (prints a JSON table; the report's §5 table)

Each line: the call a real-time player would make once per frame (1/60 s = 16.7 ms), its median and 95 % time.
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

import swing  # noqa: E402
from fresing_render.core import catenary, flex, paths, sea, vessel_motion  # noqa: E402


def timed(name, fn, n=300, note=""):
    fn()
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t) * 1e3)
    ts.sort()
    return {"what": name, "median_ms": round(statistics.median(ts), 4), "p95_ms": round(ts[int(0.95 * len(ts))], 4),
            "share_of_frame_pct": round(100 * statistics.median(ts) / 16.667, 2), "note": note}


rows = []
# 1. the hanging load (own model), 8 and 32 substeps; two loads (two cranes ≈ two constraints)
for sub in (8, 32):
    pen = swing.Pendulum((0, 0, 10), 5.0, substeps=sub)
    st = {"x": 0.0}

    def f(pen=pen, st=st):
        st["x"] += 0.01
        pen.step((st["x"], 0, 10), 5.0, 1 / 60)
    rows.append(timed(f"hanging load, own model, {sub} substeps", f, 2000, "plain Python"))

# 2. the sea: the drawn height at 1 point and at 64 hull points (a floating body's averaging); North Sea-like spec
spec = sea.Spec(hs=2.5, tp=8.0)
dr = sea.drawn(spec)
t0 = [0.0]


def h1():
    t0[0] += 1 / 60
    dr.height(10.0, 5.0, t0[0])


xs, ys = np.meshgrid(np.linspace(-60, 60, 16), np.linspace(-14, 14, 4))
xs, ys = xs.ravel(), ys.ravel()


def h64():
    t0[0] += 1 / 60
    dr.height(xs, ys, t0[0])


rows.append(timed("sea height, 1 point (64 rows, the drawn surface)", h1, 300))
rows.append(timed("sea height, 64 hull points", h64, 300))

# 3. the vessel's response: heave / roll / pitch at one moment from the rows (the Motion's sums of sines)
mot, _z = vessel_motion.spec_motion(dr.rows, 124.0, 28.0)


def vm():
    t0[0] += 1 / 60
    mot.sample(t0[0])


rows.append(timed("vessel heave / roll / pitch, one moment", vm, 1000, f"{len(mot.heave.terms)} heave terms"))

# 4. a hanging cable into the sea (catenary, one moment)
top = np.array([[0.0, 0.0, 10.0]])
start = np.array([200.0, 0.0, -50.0])


def cat():
    catenary.hang(top, start, np.array([1.0, 0.0, 0.0]), -50.0, np.array([260.0]))


rows.append(timed("cable hang-off to the seabed, one moment (catenary)", cat, 300))

# 5. a hose between two moving ends, one frame (the app's elastic rod, Newton coarse → fine)
k = {"i": 0}


def hose():
    k["i"] += 1
    d = 0.05 * math.sin(k["i"] * 0.05)
    flex.solve_hose((0, 0, 1.0), (1, 0, 0), (1.2 + d, 0.2, 0.8), (1, 0, 0), 2.0, 0.15)


rows.append(timed("one hose between two moving ends, one frame", hose, 100, "flex.solve_hose, n = 33"))

# 6. a wire over three sheaves (tight string, one moment)
wheels = [paths.Wheel(np.array([2.0, 0, 3.0]), np.array([0, 1.0, 0]), 0.3, -1),
          paths.Wheel(np.array([6.0, 0, 4.0]), np.array([0, 1.0, 0]), 0.4, -1),
          paths.Wheel(np.array([10.0, 0, 3.5]), np.array([0, 1.0, 0]), 0.3, -1)]
end = np.array([11.0, 0, -5.0])


def wire():
    end[0] = 11.0 + 0.2 * math.sin(time.perf_counter())
    paths.solve(np.array([0.0, 0, 2.5]), wheels, end)


rows.append(timed("a wire over three sheaves, one moment (tight string)", wire, 200, "paths.solve"))

print(json.dumps(rows, indent=1))
with open(os.path.join(HERE, "..", "measure_cores.json"), "w") as f:
    json.dump(rows, f, indent=1)
