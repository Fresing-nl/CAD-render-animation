"""Study 0598 – which curve kind for a drive path? Measures every candidate of ``curves.py`` (A–E below), prints
compact tables and writes ``out/curves.json``. Plain NumPy; about 20 s on 4 cores.

    ~/venv/bin/python tasks/0598/curves/measure.py

A  drawn car paths (three click sets): steering jump within 10 cm, steering rate at 30 km/h, largest steering angle,
   tighter than the vehicle turns?, wiggles, overshoot on the straights of the "nasty" set
B  locality: one click moved 1 m sideways – how far the curve changes
C  a recorded car / truck drive (0306's scripts) reduced to few points per candidate
D  vessels: a recorded drive fitted; a drawn S-bend followed by 0312's piloted vessel on each candidate's line
E  the time to make the dense curve
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import curves as C                                      # noqa: E402  (puts the repo root and proto/ on the path)

import drive as D                                       # noqa: E402  (0306's recorder)
import try_drive as TD                                  # noqa: E402  (its scripted drives; fits nothing on import)
from spec import CAR, TRUCK                             # noqa: E402
from vessels_0312 import drive as VD, presets as VP     # noqa: E402

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

CLICKS_0306 = [(0, 0), (12, 0.5), (22, 4), (30, 11), (34, 20), (40, 26), (52, 28), (64, 27)]
S_BEND = [(float(x), round(5.0 * math.sin(2 * math.pi * x / 120.0), 3)) for x in range(0, 121, 15)]
# a long straight, a street corner of R 6 m clicked at its start, middle and end, a long straight
NASTY = [(0, 0), (40, 0), (40 + 6 * math.sin(math.pi / 4), 6 - 6 * math.cos(math.pi / 4)), (46, 6), (46, 46)]
# the same corner with five clicks on its arc (every 22.5 degrees)
CORNER5 = [(0, 0)] + [(40 + 6 * math.sin(a), 6 - 6 * math.cos(a)) for a in np.radians([0, 22.5, 45, 67.5, 90])] + [(46, 46)]
SETS = {"0306 clicks": CLICKS_0306, "gentle S": S_BEND, "nasty corner": NASTY, "same corner, 5 clicks": CORNER5}
LONG = [(10.0 * k, 4 * math.sin(0.35 * k) + 2 * math.sin(0.9 * k + 1)) for k in range(21)]
VESSEL_S = np.array([(0, 0), (120, 0), (200, 40), (230, 120), (200, 190), (120, 210), (60, 260)], float)
# 0312's scripted person at the CTV's keyboard (copied from vessels_0312/measure_drive.py, which runs on import)
EV = [(0.5, "press", "UP"), (0.6, "release", "UP")] + [(0.8 + 0.25 * i, "press", "UP") for i in range(6)] + \
     [(0.85 + 0.25 * i, "release", "UP") for i in range(6)] + [
    (14.0, "press", "LEFT"), (19.0, "release", "LEFT"),
    (33.0, "press", "RIGHT"), (36.5, "release", "RIGHT"),
    (44.0, "press", "LEFT"), (45.2, "release", "LEFT"),
    (52.0, "press", "DOWN"), (52.1, "release", "DOWN"), (52.6, "press", "DOWN"), (52.7, "release", "DOWN"),
    (53.2, "press", "DOWN"), (53.3, "release", "DOWN"), (53.8, "press", "DOWN"), (53.9, "release", "DOWN"),
    (58.0, "press", "RIGHT"), (60.0, "release", "RIGHT"),
    (66.0, "press", "SPACE"), (66.1, "release", "SPACE")]
EDGE = 2            # samples (10 cm) left out at each end: the smoothing box reads zeros beyond the ends


def steer_deg(ln: C.Line, wheelbase: float) -> np.ndarray:
    return np.degrees(np.arctan(wheelbase * ln.kappa))


def steer_numbers(ln: C.Line, veh, v=None) -> dict:
    """0306's numbers: the largest change of the road-wheel angle within 10 cm, the largest rate (deg/s) at the speed
    ``v`` (a number, or one per ``ln.ss``; default 30 km/h), the largest angle."""
    d = steer_deg(ln, veh.wheelbase)[EDGE:len(ln.ss) - EDGE]
    ss = ln.ss[EDGE:len(ln.ss) - EDGE]
    v = 30 / 3.6 if v is None else v
    vm = v if np.isscalar(v) else 0.5 * (v[EDGE:len(v) - EDGE][1:] + v[EDGE:len(v) - EDGE][:-1])
    rate = np.abs(np.diff(d)) / np.diff(ss) * vm
    k = np.abs(ln.kappa[EDGE:len(ln.ss) - EDGE])
    return dict(jump_10cm_deg=float(np.abs(d[2:] - d[:-2]).max()), rate_deg_s=float(rate.max()),
                max_steer_deg=float(np.abs(d).max()), min_radius_m=float(1.0 / max(k.max(), 1e-9)),
                too_tight=bool(k.max() > 1.0 / veh.min_radius))


def sign_changes(kappa: np.ndarray, floor: float = 0.002) -> int:
    """How often the curve changes from bending one way to the other (bends weaker than R 500 m not counted)."""
    s = np.sign(kappa[np.abs(kappa) > floor])
    return int(np.count_nonzero(np.diff(s))) if len(s) else 0


def dist_to_polyline(p: np.ndarray, line: np.ndarray) -> np.ndarray:
    """Distance of each point of ``p`` to the polyline ``line``: the nearest corner first, then the two segments
    that meet there (right for a smooth, evenly sampled line)."""
    p, line = np.asarray(p, float), np.asarray(line, float)
    near = np.empty(len(p), int)
    step = max(1, int(2e6 // len(line)))
    for k in range(0, len(p), step):
        q = p[k:k + step]
        d2 = (q[:, 0, None] - line[None, :, 0]) ** 2 + (q[:, 1, None] - line[None, :, 1]) ** 2
        near[k:k + step] = d2.argmin(axis=1)
    out = np.full(len(p), np.inf)
    for o in (-1, 0):
        i = np.clip(near + o, 0, len(line) - 2)
        a, ab = line[i], line[i + 1] - line[i]
        t = np.clip(((p - a) * ab).sum(1) / np.maximum((ab ** 2).sum(1), 1e-18), 0.0, 1.0)
        out = np.minimum(out, np.linalg.norm(a + ab * t[:, None] - p, axis=1))
    return out


def straight_overshoot(ln: C.Line, i: int) -> dict:
    """On the span from click i to click i + 1 (a straight): how far the curve leaves the chord, and over which
    length it is more than 5 cm off."""
    P = ln.clicks
    a, b = P[i], P[i + 1]
    e = (b - a) / np.linalg.norm(b - a)
    m = (ln.ss >= ln.click_s[i]) & (ln.ss <= ln.click_s[i + 1])
    r = ln.xy[m] - a
    lat = r[:, 0] * e[1] - r[:, 1] * e[0]                # + = right of the way driven
    off = np.abs(lat) > 0.05
    return dict(max_m=float(np.abs(lat).max()), right_m=float(lat.max()), left_m=float(-lat.min()),
                over_5cm_m=float(off.sum() * (ln.ss[1] - ln.ss[0])))


# ---------------------------------------------------------------------------------------------------------------
# A. drawn car paths
# ---------------------------------------------------------------------------------------------------------------

def part_a() -> dict:
    out = {}
    for set_name, pts in SETS.items():
        out[set_name] = {}
        for name in C.CURVES:
            info = {}
            try:
                ln = C.line(name, pts)
            except C.NoClothoid as e:
                out[set_name][name] = {"failed": str(e)}
                continue
            row = dict(length_m=ln.length, wiggles=sign_changes(ln.kappa),
                       car=steer_numbers(ln, CAR), truck=steer_numbers(ln, TRUCK))
            if "corner" in set_name:
                a, b = straight_overshoot(ln, 0), straight_overshoot(ln, len(pts) - 2)
                row["straight_overshoot_m"] = max(a["max_m"], b["max_m"])
                row["straight_over_5cm_m"] = max(a["over_5cm_m"], b["over_5cm_m"])
                row["straight_right_m"], row["straight_left_m"] = a["right_m"], a["left_m"]
            out[set_name][name] = row
    return out


# ---------------------------------------------------------------------------------------------------------------
# B. locality
# ---------------------------------------------------------------------------------------------------------------

def moved(pts, k: int, by: float = 1.0) -> np.ndarray:
    P = np.array(pts, float)
    t = P[k + 1] - P[k - 1]
    t /= np.linalg.norm(t)
    P[k] += by * np.array([-t[1], t[0]])
    return P


def part_b() -> dict:
    out = {}
    for set_name, pts, k in (("0306 clicks, click 4 of 8", CLICKS_0306, 3), ("21 clicks 10 m apart, click 11", LONG, 10)):
        out[set_name] = {}
        for name in C.MAIN:
            a, b = C.line(name, pts), C.line(name, moved(pts, k))
            d = dist_to_polyline(a.xy, b.xy)
            row = {}
            for label, thr in (("1cm", 0.01), ("1mm", 0.001)):
                hit = np.nonzero(d > thr)[0]
                s0, s1 = a.ss[hit[0]], a.ss[hit[-1]]
                sk = a.click_s
                row[label] = dict(before_m=float(sk[k] - s0), after_m=float(s1 - sk[k]),
                                  clicks_before=int(k - (np.searchsorted(sk, s0, side="right") - 1)),
                                  clicks_after=int(np.searchsorted(sk, s1, side="left") - k),
                                  to_the_end=bool(hit[0] <= 2 or hit[-1] >= len(d) - 3))
            row["whole_m"] = float(a.length)
            out[set_name][name] = row
    return out


# ---------------------------------------------------------------------------------------------------------------
# C. a recorded car drive -> few points, per candidate (0306's drive.to_path with the curve as a parameter)
# ---------------------------------------------------------------------------------------------------------------

def reduce_path(xy, tol, name, r_min=0.0, gap=1.0, ends=(None, None), max_points=400):
    """``drive.reduce_path`` with the candidate curve ``name`` instead of ``ride.Route``."""
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
    keep = [0, len(xy) - 1]
    n0 = max(int(s[-1] / 25.0), 1)
    for k in range(1, n0):
        keep.append(int(np.searchsorted(s, s[-1] * k / n0)))
    keep = sorted(set(keep))
    while True:
        ln = C.line(name, xy[keep], ends[0], ends[1])
        dev = D._deviation(ln, xy)
        tight = []
        if r_min > 0:
            for s0, s1, _r in ln.too_tight(r_min):
                tight.append(int(np.argmin(np.abs(s - 0.5 * (s0 + s1)))))
        if (dev.max() <= tol and not tight) or len(keep) >= max_points:
            return xy[keep], float(dev.max()), ln
        add = []
        for a, b in zip(keep[:-1], keep[1:]):
            ok = np.nonzero((s > s[a] + gap) & (s < s[b] - gap))[0]
            if len(ok):
                k = int(ok[np.argmax(dev[ok])])
                if dev[k] > tol:
                    add.append(k)
                    continue
            near = [t for t in tight if s[a] <= s[t] <= s[b]]
            if near:
                ok = np.nonzero((s > s[a] + gap / 3) & (s < s[b] - gap / 3))[0]
                if len(ok):
                    add.append(int(ok[np.argmin(np.abs(s[ok] - s[near[0]]))]))
        if not add:
            return xy[keep], float(dev.max()), ln
        keep = sorted(set(keep + add))


def pieces_of(samples, step=0.10, smooth_m=0.4):
    """``drive.to_path``'s split into forward / reverse pieces: (resampled smoothed line, end directions, speed along
    it, reverse?) per piece."""
    t, x, y, v = samples[:, 0], samples[:, 1], samples[:, 2], samples[:, 4]
    sign = np.where(v > 0.05, 1, np.where(v < -0.05, -1, 0))
    out, i, n = [], 0, len(t)
    while i < n:
        while i < n and sign[i] == 0:
            i += 1
        if i >= n:
            break
        j = i
        while j < n and (sign[j] == sign[i] or (sign[j] == 0 and j + 1 < n and sign[j + 1] == sign[i])):
            j += 1
        seg = slice(max(i - 1, 0), min(j + 1, n))
        xy = np.column_stack([x[seg], y[seg]])
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
        if s[-1] >= 0.3:
            m = max(int(s[-1] / step), 2)
            ss = np.linspace(0, s[-1], m + 1)
            rs = D._smooth(np.column_stack([np.interp(ss, s, xy[:, 0]), np.interp(ss, s, xy[:, 1])]), smooth_m / step)
            k = max(int(0.3 / step), 1)
            unit = lambda w: tuple(w / max(np.linalg.norm(w), 1e-9))      # noqa: E731
            ends = (unit(rs[min(k, len(rs) - 1)] - rs[0]), unit(rs[-1] - rs[max(len(rs) - 1 - k, 0)]))
            vs = D._smooth(np.interp(ss, s, np.abs(v[seg]))[:, None], 0.3 / step)[:, 0]
            out.append(dict(rs=rs, ends=ends, share=ss / s[-1], speed=vs, reverse=bool(sign[i] < 0), length=float(s[-1])))
        i = j
    return out


def record_drives():
    """0306's three drives, recorded in the order (and with the timer jitter) of ``try_drive.py``."""
    TD.rng = np.random.default_rng(7)
    recs = []
    for veh, name, script, T, analog in ((CAR, "car, keyboard", TD.keys_script, 33.0, False),
                                         (CAR, "car, controller", TD.pad_script, 30.0, True),
                                         (TRUCK, "truck, keyboard", TD.keys_script, 33.0, False)):
        d = D.Driver(veh)
        t = 0.0
        for dt in TD.ticks(T):
            t += dt
            if analog:
                st = script(t)
                inp = D.Inputs(throttle=st.throttle, brake=st.brake, steer=D.stick(st.steer), analog=True)
            else:
                inp = script(t)
            d.tick(inp, dt)
        recs.append((veh, name, d.array()))
    return recs


