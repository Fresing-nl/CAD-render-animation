"""What the moving water sees of the parts (task 0862c, NumPy only): the closed cells, the raised bed and the thin parts of a
``Patch`` as boxes, for the picture "Show what the water sees" and for the tests."""

from __future__ import annotations

import numpy as np

F = np.float32
CLOSED, RAISED, THIN = 0, 1, 2       # a wall from the bed to above the water; the bed raised under or over it; it only brakes
OVER = 0.04                          # m: a wall is drawn so much above the water


def share(p) -> np.ndarray:
    """How much of its depth each cell is closed (0 … 1)."""
    return np.clip(p.al + (1 - p.al) * np.clip(p.T / np.maximum(p.h0, F(0.02)), 0, 1), 0, 1)


def boxes(p, least: float = 0.06) -> tuple:
    """(kind n, lower corners n x 3, upper corners n x 3): one box per cell a thing closes by ``least`` or more, as wide as
    the share it closes, so an edge that covers half a cell is drawn half as wide."""
    if not p.awake:
        return np.zeros(0, np.int64), np.zeros((0, 3)), np.zeros((0, 3))
    s = share(p)
    brakes = np.zeros(p.h.shape, bool)                         # (a wheel that rolls into a cell is no thin part)
    for _thing, d in p.marks:
        brakes[d.win] |= d.drag > 0
    kind = np.where(p.al >= 0.3, CLOSED, np.where(s >= least, RAISED, np.where(brakes & (p.cover > 0.05), THIN, -1)))
    j, i = np.nonzero((kind >= 0) & (p.h0 > 0.02))
    k = kind[j, i]
    much = np.where(k == CLOSED, np.maximum(p.al, s * p.cover)[j, i], np.where(k == THIN, p.cover[j, i], np.clip(p.cover[j, i], 0.3, 1)))
    half = 0.5 * p.dx * np.sqrt(np.clip(much, 0.05, 1))
    x, y = p.x0 + (i + 0.5) * p.dx, p.y0 + (j + 0.5) * p.dx
    low = p.b0[j, i]
    top = np.where(k == RAISED, low + p.T[j, i], np.where(k == THIN, np.maximum(p.s0, p.level())[j, i], p.s0[j, i]) + OVER)
    return k, np.stack([x - half, y - half, low], 1), np.stack([x + half, y + half, top], 1)


def mesh(lo, hi) -> tuple:
    """(points 8 n x 3, quads 5 n x 4): the boxes without their floors."""
    n = len(lo)
    pick = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], bool)
    V = np.where(pick[None], hi[:, None], lo[:, None]).reshape(-1, 3)
    Q = np.array([(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return V, (Q[None] + 8 * np.arange(n)[:, None, None]).reshape(-1, 4)
