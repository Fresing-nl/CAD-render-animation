"""World boxes of many objects and the ones a ray goes through (task 0475, study 0468 fix 4 / T4). No Blender.

A click picker's mouse ray (``blender/hover.py``) used to ask Blender's ``scene.ray_cast``, which looks at every object
of the scene: 115 ms a mouse move on a 100k-part model. Here every object is a box in world coordinates (made once per
model state from each mesh's own box and the object's matrix), and one slab test over all boxes at once says which
boxes the ray goes through and where it enters each – the caller then asks only those objects, nearest first, and
stops at the first hit nearer than the next box.

Units: whatever the caller uses (metres in the app). Distances along the ray are measured with the direction made
unit length, so they compare with ``(hit - origin).length``.
"""

from __future__ import annotations

import numpy as np

PAD_ABS = 1e-5                   # every box is made this much bigger (m): a ray grazing a face still enters its box
PAD_REL = 1e-6                   # ... plus this share of how far the box lies from the origin (float32 matrices)

# the 8 corners of a box as (x from hi?, y from hi?, z from hi?)
_CORNERS = np.array([[(c >> a) & 1 for a in range(3)] for c in range(8)], dtype=bool)


def world_boxes(lo, hi, matrices):
    """World boxes (lo, hi), each (n, 3) float64, of local boxes ``lo`` / ``hi`` (n, 3) placed by ``matrices``
    (n, 4, 4): the box round the 8 placed corners (a turned box gets bigger, never smaller), padded."""
    lo = np.asarray(lo, dtype=np.float64).reshape(-1, 3)
    hi = np.asarray(hi, dtype=np.float64).reshape(-1, 3)
    m = np.asarray(matrices, dtype=np.float64).reshape(-1, 4, 4)
    if len(lo) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3))
    # centre + half size: |R| @ half gives the placed box's half size without making 8 corners per object
    centre = (lo + hi) * 0.5
    half = (hi - lo) * 0.5
    r = m[:, :3, :3]
    wc = np.einsum("nij,nj->ni", r, centre) + m[:, :3, 3]
    wh = np.einsum("nij,nj->ni", np.abs(r), half)
    pad = PAD_ABS + PAD_REL * (np.abs(wc).max(axis=1, keepdims=True) + wh.max(axis=1, keepdims=True))
    return wc - wh - pad, wc + wh + pad


def corners(lo, hi):
    """The 8 corners (8, 3) of one box."""
    lo = np.asarray(lo, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    return np.where(_CORNERS, hi, lo)


def crossing(lo, hi, origin, direction, far=np.inf):
    """The boxes the ray (origin, direction) goes through, nearest entry first: (indices, entry distances).

    A box the origin lies inside has entry 0. Only boxes entered before ``far`` count. ``direction`` need not be unit
    length; the distances are along the unit direction."""
    lo = np.asarray(lo, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    o = np.asarray(origin, dtype=np.float64).reshape(3)
    d = np.asarray(direction, dtype=np.float64).reshape(3)
    n = float(np.linalg.norm(d))
    if len(lo) == 0 or not n > 0.0 or not np.all(np.isfinite(o)) or not np.isfinite(n):
        return np.zeros(0, dtype=np.int64), np.zeros(0)
    d = d / n
    tmin = np.zeros(len(lo))
    tmax = np.full(len(lo), np.inf)
    for a in range(3):
        if abs(d[a]) < 1e-15:                       # parallel to this slab: inside it or never
            out = (o[a] < lo[:, a]) | (o[a] > hi[:, a])
            tmax[out] = -np.inf
            continue
        inv = 1.0 / d[a]
        t1 = (lo[:, a] - o[a]) * inv
        t2 = (hi[:, a] - o[a]) * inv
        np.maximum(tmin, np.minimum(t1, t2), out=tmin)
        np.minimum(tmax, np.maximum(t1, t2), out=tmax)
    ok = np.nonzero((tmax >= tmin) & (tmin <= far))[0]
    order = ok[np.argsort(tmin[ok], kind="stable")]
    return order, tmin[order]


class Boxes:
    """Many world boxes; ``keys`` say what each one is (the caller's: object names, kinds …)."""

    def __init__(self, lo, hi, keys=()):
        self.lo = np.asarray(lo, dtype=np.float64).reshape(-1, 3)
        self.hi = np.asarray(hi, dtype=np.float64).reshape(-1, 3)
        self.keys = list(keys)

    def __len__(self) -> int:
        return len(self.lo)

    def crossing(self, origin, direction, far=np.inf):
        return crossing(self.lo, self.hi, origin, direction, far)

    def first_entry(self, origin, direction) -> float:
        """Where the ray enters the nearest of these boxes (inf: none)."""
        idx, t = self.crossing(origin, direction)
        return float(t[0]) if len(idx) else float("inf")