def part_c(recs) -> dict:
    out = {}
    for veh, drive_name, smp in recs:
        tol = 0.05 if veh is CAR else 0.08
        pcs = pieces_of(smp)
        go = np.abs(smp[1:, 4]) > 0.3
        driven = np.degrees(np.abs(np.diff(smp[:, 5])) / np.maximum(np.diff(smp[:, 0]), 1e-6))[go]
        out[drive_name] = {"pieces_m": [round(p["length"], 1) for p in pcs], "tolerance_mm": tol * 1000,
                           "driven_steer_rate_deg_s": float(np.percentile(driven, 99.5))}
        for name in C.MAIN:
            t0 = time.perf_counter()
            rows, failed = [], None
            try:
                for p in pcs:
                    pts, dev, ln = reduce_path(p["rs"], tol, name, r_min=veh.min_radius, ends=p["ends"])
                    v = np.maximum(np.interp(ln.ss / ln.length, p["share"], p["speed"]), 0.15)
                    st = steer_numbers(ln, veh, v)
                    h0 = math.atan2(p["ends"][0][1], p["ends"][0][0])
                    h1 = math.atan2(p["ends"][1][1], p["ends"][1][0])
                    e0 = abs((ln.heading[1] - h0 + math.pi) % (2 * math.pi) - math.pi)
                    e1 = abs((ln.heading[-2] - h1 + math.pi) % (2 * math.pi) - math.pi)
                    rows.append(dict(points=len(pts), dev_mm=dev * 1000, jump=st["jump_10cm_deg"], rate=st["rate_deg_s"],
                                     tight=len(ln.too_tight(veh.min_radius * 0.95)),
                                     end_dir_err_deg=math.degrees(max(e0, e1))))
            except C.NoClothoid as e:
                failed = str(e)
            fit = time.perf_counter() - t0
            out[drive_name][name] = dict(
                failed=failed, fit_ms=fit * 1000, points=[r["points"] for r in rows],
                max_dev_mm=max([r["dev_mm"] for r in rows], default=None),
                jump_10cm_deg=max([r["jump"] for r in rows], default=None),
                rate_deg_s=max([r["rate"] for r in rows], default=None),
                too_tight_stretches=sum(r["tight"] for r in rows),
                end_dir_err_deg=max([r["end_dir_err_deg"] for r in rows], default=None))
    return out


