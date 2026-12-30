"""Corrugated steel sheet on posts (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(2.4, step=True, lean=F.sunk(run) * 0.6)
    F.posts(run, B, 0.08, -0.05, "bw_zinc", off=-0.075, lean=0.7)
    F.rails(run, B, (0.35, h - 0.35), 0.06, 0.04, "bw_zinc", off=-0.05, sag=0.0)
    i = B.all
    if run.far:
        run.box(B, i, 0.0, B.L, 0.02, h, -0.03, 0.0, "bw_sheet", grain="v")
        return
    w = 0.076                                                                      # one wave
    k = int(round(float(B.L.max()) / w)) * (8 if run.close else 4) + 1
    f = np.linspace(0, 1, k)
    lo, hi = 0.02 + run.rng.uniform(0, 0.02, B.n), h + run.rng.normal(0, 0.012 * run.age, B.n)
    bent = 0.05 * max(0.0, run.age - 0.5) * run.rng.normal(0, 1, (B.n, 1)) * np.sin(f * np.pi)
    for off, back in ((0.0012, False), (-0.0012, True)):
        q = np.empty((B.n, k, 3, 3))
        q[..., 0] = (B.L[:, None] * f)[..., None]
        q[..., 1] = np.stack(np.broadcast_arrays(lo[:, None], h * 0.6, hi[:, None]), -1)
        q[..., 2] = (0.009 * np.sin(B.L[:, None] * f / w * 2 * np.pi) + off)[..., None] + bent[..., None] * [1.0, 0.2, 0.0]
        a, b = (x.ravel() for x in np.meshgrid(np.arange(k - 1), np.arange(2), indexing="ij"))
        F_ = np.column_stack([a * 3 + b, a * 3 + 3 + b, a * 3 + 4 + b, a * 3 + 1 + b])
        run._put(run.world(B, i, q.reshape(B.n, -1, 3)), (q[..., :2] + B.s[:, None, None, None] * [1, 0]).reshape(B.n, -1, 2), "bw_sheet",
                 np.linspace(0.1, 0.9, B.n) * 0 + run.tones(B.n), np.clip(run.age + run.rng.normal(0, 0.2, B.n) * run.age, 0, 1),
                 q[..., 1].reshape(B.n, -1), F_[:, ::-1] if back else F_)
    run.grown(0.05)


KIND = Kind("corrugated", "Corrugated sheet", "Wavy steel sheets on posts. Old: rust from the edges", "fence", draw, high=2.0, wide=0.10,
            post=("bw_zinc", 0.10), leaf="sheet", map=("corrugated", "corrugated_metal", "corrugated_iron", "sheet", "metal_sheet"), order=15)
