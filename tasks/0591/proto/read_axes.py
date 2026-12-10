"""Task 0591 prototype (branch only): a robot's numbers read from its six joint axes, in whatever pose it was drawn.

The app makes joints from round faces (a click, or 0590's finder). For a robot that gives six axis lines. From them,
and the flange face's middle, this reads the seven numbers ``robot_kin`` needs (shoulder height and offset, upper arm,
elbow offset, forearm, flange) and the angles the CAD file was drawn at – so the closed-form IK fits that very model.
Checked here on the invented robot drawn in random poses: every number back, and the pose of the flange.

The base frame's origin is the foot of A1 on the base's underside (``foot``); which way is + for each axis and where
its zero lies are the maker's (a robot sheet per type: not readable from geometry).
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import robot_kin as K  # noqa: E402


def closest(p1, d1, p2, d2):
    """Closest points of two lines and the distance between them."""
    d1, d2 = d1 / np.linalg.norm(d1), d2 / np.linalg.norm(d2)
    w = p1 - p2
    b = d1 @ d2
    den = 1 - b * b
    if den < 1e-12:                                   # parallel
        s, t = 0.0, w @ d2
    else:
        s = (b * (w @ d2) - (w @ d1)) / den
        t = (w @ d2) + s * b
    a, c = p1 + s * d1, p2 + t * d2
    return a, c, float(np.linalg.norm(a - c))


def read(axes, flange, foot):
    """axes: six (point, direction) in the CAD pose (mm); flange: the flange face's middle; foot: A1 at the base's
    underside. Returns the seven numbers and the CAD pose's joint angles (A6 = 0: its zero is the maker's)."""
    (p1, d1), (p2, d2), (p3, d3), (p4, d4), (p5, d5), (p6, d6) = [(np.asarray(p, float), np.asarray(d, float) /
                                                                     np.linalg.norm(d)) for p, d in axes]
    up = d1 if (d1 @ (p2 - foot)) >= 0 else -d1
    a1, a2, sx = closest(foot, up, p2, d2)            # A1 to A2: the shoulder's forward offset
    sz = float((a1 - foot) @ up)
    upper = closest(p2, d2, p3, d3)[2]                # A2 to A3: parallel lines
    e3, e4, eu = closest(p3, d3, p4, d4)              # A3 to A4: the elbow's offset
    wc, _w2, _ = closest(p4, d4, p5, d5)              # the wrist centre: A4 meets A5
    fore = float(np.linalg.norm(wc - e4))
    fl = float(np.linalg.norm(np.asarray(flange) - wc))
    nums = dict(SHOULDER_Z=sz, SHOULDER_X=sx, UPPER=upper, ELBOW_UP=eu, FOREARM=fore, FLANGE=fl)
    # the angles of the CAD pose, in robot_kin's sense
    fwd = a2 - a1
    fwd /= np.linalg.norm(fwd)
    x0 = np.array([1.0, 0.0, 0.0])
    q1 = np.arctan2(np.cross(x0, fwd) @ up, x0 @ fwd)
    on2, on3, _ = closest(p2, d2, p3, d3)
    arm = (on3 - on2) / np.linalg.norm(on3 - on2)    # the upper arm: from A2's line to A3's
    q2 = np.arctan2(arm @ fwd, arm @ up)
    fdir = (wc - e4) / np.linalg.norm(wc - e4)
    phi = np.arctan2(-(fdir @ up), fdir @ fwd)
    q3 = phi - q2
    R03 = K.rz(q1) @ K.ry(phi)
    y5 = R03.T @ d5                                  # = Rx(q4) y – or its opposite: the other wrist answer
    q4 = np.arctan2(y5[2], y5[1])
    a6 = (np.asarray(flange) - wc) / fl
    a6l = (R03 @ K.rx(q4)).T @ a6
    q5 = np.arctan2(-a6l[2], a6l[0])
    q = K._wrap(np.array([q1, q2, q3, q4, q5, 0.0]))
    return nums, q


def check(n=200, seed=5):
    rng = np.random.default_rng(seed)
    lo, hi = np.radians(K.LIMITS_DEG[:, 0]), np.radians(K.LIMITS_DEG[:, 1])
    worst_num, worst_pose = 0.0, 0.0
    truth = dict(SHOULDER_Z=K.SHOULDER_Z, SHOULDER_X=K.SHOULDER_X, UPPER=K.UPPER, ELBOW_UP=K.ELBOW_UP,
                 FOREARM=K.FOREARM, FLANGE=K.FLANGE)
    for _ in range(n):
        q = rng.uniform(lo, hi)
        q[5] = 0.0
        q[4] = np.sign(q[4]) * max(abs(q[4]), 0.05)    # not exactly lined up (A4 then means nothing)
        axes = [(o, d * rng.choice([-1, 1])) for o, d in K.frames(q)]   # a click gives either direction
        axes[0] = (axes[0][0], K.frames(q)[0][1])
        T = K.fk(q)
        nums, qr = read(axes, T[:3, 3], np.zeros(3))
        worst_num = max(worst_num, max(abs(nums[k] - truth[k]) for k in truth))
        worst_pose = max(worst_pose, float(np.linalg.norm(K.fk(qr)[:3, 3] - T[:3, 3])))
    return worst_num, worst_pose


if __name__ == "__main__":
    wn, wp = check()
    print(f"200 random CAD poses: the seven numbers back within {wn:.2e} mm; the flange point from the read angles "
          f"within {wp:.2e} mm")
