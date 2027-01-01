"""The number on a carrier's side (task 0889b): "160t" as bold figures. (``_steel.lettering`` of 0889e draws only the figure 1 and the t.)"""
from __future__ import annotations

import numpy as np

from ..heavy_parts._kit import figure
from ..kit import part


def lettering(b, text, at, look, h, mat="white_lamp", node="body", **_kw):
    """Figures on a flat side; ``at`` = their middle on it, ``look`` = where that side looks (level)."""
    if not b.v.near:
        return
    N = np.asarray(look, float)
    x = np.cross([0, 0, 1.0], N)
    R = np.stack([x, [0, 0, 1.0], N], 1)
    step = h * .74
    V, T, n = [], [], 0
    for k, c in enumerate(text):
        dx = (k - (len(text) - 1) / 2) * step
        if c == "1":
            bands = [(np.array([(-h * .06, h / 2), (-h * .10, -h / 2)]), np.array([(h * .11, h / 2), (h * .07, -h / 2)])), (np.array([(-h * .20, h * .30), (-h * .02, h / 2)]), np.array([(-h * .20, h * .14), (-h * .02, h * .32)]))]
        elif c == "t":
            s = h * .085
            bands = [(np.array([(-s, h * .40), (-s, -h / 2)]), np.array([(s, h * .40), (s, -h / 2)])), (np.array([(-s * 3, h * .24), (s * 3, h * .24)]), np.array([(-s * 3, h * .10), (s * 3, h * .10)]))]
        elif c.isdigit():
            bands = figure(c, h)
        else:
            continue
        for i, (p, q) in enumerate(bands):
            m = len(p)
            P = np.concatenate([p, q])
            t = np.array([w for j in range(m - 1) for w in ((j, m + j, m + j + 1), (j, m + j + 1, j + 1))])
            a, e, d = (P[t[:, j]] for j in range(3))
            back = (e[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (e[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0
            t[back] = t[back][:, ::-1]
            V.append(np.column_stack([P[:, 0] + dx, P[:, 1], np.full(2 * m, .002 + .0004 * i)]))
            T.append(t + n)
            n += 2 * m
    if V:
        b.add(part("LETTERS", mat, np.concatenate(V) @ R.T + np.asarray(at, float), np.concatenate(T), 20, node))
