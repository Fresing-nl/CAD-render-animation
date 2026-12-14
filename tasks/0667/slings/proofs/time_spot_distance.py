"""Task 0667 (slings review): what ONE ``check_spots`` pass costs per end on a part the size of the Stress model's largest
part (0604c: "BUSHING HV 72.5 kV", 64,194 triangles) – a tube of 64,128 triangles, the core's ``spot_distance``.

    PYTHONPATH=. ~/venv/bin/python tasks/0667/slings/proofs/time_spot_distance.py
"""
import os
import sys
import time

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
from test_lifting_wrap import _tube  # noqa: E402

from fresing_render.core import lifting_wrap as W  # noqa: E402

V, T = _tube([(0, 0, z) for z in np.linspace(0, 1.2, 334)], 0.215, 96)
ts = []
for _ in range(7):
    t = time.perf_counter()
    W.spot_distance(V, T, np.array([0.215, 0.0, 0.6]))
    ts.append((time.perf_counter() - t) * 1000)
print(f"{len(T)} triangles: spot_distance {min(ts):.1f}-{max(ts):.1f} ms (median {sorted(ts)[3]:.1f}) per end; "
      f"two ends per words-page redraw ~{2 * sorted(ts)[3]:.0f} ms")
