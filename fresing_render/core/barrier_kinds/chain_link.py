"""Chain link: woven diamonds between steel posts, coated green (task 1015f)."""

from __future__ import annotations

import numpy as np

from . import Kind, _fence as F, _kit as K


def draw(run):
    h = run.h
    B = run.bays(2.5, lean=F.sunk(run) * 0.5)
    F.posts(run, B, 0.048, 0.04, "bw_moss", round_=True)
    F.strands(run, B, (0.08, h / 2, h - 0.02), 0.0018 if run.close else 0.003, "bw_moss", sag=0.006, off=0.026)
    if not run.close:                                        # (its wires are too thin to be told apart from 4 m: a sheet with holes)
        K.sheet(run, B, B.all, 0.0, B.L, 0.05, h, "bw_net_chain", 0.026)
    else:                                                    # each wire goes up in a zigzag and hooks into its neighbour
        d = 0.05 * 2 ** 0.5
        i, u, _b = F.share(run, B, d, 0.0)
        n = int((h - 0.05) / (d / 2))
        f = np.arange(n + 1)
        side = (f % 2) * 1.0
        q = np.empty((len(i), n + 1, 3))
        q[..., 0] = u[:, None] - 0.004 + side * (d + 0.008)
        q[..., 1] = 0.05 + f * (h - 0.05) / n
        q[..., 2] = 0.026 + np.where(f % 2, 0.0022, -0.0022)
        run.wire(B, i, q, 0.0014, "bw_moss", 4)
    run.climbers(B, B.all, 0.1, B.L - 0.1, 0.05, h, 0.03)
    run.grown(0.05)


KIND = Kind("chain_link", "Chain link", "A net of woven wire between steel posts, coated green", "fence", draw, high=1.5, wide=0.06,
            post=("bw_moss", 0.076), leaf="frame", map=("chain_link", "chain", "chainlink", "net"), order=10)
