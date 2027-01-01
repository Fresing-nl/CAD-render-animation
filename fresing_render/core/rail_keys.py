"""Poses of a train as few keys (task 0905e2). No Blender.

    keep = curve(values, tol)             # which rows to key so that straight lines between them pass every row within ``tol``
    rows = wheel(axes, roll)              # a wheelset's three angles, its roll as one number that runs on for ever

60 wagons over 5 km are 430 objects with 13,000 moments each. ``thin_keys.thin`` walks a curve key by key; ``curve`` halves it, whole arrays at a time,
and then takes out what the halving left over: a few more keys, a hundredth of the time.
"""

from __future__ import annotations

import math

import numpy as np

LONGEST = 9                 # a stretch between two keys is at most 2 ** 9 rows


def curve(v, tol: float) -> np.ndarray:
    """The numbers of the rows of one curve to keep, so that straight lines between them pass every row within ``tol``."""
    v = np.asarray(v, float) / tol
    n = len(v)
    if n < 3:
        return np.arange(n)
    if float(v.max() - v.min()) <= 2.0:                    # it stands still, or nearly
        if float(np.abs(v - np.linspace(v[0], v[-1], n)).max()) <= 1.0:
            return np.array([0, n - 1])
    at = np.arange(n - 1)
    head = v[:-1]
    keep = np.zeros(n, bool)
    todo = np.ones(n - 1, bool)                            # the gaps between rows that no straight line covers yet
    keep[0] = keep[-1] = True
    for k in range(min(LONGEST, int(math.ceil(math.log2(n - 1)))), 0, -1):
        step = 1 << k
        first = np.arange(0, n - 1, step)
        last = np.minimum(first + step, n - 1)
        i = np.repeat(first, last - first)
        slope = np.repeat((v[last] - v[first]) / (last - first), last - first)
        good = np.maximum.reduceat(np.abs(v[i] + slope * (at - i) - head), first) <= 1.0
        mine = good & todo[first]
        if mine.any():
            keep[first[mine]] = keep[last[mine]] = True
            todo &= ~np.repeat(mine, last - first)
            if not todo.any():
                break
    i = np.nonzero(todo)[0]
    keep[i] = keep[i + 1] = True
    q = np.nonzero(keep)[0]
    for turn in range(6):                                  # the halves met by chance: every second key goes when it can
        m = np.arange(1 + turn % 2, len(q) - 1, 2)
        if not len(m):
            break
        a, b = q[m - 1], q[m + 1]
        long = b - a
        begin = np.concatenate([[0], np.cumsum(long)[:-1]])
        i = np.repeat(a, long)
        at = np.arange(int(long.sum())) - np.repeat(begin, long)
        slope = np.repeat((v[b] - v[a]) / long, long)
        good = np.maximum.reduceat(np.abs(v[i] + slope * at - v[i + at]), begin) <= 1.0
        q = np.delete(q, m[good])
        if turn > 1 and good.mean() < 0.02:
            break
    return q


def wheel(axes, roll) -> np.ndarray:
    """(n, 3): the angles about x, y, z of a wheelset with ``axes`` (n x 3 x 3, not rolled) that has turned by ``roll`` – turned about y first,
    then x, then z (Blender's "YXZ"), so the roll is one straight number."""
    R = np.asarray(axes, float)
    x = np.arcsin(np.clip(R[:, 2, 1], -1.0, 1.0))
    z = np.unwrap(np.arctan2(-R[:, 0, 1], R[:, 1, 1]))
    y = np.unwrap(np.arctan2(-R[:, 2, 0], R[:, 2, 2]))
    return np.column_stack([x, y + np.asarray(roll, float), z])


def as_axes(angles) -> np.ndarray:
    """The axes those angles give (for tests and for one moment)."""
    x, y, z = np.asarray(angles, float).reshape(-1, 3).T
    o, i = np.zeros(len(x)), np.ones(len(x))

    def m(*rows):
        return np.stack([np.stack(r, -1) for r in rows], 1)
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return m((cz, -sz, o), (sz, cz, o), (o, o, i)) @ m((i, o, o), (o, cx, -sx), (o, sx, cx)) @ m((cy, o, sy), (o, i, o), (-sy, o, cy))
