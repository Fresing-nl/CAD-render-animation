"""Fewer keys for a curve that is known at every frame (task 0839b; the method of study 0597): from each key kept, the
farthest next one whose straight line passes every frame between within a tolerance. No Blender."""

from __future__ import annotations

import numpy as np


def thin(t, v, tol: float) -> np.ndarray:
    """The numbers of the rows to keep, so that straight lines between them meet every row of (``t``, ``v``) within
    ``tol``. The first and the last are always kept."""
    t, v = np.asarray(t, float), np.asarray(v, float)
    n = len(v)
    if n < 3:
        return np.arange(n)
    if float(np.ptp(v)) == 0.0:
        return np.array([0, n - 1])

    def ok(i: int, j: int) -> bool:
        if j <= i + 1:
            return True
        line = v[i] + (v[j] - v[i]) * (t[i:j + 1] - t[i]) / (t[j] - t[i])
        return bool(np.abs(line - v[i:j + 1]).max() <= tol)

    keep, i = [0], 0
    while i < n - 1:
        step = 1
        while i + 2 * step <= n - 1 and ok(i, i + 2 * step):
            step *= 2
        lo, hi = i + step, min(n - 1, i + 2 * step)          # ok(i, lo) holds; the farthest that holds up to hi
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ok(i, mid):
                lo = mid
            else:
                hi = mid
        if ok(i, hi):
            lo = hi
        keep.append(lo)
        i = lo
    return np.array(keep)
