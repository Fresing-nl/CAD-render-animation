"""Machines, grounds and measures for the tests of a machine on track sets (task 0868a); no Blender."""
import math

import numpy as np

from fresing_render.core import track_ride as T

NOSE = 0.35


def shape(x, length=2.4, r=NOSE):
    a = np.radians([90, 75, 60, 45, 30, 15])
    q = [(r * math.sin(t), r - r * math.cos(t)) for t in a]
    return [(x - length / 2 - u, z) for u, z in q] + [(x - length / 2, 0.0), (x + length / 2, 0.0)] + \
        [(x + length / 2 + u, z) for u, z in q[::-1]]


def four(offsets=(0.6, -0.6), pivot=(0.0, 0.0, 0.8), at=((3, 2.5), (3, -2.5), (-3, 2.5), (-3, -2.5)), **k):
    """Four sets of tracks at ``offsets`` beside the middle of the set."""
    return T.Machine([T.Set((x + pivot[0], y + pivot[1], pivot[2]), [T.Track(y + d, 0.25, shape(x)) for d in offsets])
                      for x, y in at], **k)


def straight(length=22.0, speed=0.5, fps=25, sign=1.0):
    n = int(length / speed * fps) + 1
    return np.stack([sign * np.linspace(0, length, n), np.zeros(n)], 1), np.zeros(n)


def go(f, m=None, way=None, near=None):
    """(machine, Ride, Raster) over the ground z = f(x, y)."""
    m = m or four()
    xy, head = way or straight()
    g = T.Raster(lambda p, z: np.asarray(f(p[:, 0], p[:, 1]), float) + 0.0 * p[:, 0])
    return m, T.ride(m, xy, head, g, z0=f(xy[:, 0], xy[:, 1]) + 0.0 * xy[:, 0] if near is None else near), g


def touch(m, r, f, step=5, slack=0.04):
    """(most sunk, highest hanging) in metres over all tracks and frames, on the ground itself: a point counts as sunk by
    what is still under the ground ``slack`` to every side of it (at an upright edge a height says nothing). ``highest`` =
    the largest of the tracks' smallest gaps."""
    sunk, high = 0.0, 0.0
    fr = np.arange(0, len(r.place), step)
    for i, s in enumerate(m.sets):
        Rs = np.einsum("nij,njk->nik", r.place[fr][:, :3, :3], T._set_axes(r.tilt[fr, i], r.side[fr, i]))
        piv = np.asarray(s.pivot, float)
        at = r.place[fr][:, :3, 3] + np.einsum("nij,nj->ni", r.place[fr][:, :3, :3],
                                              piv + np.stack([0 * r.slide[fr, i], 0 * r.slide[fr, i], r.slide[fr, i]], 1))
        for t in s.tracks:
            pts = np.array([(x, t.y + w, z) for x, z in dense(t.shape) for w in (-t.half, 0.0, t.half)])
            P = at[:, None] + np.einsum("nij,mj->nmi", Rs, pts - piv)
            h = [f(P[..., 0] + a, P[..., 1] + b) for a in (-slack, 0.0, slack) for b in (-slack, 0.0, slack)]
            sunk = max(sunk, float((np.min(h, 0) - P[..., 2]).max()))
            high = max(high, float((P[..., 2] - np.max(h, 0)).min(1).max()))
    return sunk, high


def dense(sh, step=0.05):
    out = []
    for a, b in zip(sh, sh[1:]):
        n = max(int(math.hypot(b[0] - a[0], b[1] - a[1]) / step), 1)
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out + [sh[-1]]


def shake(r):
    """The largest change of a set's turning speed (degrees per frame per frame) and of the frame's height (mm)."""
    return (math.degrees(max(np.abs(np.diff(r.tilt, 2, axis=0)).max(), np.abs(np.diff(r.side, 2, axis=0)).max())),
            1000 * np.abs(np.diff(r.place[:, 2, 3], 2)).max())


def beach(x, y, up=1 / 20):
    return .12 * np.sin(x * .9) * np.cos(y * .7) + .05 * np.sin(2.3 * x + 1.1 * y) + .02 * np.sin(5 * x - 3 * y) + x * up
