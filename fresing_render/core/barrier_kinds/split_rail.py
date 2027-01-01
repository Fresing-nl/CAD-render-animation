"""Split rails: rough round posts, two or three split poles let into them (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(2.7, lean=F.sunk(run) * 1.4)
    F.posts(run, B, 0.13, 0.06, "bw_oak", round_=True)
    n = 2 if h < 1.05 else 3
    for v in [h * (j + 0.7) / n for j in range(n)]:
        there, _t, age = F.fate(run, B.n, 1.5)
        i, age = B.all[there], age[there]
        m = len(i)
        k = 2 if run.far else 13 if run.close else 6
        f = np.linspace(0, 1, k)
        bow = run.rng.normal(0, 1.0, (4, m, 1))                                    # grown crooked: a long bend and a shorter one
        bend = [a * np.sin(np.pi * f) + 0.45 * b * np.sin(2 * np.pi * f + 1.0) for a, b in (bow[:2], bow[2:])]
        way = np.stack([(B.L[i] + 0.16)[:, None] * f - 0.08, v + 0.028 * bend[0], 0.018 * bend[1]], -1)
        if run.age > 0.6 and not run.far:                                         # one end has come down
            down = run.rng.random(m) < 0.25 * (run.age - 0.6) * 2.5
            way[down, :, 1] -= (v - 0.06) * f
        r = 0.052 * (1 + 0.12 * np.sin(5 * f + 3 * bow[1])) * (1 - 0.35 * (np.abs(f - 0.5) > 0.45))
        run.wire(B, i, way, r, "bw_oak", 8 if run.close else 5 if not run.far else 4, age=age, cap=True)
    run.grown(0.08, high=0.4)


KIND = Kind("split_rail", "Split rails", "Rough posts with split poles let into them, as round a field", "fence", draw, high=1.1, wide=0.13,
            post=("bw_oak", 0.16), leaf="bars", map=("split_rail", "pole", "log"), order=6)
