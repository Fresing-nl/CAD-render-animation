"""Task 0587 prototype (a): ``tube_mesh.rings`` in better NumPy – the same greedy search, the same answer.

Today ``fits(i, j)`` is called ~10 times per kept row (doubling, then halving) on a few rows each (spans are 5–18 rows
on the stress model): NumPy's cost per call (~45 calls a check: 4 x ``np.roll`` twice, ``einsum``, ``clip`` …), not the
arithmetic, is the time. Here one check is ~14 NumPy calls: the four neighbouring segments round each point are taken
at once with one index array ((m, 4, n, 3) instead of four rolled copies), sums of products replace ``einsum``, and the
squared distance is compared (no square root). (A first try that judged every span from a kept row in one padded
batch was 5x SLOWER: it computes far more spans than the search looks at.)
"""
from __future__ import annotations

import numpy as np

NEAR = np.array((-2, -1, 0, 1))


def rings(rows: np.ndarray, gap_mm: float) -> list[int]:
    rows = np.asarray(rows, dtype=np.float64)
    d, n = rows.shape[:2]
    if d <= 2:
        return list(range(d))
    i0 = (np.arange(n)[None, :] + NEAR[:, None]) % n            # (4, n): s0 = q[:, i0] ≡ np.roll(q, -o)
    i1 = (i0 + 1) % n
    centre = rows.mean(axis=1)
    g2 = gap_mm * gap_mm

    def fits(i: int, j: int) -> bool:
        if j - i < 2:
            return True
        a, b = rows[i], rows[j]
        mid = rows[i + 1:j]                                     # (m, n, 3)
        t = (np.arange(1, j - i) / float(j - i))[:, None, None]
        q = a + t * (b - a)
        ax = centre[j] - centre[i]
        ln = float(np.sqrt(ax @ ax))
        if ln > 0:
            ax = ax / ln
            mid = mid - (mid @ ax)[..., None] * ax
            q = q - (q @ ax)[..., None] * ax
        s0 = q[:, i0]                                           # (m, 4, n, 3)
        seg = q[:, i1] - s0
        ll = (seg * seg).sum(axis=3)
        ll[ll == 0] = 1.0
        d0 = mid[:, None] - s0
        u = np.clip((d0 * seg).sum(axis=3) / ll, 0.0, 1.0)
        e = d0 - u[..., None] * seg
        return float((e * e).sum(axis=3).min(axis=1).max()) <= g2

    keep = [0]
    i = 0
    while i < d - 1:
        step = 1
        while i + step * 2 <= d - 1 and fits(i, i + step * 2):
            step *= 2
        lo, hi = i + step, min(d - 1, i + step * 2)
        if hi == d - 1 and fits(i, hi):
            lo = hi
        else:
            while hi - lo > 1:
                m = (lo + hi) // 2
                if fits(i, m):
                    lo = m
                else:
                    hi = m
        keep.append(lo)
        i = lo
    return keep
