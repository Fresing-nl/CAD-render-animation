"""A retaining wall: squared stones holding the higher ground on its left, holes that let the water out (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _wall as W


STONE = (0.62, 0.30)


def draw(run):
    h, w = run.h, run.wide
    B = W.fields(run, 3.1)
    c = 0.10
    W.body(run, h - c, w - 0.02, "bw_joint" if not run.far else "bw_block", B=B, off=0.0)
    if not run.far:
        n = max(1, int(round((h - c) / STONE[1])))
        p = (h - c) / n
        j = np.nonzero((np.diff(B.leg) > 0) & (B.d[:-1, 0] * B.d[1:, 1] - B.d[:-1, 1] * B.d[1:, 0] > 0.05))[0] + 1        # corners seen from outside
        for r in range(-1, n) if len(j) else ():
            e = w / 2 + 0.016 + 0.004 * (r % 2)
            run.box(B, j, -e, 0.006, r * p + 0.006, (r + 1) * p - 0.006, 0.0, e, "bw_ashlar", bottom=True, grain="u")
        for r in range(-1, n):
            i, u, b = W.units(run, B, STONE[0], 0.012)
            if r % 2:                                                               # half bond: every second course begins with half a stone
                m = u + b < B.L[i] - 0.05
                i = np.concatenate([i[m], B.all, B.all])
                half = b[np.searchsorted(i[: m.sum()], B.all).clip(0, max(m.sum() - 1, 0))] / 2 if m.any() else B.L / 2
                u = np.concatenate([(u + b / 2 + 0.006)[m], np.full(B.n, 0.006), B.L - half - 0.006])
                b = np.concatenate([b[m], half - 0.006, half])
            k = len(i)
            out = w / 2 + 0.012 + run.rng.normal(0, 0.006, k)
            run.box(B, i, u, u + b, r * p + 0.006, (r + 1) * p - 0.006, w / 2 - 0.05, out, "bw_ashlar", bottom=True, grain="u")
        i, u = run.posts(B, last=False)                                             # holes for the water, and what ran out of them
        z = u * 0
        u = u + B.L[i] / 2
        run.wire(B, i, np.stack([np.column_stack([u, z + 0.22, z + w / 2 - 0.05]), np.column_stack([u, z + 0.21, z + w / 2 + 0.05])], 1), 0.035, "bw_grey",
                 10 if run.close else 6, cap=True)
    W.coping(run, h - c, w, c, 0.04, 0.8, B=B)
    # the earth behind it, up to where the raised ground begins
    s = run.along(1.0)
    far = w / 2 + 1.6 * run.t.step + 0.3
    P = np.empty((len(s), 3, 3))
    back = run.xy(s, -far)
    z = run.z(back) + 0.02
    for k, (o, f) in enumerate(((far, 1.0), ((far + w / 2) / 2, 0.5), (w / 2 - 0.01, 0.0))):
        P[:, k, :2] = run.xy(s, -o)
        P[:, k, 2] = np.minimum(z, run.ground(s) + h - 0.06) if f < 1 else z
    run.skin(P, "bw_soil", P[..., :2], 0.5, turn=True)
    if run.far:
        return
    run.grown(w / 2 + 0.01)


KIND = Kind("retaining", "Retaining wall", "Squared stones that hold higher ground on the left of the line, with holes for the water", "wall", draw,
            high=1.2, wide=0.35, post=("bw_block", 0.40), leaf="iron", map=("retaining_wall", "retaining"), ground=True, order=12)
