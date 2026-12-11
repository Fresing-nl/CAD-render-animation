"""Independent check, floaters claim (e): the "body" fast water reading against the exact reading, with my own points.

Bodies at any heading (their own points: the 54 patch middles of a real container / pallet box at a random yaw, small
roll and pitch), other seeds than water_read.py. Height error (m) and the water speed error (m/s) at the patches.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "floaters"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

out = {}
r = np.random.default_rng(20261210)
for tid in ("NORTH_SEA", "STORM"):
    spec = T.type_spec(tid)
    d = S.drawn(spec)
    ex, bd = F.Water(d, "exact"), F.Water(d, "body")
    ex8 = F.Water(d, "exact", steps=8)
    out[tid] = {"hs_m": S.hs_total(spec), "lam": d.lam}
    # is "exact" (4 Newton steps) itself converged? against 8 steps, and against core's Drawn.height
    x, y = r.uniform(-5000, 5000, 4000), r.uniform(-5000, 5000, 4000)
    e48 = ex.height(x, y, 123.4) - ex8.height(x, y, 123.4)
    core = np.array([d.height(float(a), float(b), 123.4) for a, b in zip(x[:300], y[:300])])
    out[tid]["exact_4_vs_8_newton_steps"] = {"rms_m": float(np.sqrt((e48 ** 2).mean())), "max_m": float(np.abs(e48).max())}
    out[tid]["exact_vs_core_Drawn_height_max_m"] = float(np.abs(core - ex.height(x[:300], y[:300], 123.4)).max())
    for label, size in (("container_6m", (6.06, 2.44, 2.59)), ("pallet_1.2m", (1.2, 0.8, 0.144)),
                        ("barge_30m", (30.0, 10.0, 3.0))):
        pc = F.box_patches(size, (0, 0, 0))[0]
        eh, eu, ew, hh = [], [], [], []
        for g in range(150):
            t0 = float(r.uniform(0, 3600))
            n = 30
            cx, cy = r.uniform(-3000, 3000, n), r.uniform(-3000, 3000, n)
            R = F.rot_zyx(r.uniform(-0.3, 0.3, n), r.uniform(-0.2, 0.2, n), r.uniform(-np.pi, np.pi, n))
            rx, ry, rz = F._rot_apply(R, np.broadcast_to(pc, (n,) + pc.shape))
            X, Y = cx[:, None] + rx, cy[:, None] + ry
            hc = ex.height(cx, cy, t0)
            Z = hc[:, None] + rz - 0.3 * size[2]
            x0, y0 = bd.rest_linear(X, Y, cx, cy, t0)
            hb, ub, vb, wb = bd.read(X.ravel(), Y.ravel(), Z.ravel(), t0, rest=(x0.ravel(), y0.ravel()))
            he, ue, ve, we = ex.read(X.ravel(), Y.ravel(), Z.ravel(), t0)
            eh.append(hb - he)
            eu.append(np.hypot(ub - ue, vb - ve))
            ew.append(wb - we)
            hh.append(he)
        eh, eu, ew, hh = (np.concatenate(a) for a in (eh, eu, ew, hh))
        out[tid][label] = {"points": int(eh.size), "height_rms_m": float(np.sqrt((eh ** 2).mean())),
                           "height_max_m": float(np.abs(eh).max()),
                           "height_p999_m": float(np.quantile(np.abs(eh), 0.999)),
                           "speed_rms_m_s": float(np.sqrt((eu ** 2).mean())), "speed_max_m_s": float(eu.max()),
                           "w_rms_m_s": float(np.sqrt((ew ** 2).mean())),
                           "sea_height_rms_m": float(hh.std())}
    print(tid, json.dumps(out[tid], indent=1), flush=True)
json.dump(out, open(os.path.join(HERE, "out_floaters_e.json"), "w"), indent=1)
