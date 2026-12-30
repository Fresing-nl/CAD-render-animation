"""Concrete blocks with piers and a flat coping (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _wall as W


def draw(run):
    h, w = run.h, run.wide
    B = W.fields(run)
    if run.close:
        W.body(run, h - 0.05, w - 0.012, "bw_mortar", B=B)
        F, U, V, L = [], [], [], []
        for r in range(-1, int((h - 0.05) / 0.2) + 1):
            for i in range(B.n):
                a = np.arange(-1, B.L[i] / 0.4 + 1) * 0.4 + (0.2 if r % 2 else 0.0) - B.s[i] % 0.4
                a, b = np.maximum(a, 0), np.minimum(a + 0.39, B.L[i])
                k = b - a > 0.03
                F.append(np.full(k.sum(), i)), U.append(a[k]), L.append((b - a)[k]), V.append(np.full(k.sum(), r * 0.2))
        F, U, V, L = (np.concatenate(x) for x in (F, U, V, L))
        run.box(B, F, U, U + L, V + 0.005, np.minimum(V + 0.195, h - 0.051), -w / 2, w / 2, "bw_precast", grain="u", bottom=True)
    else:
        W.body(run, h - 0.05, w, "bw_block", B=B)
    W.coping(run, h - 0.05, w, 0.05, 0.025, 0.5, B=B)
    W.piers(run, B, h + 0.03, 0.40, "bw_block", every=3.0)
    run.climbers(B, B.all, 0.0, B.L, 0.0, h, w / 2)
    run.grown(w / 2)


KIND = Kind("block", "Concrete blocks", "Bare blocks in half bond with piers and a flat coping", "wall", draw, high=1.8, wide=0.20,
            post=("bw_block", 0.40), leaf="sheet", map=("concrete_block", "cinder_block", "breeze_block", "block", "blocks"), order=10)
