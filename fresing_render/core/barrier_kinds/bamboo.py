"""Bamboo canes bound together between posts (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(1.8, step=True, lean=F.sunk(run))
    F.posts(run, B, 0.08, 0.04, "bw_dark", round_=True, off=-0.05)
    i = B.all
    if run.far:
        F.far_boards(run, B, 0.03, h, look="bw_reed")
        return
    d = 0.024
    j, u, b = F.share(run, B, d if run.close else 0.036, 0.0)
    there, turn, age = F.fate(run, len(j), 1.2)
    j, u, b, turn, age = (x[there] for x in (j, u, b, turn, age))
    n = len(j)
    top = h + run.rng.normal(0, 0.012, n)
    way = np.stack([np.column_stack([u + b / 2, np.full(n, 0.02), np.zeros(n)]), np.column_stack([u + b / 2 + np.sin(turn) * h, top, np.zeros(n)])], 1)
    run.wire(B, j, way, b * run.rng.uniform(0.44, 0.54, n), "bw_bamboo", 8 if run.close else 4, age=age, cap=run.close)
    for v in (0.3, h / 2, h - 0.3):                                                # split canes across, both sides
        for w in (-0.022, 0.022):
            run.wire(B, i, np.stack([np.column_stack([i * 0.0, i * 0 + v, i * 0 + w]), np.column_stack([B.L, i * 0 + v, i * 0 + w])], 1), 0.011, "bw_bamboo",
                     6 if run.close else 4)
    run.grown(0.05)


KIND = Kind("bamboo", "Bamboo", "Canes side by side, bound to split canes across", "fence", draw, high=1.8, wide=0.06,
            post=("bw_dark", 0.10), leaf="boards", map=("bamboo",), order=13)
