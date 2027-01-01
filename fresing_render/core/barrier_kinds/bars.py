"""Coated round bars welded between two rectangular rails, unlike pointed security pales."""

import numpy as np

from . import Kind, _fence as F, _kit


def draw(run):
    B = run.bays(2.4, step=True)
    F.posts(run, B, .06, .015, "bw_iron", cap=True, lean=.18)
    if run.far:
        _kit.sheet(run, B, B.all, 0., B.L, .055, run.h, "bw_net_iron")
        return
    lo, hi = .075, run.h - .02
    F.rails(run, B, (lo, hi), .04, .03, "bw_iron", sag=0)
    i, u, b = F.share(run, B, .12, 0.)
    x = u + b / 2
    z = np.zeros_like(x)
    way = np.stack([np.column_stack([x, z + lo, z]), np.column_stack([x, z + hi, z])], 1)
    run.wire(B, i, way, .009, "bw_iron", 10 if run.close else 4)
    run.grown(.04)


KIND = Kind("bars", "Round bars", "Steel bars welded between two horizontal rails", "fence", draw,
            high=1.2, wide=.06, post=("bw_iron", .08), leaf="iron", map=("bars", "vertical_bars"), order=13)
