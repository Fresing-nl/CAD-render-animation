"""Wrought iron bars with points on a low wall (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F, _kit as K, _wall as W


def draw(run):
    h = run.h
    low = min(0.45, 0.35 * h)
    W.body(run, low, 0.24, "bw_brick_run", foot=0.25)
    W.coping(run, low, 0.24, 0.06, 0.03, 0.9)
    B = run.bays(2.4, step=False)
    lo = low + 0.07
    F.posts(run, B, 0.035, 0.05, "bw_iron", deep=-low, lean=0.2)
    i = B.all
    for v in (lo + 0.07, h - 0.16):
        run.box(B, i, 0.0, B.L, v - 0.006, v + 0.006, -0.02, 0.02, "bw_iron", bottom=True)
    if run.far:
        K.sheet(run, B, i, 0.0, B.L, lo, h, "bw_net_iron")
        return
    j, u, b = F.share(run, B, 0.12, 0.0)
    u = u + b / 2
    n, z = len(j), np.zeros(len(j))
    r = 0.008
    run.wire(B, j, np.stack([np.column_stack([u, z + lo, z]), np.column_stack([u, z + h - 0.09, z])], 1), r, "bw_iron", 8 if run.close else 4)
    v = np.array([-0.11, -0.085, -0.055, 0.0]) + h                                  # a spear head
    q = np.stack([np.repeat(u[:, None], 4, 1), np.broadcast_to(v, (n, 4)), np.zeros((n, 4))], -1)
    run.wire(B, j, q, np.broadcast_to([0.006, 0.017, 0.013, 0.001], (n, 4)), "bw_iron", 8 if run.close else 4)
    if run.close:                                                                 # a ring between every two bars, low down
        a = np.linspace(0, 2 * np.pi, 13)
        m = u + b / 2 < B.L[j] - 0.03
        c = np.stack([(u + b / 2)[m][:, None] + 0.045 * np.cos(a), np.broadcast_to(h - 0.215 + 0.045 * np.sin(a), (m.sum(), 13)),
                      np.zeros((m.sum(), 13))], -1)
        run.wire(B, j[m], c, 0.005, "bw_iron", 5)
    run.climbers(B, i, 0.1, B.L - 0.1, 0.02, low + 0.2, 0.13)
    run.grown(0.13)


KIND = Kind("iron_low_wall", "Iron railing on a low wall", "Upright iron bars with points on a knee-high brick wall", "fence", draw, high=1.35, wide=0.28,
            post=("bw_brick_run", 0.36), leaf="iron", map=("wrought_iron", "iron", "railings", "ornamental"), order=12)
