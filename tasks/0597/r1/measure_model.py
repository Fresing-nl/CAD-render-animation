"""Study 0597, piece R, items 2–4: the vessel Model behind DRIVE-API measured – cost, the S-bend per reference point
and per curve kind, the cross current, the DP hold, the stern track for the wake, the curve's meaning for a vessel.
Run: ``taskset -c 0 ~/venv/bin/python measure_model.py`` (timed parts: median of 5). Writes results/model.json,
results/reference.json, results/curve.json and img/*.png."""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive_standin as DS  # noqa: E402
from drive_vessel import FULL_HELM_DEG, KNOT, VesselModel  # noqa: E402
from vessels_proto import drive as D0, presets as P  # noqa: E402

RES = os.path.join(HERE, "results")
IMG = os.path.join(HERE, "img")
os.makedirs(RES, exist_ok=True)
os.makedirs(IMG, exist_ok=True)
G = 9.81
SBEND = np.array([(0, 0), (120, 0), (200, 40), (230, 120), (200, 190), (120, 210), (60, 260)], float)
RUNS = (("TUG", 9.0), ("CTV", 20.0), ("PSV", 11.0))
md_src = open(os.path.join(HERE, "vessels_proto", "measure_drive.py")).read()
EV = eval(md_src.split("EV = ", 1)[1].split("\n\nctv", 1)[0])     # 0312's scripted person at the keyboard


def med(fn, n=5):
    ts, out = [], None
    for _ in range(n):
        t = time.perf_counter()
        out = fn()
        ts.append(time.perf_counter() - t)
    return out, statistics.median(ts)


def hull_ends(tr, m):
    """Bow and stern middle points of a track (the reference point is x_ref ahead of midship)."""
    c, s = np.cos(tr.heading), np.sin(tr.heading)
    fb, fs = m.length / 2 - m.x_ref, m.length / 2 + m.x_ref
    return (np.column_stack([tr.x + fb * c, tr.y + fb * s]), np.column_stack([tr.x - fs * c, tr.y - fs * s]))


def dist_to_curve(curve, pts):
    return np.array([curve.locate(p)[1] for p in pts[::3]])


def heading_off(tr):
    return np.degrees((tr.heading - tr.curve.heading(tr.s) + np.pi) % (2 * np.pi) - np.pi)


def summary(tr, m):
    bow, stern = hull_ends(tr, m)
    inner = (tr.s > m.length) & (tr.s < tr.curve.length - m.length)          # the ends left out (the hull sticks out)
    bow, stern = bow[inner], stern[inner]
    moving = np.hypot(tr.u, tr.v) > 0.3
    ho = heading_off(tr)[moving]
    return {"seconds": float(tr.t[-1]), "off_mean_m": float(np.abs(tr.off).mean()),
            "off_max_m": float(np.abs(tr.off).max()),
            "bow_off_max_m": float(dist_to_curve(tr.curve, bow).max()),
            "stern_off_max_m": float(dist_to_curve(tr.curve, stern).max()),
            "heading_off_path_rms_deg": float(np.sqrt((ho ** 2).mean())),
            "heading_off_path_max_deg": float(np.abs(ho).max()),
            "share_heading_off_over_1_5_deg": float((np.abs(ho) > 1.5).mean()),
            "end_miss_m": float(np.hypot(tr.x[-1] - tr.curve.dense[-1, 0], tr.y[-1] - tr.curve.dense[-1, 1])),
            "notes": tr.notes}


