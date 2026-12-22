"""The second end of a cable that comes off a spool (prep 0532g, study 0532 note n3): the cable is finite. No Blender.

The cable is solved as always, from the spool to the sea. Once more is paid out than was on the spool, its end has come
off and runs along the same route: ``trim`` cuts the drawn cable at ``tail`` metres from the spool (every moment keeps
its number of points: those the end has passed are spread over the first piece after it). Units: whatever the points
have; ``s`` and ``tail`` in one unit."""

from __future__ import annotations

import numpy as np


def tail_of(pay, off_at):
    """Metres from where the cable leaves its spool to its end (0 while it is still on it)."""
    return np.maximum(np.asarray(pay, dtype=float) - float(off_at), 0.0)


def place_at(points, s, tail):
    """(F, 3): the point ``tail`` along each moment's cable (``points`` (F, n, 3), ``s`` (F, n))."""
    points, s = np.asarray(points, float), np.asarray(s, float)
    tail = np.broadcast_to(np.asarray(tail, float), s.shape[:1])
    n = s.shape[1]
    j = np.clip((s <= tail[:, None]).sum(axis=1) - 1, 0, n - 2)
    f = np.arange(len(s))
    ds = s[f, j + 1] - s[f, j]
    t = np.clip((tail - s[f, j]) / np.where(ds > 0.0, ds, 1.0), 0.0, 1.0)
    return points[f, j] + t[:, None] * (points[f, j + 1] - points[f, j])


def trim(points, s, tail):
    """(points, s) from the end at ``tail`` on; a moment with tail 0 is returned as it is, bit for bit."""
    points, s = np.array(points, float), np.array(s, float)
    tail = np.broadcast_to(np.asarray(tail, float), s.shape[:1])
    cut = np.flatnonzero(tail > 0.0)
    if not len(cut):
        return points, s
    at = place_at(points[cut], s[cut], tail[cut])
    n = s.shape[1]
    for k, f in enumerate(cut):
        j = int(np.searchsorted(s[f], tail[f], side="right"))       # the first point past the end
        j = min(max(j, 1), n - 1)
        t = np.arange(j) / float(j)
        s1, p1 = s[f, j], points[f, j].copy()
        points[f, :j] = at[k] + t[:, None] * (p1 - at[k])
        s[f, :j] = tail[f] + t * (s1 - tail[f])
    return points, s


def passed(first, counts, s, tail):
    """(F, W) bool: the end has gone past the whole arc on each wheel (the cable is no longer on it)."""
    s = np.asarray(s, float)
    last = np.asarray(first, int) + np.asarray(counts, int) - 1
    return s[:, last] <= np.asarray(tail, float).reshape(-1, 1)


def pad(points, s, n: int, lead: int):
    """The same cable with ``n`` points, ``lead`` of the extra ones on its first piece and the rest on its last."""
    points, s = np.asarray(points, float), np.asarray(s, float)
    extra = n - s.shape[1]
    lead = int(min(max(lead, 0), extra))
    back = extra - lead
    out_p, out_s = [], []
    if lead:
        t = np.arange(lead + 1) / (lead + 1.0)
        out_p.append(points[:, :1] + t[None, :, None] * (points[:, 1:2] - points[:, :1]))
        out_s.append(s[:, :1] + t[None] * (s[:, 1:2] - s[:, :1]))
        points, s = points[:, 1:], s[:, 1:]
    if back:
        t = np.arange(1, back + 1) / (back + 1.0)
        end_p, end_s = points[:, -1:], s[:, -1:]
        a_p, a_s = points[:, -2:-1], s[:, -2:-1]
        out_p += [points[:, :-1], a_p + t[None, :, None] * (end_p - a_p), end_p]
        out_s += [s[:, :-1], a_s + t[None] * (end_s - a_s), end_s]
    else:
        out_p.append(points)
        out_s.append(s)
    return np.concatenate(out_p, axis=1), np.concatenate(out_s, axis=1)
