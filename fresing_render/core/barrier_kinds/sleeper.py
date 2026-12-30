"""A low wall of old railway sleepers, lying on each other between upright ones (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _wall as W


def draw(run):
    h, w = run.h, run.wide
    B = run.bays(2.5, step=True)
    n = max(1, int(round(h / 0.25)))
    p = h / n
    if run.far:
        run.box(B, B.all, 0.0, B.L, -0.1, h, -w / 2, w / 2, "bw_sleeper", grain="u")
        return
    i, u = run.posts(B)
    tilt = 0.04 * run.age * run.rng.normal(0, 1, len(i))
    run.box(B, i, u - 0.125, u + 0.125, -0.5, h + 0.12 + run.rng.uniform(-0.04, 0.05, len(i)), -w / 2 - 0.14, -w / 2 - 0.004, "bw_sleeper", turn=tilt,
            about=(u, u * 0))
    j = np.repeat(B.all, n)
    k = np.tile(np.arange(n), B.n)
    o = run.rng.normal(0, 0.006, len(j))
    lift = run.rng.normal(0, 0.004, (len(j), 2))
    run.box(B, j, 0.004 + np.abs(o), B.L[j] - 0.004, np.where(k == 0, -0.12, k * p + 0.003), (k + 1) * p - 0.003, o - w / 2, o + w / 2, "bw_sleeper",
            lift=lift, bottom=True, grain="u")
    run.grown(w / 2)


KIND = Kind("sleeper", "Railway sleepers", "Old sleepers lying on each other, held by upright ones", "wall", draw, high=0.75, wide=0.14,
            post=("bw_sleeper", 0.24), leaf="boards", map=("sleeper", "sleepers", "railway_sleepers", "timber_wall"), order=11)
