"""Welded mesh panels, coated anthracite, pressed folds (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F, _kit as K


def draw(run):
    h = run.h
    B = run.bays(2.5, step=True)
    F.posts(run, B, 0.05, 0.05, "bw_grey", lean=0.4)
    r = 0.0026 if run.close else 0.0034
    i = B.all
    if run.far:
        K.sheet(run, B, i, 0.0, B.L, 0.05, h, "bw_net_weld")
        return
    folds = [v for v in (0.18, h / 2, h - 0.2)]                                    # a V pressed in stiffens the panel
    pts = [(0.05, 0.0)]
    for v in folds if run.close else ():
        pts += [(v - 0.05, 0.0), (v, 0.035), (v + 0.05, 0.0)]
    pts.append((h + 0.03, 0.0))
    j, u, _b = F.share(run, B, 0.05, 0.0)
    q = np.empty((len(j), len(pts), 3))
    q[..., 0], q[..., 1], q[..., 2] = u[:, None], [p[0] for p in pts], [0.03 + p[1] for p in pts]
    run.wire(B, j, q, r, "bw_grey", tone=np.full(len(j), run.flip))
    n = int(round((h - 0.05) / 0.2))
    lev = sorted([0.05 + (h - 0.05) * k / n for k in range(n + 1)] + [v + s for v in folds for s in (-0.05, 0.05)])
    for v in lev:
        run.wire(B, i, np.stack([np.column_stack([i * 0.0, i * 0 + v, i * 0 + 0.035]), np.column_stack([B.L, i * 0 + v, i * 0 + 0.035])], 1), r * 1.2, "bw_grey",
                 tone=np.full(B.n, run.flip))
    run.climbers(B, i, 0.1, B.L - 0.1, 0.05, h, 0.03)
    run.grown(0.05)


KIND = Kind("weld_mesh", "Welded mesh panels", "Steel panels of welded wire between slim posts, coated anthracite", "fence", draw, high=1.6, wide=0.06,
            post=("bw_grey", 0.08), leaf="frame", map=("metal_mesh", "welded", "mesh", "panel_mesh", "metal"), order=9)
