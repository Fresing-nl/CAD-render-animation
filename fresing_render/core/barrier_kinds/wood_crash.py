"""A crash barrier in wood: thick round rails on heavy posts along a road (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(2.0)
    F.posts(run, B, 0.18, -0.10, "bw_oak", lean=0.3)
    i = B.all
    for v in ((h - 0.12,) if h < 0.85 else (h - 0.12, h - 0.42)):
        run.box(B, i, 0.0, B.L, v - 0.09, v - 0.075, 0.09, 0.11, "bw_zinc", bottom=True)          # the steel band behind it
        z = i * 0.0
        run.wire(B, i, np.stack([np.column_stack([z + 0.006, z + v, z + 0.19]), np.column_stack([B.L - 0.006, z + v, z + 0.19])], 1), 0.10, "bw_larch",
                 14 if run.close else 8 if not run.far else 5, cap=True)
        if run.close:
            for u in (0.10, B.L - 0.10):                                           # bolts
                u = u + z
                run.wire(B, i, np.stack([np.column_stack([u, z + v, z + 0.27]), np.column_stack([u, z + v, z + 0.297])], 1), 0.016, "bw_zinc", 6, cap=True)
    run.grown(0.12, high=0.35)


KIND = Kind("wood_crash", "Wooden crash barrier", "Thick round rails on heavy posts, along a country road", "fence", draw, high=0.75, wide=0.40,
            post=("bw_oak", 0.20), leaf="none", map=("guard_rail", "crash_barrier", "bollard"), order=18)
