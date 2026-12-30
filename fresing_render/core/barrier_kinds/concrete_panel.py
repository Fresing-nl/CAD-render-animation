"""Concrete panels slid between slotted posts (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _wall as W


def draw(run):
    h = run.h
    B = run.bays(2.0, step=True)
    n = max(1, int(round(h / 0.40)))
    i, u = run.posts(B)
    a = 0.03 * max(0.0, run.age - 0.4) * run.rng.normal(0, 1, len(i))
    run.box(B, i, u - 0.06, u + 0.06, -0.4, h + 0.05, -0.065, 0.065, "bw_precast", turn=a, about=(u, u * 0))
    if run.far:
        run.box(B, B.all, 0.0, B.L, -0.1, h, -0.025, 0.025, "bw_precast")
        return
    j = np.repeat(B.all, n)
    k = np.tile(np.arange(n), B.n)
    p = h / n
    tone = run.tones(len(j))
    v0 = np.where(k == 0, -0.12, k * p + 0.004)
    run.box(B, j, 0.06, B.L[j] - 0.06, v0, (k + 1) * p - 0.004, -0.02, 0.02, "bw_precast", tone=tone, bottom=True, grain="u")
    for w0, w1 in ((0.02, 0.028), (-0.028, -0.02)):                                 # a raised field on each
        run.box(B, j, 0.12, B.L[j] - 0.12, k * p + 0.05, (k + 1) * p - 0.05, w0, w1, "bw_precast", tone=tone, bottom=True, grain="u")
    run.climbers(B, B.all, 0.0, B.L, 0.0, h, 0.03)
    run.grown(0.06)


KIND = Kind("concrete_panel", "Concrete panels", "Panels slid between slotted concrete posts", "wall", draw, high=2.0, wide=0.13,
            post=("bw_precast", 0.16), leaf="frame", map=("concrete_panel", "precast", "noise_barrier", "prefab_concrete"), order=7)
