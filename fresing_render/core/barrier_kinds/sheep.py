"""Sheep mesh: a knotted net between round posts, a barbed wire over it (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F, _kit as K


def draw(run):
    h = run.h
    B = run.bays(3.0, lean=F.sunk(run))
    F.posts(run, B, 0.09, 0.08, "bw_oak", round_=True, lean=1.6)
    top = h - 0.16
    r = 0.0013 if run.close else 0.002
    if run.far:
        K.sheet(run, B, B.all, 0.0, B.L, 0.04, top, "bw_net_sheep", 0.05)
    else:                                                    # level wires close together below, wider above
        g = np.linspace(0, 1, 8) ** 1.35
        F.strands(run, B, 0.04 + g * (top - 0.04), r, "bw_zinc", sag=0.012, off=0.048)
        i, u, b = F.share(run, B, 0.15, 0.0)
        o = np.full(len(i), 0.048)
        run.wire(B, i, np.stack([np.column_stack([u, u * 0 + 0.04, o]), np.column_stack([u, u * 0 + top, o])], 1), r, "bw_zinc")
    F.strands(run, B, (h,), 0.0016 if run.close else 0.0025, "bw_zinc", off=0.048, barbs=0.12)
    run.grown(0.07, high=0.45)


KIND = Kind("sheep", "Sheep mesh", "A knotted net between round posts with one barbed wire over it", "fence", draw, high=1.15, wide=0.10,
            post=("bw_oak", 0.15), leaf="bars", map=("sheep", "stock", "livestock", "deer"), order=8)