# ---------------------------------------------------------------------------------------------------------------
def model_part():
    out = {}
    ctv = VesselModel(P.BY_KEY["CTV"])
    rec, sec = med(lambda: DS.record(ctv, EV, 80.0, ticks=[1 / 60]))
    out["record_80s_ctv"] = {"ms_per_simulated_s": sec / 80 * 1000, "samples": len(rec),
                             "note": "0312's scripted person replayed through ControlsMap + VesselModel, ticks 1/60 s,"
                                     " sub-steps <= 20 ms, 30 Hz rows"}
    # the same drive smoothed by 0312's smoothing (today's code): its columns -> 0312's record layout
    rec0 = np.column_stack([rec[:, 0], rec[:, 1], rec[:, 2], rec[:, 3], np.hypot(rec[:, 4], rec[:, 5]), rec[:, 7],
                            rec[:, 8]])
    ep = D0.smooth(rec0, ctv.length)
    out["record_80s_ctv"].update(path_points=len(ep.points), speed_keys=len(ep.speed_keys),
                                 crab_keys=len(ep.crab_keys), max_off_m=ep.max_off, mean_off_m=ep.mean_off,
                                 length_m=float(ep.path.length), top_knots=float(rec0[:, 4].max() / KNOT))
    np.save(os.path.join(RES, "ctv_drive_model.npy"), rec)
    np.save(os.path.join(RES, "ctv_drive_points.npy"), ep.points[:, :2])
    for key, kn in RUNS:
        m = VesselModel(P.BY_KEY[key])
        tr, sec = med(lambda: DS.plan(SBEND, m, cruise=kn * KNOT, curve_kind="spline"), 5)
        r = summary(tr, m)
        r.update(ms_plan=sec * 1000, ms_per_simulated_s=sec / tr.t[-1] * 1000, r_min_at_cruise=m.limits(kn * KNOT).r_min,
                 r_helm=m.R, planned_min_kn_inside=float(tr.planned[50:-400].min() / KNOT))
        out[f"sbend_{key}"] = r
        np.save(os.path.join(RES, f"sbend_{key}.npy"), np.column_stack([tr.t, tr.x, tr.y, tr.heading]))
        print(key, r["off_mean_m"], r["off_max_m"], r["seconds"], sec)
    # cross current: straight 1.5 km, 0.6 m/s from starboard to port
    cur = {}
    for key, kn in (("CTV", 10.0), ("PSV", 8.0), ("TUG", 6.0)):
        m = VesselModel(P.BY_KEY[key])
        tr = DS.plan(np.array([(0.0, 0.0), (1500.0, 0.0)]), m, cruise=kn * KNOT, surface=DS.Surface((0.0, 0.6)))
        mid = (tr.s > 400) & (tr.s < 1100)
        cur[key] = {"knots": kn, "crab_deg_mid": float(np.degrees(tr.heading[mid]).mean()),
                    "crab_deg_expected": -math.degrees(math.atan2(0.6, kn * KNOT)),
                    "off_mean_mid_m": float(np.abs(tr.off[mid]).mean()), "off_max_mid_m": float(np.abs(tr.off[mid]).max()),
                    "off_max_whole_m": float(np.abs(tr.off).max()),
                    "where_whole_max": "start (no speed yet: the current sets it off before the helm bites)"
                    if np.argmax(np.abs(tr.off)) < len(tr.off) / 2 else "end (stopping: drifts with the current)",
                    "seconds": float(tr.t[-1])}
        if key == "CTV":
            np.save(os.path.join(RES, "current_ctv.npy"), np.column_stack([tr.t, tr.x, tr.y, tr.heading, tr.off]))
        # the same without the flow in the pilot's Target (it would steer the heading, not the course)
    out["cross_current_0_6"] = cur
    # an S-bend in the current: the CTV
    m = VesselModel(P.BY_KEY["CTV"])
    tr = DS.plan(SBEND, m, cruise=20 * KNOT, surface=DS.Surface((0.0, 0.6)))
    out["sbend_CTV_current_0_6"] = summary(tr, m)
    np.save(os.path.join(RES, "sbend_ctv_current.npy"), np.column_stack([tr.t, tr.x, tr.y, tr.heading]))
    # DP hold in a current (PSV): stop from 6 kn, current 0.3 m/s across
    m = VesselModel(P.BY_KEY["PSV"])
    rec = DS.record(m, [(1.0, "press", "SPACE"), (1.1, "release", "SPACE")], 400.0,
                    start=m.start(0, 0, 0, 6 * KNOT), surface=DS.Surface((0.0, 0.3)))
    hold = (rec[:, 11].astype(int) & DS.FLAG_HOLD) > 0
    tail = rec[hold]
    settle = tail[tail[:, 0] > tail[0, 0] + 120]
    out["dp_hold_psv_current_0_3"] = {
        "t_hold_starts_s": float(tail[0, 0]),
        "drift_first_120s_max_m": float(np.hypot(tail[:, 1] - tail[0, 1], tail[:, 2] - tail[0, 2])
                                         [tail[:, 0] <= tail[0, 0] + 120].max()),
        "after_120s_max_m": float(np.hypot(settle[:, 1] - tail[0, 1], settle[:, 2] - tail[0, 2]).max()),
        "heading_max_deg": float(np.degrees(np.abs(tail[:, 3] - tail[0, 3])).max())}
    # the stern's track and its speed through the water for the wake, from the Track alone
    m = VesselModel(P.BY_KEY["PSV"])
    tr = DS.plan(SBEND, m, cruise=11 * KNOT, surface=DS.Surface((0.3, 0.0)))
    _, stern = hull_ends(tr, m)
    dt = np.diff(tr.t)
    vg = np.diff(stern, axis=0) / dt[:, None]                                   # over the ground, measured
    c, s = np.cos(tr.heading), np.sin(tr.heading)
    xs = m.length / 2 + m.x_ref
    us, vs = tr.u, tr.v - tr.r * xs                                            # through the water at the stern
    vw = np.column_stack([us * c - vs * s + tr.flow_x, us * s + vs * c + tr.flow_y])
    vmid = 0.5 * (vw[1:] + vw[:-1])
    err = np.hypot(*(vg - vmid).T)
    alloc = [m.allocate(*row, P.BY_KEY["PSV"].thrusters) for row in
             np.column_stack([tr.go, tr.steer, tr.side, tr.spin])[::150]]
    out["stern_from_track"] = {"psv_sbend_current_0_3": True,
                               "stern_speed_error_max_ms": float(err.max()), "stern_speed_mean_ms": float(np.hypot(*vg.T).mean()),
                               "allocation_example_every_5s": [[(round(a, 2), round(math.degrees(j))) for a, j in row]
                                                               for row in alloc[:6]]}
    return out


