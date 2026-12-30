"""A dry stone wall: flat stones without mortar, narrower at the top, stones on edge along it (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _kit as K, _wall as W


def draw(run):
    h, w = run.h, run.wide
    B = W.fields(run, 2.0, step=False)
    top, c = 0.68, min(0.22, 0.2 * h)
    body = h - c
    if run.close:
        W.body(run, body - 0.05, w - 0.16, "bw_stone", B=B, top=top)
        W.stone_faces(run, B, body, w, (0.06, 0.15), (0.14, 0.42), "bw_stone", top=top)
    else:
        W.body(run, body, w, "bw_dry", B=B, top=top)
    if run.far:
        run.box(B, B.all, 0.0, B.L, body, h, -w * top / 2, w * top / 2, "bw_dry", grain="v")
        return
    i, u, b = W.units(run, B, 0.115, 0.0)                                            # cock and hen: a high one, a low one
    down = K.noise(np.column_stack([B.s[i] + u, u * 0, u * 0]), 1.4) > 1.25 - 1.1 * max(0.0, run.age - 0.35)   # where it has come down
    i, u, b = i[~down], u[~down], b[~down]
    n = len(i)
    t = c * run.rng.uniform(0.75, 1.3, n)
    C = run.world(B, i, np.stack([u + b / 2, body + t * 0.42, run.rng.normal(0, 0.012, n)], -1)[:, None])[:, 0]
    a = run.rng.normal(0.12, 0.10, n)
    X = np.column_stack([B.d[i], a])
    run.stones(C, X, np.column_stack([b * run.rng.uniform(0.75, 1.15, n), w * top * run.rng.uniform(0.85, 1.08, n), t * 1.15]), "bw_stone", up=np.full(n, h))
    W.tumbled(run, w, (0.26, 0.18, 0.10), "bw_stone", 2.2)
    run.climbers(B, B.all, 0.0, B.L, 0.0, h, w / 2 * 0.85, much=(run.age - 0.6) * 1.5)
    run.grown(w / 2, high=0.35)


KIND = Kind("dry_stone", "Dry stone wall", "Flat stones laid without mortar, stones on edge along the top", "wall", draw, high=1.2, wide=0.60,
            post=("bw_stone", 0.50), leaf="bars", map=("dry_stone",), order=4)