# ---------------------------------------------------------------------------------------------------------------
# D. vessels
# ---------------------------------------------------------------------------------------------------------------

def vessel_line(name, pts, **kw) -> C.Line:
    """A candidate's line for a vessel-sized path: a dense point every 10 cm, measured every 25 cm."""
    return C.line(name, pts, dense_step=0.10, step=0.25, box=1, **kw)


def follow_line(m, dense, knots, stop_at_end=True, max_t=900.0):
    """0312's ``drive.follow`` (line-of-sight steering, the speed planner, the stop at the end), unchanged but for
    its first lines: it takes the dense line of any curve instead of making ``camera_path.Path`` itself.
    The samples have one more column: 1 in the stop at the end (no steering there). Returns (samples, xte)."""
    KNOT, DT, REC_HZ, State, step = VD.KNOT, VD.DT, VD.REC_HZ, VD.State, VD.step
    dense = np.asarray(dense, float)[:, :2]
    along = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))])
    sv = np.linspace(0, along[-1], 3000)
    dense = np.column_stack([np.interp(sv, along, dense[:, 0]), np.interp(sv, along, dense[:, 1])])
    seg = np.r_[0.0, np.cumsum(np.hypot(*np.diff(dense, axis=0).T))]
    total = seg[-1]
    h = np.unwrap(np.arctan2(*np.gradient(dense, axis=0)[:, ::-1].T))
    kappa = np.abs(np.gradient(h) / np.maximum(np.gradient(seg), 1e-6))
    kappa = np.convolve(kappa, np.ones(25) / 25, mode="same")
    u_want = max(knots, 0.1) * KNOT
    u_bend = np.full(len(seg), u_want)
    for i, k in enumerate(kappa):
        R = 1.0 / max(k, 1e-9)
        if R < m.r_min:
            u_ok = m.spin * 0.6 * R / max(1 - R / m.r_min, 1e-3) if m.spin > 0 else 0.0
            u_bend[i] = min(u_want, max(u_ok, 0.5 * KNOT))
    brake = m.a * m.u_cruise ** 2 * 0.35
    for i in range(len(seg) - 2, -1, -1):
        u_bend[i] = min(u_bend[i], math.sqrt(u_bend[i + 1] ** 2 + 2 * brake * (seg[i + 1] - seg[i])))
    if stop_at_end:
        for i in range(len(seg) - 1, -1, -1):
            u_bend[i] = min(u_bend[i], math.sqrt(2 * brake * 0.5 * (total - seg[i])) + 0.05)
    tight_share = float((1.0 / np.maximum(kappa, 1e-9) < m.r_min).mean())
    d0 = dense[1] - dense[0]
    s = State(dense[0, 0], dense[0, 1], math.atan2(d0[1], d0[0]), 0.0)
    rec, xte = [], []
    j = k = 0
    look = max(1.2 * m.length, 15.0)
    every = int(round(1.0 / (REC_HZ * DT)))
    while s.t < max_t:
        win = slice(j, min(j + 400, len(dense)))
        dd = np.hypot(dense[win, 0] - s.x, dense[win, 1] - s.y)
        j = j + int(np.argmin(dd))
        xte.append(float(dd.min()))
        if seg[j] > total - max(0.3 * m.length, 5.0):
            if abs(s.u) < 0.1 and abs(s.r) < 0.01:
                break
            lever = -0.3 if s.u > 0.15 else 0.0
            if k % every == 0:
                rec.append((s.t, s.x, s.y, s.psi, math.hypot(s.u, s.v), lever, 0.0, 1.0))
            s = step(m, s, lever, 0.0, 0.0, 0.0)
            k += 1
            continue
        tgt = dense[min(int(np.searchsorted(seg, seg[j] + look)), len(dense) - 1)]
        err = (math.atan2(tgt[1] - s.y, tgt[0] - s.x) - s.psi + math.pi) % (2 * math.pi) - math.pi
        r_need = 1.6 * err
        helm_rate = abs(s.u) / m.r_min
        helm = max(-1.0, min(1.0, r_need / max(helm_rate, 1e-6))) if helm_rate > 1e-4 else 0.0
        rest = r_need - helm * helm_rate
        spin = max(-1.0, min(1.0, rest / max(m.spin * m._spin_share(s.u), 1e-6))) if m.spin > 0 else 0.0
        u_t = u_bend[j]
        if abs(err) > math.radians(60) and m.spin <= 0:
            u_t = min(u_t, 0.5 * u_want)
        lever = max(-1.0, min(1.0, (u_t / m.u_top) ** 2 * math.copysign(1, u_t) + 0.8 * (u_t - s.u) / m.u_top))
        if k % every == 0:
            rec.append((s.t, s.x, s.y, s.psi, math.hypot(s.u, s.v), lever, helm, 0.0))
        s = step(m, s, lever, helm, 0.0, spin)
        k += 1
    return np.array(rec), np.array(xte), tight_share