# ---------------------------------------------------------------------------------------------------------------
def reference_part():
    out = {}
    for key, kn in RUNS:
        for ref in ("midship", "pivot"):
            m = VesselModel(P.BY_KEY[key], ref)
            tr = DS.plan(SBEND, m, cruise=kn * KNOT, curve_kind="spline")
            r = summary(tr, m)
            # the midship point's distance from the path (what a user sees: the hull's middle)
            c, s = np.cos(tr.heading), np.sin(tr.heading)
            mid = np.column_stack([tr.x - m.x_ref * c, tr.y - m.x_ref * s])
            inner = (tr.s > m.length) & (tr.s < tr.curve.length - m.length)
            r["midship_off_max_m"] = float(dist_to_curve(tr.curve, mid[inner]).max())
            out[f"{key}_{ref}"] = r
            np.save(os.path.join(RES, f"ref_{key}_{ref}.npy"), np.column_stack([tr.t, tr.x, tr.y, tr.heading]))
            print(key, ref, round(r["off_mean_m"], 2), round(r["heading_off_path_rms_deg"], 2))
    # a steady turn: the drift angle at each point (heading vs the point's own way over the ground)
    st = {}
    for key, _ in RUNS:
        m = VesselModel(P.BY_KEY[key], "midship")
        s = m.start(0, 0, 0, m.u_cruise)
        for _ in range(int(300 / 0.02)):
            s = m.step(s, DS.Controls(go=(m.u_cruise / m.u_top) ** 2, steer=1.0), 0.02)
        st[key] = {"drift_deg_at_midship": math.degrees(math.atan2(s.v, s.u)),
                   "pivot_from_bow_share_of_L": 0.5 - (-s.v / s.r) / m.length if s.r else None}
    out["steady_turn"] = st
    return out


