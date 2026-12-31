"""A steel palisade: pressed pales split into three points, two angle rails (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F, _kit as K


def draw(run):
    h = run.h
    B = run.bays(2.75, step=True)
    F.posts(run, B, 0.076, -0.12, "bw_zinc", lean=0.3)
    i = B.all
    for v in (0.32, h - 0.32):                                                      # angle rails
        run.box(B, i, 0.0, B.L, v - 0.025, v + 0.025, 0.038, 0.044, "bw_zinc", bottom=True)
        run.box(B, i, 0.0, B.L, v + 0.019, v + 0.025, 0.044, 0.088, "bw_zinc", bottom=True)
    if run.far:
        K.sheet(run, B, i, 0.0, B.L, 0.05, h, "bw_net_pales", 0.09)
        return
    j, u, b = F.share(run, B, 0.068, 0.082)
    there, turn, age = F.fate(run, len(j), 0.5)
    j, u, b, turn, age = (x[there] for x in (j, u, b, turn, age))
    n = len(j)
    k = 3                                                                          # a W section: three narrow faces, bent
    x = np.array([0.0, 0.30, 0.70, 1.0])
    w = np.array([0.0, 0.016, 0.016, 0.0])
    tip = np.array([0.075, 0.13, 0.075])
    lean = np.array([-0.02, 0.0, 0.02])
    for s in range(k):
        for off, back in ((0.0, False), (-0.003, True)):
            c = np.empty((n, 5, 3))
            for m, (f, v) in enumerate(((0, 0.05), (1, 0.05), (1, h - 0.13), (0.5, h - 0.13 + tip[s]), (0, h - 0.13))):
                c[:, m, 0] = u + b * (x[s] + (x[s + 1] - x[s]) * f) + (lean[s] if f == 0.5 else 0.0)
                c[:, m, 1] = v
                c[:, m, 2] = 0.09 + w[s] + (w[s + 1] - w[s]) * f + off
            c = K._turned(c, turn, (u + b / 2, np.full(n, h - 0.32)))
            tone = np.full(n, run.flip)
            tri = np.array([(0, 1, 2), (0, 2, 4), (4, 2, 3)])
            run._put(run.world(B, j, c), c[..., :2] + u[:, None, None], "bw_zinc", tone, age, c[..., 1], tri[:, ::-1] if back else tri, True)
    run.climbers(B, i, 0.1, B.L - 0.1, 0.05, h, 0.10)
    run.grown(0.1)


KIND = Kind("pales", "Steel palisade", "Pressed steel pales with three points on two rails, round works and yards", "fence", draw, high=2.1, wide=0.12,
            post=("bw_zinc", 0.12), leaf="iron", map=("palisade", "metal_bars", "pales"), order=11)
