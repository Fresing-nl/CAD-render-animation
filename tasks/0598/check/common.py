"""Study 0598 – independent check of the drive prototype: shared helpers of check_fit.py and break_it.py.

Written by a tester that did not write ``proto/drivecore.py``. All distances here are brute force (every recorded
sample against every segment of a densely sampled line); nothing calls ``drivecore.deviation`` or the author's
``replay_error``.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.join(os.path.dirname(HERE), "proto")
sys.path.insert(0, PROTO)

import drivecore as DC                           # noqa: E402
from spec import CAR, TRUCK                      # noqa: E402

FPS = 25.0


# ---- the author's five drives, as inputs (same keys, same seed -> the same recordings as out/drive.json) --------------

def hold(key, a, b):
    return [(a, "press", key), (b, "release", key)]


def tap(key, t):
    return [(t, "press", key), (t + 0.05, "release", key)]


def author_ticks(rng, Tm, hz=60.0):
    t, out = 0.0, []
    while t < Tm:
        dt = max(1.0 / hz + rng.normal(0, 0.003) + (rng.uniform(0.04, 0.12) if rng.random() < 0.01 else 0.0), 0.004)
        t += dt
        out.append(dt)
    return out


def author_kinds():
    car = DC.WheeledModel(CAR, kind="car")
    truck = DC.WheeledModel(TRUCK, kind="truck")
    fork = DC.WheeledModel(CAR, kind="forklift", rear_steer=True, name="Rear-steer test machine")
    crane = DC.WheeledModel(TRUCK, kind="crane", crab_max=math.radians(20.0), name="Test crane carrier")
    crawler = DC.TrackedModel()
    K = []
    K.append(("car", car, 34.0, 0.05, hold("UP", 0.3, 6.0) + hold("LEFT", 3.0, 5.2) + hold("UP", 7.0, 12.0)
              + hold("RIGHT", 8.0, 10.5) + hold("LEFT", 12.5, 14.0) + hold("DOWN", 14.5, 22.0)
              + hold("RIGHT", 18.5, 21.0) + hold("UP", 22.5, 29.0) + hold("LEFT", 24.0, 26.5) + hold("DOWN", 30.0, 33.0)))
    K.append(("truck", truck, 46.0, 0.10, hold("UP", 0.3, 9.0) + hold("RIGHT", 4.0, 8.0) + hold("UP", 11.0, 18.0)
              + hold("LEFT", 12.0, 16.5) + hold("DOWN", 19.0, 30.0) + hold("LEFT", 25.0, 29.0)
              + hold("UP", 31.0, 40.0) + hold("RIGHT", 33.0, 37.0) + hold("DOWN", 41.0, 45.0)))
    K.append(("forklift", fork, 30.0, 0.05, hold("UP", 0.3, 3.0) + hold("LEFT", 1.5, 4.0) + hold("DOWN", 4.5, 11.0)
              + hold("RIGHT", 7.5, 10.0) + hold("UP", 11.5, 15.0) + hold("RIGHT", 12.0, 14.5) + hold("DOWN", 15.5, 22.0)
              + hold("LEFT", 18.0, 21.0) + hold("UP", 22.5, 25.0) + hold("DOWN", 26.0, 29.0)))
    K.append(("crane (crab)", crane, 44.0, 0.10, hold("UP", 0.3, 5.0) + hold("Q", 6.0, 16.0) + hold("UP", 7.0, 14.0)
              + hold("UP", 18.0, 24.0) + hold("LEFT", 19.0, 23.0) + hold("E", 26.0, 36.0) + hold("UP", 27.0, 33.0)
              + hold("DOWN", 37.0, 43.0)))
    K.append(("tracked", crawler, 150.0, 0.10,
              tap("UP", 1.0) + tap("UP", 1.5) + tap("UP", 2.0) + tap("UP", 2.5) + tap("UP", 3.0)
              + tap("UP", 3.5) + tap("UP", 4.0) + tap("UP", 4.5) + tap("UP", 5.0) + tap("UP", 5.5)
              + hold("LEFT", 30.0, 50.0) + hold("SPACE", 70.0, 76.0) + hold("A", 78.0, 93.0)
              + tap("UP", 96.0) + tap("UP", 96.5) + tap("UP", 97.0) + tap("UP", 97.5) + tap("UP", 98.0)
              + hold("RIGHT", 110.0, 125.0) + hold("SPACE", 140.0, 149.0)))
    return K


def author_recordings():
    """(name, model, tol, samples) – the recordings of measure_drive.py (seed 11, the kinds in its order)."""
    rng = np.random.default_rng(11)
    out = []
    for name, model, secs, tol, ev in author_kinds():
        tk = author_ticks(rng, secs)
        out.append((name, model, tol, DC.play(model, ev, secs, hz_ticks=tk)))
    return out


# ---- brute-force geometry ---------------------------------------------------------------------------------------------

def dist_to_polyline(pts, line, chunk=400):
    """For each point: (distance, index of the nearest segment, share along it) to the polyline ``line`` (m x 2).
    Every point against every segment."""
    pts = np.asarray(pts, float)
    a, b = line[:-1], line[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-18)
    d_out = np.empty(len(pts))
    i_out = np.empty(len(pts), int)
    f_out = np.empty(len(pts))
    for k in range(0, len(pts), chunk):
        p = pts[k:k + chunk]
        ap = p[:, None, :] - a[None, :, :]
        f = np.clip((ap * ab[None]).sum(2) / L2[None], 0.0, 1.0)
        q = a[None] + f[..., None] * ab[None]
        d = np.linalg.norm(p[:, None, :] - q, axis=2)
        j = d.argmin(1)
        r = np.arange(len(p))
        d_out[k:k + chunk], i_out[k:k + chunk], f_out[k:k + chunk] = d[r, j], j, f[r, j]
    return d_out, i_out, f_out


def dense_curve(piece, step=0.02):
    """The piece's curve as a polyline every ``step`` m, with metres along and my own curvature (finite differences
    of the direction over +-0.5 m)."""
    cv = piece.curve()
    n = max(int(cv.length / step), 2)
    s = np.linspace(0.0, cv.length, n + 1)
    xy = cv.point(s)
    return cv, s, xy


def curvature_at(xy, s, s0, span=0.5):
    i0 = int(np.searchsorted(s, max(s0 - span, 0.0)))
    i1 = int(min(np.searchsorted(s, min(s0 + span, s[-1])), len(s) - 1))
    im = int(min(np.searchsorted(s, s0), len(s) - 1))
    if i0 >= im or im >= i1:
        return 0.0
    d0 = xy[im] - xy[i0]
    d1 = xy[i1] - xy[im]
    a = math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0[0] * d1[0] + d0[1] * d1[1])
    return a / max(0.5 * (s[i1] - s[i0]), 1e-9)


def wrap(a):
    return (np.asarray(a) + math.pi) % (2 * math.pi) - math.pi


def moved(smp):
    return float(np.hypot(np.diff(smp[:, 1]), np.diff(smp[:, 2])).sum())


def track_at(trk, t):
    """The planned place at moment(s) t (held at its last place after the track's end)."""
    return np.column_stack([np.interp(t, trk.t, trk.x), np.interp(t, trk.t, trk.y)])


def finite_track(trk):
    return all(np.isfinite(getattr(trk, k)).all() for k in ("t", "x", "y", "heading", "u", "v", "r", "s"))
