"""What reading the water "as drawn" costs (study 0597, piece F).

(a) exact: the drawn height – the crest push undone by 4 Newton steps (as ``core/sea.Drawn.height``);
(a2) the same with 2 Newton steps;
(b) plain: the sines at the point itself, no crest push;
(c) body: one Newton solve per body at its centre, its patches' rest points by the drawn map's Jacobian there.
Errors of (a2) and (b) against (a) on the North Sea and the Storm type (height in m, rms and largest, over 20,000
random points in 1 km x 1 km and 10 minutes; the orbital speed at the surface too), and the cost of one read of
5,400 points (100 floaters x 54 patches) in each mode. Also checks floaters2.Water against core/sea.Drawn itself.
Timed: ``taskset -c 0 ~/venv/bin/python water_read.py`` (median of 7). Writes results/water_read.json.
"""
import json
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402


def main():
    out = {}
    r = np.random.default_rng(5)
    n = 20000
    x, y = r.uniform(0, 1000, n), r.uniform(0, 1000, n)
    tt = r.uniform(0, 600, n)
    for tid in ("NORTH_SEA", "STORM"):
        spec = T.type_spec(tid)
        d = S.drawn(spec)
        ex = F.Water(d, "exact")
        e2 = F.Water(d, "exact", steps=2)
        pl = F.Water(d, "plain")
        he, h2, hp, ue, up = (np.empty(n) for _ in range(5))
        # Water takes one t per read: the points in 200 groups of moments
        groups = np.array_split(np.argsort(tt), 200)
        for g in groups:
            t0 = float(np.median(tt[g]))
            tt[g] = t0
            he[g] = ex.height(x[g], y[g], t0)
            h2[g] = e2.height(x[g], y[g], t0)
            hp[g] = pl.height(x[g], y[g], t0)
            ue[g] = ex.read(x[g], y[g], he[g], t0)[1]
            up[g] = pl.read(x[g], y[g], hp[g], t0)[1]
        ref = d.height(x[:400], y[:400], tt[:400])
        hs = S.hs_total(spec)
        out[tid] = {"hs_m": hs, "crest_push_lam": d.lam,
                    "check_vs_core_Drawn_height_max_m": float(np.abs(ref - he[:400]).max()),
                    "two_newton_steps": {"rms_m": float(np.sqrt(np.mean((h2 - he) ** 2))),
                                         "max_m": float(np.abs(h2 - he).max())},
                    "plain_sines": {"rms_m": float(np.sqrt(np.mean((hp - he) ** 2))),
                                    "max_m": float(np.abs(hp - he).max()),
                                    "rms_share_of_hs": float(np.sqrt(np.mean((hp - he) ** 2)) / hs),
                                    "surface_speed_rms_m_s": float(np.sqrt(np.mean((up - ue) ** 2)))}}
        print(tid, out[tid])
        # (c) "body": one Newton solve per body centre, the patches by the Jacobian there – container-sized (+-3 m)
        # and pallet-sized (+-0.6 m) bodies, 54 patch points each
        bd = F.Water(d, "body")
        # round 2: any heading (the checker found the numbers worse than an x-aligned test said), the water speed too,
        # a 30 m barge, and the fix: one Newton step per patch after the body's linear guess ("refined")
        for label, half in (("body_mode_container_6m", 3.0), ("body_mode_pallet_1m", 0.6), ("body_mode_barge_30m", 15.0)):
            errs = {"linear": [], "refined": []}
            uerr = {"linear": [], "refined": []}
            for g in range(60):
                t0 = 7.3 * g
                cx, cy = r.uniform(0, 1000, 20), r.uniform(0, 1000, 20)
                a = r.uniform(0, 2 * np.pi, 20)[:, None]
                lx, ly = r.uniform(-half, half, (20, 54)), r.uniform(-half / 2.5, half / 2.5, (20, 54))
                X = cx[:, None] + np.cos(a) * lx - np.sin(a) * ly
                Y = cy[:, None] + np.sin(a) * lx + np.cos(a) * ly
                Z = np.full(X.size, -0.4)
                he, ue, ve, _ = ex.read(X.ravel(), Y.ravel(), Z, t0)
                x0, y0 = bd.rest_linear(X, Y, cx, cy, t0)
                x0, y0 = x0.ravel(), y0.ravel()
                for how in ("linear", "refined"):
                    if how == "refined":
                        x0, y0 = bd.rest(X.ravel(), Y.ravel(), t0, start=(x0, y0), steps=1)
                    hb, ub, vb, _ = bd.read(X.ravel(), Y.ravel(), Z, t0, rest=(x0, y0))
                    errs[how].append(hb - he)
                    uerr[how].append(np.hypot(ub - ue, vb - ve))
            for how in ("linear", "refined"):
                e_ = np.concatenate(errs[how])
                u_ = np.concatenate(uerr[how])
                out[tid]["%s_%s" % (label, how)] = {"rms_m": float(np.sqrt(np.mean(e_ ** 2))),
                                                    "max_m": float(np.abs(e_).max()),
                                                    "speed_rms_m_s": float(np.sqrt(np.mean(u_ ** 2))),
                                                    "speed_max_m_s": float(u_.max())}
        # cost of one read of 5,400 points (100 floaters x 54 patches), 64 rows
        pts = 5400
        px, py, pz = r.uniform(0, 300, pts), r.uniform(0, 300, pts), np.zeros(pts)
        cost = {}
        for name, w in (("exact_4_steps", ex), ("exact_2_steps", e2), ("plain", pl), ("body", bd)):
            ts = []
            for k in range(7):
                t0 = time.perf_counter()
                if name == "body":
                    cx, cy = px[::54], py[::54]
                    X, Y = px.reshape(100, 54), py.reshape(100, 54)
                    x0, y0 = w.rest_linear(X, Y, cx, cy, 10.0 + k)
                    x0, y0 = w.rest(px, py, 10.0 + k, start=(x0.ravel(), y0.ravel()), steps=1)   # round 2: refined
                    w.read(px, py, pz, 10.0 + k, rest=(x0, y0))
                else:
                    w.read(px, py, pz, 10.0 + k)
                ts.append(time.perf_counter() - t0)
            cost[name] = statistics.median(ts) * 1000
        out[tid]["ms_per_read_of_5400_points"] = cost
        print(cost)
    out["timing"] = "median of 7, 1 core (taskset -c 1 in round 2) of the shared 4-core web machine; 64 rows"
    json.dump(out, open(os.path.join(HERE, "results", "water_read.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
