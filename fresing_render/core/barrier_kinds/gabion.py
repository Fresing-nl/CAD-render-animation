"""Gabions: baskets of welded wire filled with broken stone (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _wall as W


def draw(run):
    h, w = run.h, run.wide
    B = run.bays(1.0, step=True)
    if run.close:
        W.body(run, h - 0.06, w - 0.12, "bw_broken", B=B)
        W.stone_faces(run, B, h, w - 0.02, (0.08, 0.15), (0.09, 0.19), "bw_broken", deep=0.12, out=0.0)
        i, u, b = W.units(run, B, 0.13, 0.0)
        for o in np.arange(-w / 2 + 0.07, w / 2 - 0.05, 0.12):
            n = len(i)
            C = run.world(B, i, np.stack([u + b / 2, h - 0.05 + run.rng.normal(0, 0.01, n), o + run.rng.normal(0, 0.012, n)], -1)[:, None])[:, 0]
            q = run.rng.uniform(0, 3, n)
            run.stones(C, np.column_stack([np.cos(q), np.sin(q), 0 * q]), run.rng.uniform(0.09, 0.15, (n, 3)), "bw_broken", up=np.full(n, h))
    else:
        W.body(run, h - 0.01, w - 0.02, "bw_gabion", B=B)
    if run.far:
        return
    r, d = 0.0022, 0.10
    bulge = 0.02 + 0.03 * run.age
    j, u, _b = W.units(run, B, d, 0.0)
    z = u * 0
    for sg in (1.0, -1.0):                                                          # it bulges a little where the stones press
        o = sg * w / 2
        m = sg * (w / 2 + bulge * 0.4)
        run.wire(B, j, np.stack([np.column_stack([u, z, z + o]), np.column_stack([u, z + h / 2, z + m]), np.column_stack([u, z + h, z + o])], 1), r, "bw_zinc")
        for v in np.arange(0.0, h + 0.01, d):
            x = o + (m - o) * (1 - abs(2 * v / h - 1))
            k = B.all * 0.0
            run.wire(B, B.all, np.stack([np.column_stack([k, k + v, k + x]), np.column_stack([B.L, k + v, k + x])], 1), r, "bw_zinc")
    run.wire(B, j, np.stack([np.column_stack([u, z + h, z - w / 2]), np.column_stack([u, z + h, z + w / 2])], 1), r, "bw_zinc")
    run.grown(w / 2 + 0.02)


KIND = Kind("gabion", "Gabions", "Baskets of welded wire filled with broken stone", "wall", draw, high=1.0, wide=0.50,
            post=("bw_zinc", 0.08), leaf="frame", map=("gabion", "gabions"), order=9)