# ---------------------------------------------------------------------------------------------------------------
def curve_part():
    out = {}
    pts_ctv = np.load(os.path.join(RES, "ctv_drive_points.npy")) if os.path.exists(
        os.path.join(RES, "ctv_drive_points.npy")) else None
    sets = {"sbend": (SBEND, (("TUG", 9.0), ("CTV", 20.0), ("PSV", 11.0))),
            "ctv_drive": (pts_ctv, (("CTV", 20.0),))}
    for name, (pts, runs) in sets.items():
        res = {}
        for kind in ("catmull", "spline"):
            cv = DS.Curve(pts, kind)
            n = 200
            jumps, hjumps = [], []
            for j in range(1, len(pts) - 1):
                i = j * n
                kl = cv.kappa_left[i] if kind == "catmull" else cv.kappa[i - 1]
                kr = cv.kappa[i] if kind == "catmull" else cv.kappa[i + 1]
                jumps.append(abs(kr - kl))
                hjumps.append(abs(cv.head[i + 1] - cv.head[i - 1]) - abs(cv.kappa[i]) * (cv.along[i + 1] - cv.along[i - 1]))
            r = {"points": len(pts), "length_m": cv.length,
                 "kappa_jump_max_1_per_m": float(max(jumps)), "kappa_jump_mean_1_per_m": float(np.mean(jumps)),
                 "path_heading_jump_max_deg": float(np.degrees(max(abs(h) for h in hjumps))),
                 "kappa_max_1_per_m": float(np.abs(cv.kappa).max())}
            for key, kn in runs:
                m = VesselModel(P.BY_KEY[key])
                u = kn * KNOT
                R = m.R
                tr = DS.plan(cv, m, cruise=u)
                dr = np.abs(np.diff(tr.r)) * 30.0                          # rad/s^2 (30 frames a second)
                at_pts = []
                for sp in cv.at_point[1:-1]:
                    k = np.nonzero(np.abs(tr.s - sp) < 1e-9 + 2.0 * u / 30.0 * 15)[0]   # +-0.5 s round the point
                    if len(k):
                        w = (tr.t > tr.t[k[0]] - 1.0) & (tr.t < tr.t[k[-1]] + 1.0)
                        at_pts.append(float(np.ptp(tr.r[w])))
                ay = tr.u * tr.r
                dep = P.BY_KEY[key].depth
                kg, T = 0.6 * dep, P.BY_KEY[key].draught
                gm = P.gm_for(P.BY_KEY[key].beam, T, P.BY_KEY[key].length, P.BY_KEY[key].roll_period)
                heel = np.degrees(ay * (kg - T / 2) / (G * gm))
                dheel = np.abs(np.diff(heel)) * 30.0
                path_r_jump = [u * jj for jj in jumps]
                r[key] = {"helm_jump_share_of_full_max": float(max(jumps) * R),
                          "helm_jump_deg_max": float(max(jumps) * R * FULL_HELM_DEG),
                          "helm_jump_share_of_full_mean": float(np.mean(jumps) * R),
                          "path_yaw_rate_jump_at_points_max_deg_s": float(np.degrees(max(path_r_jump))),
                          "track_yaw_rate_change_within_1s_at_points_max_deg_s": float(np.degrees(max(at_pts)))
                          if at_pts else None,
                          "track_yaw_accel_max_deg_s2": float(np.degrees(dr.max())),
                          "track_lateral_accel_max_ms2": float(np.abs(ay).max()),
                          "heel_max_deg": float(np.abs(heel).max()), "heel_rate_max_deg_s": float(dheel.max()),
                          "off_mean_m": float(np.abs(tr.off).mean()), "off_max_m": float(np.abs(tr.off).max()),
                          "seconds": float(tr.t[-1]),
                          "planned_min_kn_before_the_end": float(tr.planned[: int(0.8 * len(tr.planned))].min() / 0.514444),
                          "heel_formula": "a_y (KG - T/2) / (g GM), KG = 0.6 depth, GM from"
                                                                       " the preset's roll period (IMO rule)"}
                np.save(os.path.join(RES, f"curve_{name}_{kind}_{key}.npy"),
                        np.column_stack([tr.t, tr.x, tr.y, tr.heading, tr.r, tr.s, tr.steer]))
            res[kind] = r
            np.save(os.path.join(RES, f"curve_{name}_{kind}_kappa.npy"), np.column_stack([cv.along, cv.kappa]))
            np.save(os.path.join(RES, f"curve_{name}_{kind}_atpoint.npy"), cv.at_point)
            print(name, kind, r["kappa_jump_max_1_per_m"], {k: (v["helm_jump_deg_max"], v["track_yaw_accel_max_deg_s2"],
                                                                 v["off_mean_m"]) for k, v in r.items() if isinstance(v, dict)})
        out[name] = res
    return out


if __name__ == "__main__":
    model = model_part()
    model["machine"] = "web machine, 4 cores, core 1 only, one thread (round 2: taskset -c 1, OMP_NUM_THREADS=1); median of 5 for the timed lines"
    json.dump(model, open(os.path.join(RES, "model.json"), "w"), indent=1, default=float)
    json.dump(reference_part(), open(os.path.join(RES, "reference.json"), "w"), indent=1, default=float)
    json.dump(curve_part(), open(os.path.join(RES, "curve.json"), "w"), indent=1, default=float)
    print("written results/model.json, reference.json, curve.json")
