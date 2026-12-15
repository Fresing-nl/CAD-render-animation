"""The sea cut-away grown so the camera sees the hanging cable and the touch-down (task 0532d, owner note n6; prep
0532d's measured ``tasks/0532d_prep/cutaway_fit.py``). No Blender. World metres; a box is the dict of
``paths_sea.cut_box``: {"origin": (x, y) its front middle, "dir": (ux, uy) aft, "length", "width"}."""
from __future__ import annotations

import numpy as np


def frame(box):
    o = np.array(box["origin"], float)[:2]
    u = np.array(box["dir"], float)[:2]
    u = u / max(float(np.linalg.norm(u)), 1e-12)
    v = np.array([-u[1], u[0]])
    return o, u, v


def crossings(cam, pts, waterline: float) -> np.ndarray:
    """(n, 2): where the lines from the camera (3,) to the points under water (n, 3) cross the water's surface; the
    camera must be above the water (else: no crossing – nothing of the sea's surface lies between)."""
    cam = np.asarray(cam, float)
    p = np.asarray(pts, float).reshape(-1, 3)
    p = p[p[:, 2] < waterline]
    if cam[2] <= waterline + 1e-6 or not len(p):
        return np.zeros((0, 2))
    t = (cam[2] - waterline) / (cam[2] - p[:, 2])
    return (cam[None, :] + t[:, None] * (p - cam[None, :]))[:, :2]


def seen(box, cam, pts, waterline: float) -> np.ndarray:
    """(n,) bool for the points under water: seen through the box."""
    p = np.asarray(pts, float).reshape(-1, 3)
    n = int((p[:, 2] < waterline).sum())
    q = crossings(cam, p, waterline)
    if len(q) != n:                             # a camera at or under the water: nothing seen through the box
        return np.zeros(n, bool)
    o, u, v = frame(box)
    d = q - o
    a, b = d @ u, d @ v
    return (a >= -1e-9) & (a <= box["length"] + 1e-9) & (np.abs(b) <= box["width"] / 2 + 1e-9)


def fit(box, cams, pts, waterline: float, margin: float = 2.0, most: float = 4.0) -> dict:
    """Today's box grown (never shrunk, never forward under the hull) so that every crossing of the cameras' lines
    to ``pts`` lies ``margin`` inside it. ``most``: at most this many times today's width and length (a camera almost
    at the water's surface would ask for a box kilometres wide: past that, the box stops – the cable is then partly
    hidden, and said so)."""
    o, u, v = frame(box)
    a0, a1 = 0.0, float(box["length"])
    b0, b1 = -float(box["width"]) / 2, float(box["width"]) / 2
    for cam in cams:
        q = crossings(cam, pts, waterline)
        if not len(q):
            continue
        d = q - o
        a, b = d @ u, d @ v
        a1 = max(a1, float(a.max()) + margin)
        b0, b1 = min(b0, float(b.min()) - margin), max(b1, float(b.max()) + margin)
    L, W = float(box["length"]), float(box["width"])
    capped = a1 > most * L + 1e-9 or b0 < -most * W / 2 - 1e-9 or b1 > most * W / 2 + 1e-9
    a1 = min(a1, most * L)
    b0, b1 = max(b0, -most * W / 2), min(b1, most * W / 2)
    centre = o + u * a0 + v * (0.5 * (b0 + b1))
    return {"origin": (float(centre[0]), float(centre[1])), "dir": (float(u[0]), float(u[1])),
            "length": float(a1 - a0), "width": float(b1 - b0), "capped": bool(capped)}


def seen_share(box, cams, pts, waterline: float) -> float:
    """0 … 1: the share of the points under water seen through ``box`` from every camera (the worst camera)."""
    p = np.asarray(pts, float).reshape(-1, 3)
    if not len(p[p[:, 2] < waterline]):
        return 1.0
    worst = 1.0
    for cam in cams:
        if float(np.asarray(cam, float)[2]) <= waterline + 1e-6:
            return 0.0
        worst = min(worst, float(np.mean(seen(box, cam, p, waterline))))
    return worst
