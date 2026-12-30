"""Poses of a train as few keys (task 0905e2). No Blender.

    keep = blocks(rows, tol)              # rows n x c, tol per column: which rows to key so that straight lines between them pass every row
    rows = wheel(axes, roll)              # a wheelset's three angles, its roll as one number that runs on for ever

60 wagons over 5 km are 400 objects with 5,000 moments each. ``thin_keys.thin`` walks one curve key by key; ``blocks`` halves all of an
object's curves together, whole arrays at a time: some more keys, a hundredth of the time.
"""

from __future__ import annotations

import numpy as np

LONGEST = 9                 # a stretch between two keys is at most 2 ** 9 rows


def blocks(rows, tol) -> np.ndarray:
    """The numbers of the rows to keep; the first and the last are always among them."""
    v = np.asarray(rows, float)
    v = v.reshape(len(v), -1)
    n = len(v)
    if n < 3:
        return np.arange(n)
    v = v / np.broadcast_to(np.asarray(tol, float), v.shape[1:])
    if float(np.ptp(v, axis=0).max()) <= 1.0:              # it stands still
        v0 = v[0] + (v[-1] - v[0]) * np.linspace(0.0, 1.0, n)[:, None]
        if float(np.abs(v - v0).max()) <= 1.0:
            return np.array([0, n - 1])
    todo = np.ones(n - 1, bool)                            # the gaps between rows that no straight line covers yet
    keep = np.zeros(n, bool)
    keep[0] = keep[-1] = True
    at = np.arange(n - 1)
    for k in range(min(LONGEST, int(np.ceil(np.log2(n - 1)))), 0, -1):
        step = 1 << k
        a = at // step * step
        b = np.minimum(a + step, n - 1)
        u = ((at - a) / (b - a))[:, None]
        off = np.abs(v[a] + (v[b] - v[a]) * u - v[:-1]).max(axis=1)
        good = np.maximum.reduceat(off, np.arange(0, n - 1, step)) <= 1.0
        mine = good[a // step] & todo
        keep[a[mine]] = keep[b[mine]] = True
        todo &= ~mine
    i = np.nonzero(todo)[0]
    keep[i] = keep[i + 1] = True
    return np.nonzero(keep)[0]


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
