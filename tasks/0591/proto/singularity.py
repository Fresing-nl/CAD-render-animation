"""Task 0591 prototype (branch only): two side experiments in NumPy.

1. A straight move whose tool passes close to the wrist's line-up (A5 = 0, a "wrist singularity"): how fast A4 and
   A6 must turn, against their top speeds, for passes 0.5° / 2° / 5° / 10° from it.
2. The numeric way (damped least squares) started cold (from all zeros, as a reader without the S / T bits would):
   for random reachable poses, how often it lands in the configuration the programmer taught.
"""
import math
import sys
import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import krl  # noqa: E402
import robot_kin as K  # noqa: E402


def wrist_pass(miss_deg, seconds=1.0, n=2001):
    # start and end: the tool turned +-20 deg about a horizontal axis, passing miss_deg beside the line-up
    q_mid = np.radians([0, 0, 40, 0, 0, 0])
    T_mid = K.fk(q_mid)
    out = []
    Ra = K.rz(np.radians(0)) @ K.rx(np.radians(miss_deg))
    T_a = T_mid.copy(); T_b = T_mid.copy()
    T_a[:3, :3] = T_mid[:3, :3] @ Ra @ K.ry(np.radians(-20))
    T_b[:3, :3] = T_mid[:3, :3] @ Ra @ K.ry(np.radians(20))
    qa_, qb_ = krl.quat(T_a[:3, :3]), krl.quat(T_b[:3, :3])
    u = np.linspace(0, 1, n)
    Q = krl.slerp(qa_, qb_, u)
    T = np.repeat(T_mid[None], n, 0)
    T[:, :3, :3] = krl.qmat(Q)
    q0, ok = K.pick(T[:1], near=q_mid[None])
    qs, ok = K.pick_path(T, q0[0])
    sp = np.abs(np.diff(qs, axis=0)) / (seconds / (n - 1))
    ratio = sp.max(0) / np.radians(K.SPEED_DEG)
    return ratio


rng = np.random.default_rng(7)
print("1. tool turns 40 deg in 1 s, passing the wrist line-up at:")
for miss in (10, 5, 2, 0.5):
    r = wrist_pass(miss)
    print(f"   {miss:4} deg: A4 needs {r[3]:.2f} x its top speed, A6 {r[5]:.2f} x")

print("2. numeric way from all zeros, 200 random poses inside the limits:")
lo, hi = np.radians(K.LIMITS_DEG[:, 0]), np.radians(K.LIMITS_DEG[:, 1])
same = conv = 0
iters = []
N = 200
for _ in range(N):
    q = rng.uniform(lo, hi)
    q[3] = rng.uniform(-math.pi, math.pi); q[5] = rng.uniform(-math.pi, math.pi)
    T = K.fk(q)
    qn = np.zeros(6)
    for it in range(200):
        qn, err = K.dls_step(qn, T)
        if err < 1e-3:
            break
    Tn = K.fk(qn)
    good = np.linalg.norm(Tn[:3, 3] - T[:3, 3]) < 1e-2 and np.abs(Tn[:3, :3] - T[:3, :3]).max() < 1e-4
    conv += good
    iters.append(it + 1)
    if good and all(a == b for a, b in zip(K.config(qn), K.config(q))):
        same += 1
print(f"   reached the pose: {conv}/{N}; in the taught configuration: {same}/{N}; "
      f"steps median {np.median(iters):.0f}, max {max(iters)}")
