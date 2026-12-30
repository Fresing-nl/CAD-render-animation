"""Reed mats on posts and wires (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F, _kit as K


def draw(run):
    h = run.h
    B = run.bays(1.8, lean=F.sunk(run))
    F.posts(run, B, 0.08, 0.03, "bw_green", round_=True, off=-0.07)
    F.rails(run, B, (0.3, h - 0.3), 0.06, 0.04, "bw_green", off=-0.05)
    s = run.along(0.3 if not run.far else 2.0)
    wav = 0.008 * K.noise(np.column_stack([s, s * 0, s * 0]), 0.4) if not run.far else 0 * s
    v = np.array([0.02, h * 0.5, h])
    for w, turn in ((0.012, False), (-0.012, True)):                                # the mat, both faces
        P = np.empty((len(s), 3, 3))
        for k, z in enumerate(v):
            q = run.xy(s, wav + w - 0.01)
            P[:, k] = np.column_stack([q, run.ground(s) + z - (0.10 * run.age * (0.5 + 0.5 * K.noise(np.column_stack([s, s * 0, s * 0]), 0.9)) if k == 2 else 0)])
        run.skin(P, "bw_reed", np.stack(np.broadcast_arrays(s[:, None], v[None]), -1), v, turn=turn)
    if not run.far:                                                                # loose stalks at the top
        i, u, b = F.share(run, B, 0.012 if run.close else 0.05, 0.0)
        n = len(i)
        t = h - 0.10 * run.age * 0.5
        a = np.column_stack([u, np.full(n, t - 0.12), run.rng.uniform(-0.02, 0.005, n)])
        e = a + np.column_stack([run.rng.normal(0, 0.01 + 0.03 * run.age, n), 0.12 + run.rng.uniform(0.0, 0.07, n), run.rng.normal(0, 0.012, n)])
        run.wire(B, i, np.stack([a, e], 1), 0.0028 if run.close else 0.006, "bw_reed", 3)
        for z in np.arange(0.2, h - 0.05, 0.3 if not run.close else 0.12):                # the wires that hold it
            F.strands(run, B, (z,), 0.001 if run.close else 0.0016, "bw_zinc", sag=0.0, off=0.004)
    run.grown(0.05)


KIND = Kind("reed", "Reed mats", "Mats of reed wired to posts and rails", "fence", draw, high=1.7, wide=0.06,
            post=("bw_green", 0.10), leaf="boards", map=("reed", "reeds", "straw", "brushwood"), order=14)
