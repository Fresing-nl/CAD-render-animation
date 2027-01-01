"""Woven panels between posts: thin laths over and under, or willow round stakes (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F


def draw(run):
    h = run.h
    B = run.bays(1.83, step=True, lean=F.sunk(run))
    F.posts(run, B, 0.09, 0.05, "bw_green", cap=True)
    if run.far:
        F.far_boards(run, B, 0.05, h)
        return
    panel(run, B, h)
    run.climbers(B, B.all, 0.1, B.L - 0.1, 0.05, h, 0.03)
    run.grown(0.05)


def panel(run, B, h):
    """Weave over three ribs in the frame of a fixed panel or moving leaf."""
    i = B.all
    for u0, u1 in ((0.05, 0.085), (B.L - 0.085, B.L - 0.05)):                       # the panel's own frame
        run.box(B, i, u0, u1, 0.05, h - 0.02, -0.022, 0.022, "bw_green")
    for v in (0.05, h - 0.055):
        run.box(B, i, 0.085, B.L - 0.085, v, v + 0.035, -0.022, 0.022, "bw_green", bottom=True)
    ribs = np.linspace(0, 1, 5)
    for q in ribs[1:-1]:
        run.box(B, i, B.L * q - 0.016, B.L * q + 0.016, 0.08, h - 0.05, -0.008, 0.008, "bw_green")
    n = max(2, int(round((h - 0.12) / 0.085)))
    v = 0.085 + np.arange(n) * (h - 0.14) / n
    j = np.repeat(i, n)
    there, _t, age = F.fate(run, len(j), 1.6)
    k = 9 if not run.close else 25                                                 # points along a lath that goes in and out
    f = np.linspace(0, 1, k)
    row = np.tile(np.arange(n), B.n)
    j, row, age = j[there], row[there], age[there]
    w = 0.014 * np.cos(f * 4 * np.pi)[None] * np.where(row % 2, 1.0, -1.0)[:, None]
    for s in (0.003, -0.003):
        q = np.empty((len(j), k, 2, 3))
        q[..., 0] = (0.085 + (B.L[j] - 0.17)[:, None] * f)[..., None]
        q[..., 1] = v[row][:, None, None] + np.array([0.0, (h - 0.14) / n * 1.06])
        q[..., 2] = (w + s)[..., None]
        P = run.world(B, j, q.reshape(len(j), -1, 3))
        a = np.arange(k - 1) * 2
        face = np.column_stack([a, a + 2, a + 3, a + 1])
        tone = run.tones(len(j))
        UV = np.stack([q[..., 1] + tone[:, None, None], q[..., 0] + tone[:, None, None] * 9], -1).reshape(len(j), -1, 2)
        run._put(P, UV, "bw_green", tone, age, q[..., 1].reshape(len(j), -1), face if s > 0 else face[:, ::-1])


KIND = Kind("woven", "Woven panels", "Panels of thin laths woven over and under, between posts", "fence", draw, high=1.8, wide=0.09,
            post=("bw_green", 0.10), leaf="boards", map=("woven", "wattle", "lap_panel"), order=3)