def vessel_fit(xy, tol, name, gap):
    """Few points whose curve stays within ``tol`` of the sailed track: the worst point of every stretch that is off
    is added (as for cars), never closer than ``gap`` to a kept point."""
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
    keep = [0, len(xy) - 1]
    while True:
        ln = vessel_line(name, xy[keep])
        dev = dist_to_polyline(xy, ln.dense[::2])
        if dev.max() <= tol or len(keep) > 60:
            return xy[keep], float(dev.max())
        add = []
        for a, b in zip(keep[:-1], keep[1:]):
            ok = np.nonzero((s > s[a] + gap) & (s < s[b] - gap))[0]
            if len(ok) and dev[ok].max() > tol:
                add.append(int(ok[np.argmax(dev[ok])]))
        if not add:
            return xy[keep], float(dev.max())
        keep = sorted(set(keep + add))


def part_d() -> dict:
    out = {}
    # (1) the recorded CTV drive
    ctv = VP.BY_KEY["CTV"]
    m = VD.Model.of(ctv)
    rec = VD.drive(m, EV, 80.0)
    xy = rec[:, 1:3]
    eps = max(0.5, 0.03 * ctv.length)
    idx = VD.rdp(xy, eps)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
    ss = np.arange(0.0, s[-1], 0.5)
    rs = np.column_stack([np.interp(ss, s, xy[:, 0]), np.interp(ss, s, xy[:, 1])])       # a point every 0.5 m
    fit = {"track_m": float(s[-1]), "tolerance_m": eps, "rdp_points": len(idx)}
    for name in C.MAIN:
        try:
            ln = vessel_line(name, xy[idx])
            off = dist_to_polyline(rs, ln.dense[::2])
            t0 = time.perf_counter()
            pts, dev = vessel_fit(rs, eps, name, gap=0.5 * ctv.length)
            fit[name] = dict(rdp_max_off_m=float(off.max()), rdp_mean_off_m=float(off.mean()),
                             fit_points=len(pts), fit_max_off_m=dev, fit_within_tolerance=bool(dev <= eps),
                             fit_ms=(time.perf_counter() - t0) * 1000)
        except C.NoClothoid as e:
            fit[name] = {"failed": str(e)}
    out["recorded CTV drive"] = fit
    # (2) the drawn S-bend, piloted
    pil = {}
    lines = {name: vessel_line(name, VESSEL_S) for name in C.MAIN}
    pil["paths_apart_m"] = {name: dict(zip(("max", "mean"), _apart(lines["catmull"].xy, lines[name].xy)))
                            for name in C.MAIN if name != "catmull"}
    for key, kn in (("TUG", 9), ("PSV", 11), ("CTV", 20)):
        p = VP.BY_KEY[key]
        mm = VD.Model.of(p)
        row = {"knots": kn, "length_m": p.length, "r_min_m": mm.r_min, "t_r_s": mm.t_r}
        tr = {}
        for name in C.MAIN:
            r, xte, tight = follow_line(mm, lines[name].dense, kn)
            st = r[r[:, 7] < 0.5]
            st = st[st[:, 0] > 2.0]                          # the steering part, without the first 2 s (the start)
            yaw_rate = np.diff(np.unwrap(st[:, 3])) * VD.REC_HZ
            yaw_acc = np.diff(yaw_rate) * VD.REC_HZ
            row[name] = dict(xte_mean_m=float(xte.mean()), xte_max_m=float(xte.max()), seconds=float(r[-1, 0]),
                             yaw_acc_max_rad_s2=float(np.abs(yaw_acc).max()),
                             yaw_rate_max_deg_s=float(np.degrees(np.abs(yaw_rate).max())),
                             helm_change_max_per_s=float(np.abs(np.diff(st[:, 6])).max() * VD.REC_HZ),
                             path_tighter_than_vessel_share=tight)
            tr[name] = r[:, 1:3]
        for name in C.MAIN:
            if name != "catmull":
                row[name]["track_vs_catmull_max_m"], row[name]["track_vs_catmull_mean_m"] = _apart(tr["catmull"], tr[name])
        pil[key] = row
    out["drawn S-bend, piloted"] = pil
    # the copy of the follower gives 0312's own record when it gets 0312's own dense line
    from fresing_render.core import camera_path as CP
    mm = VD.Model.of(VP.BY_KEY["PSV"])
    r0, _n, _d = VD.follow(mm, VESSEL_S, 11)
    r1, _x, _t = follow_line(mm, CP.Path(np.column_stack([VESSEL_S, np.zeros(len(VESSEL_S))])).dense, 11)
    out["follower copy equals 0312's (PSV, max difference of the records)"] = (
        float(np.abs(r0 - r1[:, :7]).max()) if r0.shape == r1[:, :7].shape else "different length")
    # (3) not piloted: the vessel exactly on the curve
    exact = {}
    for name in ("catmull", "c2", "c2_centripetal", "quintic", "clothoid"):
        ln = C.line(name, VESSEL_S, dense_step=0.02, step=0.05, box=1)
        jumps = []
        for sk in ln.click_s[1:-1]:
            jumps.append(float(np.interp(sk + 0.25, ln.ss, ln.kappa) - np.interp(sk - 0.25, ln.ss, ln.kappa)))
        dk = float(np.abs(jumps).max())
        inner = (ln.ss > 1) & (ln.ss < ln.length - 1)
        row = {"curvature_step_at_a_click_1_per_m": dk, "tightest_radius_m": float(1 / np.abs(ln.kappa[inner]).max()),
               "curvature_rate_max_1_per_m2": float(np.abs(np.gradient(ln.kappa, ln.ss))[inner].max())}
        for key in ("TUG", "PSV", "CTV"):
            mm = VD.Model.of(VP.BY_KEY[key])
            row[key] = dict(cruise_knots=mm.u_cruise / VD.KNOT, yaw_rate_step_deg_s=math.degrees(mm.u_cruise * dk),
                            yaw_rate_in_the_bend_deg_s=math.degrees(mm.u_cruise * np.abs(ln.kappa[inner]).max()),
                            yaw_rate_it_can_deg_s=math.degrees(mm.u_cruise / mm.r_min))
        exact[name] = row
    out["drawn S-bend, exactly on the curve"] = exact
    return out


