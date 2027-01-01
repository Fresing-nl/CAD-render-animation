"""1017a · The plain pad also used by the bunk. Full seats live in seats.py."""
from __future__ import annotations

import math

import numpy as np

from ..kit import Part, box_cage, smooth, tris, vertex_normals


def pad(name, size, at, lean=0.0, dish=.0, level=1, n=(4, 5, 3)):
    L, W, H = size

    def pos(i, j, k):
        x, y, z = i / (n[0] - 1) - .5, j / (n[1] - 1) - .5, k / (n[2] - 1) - .5
        return x * L, y * W, z * H - dish * (1 - (2 * y) ** 2) * (k == n[2] - 1)
    V, F, _ = box_cage(*n, pos)
    V, F = smooth(V, F, level)
    c, s = math.cos(lean), math.sin(lean)
    V = V @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T + at
    T = tris(F)
    return Part(name, "seat", V, T, vertex_normals(V, T))
