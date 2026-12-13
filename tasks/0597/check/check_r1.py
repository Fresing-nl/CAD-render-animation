"""Independent check of tasks/0597/r1 (drive_vessel.py, drive_standin.py). Writes out_r1.json.
Run: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 taskset -c 1 ~/venv/bin/python check_r1.py [a b c d e f g]
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time
import traceback
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R1 = os.path.join(HERE, "..", "r1")
sys.path.insert(0, R1)
import drive_standin as DS  # noqa: E402
from drive_vessel import KNOT, VesselModel  # noqa: E402
from vessels_proto import presets as P  # noqa: E402

C = {c: i for i, c in enumerate(DS.COLUMNS)}
OUT = {}
WHAT = sys.argv[1:] or list("abcdefg")


def finite(a):
    return bool(np.all(np.isfinite(np.asarray(a, float))))


def tryit(name, fn):
    t0 = time.perf_counter()
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            r = fn()
        if w:
            r = {"result": r, "warnings": sorted({str(x.message)[:80] for x in w})}
    except Exception as e:  # noqa: BLE001
        r = {"CRASH": f"{type(e).__name__}: {e}", "where": traceback.format_exc().strip().splitlines()[-3].strip()}
    dt = time.perf_counter() - t0
    print(f"  {name}: {json.dumps(r, default=float)[:600]}   [{dt:.1f} s]", flush=True)
    return r


def circle3(xy):
    """Own circle: the mean of the centres of many 3-point circles (not their least-squares fit)."""
    n = len(xy)
    i = np.arange(0, n // 3)
    a, b, c = xy[i], xy[i + n // 3], xy[i + 2 * (n // 3)]
    d = 2 * (a[:, 0] * (b[:, 1] - c[:, 1]) + b[:, 0] * (c[:, 1] - a[:, 1]) + c[:, 0] * (a[:, 1] - b[:, 1]))
    ok = np.abs(d) > 1e-6
    a, b, c, d = a[ok], b[ok], c[ok], d[ok]
    sa, sb, sc = (a ** 2).sum(1), (b ** 2).sum(1), (c ** 2).sum(1)
    ux = (sa * (b[:, 1] - c[:, 1]) + sb * (c[:, 1] - a[:, 1]) + sc * (a[:, 1] - b[:, 1])) / d
    uy = (sa * (c[:, 0] - b[:, 0]) + sb * (a[:, 0] - c[:, 0]) + sc * (b[:, 0] - a[:, 0])) / d
    cx, cy = np.median(ux), np.median(uy)
    r = np.hypot(xy[:, 0] - cx, xy[:, 1] - cy)
    return float(r.mean()), float(r.max() - r.min())


# ------------------------------------------------------------------------------------------------ (a) deterministic
def check_a():
    print("(a) deterministic")
    ticks = [0.013, 0.05, 0.021, 0.1, 0.017, 0.3]
    ev = []
    for i in range(7):
        ev += [(0.4 + 0.31 * i, "press", "UP"), (0.45 + 0.31 * i, "release", "UP")]
    ev += [(9, "press", "LEFT"), (14, "release", "LEFT"), (16, "press", "D"), (19, "release", "D"),
           (22, "press", "Q"), (25, "release", "Q"), (30, "press", "SPACE"), (30.1, "release", "SPACE"),
           (50, "press", "DOWN"), (56, "release", "DOWN"), (20, "press", "SHIFT"), (24, "release", "SHIFT")]
    res = {}
    h = hashlib.sha256()
    for key in ("CTV", "PSV", "TUG", "YACHT"):
        a = DS.record(VesselModel(P.BY_KEY[key]), ev, 90.0, ticks=ticks, surface=DS.Surface((0.3, -0.2)))
        b = DS.record(VesselModel(P.BY_KEY[key]), list(reversed(ev)), 90.0, ticks=ticks,
                      surface=DS.Surface((0.3, -0.2)))
        res[f"record_{key}"] = {"same": bool(np.array_equal(a, b)), "rows": len(a), "finite": finite(a)}
        h.update(a.tobytes())
    pts = np.array([(0, 0), (150, 10), (260, 90), (300, 220), (220, 330), (80, 360)], float)
    for key in ("CTV", "TUG"):
        for kind in ("spline", "catmull"):
            t1 = DS.plan(pts, VesselModel(P.BY_KEY[key]), cruise=12 * KNOT, surface=DS.Surface((0.2, 0.4)),
                         curve_kind=kind)
            t2 = DS.plan(pts.copy(), VesselModel(P.BY_KEY[key]), cruise=12 * KNOT, surface=DS.Surface((0.2, 0.4)),
                         curve_kind=kind)
            same = all(np.array_equal(getattr(t1, n), getattr(t2, n)) for n in
                       ("t", "x", "y", "heading", "u", "v", "r", "go", "steer", "side", "spin", "s", "off"))
            res[f"plan_{key}_{kind}"] = {"same": bool(same), "rows": len(t1.t)}
            h.update(np.column_stack([t1.x, t1.y, t1.heading, t1.u]).tobytes())
    res["sha256_of_all"] = h.hexdigest()          # compare between two processes with other PYTHONHASHSEED
    print("  ", json.dumps(res))
    OUT["a"] = res


# ------------------------------------------------------------------------------------------------ (b) turning circle
def steady_turn(m, helm, spin, u0=None, dt=0.02, t=900.0, tail=300.0):
    u0 = m.u_cruise if u0 is None else u0
    s = m.start(0.0, 0.0, 0.0, u0)
    c = DS.Controls(go=(u0 / m.u_top) ** 2, steer=helm, spin=spin)
    ref, mid = [], []
    n = int(t / dt)
    for i in range(n):
        s = m.step(s, c, dt)
        if i * dt > t - tail:
            ref.append((s.x, s.y))
            mid.append((s.x - m.x_ref * math.cos(s.heading), s.y - m.x_ref * math.sin(s.heading)))
    r_ref, spread = circle3(np.array(ref))
    r_mid, _ = circle3(np.array(mid))
    return r_ref, r_mid, spread, s


def check_b():
    print("(b) steady turning circle")
    res = {}
    for key, p in P.BY_KEY.items():
        def one(p=p):
            m = VesselModel(p)
            r1, r1m, sp, s = steady_turn(m, 1.0, 0.0)
            R = p.turn_diameter * p.length / 2
            out = {"preset_half_tactical_diameter": R, "model_R": m.R, "helm_only_radius_ref": r1,
                   "helm_only_radius_midship": r1m, "helm_only_err_pct": 100 * (r1 / m.R - 1),
                   "u_end_over_cruise": s.u / m.u_cruise, "radius_spread_m": sp,
                   "own_u_over_r": s.u / s.r if s.r else None}
            if m.w_spin > 0:
                r2, r2m, sp2, s2 = steady_turn(m, 1.0, 1.0)
                lim = m.limits(s2.u).r_min
                out.update({"helm_spin_radius_ref": r2, "limits_r_min": lim, "helm_spin_err_pct": 100 * (r2 / lim - 1),
                            "own_r_min": s2.u / (s2.u / m.R + m.w_spin * max(0.25, 1 - s2.u / m.u_cruise))})
            # half helm and half speed
            r3, _, _, s3 = steady_turn(m, 0.5, 0.0)
            out["half_helm_radius_over_R"] = r3 / m.R
            r4, _, _, s4 = steady_turn(m, 1.0, 0.0, u0=0.5 * m.u_cruise)
            out["half_speed_radius_over_R"] = r4 / m.R
            # dt 1/60 and 0.005
            out["dt_60_radius"] = steady_turn(m, 1.0, 0.0, dt=1 / 60)[0]
            # reference = midship
            mm = VesselModel(p, reference="midship")
            out["reference_midship_radius"] = steady_turn(mm, 1.0, 0.0)[0]
            out["expected_midship_radius"] = math.hypot(m.R, 0.25 * p.length / 2)
            return out
        res[key] = tryit(key, one)
    OUT["b"] = res


# ------------------------------------------------------------------------------------------------ (c) stopping
def check_c():
    print("(c) crash-stop distance")
    res = {}
    for key, p in P.BY_KEY.items():
        def one(p=p):
            m = VesselModel(p)
            want = p.stop_lengths * p.length
            out = {"preset_m": want, "model_formula_m": m.stop_distance(m.u_cruise)}
            # own: RK4 of du/dt = -a (c + u^2), dx/dt = u, tiny step, stop at u = 0 by a last partial step
            a, c = m.a, m.c_astern
            u, x, h = m.u_cruise, 0.0, 0.001
            f = lambda u: -a * (c + u * u)  # noqa: E731
            while True:
                k1 = f(u); k2 = f(u + h / 2 * k1); k3 = f(u + h / 2 * k2); k4 = f(u + h * k3)  # noqa: E702
                un = u + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
                if un <= 0:
                    x += u * (u / (u - un)) * h / 2
                    break
                x += h * (u + un) / 2
                u = un
            out["own_rk4_m"] = x
            for dt in (0.01, 0.02, 1 / 60, 0.1):
                s = m.start(0.0, 0.0, 0.0, m.u_cruise)
                n = 0
                while s.u > 0 and n < 10 ** 7:
                    s = m.step(s, DS.Controls(go=-1.0), dt)
                    n += 1
                out[f"model_dt_{dt:.4f}_m"] = s.x
                out[f"err_pct_dt_{dt:.4f}"] = 100 * (s.x / want - 1) if want else None
            # Space (what the user presses): crash stop, then idle / hold
            rec = DS.record(m, [(0.0, "press", "SPACE"), (0.1, "release", "SPACE")], 900.0,
                            start=m.start(0, 0, 0, m.u_cruise), ticks=[1 / 60])
            out["space_key_way_m"] = float(rec[:, C["x"]].max())
            out["space_key_end_m"] = float(rec[-1, C["x"]])
            out["space_key_err_pct"] = 100 * (rec[:, C["x"]].max() / want - 1) if want else None
            out["space_key_end_speed"] = float(rec[-1, C["u"]])
            # from top speed (not the preset's number, the model's own formula)
            s = m.start(0.0, 0.0, 0.0, m.u_top)
            while s.u > 0:
                s = m.step(s, DS.Controls(go=-1.0), 0.01)
            out["from_top_speed_m"] = s.x
            out["from_top_formula_m"] = m.stop_distance(m.u_top)
            return out
        res[key] = tryit(key, one)
    OUT["c"] = res


# ------------------------------------------------------------------------------------------------ (d) crab
def check_d():
    print("(d) crab angle in a cross current")
    res = {}
    cases = [("CTV", 10.0, (0.0, 0.6)), ("CTV", 10.0, (0.0, -0.6)), ("CTV", 20.0, (0.0, 0.6)),
             ("CTV", 10.0, (0.6, 0.0)), ("CTV", 10.0, (-0.6, 0.0)), ("CTV", 3.0, (0.0, 0.6)),
             ("PSV", 8.0, (0.0, 0.6)), ("TUG", 6.0, (0.0, 0.6)), ("CTV", 10.0, (0.42, 0.42)),
             ("YACHT", 5.0, (0.0, 0.6)), ("CTV", 1.0, (0.0, 0.6)), ("TUG", 1.0, (0.0, 0.6))]
    for key, kn, flow in cases:
        def one(key=key, kn=kn, flow=flow):
            m = VesselModel(P.BY_KEY[key])
            tr = DS.plan(np.array([(0.0, 0.0), (1500.0, 0.0)]), m, cruise=kn * KNOT, surface=DS.Surface(flow),
                         max_t=3000.0)
            mid = (tr.s > 500) & (tr.s < 1000)
            if not mid.any():
                return {"never_reached_the_middle": True, "t_end": float(tr.t[-1]), "s_end": float(tr.s[-1]),
                        "x_end": float(tr.x[-1]), "y_end": float(tr.y[-1]), "off_max": float(np.abs(tr.off).max())}
            G = kn * KNOT
            hd = np.degrees(tr.heading[mid])
            u = tr.u[mid]
            # over-ground speed measured from the track itself
            gx = np.gradient(tr.x, tr.t)[mid]
            gy = np.gradient(tr.y, tr.t)[mid]
            fx, fy = flow
            out = {"heading_mean_deg": float(hd.mean()), "heading_spread_deg": float(hd.max() - hd.min()),
                   "u_through_water": float(u.mean()), "v_mean": float(tr.v[mid].mean()),
                   "ground_speed_along": float(gx.mean()), "ground_speed_across": float(gy.mean()),
                   "planned_ground_speed": G,
                   "own_crab_atan_c_over_ground_speed_planned": -math.degrees(math.atan2(fy, G - fx)),
                   "own_crab_asin_c_over_water_speed_measured": -math.degrees(math.asin(max(-1, min(1, fy / u.mean())))),
                   "asin_c_over_planned_speed": -math.degrees(math.asin(max(-1, min(1, fy / G)))),
                   "off_max_mid_m": float(np.abs(tr.off[mid]).max()), "off_max_whole_m": float(np.abs(tr.off).max()),
                   "end_miss_m": float(math.hypot(tr.x[-1] - 1500, tr.y[-1])), "seconds": float(tr.t[-1]),
                   "finite": finite(tr.x) and finite(tr.heading)}
            return out
        res[f"{key}_{kn:g}kn_flow_{flow[0]:g}_{flow[1]:g}"] = tryit(f"{key} {kn} kn flow {flow}", one)
    OUT["d"] = res


# ------------------------------------------------------------------------------------------------ (e) edge cases
def check_e():
    print("(e) edge cases")
    res = {}
    ctv, psv, tug, yacht = (P.BY_KEY[k] for k in ("CTV", "PSV", "TUG", "YACHT"))

    def zero_speed_helm(p, spin):
        m = VesselModel(p)
        s = m.start(0.0, 0.0, 0.0, 0.0)
        for _ in range(int(60 / 0.02)):
            s = m.step(s, DS.Controls(go=0.0, steer=1.0, spin=spin), 0.02)
        return {"x": s.x, "y": s.y, "heading_deg": math.degrees(s.heading), "u": s.u, "v": s.v,
                "r_deg_s": math.degrees(s.r), "preset_spin_deg_s": p.spin_deg_s, "limits0_r_min": m.limits(0.0).r_min,
                "limits0_yaw_max_deg_s": math.degrees(m.limits(0.0).yaw_max)}
    for p in (ctv, psv, tug, yacht):
        res[f"zero_speed_helm_{p.key}"] = tryit(f"zero speed, helm hard over {p.key}", lambda p=p: zero_speed_helm(p, 0.0))
        if p.spin_deg_s:
            res[f"zero_speed_helm_spin_{p.key}"] = tryit(f"zero speed, helm + spin {p.key}",
                                                         lambda p=p: zero_speed_helm(p, 1.0))

    def run_plan(points, p=ctv, **kw):
        m = VesselModel(p)
        tr = DS.plan(np.array(points, float), m, **kw)
        return {"rows": len(tr.t), "seconds": float(tr.t[-1]), "finite": finite(np.column_stack(
            [tr.x, tr.y, tr.heading, tr.u, tr.v, tr.r, tr.go, tr.steer, tr.s, tr.off])),
            "off_max": float(np.nanmax(np.abs(tr.off))), "end": [float(tr.x[-1]), float(tr.y[-1])],
            "u_max": float(np.nanmax(np.abs(tr.u))), "length": tr.curve.length}

    paths = {
        "two_identical_points": [(10, 5), (10, 5)],
        "two_points": [(0, 0), (300, 0)],
        "two_points_1mm_apart": [(0, 0), (0.001, 0)],
        "two_points_2m_apart": [(0, 0), (2, 0)],
        "three_points_middle_doubled": [(0, 0), (150, 0), (150, 0), (300, 50)],
        "three_points_last_doubled": [(0, 0), (150, 0), (300, 50), (300, 50)],
        "one_point": [(0, 0)],
        "hairpin_180": [(0, 0), (300, 0), (0, 1)],
        "sharp_90_no_room": [(0, 0), (30, 0), (30, 30)],
        "nan_point": [(0, 0), (float("nan"), 0), (300, 0)],
        "three_d_points": [(0, 0, 5), (300, 0, 5)],
    }
    for name, pts in paths.items():
        for kind in ("spline", "catmull"):
            res[f"path_{name}_{kind}"] = tryit(f"path {name} [{kind}]",
                                               lambda pts=pts, kind=kind: run_plan(pts, curve_kind=kind, max_t=600.0))
    # path behind the vessel (start heading opposite)
    for p in (ctv, yacht, psv):
        res[f"start_heading_opposite_{p.key}"] = tryit(
            f"2-point path, start heading 180 deg off {p.key}",
            lambda p=p: run_plan([(0, 0), (600, 0)], p=p, start_heading=math.pi, max_t=1500.0))
    # reverse
    def reverse(p):
        m = VesselModel(p)
        s = m.start(0.0, 0.0, 0.0, 0.0)
        umin = 0.0
        for i in range(int(600 / 0.02)):
            s = m.step(s, DS.Controls(go=-1.0, steer=1.0 if i * 0.02 > 300 else 0.0), 0.02)
            umin = min(umin, s.u)
        lim = m.limits(0.0)
        return {"u_end": s.u, "u_min": umin, "limits_u_reverse": -lim.u_reverse, "u_reverse_over_cruise": lim.u_reverse / m.u_cruise,
                "u_reverse_knots": lim.u_reverse / KNOT, "r_deg_s_end": math.degrees(s.r),
                "turn_radius_astern": abs(s.u / s.r) if s.r else None, "R": m.R, "finite": finite([s.x, s.y, s.heading])}
    for p in P.KINDS:
        res[f"reverse_{p.key}"] = tryit(f"reverse go=-1 {p.key}", lambda p=p: reverse(p))
    # go -0.3 (part astern): terminal speed
    def part_astern():
        m = VesselModel(ctv)
        s = m.start(0, 0, 0, 0)
        for _ in range(int(600 / 0.02)):
            s = m.step(s, DS.Controls(go=-0.3), 0.02)
        return {"u_end": s.u, "expected_-sqrt(0.3 c)": -math.sqrt(0.3 * m.c_astern)}
    res["part_astern_CTV"] = tryit("go=-0.3 CTV", part_astern)

    # huge time steps straight into step()
    def big_dt(p, dt, c, u0=None, T=600.0, mode=None):
        m = VesselModel(p)
        s = m.start(0.0, 0.0, 0.0, m.u_cruise if u0 is None else u0)
        if mode == "space":
            s = m.step(s, DS.Controls(stop=True), dt)
        peak_u = peak_r = peak_v = 0.0
        for _ in range(int(T / dt)):
            s = m.step(s, c, dt)
            if not all(map(math.isfinite, (s.x, s.y, s.heading, s.u, s.v, s.r))):
                return {"NOT_FINITE_at_t": s.t}
            peak_u, peak_r, peak_v = max(peak_u, abs(s.u)), max(peak_r, abs(s.r)), max(peak_v, abs(s.v))
        return {"u_end": s.u, "r_end_deg_s": math.degrees(s.r), "v_end": s.v, "peak_u_over_top": peak_u / m.u_top,
                "peak_r_over_yawmax": peak_r / max(m.limits(m.u_cruise).yaw_max + m.w_spin, 1e-9), "peak_v": peak_v,
                "x": s.x, "y": s.y, "mode": s.own.get("mode"), "t_r": m.t_r, "t_v": m.t_v}
    for p in (ctv, psv, tug, yacht, P.BY_KEY["RIB"]):
        for dt in (1.0, 2.0, 4.0, 8.0):
            res[f"dt_{dt:g}_turn_{p.key}"] = tryit(
                f"dt {dt} s full ahead + helm {p.key}", lambda p=p, dt=dt: big_dt(p, dt, DS.Controls(go=1.0, steer=1.0)))
    for p in (ctv, P.BY_KEY["RIB"], psv):
        for dt in (1.0, 5.0, 20.0, 60.0):
            res[f"dt_{dt:g}_coast_{p.key}"] = tryit(
                f"dt {dt} s lever 0 from top speed {p.key}",
                lambda p=p, dt=dt: big_dt(p, dt, DS.Controls(), u0=VesselModel(p).u_top, T=1200.0))
            res[f"dt_{dt:g}_astern_{p.key}"] = tryit(
                f"dt {dt} s full astern from top speed {p.key}",
                lambda p=p, dt=dt: big_dt(p, dt, DS.Controls(go=-1.0), u0=VesselModel(p).u_top, T=1200.0))
    for dt in (0.5, 1.0, 2.0, 5.0):
        res[f"dt_{dt:g}_dp_hold_PSV"] = tryit(f"dt {dt} s Space then DP hold PSV",
                                              lambda dt=dt: big_dt(psv, dt, DS.Controls(), T=900.0, mode="space"))
    # plan() with big dt (its doc says <= SUB_DT but nothing checks it)
    for dt in (0.1, 0.5, 1.0):
        res[f"plan_dt_{dt:g}"] = tryit(f"plan dt {dt}", lambda dt=dt: run_plan(
            [(0, 0), (120, 0), (200, 40), (230, 120), (200, 190), (120, 210), (60, 260)], dt=dt, max_t=600.0))
    # record() with a 1 s tick and a 10 s tick (it caps at 0.5 s)
    def rec_tick(tk):
        m = VesselModel(ctv)
        ev = [(0.0, "press", "UP"), (20.0, "release", "UP"), (30.0, "press", "LEFT"), (40.0, "release", "LEFT")]
        a = DS.record(m, ev, 60.0, ticks=[1 / 60])
        b = DS.record(m, ev, 60.0, ticks=[tk])
        return {"rows": [len(a), len(b)], "end_apart_m": float(math.hypot(a[-1, 1] - b[-1, 1], a[-1, 2] - b[-1, 2])),
                "way_m": float(a[-1, 1]), "finite": finite(b)}
    for tk in (0.1, 1.0, 10.0):
        res[f"record_tick_{tk:g}"] = tryit(f"record tick {tk} s vs 1/60", lambda tk=tk: rec_tick(tk))
    # wild controls (nothing clamps them in step)
    def wild(c):
        m = VesselModel(ctv)
        s = m.start(0, 0, 0, 0)
        for _ in range(int(300 / 0.02)):
            s = m.step(s, c, 0.02)
        return {"u_over_top": s.u / m.u_top, "r_deg_s": math.degrees(s.r), "finite": finite([s.x, s.y, s.u, s.r])}
    res["go_5"] = tryit("go = 5 (not clamped?)", lambda: wild(DS.Controls(go=5.0)))
    res["steer_5"] = tryit("go 1 steer = 5", lambda: wild(DS.Controls(go=1.0, steer=5.0)))
    res["go_nan"] = tryit("go = NaN", lambda: wild(DS.Controls(go=float("nan"))))
    # every preset can be made and stepped (BARGE has speed_max 0)
    def every(p):
        m = VesselModel(p)
        lim = m.limits(1.0)
        s = m.start(0, 0, 0, 0)
        for _ in range(int(600 / 0.02)):
            s = m.step(s, DS.Controls(go=1.0, steer=0.3), 0.02)
        return {"u_top_kn": m.u_top / KNOT, "u_cruise_kn": m.u_cruise / KNOT, "u_end_kn": s.u / KNOT,
                "cruise_above_top": m.u_cruise > m.u_top + 1e-9, "c_astern": m.c_astern, "R": m.R,
                "u_reverse_kn": lim.u_reverse / KNOT, "finite": finite([s.x, s.y, s.u, s.r, s.heading])}
    for p in P.KINDS:
        res[f"preset_{p.key}"] = tryit(f"preset {p.key}", lambda p=p: every(p))
    OUT["e"] = res


# ------------------------------------------------------------------------------------------------ (f) lever at 0
def check_f():
    print("(f) lever at 0: must only slow down")
    res = {}
    for p in P.KINDS:
        def one(p=p):
            m = VesselModel(p)
            out = {}
            for name, u0, c, r0 in (("ahead_from_top", m.u_top, DS.Controls(), 0.0),
                                    ("astern_from_reverse", -math.sqrt(m.c_astern), DS.Controls(), 0.0),
                                    ("helm_over", m.u_top, DS.Controls(steer=1.0), 0.0),
                                    ("in_a_turn_then_let_go", m.u_cruise, DS.Controls(), None)):
                for dt in (0.02, 1 / 60):
                    s = m.start(0.0, 0.0, 0.0, u0)
                    if r0 is None:                       # first 60 s of full helm at cruise, then everything let go
                        for _ in range(int(60 / dt)):
                            s = m.step(s, DS.Controls(go=(m.u_cruise / m.u_top) ** 2, steer=1.0), dt)
                    e0 = s.u ** 2 + s.own["vm"] ** 2
                    w0 = abs(s.r)
                    grew_speed = grew_energy = grew_r = 0.0
                    last_u, last_e, last_r = abs(s.u), e0, abs(s.r)
                    crossed = False
                    for i in range(int(1800 / dt)):
                        s = m.step(s, c, dt)
                        e = s.u ** 2 + s.own["vm"] ** 2
                        grew_speed = max(grew_speed, abs(s.u) - last_u)
                        grew_energy = max(grew_energy, e - last_e)
                        if c.steer == 0.0 and i * dt > 3 * m.t_r:
                            grew_r = max(grew_r, abs(s.r) - last_r)
                        if u0 and s.u * u0 < 0:
                            crossed = True
                        last_u, last_e, last_r = abs(s.u), e, abs(s.r)
                    out[f"{name}_dt{dt:.4f}"] = {"u0": u0, "u_after_30min": s.u, "largest_rise_of_|u|_in_a_step": grew_speed,
                                                 "largest_rise_of_u2+vm2_in_a_step": grew_energy,
                                                 "largest_rise_of_|r|_in_a_step": grew_r, "changed_sign": crossed,
                                                 "way_m": math.hypot(s.x, s.y)}
            # how long / far it coasts from cruise to 0.1 m/s
            s = m.start(0, 0, 0, m.u_cruise)
            while s.u > 0.1 and s.t < 7200:
                s = m.step(s, DS.Controls(), 0.02)
            out["coast_cruise_to_0.1_s"] = s.t
            out["coast_cruise_to_0.1_lengths"] = s.x / p.length
            return out
        r = tryit(p.key, one)
        res[p.key] = r
    OUT["f"] = res


# ------------------------------------------------------------------------------------------------ (g) extras: DP hold
def check_g():
    print("(g) extra: DP hold in a current, stop at the path's end in a current")
    res = {}
    for key in ("PSV", "CLV", "JACKUP"):
        for flow in ((0.0, 0.0), (0.3, 0.0), (0.6, 0.0), (-0.6, 0.0), (0.0, 0.3), (0.0, 0.6), (1.0, 0.0)):
            def one(key=key, flow=flow):
                m = VesselModel(P.BY_KEY[key])
                s = m.start(0.0, 0.0, 0.0, 0.0)
                s = m.step(s, DS.Controls(stop=True), 0.02)
                s = m.step(s, DS.Controls(), 0.02)
                hold = s.own.get("hold")
                far = 0.0
                d600 = None
                for i in range(int(1800 / 0.02)):
                    s0 = s
                    s = m.step(s, DS.Controls(), 0.02)
                    s = DS._with_flow(s, DS.Surface(flow), s.t - s0.t)
                    d = math.hypot(s.x - hold[0], s.y - hold[1])
                    far = max(far, d)
                    if abs(i * 0.02 - 600) < 0.011:
                        d600 = d
                return {"mode": s.own.get("mode"), "off_after_10min_m": d600, "off_after_30min_m": math.hypot(s.x - hold[0], s.y - hold[1]),
                        "farthest_m": far, "heading_off_deg": math.degrees(s.heading - hold[2]),
                        "v_side_m_s": m.v_side, "u_top_m_s": m.u_top}
            res[f"hold_{key}_flow_{flow[0]:g}_{flow[1]:g}"] = tryit(f"DP hold {key} current {flow}", one)
    OUT["g"] = res


for w in WHAT:
    {"a": check_a, "b": check_b, "c": check_c, "d": check_d, "e": check_e, "f": check_f, "g": check_g}[w]()
name = os.path.join(HERE, "out_r1_" + "".join(WHAT) + ".json")
with open(name, "w") as f:
    json.dump(OUT, f, indent=1, default=float)
print("wrote", name)
