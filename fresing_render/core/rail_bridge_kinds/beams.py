"""Ready-made concrete beams side by side with a slab on them: the usual short bridge of today."""

import numpy as np

from .. import rail_bridge_shapes as B
from ..rail_work_mesh import rect
from ..rail_work_row import Kind

KIND = Kind("beams", "Concrete beams", "Ready-made concrete beams side by side with a slab on top, on round columns. Quickly built, and seen everywhere.", "bridge",
            (("weathered", "Weathered concrete"), ("new", "New concrete")), 18.0, "Between piers", (8.0, 35.0), years=(1950, 9999), countries=("nl", "us", "jp", "fr"),
            for_what=("road", "track"))
PIER = "columns"
SLAB = 0.30


def beam(s, span):
    return SLAB + min(max(0.85, span / 16.0), 2.2)


def rows(s, u):
    """Where the beams' middles lie: (n, k)."""
    a, b = B.deck_edges(s, np.atleast_1d(np.asarray(u, float)))
    k = max(4, int(np.ceil(float((a - b).max()) / 1.55)))
    f = np.linspace(0.0, 1.0, k)
    return (a - 0.75)[:, None] + ((b + 0.75) - (a - 0.75))[:, None] * f


def carrying(s, u):
    return rows(s, u)


def build(m, s, at, under, ground):
    h = beam(s, s.opening) - SLAB
    up = -s.base - SLAB
    w, f = 0.34, 0.10                                      # an I with a thick foot
    prof = np.array([(-w, -h), (w, -h), (w, -h + 0.20), (f, -h + 0.42), (f, -0.20), (0.40, -0.10), (0.40, 0.012), (-0.40, 0.012), (-0.40, -0.10), (-f, -0.20), (-f, -h + 0.42), (-w, -h + 0.20)])
    for a, b in zip(at, at[1:]):
        a, b = B._ends(s, a, b)
        B.tray(m, s, a, b, SLAB)
        u3 = np.array([a, 0.5 * (a + b), b])
        Y = rows(s, u3)
        ends = []
        for j in range(Y.shape[1]):
            A, C, t, left = B.chord(s, a, b, Y[:, j])
            P = np.array([A, C]) + B.Z * up
            m.sweep(P, np.tile(left[:2], (2, 1)), prof, "concrete", along=np.array([a, b]), low=np.clip(-prof[:, 1], 0, 2))
            ends.append((A, C, t))
        for i in range(1, len(ends)):                      # cross walls at both ends and in the middle
            (A, C, t), (D, E, _t) = ends[i - 1], ends[i]
            f_ = np.array([0.35 / (b - a), 0.5, 1 - 0.35 / (b - a)])[:, None]
            p, q = A + (C - A) * f_, D + (E - D) * f_
            m.bars(p + B.Z * (up - 0.5 * h + 0.06), q + B.Z * (up - 0.5 * h + 0.06), rect(0.24, 0.66 * h), B.Z, "concrete")
