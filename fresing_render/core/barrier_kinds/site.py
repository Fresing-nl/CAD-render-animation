"""A site fence: loose panels of thin wire in a frame, on concrete feet (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F, _kit as K


def draw(run):
    h = run.h
    B = run.bays(3.5, step=True)
    i = B.all
    a = 0.02 + 0.10 * max(0.0, run.age - 0.3)
    zig = run.rng.uniform(-a, a, B.n) if not run.far else 0.0                       # nobody sets them quite straight
    L = B.L
    r = 0.021
    for u in (np.full(B.n, 0.05), L - 0.05):
        run.wire(B, i, np.stack([np.column_stack([u, i * 0.0 + 0.02, i * 0.0]), np.column_stack([u, i * 0.0 + h, zig + i * 0.0])], 1), r, "bw_zinc",
                 10 if run.close else 5)
    for v in (0.15, h - 0.02):
        w = zig * v / h + i * 0.0
        run.wire(B, i, np.stack([np.column_stack([i * 0.0 + 0.05, i * 0.0 + v, w]), np.column_stack([L - 0.05, i * 0.0 + v, w])], 1), r * 0.8, "bw_zinc",
                 10 if run.close else 5)
    if run.far:
        K.sheet(run, B, i, 0.05, L - 0.05, 0.15, h, "bw_net_weld")
    else:
        t = 0.0016 if run.close else 0.0024
        j, u, _b = F.share(run, B, 0.10, 0.0, 0.05, 0.05)
        z = (zig + i * 0.0)[j]
        run.wire(B, j, np.stack([np.column_stack([u, u * 0 + 0.15, z * 0.15 / h]), np.column_stack([u, u * 0 + h - 0.02, z])], 1), t, "bw_zinc")
        for v in np.arange(0.4, h - 0.1, 0.25):
            w = zig * v / h + i * 0.0
            run.wire(B, i, np.stack([np.column_stack([i * 0.0 + 0.05, i * 0.0 + v, w]), np.column_stack([L - 0.05, i * 0.0 + v, w])], 1), t, "bw_zinc")
    j, u = run.posts(B)
    o = np.array([(-0.13, 0.0), (0.13, 0.0), (0.13, 0.09), (0.09, 0.13), (-0.09, 0.13), (-0.13, 0.09)])
    run.plate(B, j, u[:, None, None] * [1.0, 0.0] + o, -0.35, 0.35, "bw_precast")
    if not run.far:
        run.box(B, j, u - 0.06, u + 0.06, h * 0.55, h * 0.55 + 0.05, -0.03, 0.03, "bw_zinc", bottom=True)    # the clamp between two


KIND = Kind("site", "Site fence", "Loose panels of thin wire in a frame, standing in concrete feet", "fence", draw, high=2.0, wide=0.10,
            post=("bw_zinc", 0.05), leaf="frame", map=("temporary", "construction", "heras"), order=16)
