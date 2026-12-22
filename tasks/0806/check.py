"""Study 0806: the faults an eye may miss, in numbers. Cow: how far a standing hoof slides and whether a hoof goes into the
ground. Gull: wings through the body in any pose. ``~/venv/bin/python tasks/0806/check.py``"""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cow, gull, life  # noqa: E402,E401

out = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
rest = cow.build(bpy, voxel=0.028)
P, F, W, R = rest
hoof = {n: np.where((R == 1) & (np.sign(P[:, 1]) == (1 if n[1] == "L" else -1)) & ((P[:, 0] > 0) == (n[0] == "F")))[0] for n in cow.ORDER}
K = life.WALK
track = {n: [] for n in hoof}
for f in range(2 * K):
    p = cow.pose(rest, phase=(f % K) / K)[0]
    for n, idx in hoof.items():
        q = p[idx]
        low = q[:, 2].min()
        track[n].append((q[:, 0].mean() + cow.STRIDE * f / K, low, ((f / K - cow.ORDER[n]) % 1.0) < cow.STANCE - 0.02))
slip, lift = [], []
for n, t in track.items():
    t = np.array(t)
    on = t[:, 2] > 0
    run = []
    for k in range(len(t)):
        if on[k]:
            run.append(t[k, 0])
            lift.append(t[k, 1])
        elif run:
            slip.append(max(run) - min(run))
            run = []
out["cow_hoof_slip_mm"] = round(1000 * max(slip), 1)
out["cow_hoof_above_ground_while_standing_mm"] = round(1000 * max(lift), 1)
# the wing's outer half must stay outside the body's shape in every flying pose
worst = 1e9
A = np.array(gull.FLIGHT)
for amp in (0.45, 1.0, 1.35):
    for i in range(24):
        b = gull.Buf()
        gull.wing(b, 1, {**dict(fold=0.0, neck=0.0, legs=0.0), **gull.flap(i / 24, amp)})
        p = np.concatenate(b.p)
        p = p[p[:, 1] > 0.16]
        w, h, z = (np.interp(p[:, 0], A[:, 0], A[:, j]) for j in (2, 3, 1))
        worst = min(worst, float(np.sqrt((p[:, 1] / w) ** 2 + ((p[:, 2] - z) / h) ** 2).min()))
out["gull_outer_wing_from_body_axis_in_body_radii"] = round(worst, 2)
m, f, c = gull.mesh({})
out["gull_span_m"], out["gull_length_m"] = round(float(np.ptp(m[:, 1])), 2), round(float(np.ptp(m[:, 0])), 2)
out["triangles"] = {"gull near": sum(len(q) - 2 for q in f), "gull far": sum(len(q) - 2 for q in gull.lite({})[1]),
                    "cow": sum(len(q) - 2 for q in cow.pose(rest)[1])}
print(json.dumps(out, indent=1))
