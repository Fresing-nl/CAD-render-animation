"""Study 0597, piece R, item 1: study 0312's measurements re-run on today's main.

Uses 0312's prototype unchanged (``vessels_proto/`` = a copy of ``tools/vessels_proto`` of branch
``task/0312-study-vessels-on-the-sea``; only drive.py's ``sys.path`` line changed: the folder is two levels deeper).
Timed parts: run as ``taskset -c 0 ~/venv/bin/python round1.py`` (median of REPEATS).

Writes ``results/round1.json``: per item 0312's number (from 0312's own ``out/*.json``, copied as
``vessels_proto/out_0312_*.json``), today's, and the ratio.
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

from vessels_proto import drive as D, hulls, presets as P  # noqa: E402
from vessels_proto.measure_presets import hull_of  # noqa: E402  (runs 0312's script once: writes its out/)
from fresing_render.core import sea as S, sea_types as ST  # noqa: E402

REPEATS = 5
OLD = {k: json.load(open(os.path.join(HERE, "vessels_proto", f"out_0312_{k}.json")))
       for k in ("presets", "drive", "pushon")}


def timed(fn, n=REPEATS):
    ts, out = [], None
    for _ in range(n):
        t = time.perf_counter()
        out = fn()
        ts.append(time.perf_counter() - t)
    return out, statistics.median(ts)


def hydro_rows():
    rows = []
    old = {r["key"]: r for r in OLD["presets"]}
    for p in P.KINDS:
        v, f = hull_of(p)
        r, sec = timed(lambda: P.apply(p, v, f))
        o = old[p.key]
        row = {"key": p.key, "tris": int(len(f)), "closed_volume_m3": hulls.volume(v, f), "ms_today": sec * 1000,
               "ms_0312": o["ms"]}
        for k in ("draught", "waterline_z", "cb", "kb", "bmt", "gm", "kg_share", "heave_period"):
            row[k + "_today"] = r[k]
            row[k + "_0312"] = o[k]
        row["same_numbers"] = all(abs(r[k] - o[k]) < 1e-6 for k in ("draught", "cb", "kb", "bmt", "gm"))
        rows.append(row)
        print(p.key, f"draught {r['draught']:.2f} Cb {r['cb']:.2f} KB {r['kb']:.2f} BM {r['bmt']:.2f} "
                     f"GM {r['gm']:.2f} KG/depth {r['kg_share']:.2f}  {sec*1000:.0f} ms (0312 {o['ms']:.0f})")
    return rows


def drive_numbers():
    import importlib
    md_src = open(os.path.join(HERE, "vessels_proto", "measure_drive.py")).read()
    ev = eval(md_src.split("EV = ", 1)[1].split("\n\nctv", 1)[0])           # the scripted person, as 0312 wrote it
    ctv = P.BY_KEY["CTV"]
    m = D.Model.of(ctv)
    rec, sec = timed(lambda: D.drive(m, ev, 80.0))
    ep, ssec = timed(lambda: D.smooth(rec, ctv.length), 3)
    o = OLD["drive"]["drive"]
    out = {"drive": {"sim_ms_per_simulated_s_today": sec / 80 * 1000, "sim_ms_per_simulated_s_0312": o["sim_ms_per_s"],
                     "smooth_ms_today": ssec * 1000, "smooth_ms_0312": o["smooth_ms"],
                     "samples": len(rec), "path_points": len(ep.points), "speed_keys": len(ep.speed_keys),
                     "crab_keys": len(ep.crab_keys), "max_off_m": ep.max_off, "mean_off_m": ep.mean_off,
                     "length_m": float(ep.path.length), "top_knots": float(rec[:, 4].max() / D.KNOT),
                     "0312": {k: o[k] for k in ("samples", "path_points", "speed_keys", "crab_keys", "max_off_m",
                                                "mean_off_m", "length_m", "top_knots")}},
           "follow": {}}
    drawn = np.array([(0, 0), (120, 0), (200, 40), (230, 120), (200, 190), (120, 210), (60, 260)], float)
    for key, kn in (("TUG", 9), ("PSV", 11), ("CTV", 20)):
        mm = D.Model.of(P.BY_KEY[key])
        (r, notes, dense), sec = timed(lambda: D.follow(mm, drawn, kn), 3)
        out["follow"][key] = {"seconds_today": float(r[-1, 0]), "notes_today": notes, "ms_today": sec * 1000,
                              "seconds_0312": OLD["drive"]["follow"][key]["seconds"],
                              "notes_0312": OLD["drive"]["follow"][key]["notes"],
                              "ms_0312": OLD["drive"]["follow"][key]["ms"], "r_min": mm.r_min}
        print(key, notes)
    return out


def bow_motion(height_fn, t_end=120.0, dt=0.1):
    """0312's push-on measure: a plane fitted to the water under 80 % of the CTV's waterplane (9 x 5 points), its
    height at the bow (x = L/2) – how much the bow would go up and down if it followed the water. Heading +x."""
    ctv = P.BY_KEY["CTV"]
    L, B = ctv.length * 0.8, ctv.beam * 0.8
    U, V = np.meshgrid(np.linspace(-L / 2, L / 2, 9), np.linspace(-B / 2, B / 2, 5), indexing="ij")
    A_ = np.column_stack([np.ones(U.size), U.ravel(), V.ravel()])
    pinv = np.linalg.pinv(A_)
    zs = []
    for t in np.arange(0, t_end, dt):
        H = height_fn(U.ravel(), V.ravel(), t)
        c = pinv @ H
        zs.append(c[0] + c[1] * ctv.length / 2)
    zs = np.array(zs)
    return {"bow_up_down_m": float(zs.max() - zs.min()), "bow_speed_max_ms": float(np.abs(np.diff(zs)).max() / dt),
            "bow_std_m": float(zs.std())}


def pushon():
    out = {}
    for bft in (3.0, 4.0, 5.0):
        comps = S.components(bft, 20.0)
        r = bow_motion(lambda x, y, t: S.height(x, y, t, comps))
        r["hs"] = S.hs(comps)
        o = OLD["pushon"][f"bft{bft:g}"]
        r["0312"] = o
        r["same_as_0312"] = abs(r["bow_up_down_m"] - o["bow_up_down_m"]) < 1e-6
        # the same wind sea as a Spec (today's way: Hs + Tp + gamma of the wind sea, 64 rows, crest push 0.5)
        hs, tp, gamma = S.wind_sea(bft)
        for chop in (0.0, 0.5):
            d = S.drawn(S.Spec(hs=hs, tp=tp, gamma=gamma, toward=20.0, chop=chop))
            r2 = bow_motion(d.height)
            r2.update(hs=hs, tp=tp, lam=d.lam, rows=len(d.rows))
            r[f"as_spec_chop{chop:g}"] = r2
        out[f"bft{bft:g}"] = r
        print("Bft", bft, r["bow_up_down_m"], r["as_spec_chop0.5"]["bow_up_down_m"])
    for tid in ("NORTH_SEA", "BALTIC", "ATLANTIC", "STORM"):
        spec = ST.type_spec(tid)
        d = S.drawn(spec)
        r, sec = timed(lambda: bow_motion(d.height), 1)
        r.update(hs_total=S.hs_total(spec), lam=d.lam, rows=len(d.rows), ms_per_frame_45_points=sec / 1200 * 1000)
        out[tid] = r
        print(tid, r)
    return out


if __name__ == "__main__":
    res = {"machine": "web machine, 4 cores, run on core 0 (taskset -c 0)", "repeats": REPEATS}
    res["hydrostatics"] = hydro_rows()
    res.update(drive_numbers())
    res["pushon"] = pushon()
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "results", "round1.json"), "w"), indent=1, default=float)
    print("written results/round1.json")
