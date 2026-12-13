"""Study 0598 – independent check of the drive prototype's claimed numbers (claims 1–6 of the tester's brief).

    ~/venv/bin/python tasks/0598/check/check_fit.py            (about 20 s; writes check_fit.json beside this file)

Own measuring code: every recorded sample against every segment of a dense polyline (``common.dist_to_polyline``).
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import replace

import numpy as np

import common as C
from common import DC, FPS

OUT = {}
R = lambda v, n=3: round(float(v), n)          # noqa: E731


def stretches(smp, eps=0.01, twitch=0.3):
    """My own split of a recording: stretches where it moves (speed > eps) in one direction, twitches dropped."""
    sp = np.hypot(smp[:, 4], smp[:, 5])
    sg = np.where(sp > eps, np.where(smp[:, 4] < 0, -1, 1), 0)
    out, i, n = [], 0, len(sg)
    while i < n:
        if sg[i] == 0:
            i += 1
            continue
        j = i
        while j + 1 < n and sg[j + 1] == sg[i]:
            j += 1
        d = float(np.hypot(np.diff(smp[i:j + 1, 1]), np.diff(smp[i:j + 1, 2])).sum())
        if d >= twitch:
            out.append((i, j, int(sg[i]), d))
        i = j + 1
    return out


def where(share, s, length, speed, kappa, r_ref):
    if s < 1.0 or share < 0.03:
        return "start"
    if length - s < 1.0 or share > 0.97:
        return "end"
    if speed < 0.3:
        return "stop / crawl"
    if abs(kappa) > 1.0 / (3.0 * r_ref):
        return f"bend (R {1 / abs(kappa):.1f} m)"
    return "straight / gentle"


def replay(trk, smp, drive0, label):
    """The planned track against the recording: place at the same moment, the line, time at the same place, total
    time, waits."""
    t = smp[:, 0]
    sp = np.hypot(smp[:, 4], smp[:, 5])
    mv = sp > 0.05
    d = np.hypot(*(C.track_at(trk, t) - smp[:, 1:3]).T)
    res = dict(same_moment_m_mean_all=R(d.mean()), same_moment_m_max_all=R(d.max()),
               same_moment_m_mean_moving=R(d[mv].mean()), same_moment_m_max_moving=R(d[mv].max()),
               t_of_worst=R(t[int(np.argmax(d))], 2))
    # the line: every recorded sample against the planned line (all frames, as a polyline) – brute force
    line = np.column_stack([trk.x, trk.y])
    dl, _, _ = C.dist_to_polyline(smp[:, 1:3], line)
    res.update(line_mm_mean=R(dl.mean() * 1000, 1), line_mm_max=R(dl.max() * 1000, 1), line_worst_t=R(t[int(np.argmax(dl))], 2))
    # time at the same place, heading at the same place: per piece, within +-6 s
    dts, dh_place, dh_moment = [], [], []
    h_rec = np.unwrap(smp[:, 3])
    h_same_moment = np.interp(t, trk.t, trk.heading)
    per_piece_h = []
    for pi, p in enumerate(drive0.pieces):
        m = trk.piece == pi
        tt, tx, ty, th = trk.t[m], trk.x[m], trk.y[m], trk.heading[m]
        a, b = p.samples[0, 0], p.samples[-1, 0]
        idx = np.nonzero((t >= a - 1e-6) & (t <= b + 1e-6) & mv)[0]
        e_p, e_m, e_t = [], [], []
        for i in idx:
            w = np.nonzero(np.abs(tt - t[i]) < 6.0)[0]
            if len(w) < 2:
                w = np.arange(len(tt))
            dd, k, f = C.dist_to_polyline(smp[i:i + 1, 1:3], np.column_stack([tx[w], ty[w]]))
            k, f = int(k[0]), float(f[0])
            e_t.append(tt[w][k] + f * (tt[w][k + 1] - tt[w][k]) - t[i])
            e_p.append(float(C.wrap(th[w][k] + f * (th[w][k + 1] - th[w][k]) - h_rec[i])))
            e_m.append(float(C.wrap(h_same_moment[i] - h_rec[i])))
        dts += e_t
        dh_place += e_p
        dh_moment += e_m
        if len(idx):
            per_piece_h.append(dict(piece=pi + 1, reverse=bool(p.reverse),
                                    heading_err_same_place_deg_max=R(np.degrees(np.abs(e_p).max()), 2),
                                    heading_err_same_place_deg_mean=R(np.degrees(np.abs(e_p).mean()), 2),
                                    heading_err_same_moment_deg_max=R(np.degrees(np.abs(e_m).max()), 2),
                                    time_err_s_max=R(np.abs(e_t).max(), 2), time_err_s_mean=R(np.abs(e_t).mean(), 2)))
    dts = np.array(dts)
    res.update(time_at_same_place_s_mean_abs=R(np.abs(dts).mean(), 3), time_at_same_place_s_max_abs=R(np.abs(dts).max(), 3),
               time_at_same_place_s_mean_signed=R(dts.mean(), 3),
               heading_same_place_deg_max=R(np.degrees(np.abs(dh_place).max()), 2),
               heading_same_place_deg_mean=R(np.degrees(np.abs(dh_place).mean()), 2),
               heading_same_moment_deg_max=R(np.degrees(np.abs(dh_moment).max()), 2),
               heading_same_moment_deg_mean=R(np.degrees(np.abs(dh_moment).mean()), 2),
               per_piece=per_piece_h)
    # total time and waits (my own stretches of the recording)
    st = stretches(smp)
    rec_start = [t[i] for i, j, g, dd in st]
    rec_end = [t[j] for i, j, g, dd in st]
    pl_start = [float(trk.t[trk.piece == pi][0]) for pi in range(len(drive0.pieces))]
    pl_end = [float(trk.t[trk.piece == pi][-1]) for pi in range(len(drive0.pieces))]
    res.update(seconds_recording=R(t[-1], 2), seconds_until_last_movement=R(rec_end[-1], 2) if st else None,
               seconds_track=R(trk.t[-1], 2), my_stretches=len(st), pieces=len(drive0.pieces))
    if len(st) == len(drive0.pieces):
        res["piece_start_s_recorded"] = [R(v, 2) for v in rec_start]
        res["piece_start_s_planned"] = [R(v, 2) for v in pl_start]
        res["piece_end_s_recorded"] = [R(v, 2) for v in rec_end]
        res["piece_end_s_planned"] = [R(v, 2) for v in pl_end]
        res["wait_s_recorded"] = [R(rec_start[0], 2)] + [R(rec_start[k] - rec_end[k - 1], 2) for k in range(1, len(st))]
        res["wait_s_planned"] = [R(pl_start[0], 2)] + [R(pl_start[k] - pl_end[k - 1], 2) for k in range(1, len(st))]
        res["piece_seconds_recorded"] = [R(b - a, 2) for a, b in zip(rec_start, rec_end)]
        res["piece_seconds_planned"] = [R(b - a, 2) for a, b in zip(pl_start, pl_end)]
    # heading while it stands (the gaps between the pieces): what the track says there against the recording
    still = ~mv & (t <= trk.t[-1])
    if still.any():
        e = np.degrees(np.abs(C.wrap(h_same_moment[still] - h_rec[still])))
        res["heading_while_standing_deg_max"] = R(e.max(), 2)
    res["finite"] = C.finite_track(trk)
    return res


# =====================================================================================================================
print("=== 1–4. the five drives of measure_drive.py (same keys, same seed) ===")
kinds = {}
for name, model, tol, smp in C.author_recordings():
    drive, rep = DC.fit(smp, model)
    K = dict(samples=len(smp), recorded_m=R(C.moved(smp), 2), pieces=len(drive.pieces),
             fitted_driven_m=R(sum(p.driven_length for p in drive.pieces), 2), tol_mm=tol * 1000)
    r_ref = model.limits(0.0).r_min or 5.0
    # ---- 1. the fitted path against the driven line (raw samples of each piece) -----------------------------------
    pcs, lines = [], []
    for pi, p in enumerate(drive.pieces):
        cv, s, xy = C.dense_curve(p)
        lines.append(xy)
        d, k, f = C.dist_to_polyline(p.samples[:, 1:3], xy)
        w = int(np.argmax(d))
        sw = s[k[w]] + f[w] * (s[k[w] + 1] - s[k[w]])
        spd = float(np.hypot(p.samples[w, 4], p.samples[w, 5]))
        kap = C.curvature_at(xy, s, sw)
        # the two ends on their own: how far is the first / last recorded sample from the curve's first / last point
        pcs.append(dict(piece=pi + 1, reverse=bool(p.reverse), length_m=R(cv.length, 2), points=len(p.points),
                        max_mm=R(d.max() * 1000, 1), mean_mm=R(d.mean() * 1000, 1),
                        author_max_mm=rep[pi]["max_dev_mm"], author_mean_mm=rep[pi]["mean_dev_mm"],
                        within_tol=bool(d.max() <= tol), worst_at_m=R(sw, 2), worst_share=R(sw / cv.length, 3),
                        worst_speed_mps=R(spd, 2), worst_where=where(sw / cv.length, sw, cv.length, spd, kap, r_ref),
                        start_gap_mm=R(np.hypot(*(p.samples[0, 1:3] - xy[0])) * 1000, 1),
                        end_gap_mm=R(np.hypot(*(p.samples[-1, 1:3] - xy[-1])) * 1000, 1),
                        share_over_tol=R((d > tol).mean(), 4)))
    K["fit_per_piece"] = pcs
    K["fit_max_mm"] = max(q["max_mm"] for q in pcs)
    K["fit_mean_mm"] = R(np.mean([q["mean_mm"] for q in pcs]), 1)
    # every sample of the whole recording against the nearest of all the pieces' curves
    dall = np.min([C.dist_to_polyline(smp[:, 1:3], xy)[0] for xy in lines], axis=0)
    K["all_samples_to_any_piece_mm_max"] = R(dall.max() * 1000, 1)
    K["all_samples_worst_t"] = R(smp[int(np.argmax(dall)), 0], 2)
    K["my_stretches"] = [(R(smp[i, 0], 2), R(smp[j, 0], 2), g, R(d, 2)) for i, j, g, d in stretches(smp)]
    # ---- 2. the unedited recording replayed -----------------------------------------------------------------------
    K["replay_recording"] = replay(DC.plan(drive, model, FPS), smp, drive, "recording")
    # ---- 3. the edited form (samples dropped) -----------------------------------------------------------------------
    form = DC.Drive(drive.kind, drive.preset, [replace(p, samples=None) for p in drive.pieces], made="driven")
    K["replay_form"] = replay(DC.plan(form, model, FPS), smp, drive, "form")
    fine = DC.plan(form, model, 200.0)                       # the line itself, frames close together
    dl, _, _ = C.dist_to_polyline(smp[:, 1:3], np.column_stack([fine.x, fine.y]))
    K["replay_form"]["line_mm_max_200fps"] = R(dl.max() * 1000, 1)
    K["replay_form"]["line_mm_mean_200fps"] = R(dl.mean() * 1000, 1)
    # heading keys kept?
    K["heading_keys"] = [0 if p.heading_keys is None else len(p.heading_keys) for p in drive.pieces]
    kinds[name] = K
    print(f"\n--- {name}: {len(smp)} samples, {K['recorded_m']} m recorded, {K['pieces']} pieces (my stretches: "
          f"{len(K['my_stretches'])}), tol {tol * 1000:.0f} mm")
    for q in pcs:
        print(f"  piece {q['piece']}{' R' if q['reverse'] else '  '} {q['length_m']:7.2f} m {q['points']:3d} pts  "
              f"max {q['max_mm']:6.1f} mm (author {q['author_max_mm']:5.1f})  mean {q['mean_mm']:5.1f} (author "
              f"{q['author_mean_mm']:5.1f})  {'OK ' if q['within_tol'] else 'OVER'}  worst at {q['worst_at_m']} m = "
              f"{q['worst_where']}, {q['worst_speed_mps']} m/s; over tol {100 * q['share_over_tol']:.1f} % of samples; "
              f"end gaps {q['start_gap_mm']} / {q['end_gap_mm']} mm")
    for lab in ("replay_recording", "replay_form"):
        q = K[lab]
        print(f"  {lab}: same moment mean {q['same_moment_m_mean_moving']} max {q['same_moment_m_max_moving']} m (moving),"
              f" all samples max {q['same_moment_m_max_all']} m at t {q['t_of_worst']};  line mean {q['line_mm_mean']}"
              f" max {q['line_mm_max']} mm;  time at the same place mean |{q['time_at_same_place_s_mean_abs']}| max "
              f"|{q['time_at_same_place_s_max_abs']}| s (signed mean {q['time_at_same_place_s_mean_signed']})")
        print(f"     seconds: recording {q['seconds_recording']}, last movement {q['seconds_until_last_movement']}, "
              f"track {q['seconds_track']};  heading same place max {q['heading_same_place_deg_max']} mean "
              f"{q['heading_same_place_deg_mean']} deg; same moment max {q['heading_same_moment_deg_max']} mean "
              f"{q['heading_same_moment_deg_mean']} deg; standing: {q.get('heading_while_standing_deg_max')} deg")
        if "wait_s_recorded" in q:
            print(f"     waits recorded {q['wait_s_recorded']}\n     waits planned  {q['wait_s_planned']}")
            print(f"     piece seconds recorded {q['piece_seconds_recorded']}\n     piece seconds planned  {q['piece_seconds_planned']}")
        for pp in q["per_piece"]:
            print(f"       piece {pp['piece']}{' R' if pp['reverse'] else '  '} heading err same place max "
                  f"{pp['heading_err_same_place_deg_max']} mean {pp['heading_err_same_place_deg_mean']} deg; "
                  f"same moment max {pp['heading_err_same_moment_deg_max']} deg; time err max {pp['time_err_s_max']} "
                  f"mean {pp['time_err_s_mean']} s")
OUT["kinds"] = kinds

# =====================================================================================================================
print("\n=== 5. where a key lives (own locate, own at <-> metres) ===")


def knots_s(dense, s, pts):
    """Metres along at every path point: each point located on the dense line, in order."""
    out, lo = [], 0
    for p in pts:
        d = np.hypot(dense[lo:, 0] - p[0], dense[lo:, 1] - p[1])
        k = lo + int(np.argmin(d))
        out.append(s[k])
        lo = k
    return np.array(out)


def my_curve(pts, step=0.005):
    cv = DC.Curve(pts)
    n = int(cv.length / step)
    s = np.linspace(0, cv.length, n + 1)
    xy = cv.point(s)
    s_true = np.r_[0.0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]       # my own metres along
    return xy, s_true, knots_s(xy, s_true, np.asarray(pts, float))


def my_point(xy, s, s0):
    return np.array([np.interp(s0, s, xy[:, 0]), np.interp(s0, s, xy[:, 1])])


base = np.array([(0, 0), (25, 0), (50, 6), (75, 2), (100, 10), (125, 6), (150, 0), (175, 4), (200, 0)], float)
xy0, s0_, k0 = my_curve(base)
key_world = np.array([162.0, 2.2])
d, k, f = C.dist_to_polyline(key_world[None], xy0)
s_key = float(s0_[k[0]] + f[0] * (s0_[k[0] + 1] - s0_[k[0]]))
at_key = float(np.interp(s_key, k0, np.arange(len(k0))))
p_key = my_point(xy0, s0_, s_key)
share = s_key / s0_[-1]
edits = {
    "move point 3 (far before the key) 8 m sideways": np.array([p if i != 2 else p + (0, 8.0) for i, p in enumerate(base)]),
    "move point 7 (the point before the key) 3 m sideways": np.array([p if i != 6 else p + (0, 3.0) for i, p in enumerate(base)]),
    "add a detour of two points before the key": np.vstack([base[:3], [(60, 22), (72, 20)], base[3:]]),
    "delete point 4": np.vstack([base[:3], base[4:]]),
}
claimed = json.load(open(os.path.join(os.path.dirname(C.HERE), "out", "drive.json")))["where_a_key_lives"]
keys_tab = {}
print(f"key at s {s_key:.2f} m of {s0_[-1]:.1f} m, at {at_key:.3f}")
for label, pts in edits.items():
    xy1, s1_, k1 = my_curve(pts)
    a1 = at_key + (len(pts) - len(base))
    row = {}
    for scheme, s1 in (("path points (at)", float(np.interp(a1, np.arange(len(k1)), k1))),
                       ("metres from the start", s_key), ("share of the length", share * s1_[-1])):
        row[scheme] = R(np.hypot(*(my_point(xy1, s1_, min(s1, s1_[-1])) - p_key)), 2)
    keys_tab[label] = dict(length_after_m=R(s1_[-1], 1), mine=row, claimed=claimed[label]["key_moved_m"])
    print(f"  {label}: length {s0_[-1]:.1f} -> {s1_[-1]:.1f} (claimed {claimed[label]['length_after_m']})\n"
          f"      mine    {row}\n      claimed {claimed[label]['key_moved_m']}")
# beyond the table: a key every half point, one point moved – how far does each key move (at scheme)?
sweep = {}
for label, pts in list(edits.items())[:2]:
    xy1, s1_, k1 = my_curve(pts)
    moved_pt = 2 if "point 3" in label else 6
    rows = []
    for a in np.arange(0.5, 8.0, 0.5):
        p0 = my_point(xy0, s0_, float(np.interp(a, np.arange(len(k0)), k0)))
        p1 = my_point(xy1, s1_, float(np.interp(a, np.arange(len(k1)), k1)))
        rows.append((float(a), R(np.hypot(*(p1 - p0)), 2)))
    sweep[label] = rows
    print(f"  keys every half point after '{label}' (point index {moved_pt} moved): (at, moved m) {rows}")
OUT["where_a_key_lives"] = dict(table=keys_tab, sweep=sweep, s_key=R(s_key, 2), at_key=R(at_key, 3))

# =====================================================================================================================
print("\n=== 6. redrive (the author's two takes, measured with my own distances) ===")
from spec import CAR                               # noqa: E402

car = DC.WheeledModel(CAR, kind="car")
line = np.array([(0, 0), (40, 0), (80, 4), (120, 0), (160, -6), (200, 0), (240, 0)], float)
d0 = DC.Drive("car", CAR.name, [DC.Piece(points=line, speed_keys=np.array([(0, 8.0), (3.0, 5.0), (6.0, 8.0)]))],
              made="drawn")
cv = d0.pieces[0].curve()
st, s_cut = DC.state_at(d0, car, 0, 1.5)


def drive_offset(model, st, cv, s_from, offs, secs):
    """The author's scripted driver with a stick (an input, copied): aims at a point ahead on the old path pushed
    sideways by offs(s)."""
    rec = DC.Recorder(model, start=st)
    s_near = s_from
    for _ in range(int(secs * 60)):
        s_near, _e = cv.locate((rec.s.x, rec.s.y), near=s_near)
        sa = min(s_near + 6.0, cv.length)
        p = cv.point([sa])[0]
        h = float(cv.head([sa])[0])
        tgt = p + offs(sa) * np.array([-math.sin(h), math.cos(h)])
        err = (math.atan2(tgt[1] - rec.s.y, tgt[0] - rec.s.x) - rec.s.heading + math.pi) % (2 * math.pi) - math.pi
        go = 0.5 if rec.s.u < 8.0 else 0.0
        rec.tick(DC.Controls(go=go, steer=float(np.clip(err / model.steer_mid * 1.2, -1, 1)), analog=True), 1 / 60.0)
        if s_near > cv.length - 1.0:
            break
    return rec.array()


def dense(piece, step=0.02):
    c = piece.curve()
    s = np.linspace(0, c.length, int(c.length / step) + 1)
    return c, s, c.point(s)


def speed_on(piece, c, s):
    ks = c.at_to_s(piece.speed_keys[:, 0])
    return np.sqrt(np.maximum(np.interp(s, ks, piece.speed_keys[:, 1] ** 2), 0))


cv_o, s_o, xy_o = dense(d0.pieces[0])
v_o = speed_on(d0.pieces[0], cv_o, s_o)
claimed_r = json.load(open(os.path.join(os.path.dirname(C.HERE), "out", "drive.json")))["redrive"]
red = {}
for label, offs, secs in (("round a parked thing and back", lambda s: 3.0 * math.exp(-((s - (s_cut + 40)) / 14.0) ** 2), 14.0),
                          ("off to another end", lambda s: min(0.25 * max(s - s_cut - 5, 0), 30.0), 12.0)):
    take = drive_offset(car, st, cv, s_cut, offs, secs)
    d1, info = DC.redrive(d0, car, 0, 1.5, take)
    cv_n, s_n, xy_n = dense(d1.pieces[0])
    dist, kk, ff = C.dist_to_polyline(xy_o, xy_n)                 # every old curve point against the new curve
    res = dict(info=info, cut_m=R(s_cut, 2))
    res["before_cut_moved_mm"] = {f"margin {m} m": R(dist[s_o < s_cut - m].max() * 1000, 1) for m in (0, 1, 3, 5, 10)}
    # the speed wanted at the same world place, before the cut
    s_on_new = s_n[kk] + ff * (s_n[np.minimum(kk + 1, len(s_n) - 1)] - s_n[kk])
    v_n_at = speed_on(d1.pieces[0], cv_n, s_on_new)
    m = s_o < s_cut - 1.0
    res["speed_before_cut_changed_mps_max"] = R(np.abs(v_n_at[m] - v_o[m]).max(), 3)
    if info["rejoined"]:
        rj = info["rejoin_at_old_m"]
        res["after_rejoin_moved_mm"] = {f"margin {mm} m": R(dist[s_o > rj + mm].max() * 1000, 1) for mm in (0, 3, 6, 12, 20, 40)}
        m = s_o > rj + 12.0
        res["speed_after_rejoin_changed_mps_max"] = R(np.abs(v_n_at[m] - v_o[m]).max(), 3)
        res["speed_after_rejoin_changed_at_old_m"] = R(s_o[m][int(np.argmax(np.abs(v_n_at[m] - v_o[m])))], 1)
    # the take against the new curve: the part of the take that the new path is meant to follow
    dt_, kt, ft = C.dist_to_polyline(take[:, 1:3], xy_n)
    dto, kto, fto = C.dist_to_polyline(take[:, 1:3], xy_o)
    s_take_on_old = s_o[kto]
    if info["rejoined"]:
        first_back = int(np.argmax(s_take_on_old >= info["rejoin_at_old_m"]))
        res["take_to_new_curve_mm_until_rejoin"] = dict(max=R(dt_[:first_back].max() * 1000, 1), mean=R(dt_[:first_back].mean() * 1000, 1),
                                                         samples=first_back, worst_take_m=R(np.hypot(*np.diff(take[:int(np.argmax(dt_[:first_back])) + 1, 1:3], axis=0).T).sum(), 1))
        res["take_off_old_path_at_rejoin_mm"] = R(dto[first_back] * 1000, 1)
        res["take_after_rejoin_to_new_curve_mm_max"] = R(dt_[first_back:].max() * 1000, 1)
    else:
        res["take_to_new_curve_mm"] = dict(max=R(dt_.max() * 1000, 1), mean=R(dt_.mean() * 1000, 1))
    # speed keys: world place and value, old against new
    ko = d0.pieces[0].speed_keys
    kn = d1.pieces[0].speed_keys
    po = cv_o.point(cv_o.at_to_s(ko[:, 0]))
    pn = cv_n.point(cv_n.at_to_s(kn[:, 0]))
    so = cv_o.at_to_s(ko[:, 0])
    res["old_keys"] = [dict(at=R(a, 3), s_m=R(s, 1), xy=[R(p[0], 2), R(p[1], 2)], mps=R(v, 2),
                            outside=bool(s < s_cut or (info["rejoined"] and s > info["rejoin_at_old_m"])))
                       for (a, v), s, p in zip(ko, so, po)]
    res["new_keys"] = [dict(at=R(a, 3), xy=[R(p[0], 2), R(p[1], 2)], mps=R(v, 2)) for (a, v), p in zip(kn, pn)]
    kept = []
    for q, p in zip(res["old_keys"], po):
        if q["outside"]:
            j = int(np.argmin(np.hypot(*(pn - p).T)))
            kept.append(dict(old_at=q["at"], new_at=R(kn[j, 0], 3), moved_m=R(np.hypot(*(pn[j] - p)), 3),
                             value_old=q["mps"], value_new=R(kn[j, 1], 2)))
    res["keys_outside_kept"] = kept
    # the new curve: tighter than the car can turn anywhere? a kink at the joints?
    hd = np.unwrap(np.arctan2(np.gradient(xy_n[:, 1]), np.gradient(xy_n[:, 0])))
    kap = np.gradient(hd, s_n)
    kap = np.convolve(kap, np.ones(25) / 25, mode="same")                       # over 0.5 m
    res["new_curve_tightest_R_m"] = R(1 / np.abs(kap[30:-30]).max(), 2)
    res["new_curve_tightest_at_m"] = R(s_n[30:-30][int(np.argmax(np.abs(kap[30:-30])))], 1)
    res["car_r_min_m"] = R(car.limits().r_min, 2)
    trk = DC.plan(d1, car, FPS)
    res["plan_finite"] = C.finite_track(trk)
    res["plan_notes"] = trk.notes
    res["plan_off_path_max_m"] = R(trk.off.max(), 3)
    res["claimed"] = {k: v for k, v in claimed_r[label].items() if k != "without_pins"}
    red[label] = res
    print(f"\n--- {label}: {info}")
    for k_, v_ in res.items():
        if k_ not in ("info",):
            print(f"   {k_}: {v_}")
OUT["redrive"] = red

with open(os.path.join(C.HERE, "check_fit.json"), "w") as fh:
    json.dump(OUT, fh, indent=1, default=float)
print("\nwritten", os.path.join(C.HERE, "check_fit.json"))