def _apart(a: np.ndarray, b: np.ndarray):
    d1, d2 = dist_to_polyline(a, b), dist_to_polyline(b, a)
    return float(max(d1.max(), d2.max())), float(0.5 * (d1.mean() + d2.mean()))


# ---------------------------------------------------------------------------------------------------------------
# E. cost
# ---------------------------------------------------------------------------------------------------------------

def part_e() -> dict:
    out = {}
    for n in (8, 30, 200):
        P = np.array([(10.0 * k, 4 * math.sin(0.35 * k) + 2 * math.sin(0.9 * k + 1)) for k in range(n)])
        smp = C.samples_for(P)
        out[str(n)] = {"dense_points": (n - 1) * smp + 1}
        for name in C.CURVES:
            best = 1e9
            for _ in range(5 if name != "clothoid" or n < 100 else 2):
                t0 = time.perf_counter()
                C.CURVES[name](P, samples=smp)
                best = min(best, time.perf_counter() - t0)
            out[str(n)][name] = best * 1000
            if name == "clothoid":
                info = {}
                C.clothoid(P, samples=smp, info=info)
                out[str(n)]["clothoid_newton_steps"] = info["iterations"]
    return out


def clothoid_robustness(n_sets: int = 200) -> dict:
    """Random click sets (6 clicks, spans 2 … 40 m, turns up to 100 degrees a click): how often Newton finds no
    clothoid spline, and its steps."""
    rng = np.random.default_rng(598)
    fails, steps = 0, []
    for _ in range(n_sets):
        h, p, pts = 0.0, np.zeros(2), [np.zeros(2)]
        for _k in range(5):
            h += math.radians(rng.uniform(-100, 100))
            p = p + rng.uniform(2, 40) * np.array([math.cos(h), math.sin(h)])
            pts.append(p)
        info = {}
        try:
            C.clothoid(np.array(pts), samples=24, info=info)
            steps.append(info["iterations"])
        except C.NoClothoid:
            fails += 1
    return dict(sets=n_sets, failed=fails, newton_steps_median=float(np.median(steps)), newton_steps_max=int(max(steps)))


