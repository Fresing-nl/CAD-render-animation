"""Task 0587: today's rings, the better NumPy and the Rust prototype on 600 made-up tubes (bent, wobbling, twisted,
oval, with noise) – they must keep the same rows."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fr_fast  # noqa: E402
import rings_numpy  # noqa: E402
from fresing_render.importer import tube_mesh  # noqa: E402

rng = np.random.default_rng(587)
bad = {"numpy": 0, "rust": 0}
for case in range(600):
    D = int(rng.integers(2, 400))
    n = int(rng.integers(6, 30))
    s = np.linspace(0, 1, D)
    bend = rng.uniform(0, 3)                                  # radians along the tube
    R = rng.uniform(50, 2000)
    r = rng.uniform(5, 100) * (1 + rng.uniform(0, 0.3) * np.sin(rng.uniform(0, 20) * s))   # wobbling radius
    twist = rng.uniform(0, 1) * s
    phi = np.linspace(0, 2 * np.pi, n, endpoint=False)[None, :] + twist[:, None]
    ov = rng.uniform(0.7, 1.0)
    th = bend * s
    cx, cz = R * np.sin(th), R * (1 - np.cos(th))
    tx, tz = np.cos(th), np.sin(th)                           # along the tube
    nx, nz = -tz, tx
    pts = np.empty((D, n, 3))
    pts[..., 0] = cx[:, None] + r[:, None] * np.cos(phi) * ov * nx[:, None]
    pts[..., 1] = r[:, None] * np.sin(phi)
    pts[..., 2] = cz[:, None] + r[:, None] * np.cos(phi) * ov * nz[:, None]
    pts += rng.normal(0, rng.uniform(0, 0.05), pts.shape)
    if case % 50 == 0:
        pts[:] = pts[:1]                                      # all rows the same: a zero-length axis
    gap = float(rng.choice([0.01, 0.05, 0.1, 0.5, 2.0]))
    ref = list(map(int, tube_mesh.rings(pts, gap)))
    bad["numpy"] += list(map(int, rings_numpy.rings(pts, gap))) != ref
    bad["rust"] += list(map(int, fr_fast.rings(np.ascontiguousarray(pts), gap))) != ref
print("600 made-up tubes, answers that differ from today's:", bad)
