"""A snow fence: orange netting tied to thin posts (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(2.5, lean=F.sunk(run) * 1.5)
    F.posts(run, B, 0.04, 0.12, "bw_oak", round_=True, lean=1.8)
    k = 2 if run.far else 9
    q = np.linspace(0, 1, k)
    m = 4 if not run.far else 2
    up = np.linspace(0.06, h, m)
    drop = (0.03 + 0.28 * run.age) * run.rng.uniform(0.5, 1.2, (B.n, 1)) * 4 * q * (1 - q)
    c = np.empty((B.n, k, m, 3))
    c[..., 0] = (B.L[:, None] * q)[..., None]
    c[..., 1] = up - drop[..., None] * np.linspace(0.15, 1.0, m)
    c[..., 2] = 0.022 + (0.05 * run.rng.normal(0, 1, (B.n, 1)) * 4 * q * (1 - q))[..., None] * np.sin(np.linspace(0, 3, m))
    a, b = (x.ravel() for x in np.meshgrid(np.arange(k - 1), np.arange(m - 1), indexing="ij"))
    face = np.column_stack([a * m + b, (a + 1) * m + b, (a + 1) * m + b + 1, a * m + b + 1])
    UV = np.stack(np.broadcast_arrays((B.s[:, None] + B.L[:, None] * q)[..., None], up), -1).reshape(B.n, -1, 2)
    run._put(run.world(B, B.all, c.reshape(B.n, -1, 3)), UV, "bw_net_snow", run.tones(B.n), None, c[..., 1].reshape(B.n, -1), face)
    run.grown(0.05, high=0.35)


KIND = Kind("snow", "Snow fence", "Orange netting tied to thin posts, for a site or against drifting snow", "fence", draw, high=1.0, wide=0.05,
            post=("bw_oak", 0.05), leaf="none", map=("snow", "snow_fence", "barrier_netting"), order=17)