# ---------------------------------------------------------------------------------------------------------------

def main():
    t_all = time.perf_counter()
    res = {"vehicles": {v.name: dict(wheelbase_m=v.wheelbase, min_radius_m=v.min_radius,
                                     full_lock_bicycle_deg=math.degrees(math.atan(v.wheelbase / v.min_radius)))
                        for v in (CAR, TRUCK)},
           "click_sets": {k: [list(map(float, p)) for p in v] for k, v in SETS.items()}}
    res["A drawn car paths"] = A = part_a()
    print("A. drawn paths – per set / candidate: car [jump within 10 cm (deg) | rate at 30 km/h (deg/s) | largest steer"
          " (deg) | tighter than it turns] truck [same] | bends change side | overshoot on the straights")
    for set_name, rows in A.items():
        print(f"  {set_name}")
        for name, r in rows.items():
            if "failed" in r:
                print(f"    {name:15s} failed: {r['failed']}")
                continue
            c, t = r["car"], r["truck"]
            extra = (f" | straights: {r['straight_overshoot_m'] * 100:6.1f} cm off, {r['straight_over_5cm_m']:4.1f} m"
                     f" more than 5 cm off") if "straight_overshoot_m" in r else ""
            print(f"    {name:15s} car {c['jump_10cm_deg']:6.2f} {c['rate_deg_s']:7.1f} {c['max_steer_deg']:5.1f}"
                  f" {'TIGHT' if c['too_tight'] else 'ok   '} | truck {t['jump_10cm_deg']:6.2f} {t['rate_deg_s']:7.1f}"
                  f" {t['max_steer_deg']:5.1f} {'TIGHT' if t['too_tight'] else 'ok   '} | R min {c['min_radius_m']:5.2f} m"
                  f" | {r['wiggles']} side changes{extra}")
    res["B locality"] = B = part_b()
    print("B. one click moved 1 m sideways: the curve moves more than 1 cm / 1 mm over (m before + after; clicks)")
    for set_name, rows in B.items():
        print(f"  {set_name}")
        for name, r in rows.items():
            a, b = r["1cm"], r["1mm"]
            print(f"    {name:15s} >1 cm: {a['before_m']:5.1f} + {a['after_m']:5.1f} m ({a['clicks_before']} + "
                  f"{a['clicks_after']} clicks{', to the end' if a['to_the_end'] else ''})   >1 mm: {b['before_m']:5.1f}"
                  f" + {b['after_m']:5.1f} m ({b['clicks_before']} + {b['clicks_after']} clicks"
                  f"{', to the end' if b['to_the_end'] else ''})   of {r['whole_m']:.0f} m")
    recs = record_drives()
    res["C recorded car drives"] = Cc = part_c(recs)
    print("C. recorded drives fitted: points per piece | largest deviation (mm) | jump within 10 cm (deg) | rate at the"
          " driven speed (deg/s) | tighter-than-full-lock stretches | end direction off (deg) | fit time (ms)")
    for drive_name, rows in Cc.items():
        print(f"  {drive_name} (pieces {rows['pieces_m']} m, tolerance {rows['tolerance_mm']:.0f} mm; the driver's own"
              f" steering rate while moving: {rows['driven_steer_rate_deg_s']:.0f} deg/s)")
        for name in C.MAIN:
            r = rows[name]
            if r["failed"]:
                print(f"    {name:15s} failed: {r['failed']} ({r['fit_ms']:.0f} ms)")
                continue
            print(f"    {name:15s} {str(r['points']):22s} sum {sum(r['points']):3d} | {r['max_dev_mm']:5.1f} |"
                  f" {r['jump_10cm_deg']:6.2f} | {r['rate_deg_s']:7.1f} | {r['too_tight_stretches']} |"
                  f" {r['end_dir_err_deg']:5.2f} | {r['fit_ms']:6.0f}")
    res["D vessels"] = Dd = part_d()
    f = Dd["recorded CTV drive"]
    print(f"D1. recorded CTV drive ({f['track_m']:.0f} m, tolerance {f['tolerance_m']:.2f} m): 0312's {f['rdp_points']} RDP"
          f" points -> largest / mean distance (m) | fitted: points, largest distance (m), ms")
    for name in C.MAIN:
        r = f[name]
        print(f"    {name:15s} " + (f"failed: {r['failed']}" if "failed" in r else
              f"{r['rdp_max_off_m']:5.2f} / {r['rdp_mean_off_m']:4.2f} | {r['fit_points']:2d} points,"
              f" {r['fit_max_off_m']:4.2f} m{'' if r['fit_within_tolerance'] else ' (NOT within the tolerance)'},"
              f" {r['fit_ms']:5.0f} ms"))
    pil = Dd["drawn S-bend, piloted"]
    print("D2. drawn S-bend piloted (0312's follower): cross-track mean / max (m) | seconds | yaw acceleration max"
          " (rad/s2) | helm change max (1/s) | its real track vs the track on catmull: max / mean (m)")
    print("    the paths themselves apart from catmull (max / mean m): " + ", ".join(
        f"{k} {v['max']:.2f} / {v['mean']:.2f}" for k, v in pil["paths_apart_m"].items()))
    for key in ("TUG", "PSV", "CTV"):
        row = pil[key]
        print(f"  {key} {row['knots']} kn (L {row['length_m']:.0f} m, turns R {row['r_min_m']:.0f} m)")
        for name in C.MAIN:
            r = row[name]
            vs = (f"{r['track_vs_catmull_max_m']:5.2f} / {r['track_vs_catmull_mean_m']:4.2f}"
                  if "track_vs_catmull_max_m" in r else "  –")
            print(f"    {name:15s} {r['xte_mean_m']:5.2f} / {r['xte_max_m']:5.2f} | {r['seconds']:6.1f} |"
                  f" {r['yaw_acc_max_rad_s2']:.4f} | {r['helm_change_max_per_s']:5.2f} | {vs}")
    print("    follower copy vs 0312's own on its own line:", Dd["follower copy equals 0312's (PSV, max difference of the records)"])
    print("D3. a vessel exactly on the curve at cruise speed: step of the yaw rate at a click (deg/s) TUG / PSV / CTV"
          " | yaw rate in the tightest bend | the yaw rate it can make (full helm)")
    for name, r in Dd["drawn S-bend, exactly on the curve"].items():
        print(f"    {name:15s} " + " / ".join(f"{r[k]['yaw_rate_step_deg_s']:5.2f}" for k in ("TUG", "PSV", "CTV"))
              + " | " + " / ".join(f"{r[k]['yaw_rate_in_the_bend_deg_s']:5.2f}" for k in ("TUG", "PSV", "CTV"))
              + " | " + " / ".join(f"{r[k]['yaw_rate_it_can_deg_s']:5.2f}" for k in ("TUG", "PSV", "CTV"))
              + f" | tightest R {r['tightest_radius_m']:.0f} m")
    res["E cost ms"] = E = part_e()
    print("E. time to make the dense curve (ms; a point every 2 cm) for 8 / 30 / 200 clicks")
    for name in C.CURVES:
        print(f"    {name:15s} " + " / ".join(f"{E[n][name]:7.2f}" for n in ("8", "30", "200")))
    print("    dense points:", [E[n]["dense_points"] for n in ("8", "30", "200")], " clothoid Newton steps:",
          [E[n]["clothoid_newton_steps"] for n in ("8", "30", "200")])
    res["clothoid robustness"] = rb = clothoid_robustness()
    print(f"    clothoid on {rb['sets']} random click sets (6 clicks, spans 2-40 m, turns up to 100 deg): no curve found"
          f" for {rb['failed']}; Newton steps median {rb['newton_steps_median']:.0f}, most {rb['newton_steps_max']}")
    res["seconds"] = time.perf_counter() - t_all
    with open(os.path.join(OUT, "curves.json"), "w") as fjson:
        json.dump(res, fjson, indent=1)
    print(f"done in {res['seconds']:.0f} s -> out/curves.json")


if __name__ == "__main__":
    main()
