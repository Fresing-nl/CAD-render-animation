"""Independent check of tasks/0597/travel (travel.py on vm0403.py). Run from the repository root, core 1.

(a) one regular wave: my own encounter frequency, my own hull filter and my own oscillator (RK4 from rest, the late
    part) against travel.motion – head sea 12 kn, an overtaken following wave, a beam sea;
(b) 0 kn against 0403's spec_motion; (c) 24 / 30 / 60 fps at the same moments; (d) the keys' thinning;
(e) a current: standing still over the ground, and drifting with the water.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "travel"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import track as TR  # noqa: E402
import travel  # noqa: E402
import keys as K  # noqa: E402
import vm0403 as V  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

G = 9.81
KN = 1852.0 / 3600.0
L, B = 124.0, 28.0
GAIN = V.SPEC_GAINS
out = {}


# ---- my own pieces ----------------------------------------------------------------------------------------------------
def my_sinc(x):
    return 1.0 if abs(x) < 1e-9 else math.sin(x) / x


def my_slope_fit(u):
    """Least-squares line through sin(u s) on s in -1 … 1, slope as a share of u: by a plain sum (no closed form)."""
    s = np.linspace(-1, 1, 20001)
    if abs(u) < 1e-9:
        return 1.0
    return float(np.sum(s * np.sin(u * s)) / np.sum(s * s) / u)


def my_forcing(amp, dx, dy, k, ph, om, x, y, psi, t):
    """heave, pitch forcing, roll forcing at world place (x, y), bow direction psi, time t (arrays).
    hull x = towards the stern, hull y = to starboard."""
    ex = (-math.cos(psi), -math.sin(psi))
    ey = (math.sin(psi), -math.cos(psi))
    kx, ky = k * (dx * ex[0] + dy * ex[1]), k * (dx * ey[0] + dy * ey[1])
    phase = k * (dx * x + dy * y) + ph - om * t
    heave = amp * my_sinc(kx * L / 2) * my_sinc(ky * B / 2) * np.sin(phase)
    fp = -amp * kx * my_slope_fit(kx * L / 2) * my_sinc(ky * B / 2) * np.cos(phase)
    fr = amp * ky * my_slope_fit(ky * B / 2) * my_sinc(kx * L / 2) * np.cos(phase)
    return heave, fp, fr


def rk4(f_of_t, period, zeta, t_end, h=0.002):
    """x'' + 2 z w x' + w^2 x = w^2 f(t) from rest; returns t, x."""
    w = 2 * math.pi / period
    n = int(round(t_end / h))
    t = np.arange(n + 1) * h
    f = f_of_t(t)
    fm = f_of_t(t[:-1] + h / 2)
    x = np.empty(n + 1)
    a, b = 0.0, 0.0
    x[0] = 0.0
    for i in range(n):
        def acc(aa, bb, ff):
            return -2 * zeta * w * bb - w * w * aa + w * w * ff
        k1a, k1b = b, acc(a, b, f[i])
        k2a, k2b = b + h / 2 * k1b, acc(a + h / 2 * k1a, b + h / 2 * k1b, fm[i])
        k3a, k3b = b + h / 2 * k2b, acc(a + h / 2 * k2a, b + h / 2 * k2b, fm[i])
        k4a, k4b = b + h * k3b, acc(a + h * k3a, b + h * k3b, f[i + 1])
        a += h / 6 * (k1a + 2 * k2a + 2 * k3a + k4a)
        b += h / 6 * (k1b + 2 * k2b + 2 * k3b + k4b)
        x[i + 1] = a
    return t, x


def period_of(t, v):
    up = [t[i] - v[i] * (t[i + 1] - t[i]) / (v[i + 1] - v[i]) for i in range(len(v) - 1) if v[i] < 0 <= v[i + 1]]
    return float(np.mean(np.diff(up))) if len(up) > 2 else float("nan")


# ---- (a) one regular wave ---------------------------------------------------------------------------------------------
def claim_a():
    res = {}
    U = 12 * KN
    ZR = 0.06
    cases = {
        # the wave runs towards +x. Head sea: the vessel sails towards -x (bow psi = pi)
        "head sea, wave 8 s, 12 kn": (8.0, (1.0, 0.0), math.pi),
        # following sea, overtaken: a 3 s wave runs at 4.7 m/s, the vessel at 6.2 m/s the same way
        "following sea OVERTAKEN, wave 3 s, 12 kn": (3.0, (1.0, 0.0), 0.0),
        "following sea not overtaken, wave 8 s, 12 kn": (8.0, (1.0, 0.0), 0.0),
        "beam sea, wave 8 s, 12 kn": (8.0, (1.0, 0.0), math.pi / 2),
        "bow quarter 40 deg off, wave 6 s, 12 kn": (6.0, (math.cos(0.3), math.sin(0.3)), math.pi - 0.4),
    }
    for name, (Tw, d, psi) in cases.items():
        om = 2 * math.pi / Tw
        k = om * om / G
        amp, ph = 1.0, 0.7
        row = (amp, d[0], d[1], k, ph, om)
        vx, vy = U * math.cos(psi), U * math.sin(psi)
        # my encounter frequency: omega - k U cos(angle between the wave's travel direction and the course)
        cosang = d[0] * math.cos(psi) + d[1] * math.sin(psi)
        we = om - k * U * cosang
        seconds, fps = 700.0, 25.0
        tr = TR.straight(U, psi, seconds, fps, x0=13.0, y0=-7.0)
        h, r, p = travel.motion([row], tr, L, B, zeta=ZR)

        def forcing(t):
            return my_forcing(amp, d[0], d[1], k, ph, om, 13.0 + vx * t, -7.0 + vy * t, psi, t)
        t_f, xr = rk4(lambda t: forcing(t)[2], 11.0, ZR, seconds)
        _, xp = rk4(lambda t: forcing(t)[1], V.PITCH_PERIOD, V.PITCH_DAMPING, seconds)
        step = int(round((1 / fps) / 0.002))
        late = tr.t >= 500.0                                    # my run starts from rest: compare after it died out
        mine = {"heave": forcing(tr.t)[0] * GAIN["heave"], "roll": xr[::step] * GAIN["roll"],
                "pitch": xp[::step] * GAIN["pitch"]}
        theirs = {"heave": h, "roll": r, "pitch": p}
        err = {}
        for ch in mine:
            pk = float(np.abs(mine[ch][late]).max())
            err[ch] = {"peak": pk, "max_diff_share_of_peak": (float(np.abs(mine[ch][late] - theirs[ch][late]).max() / pk)
                                                              if pk > 1e-9 else None),
                       "their_peak_first_100s": float(np.abs(theirs[ch][tr.t < 100]).max())}
        res[name] = {"omega": om, "k": k, "wave_speed_m_s": om / k, "my_omega_e": we,
                     "my_encounter_period_s": 2 * math.pi / abs(we), "wave_period_s": Tw,
                     "period_measured_in_their_heave_s": period_of(tr.t, h),
                     "their_encounter_period_fn_s": travel.encounter_period(om, k, d[0] * vx + d[1] * vy),
                     "errors": err}
        # the closed form of theirs too
        cf = travel.closed_form([row], 13.0, -7.0, psi, (vx, vy), L, B, zeta=ZR).sample(tr.t)
        res[name]["their_time_domain_vs_their_closed_form_share_of_peak"] = {
            ch: (float(np.abs(theirs[ch] - cf[ch]).max() / max(np.abs(cf[ch]).max(), 1e-12))) for ch in theirs}
    return res


# ---- (b) 0 kn = spec_motion -------------------------------------------------------------------------------------------
def rows_of(tid, from_deg=0.0):
    v = T.type_values(tid)
    v["from_deg"] = from_deg
    return S.sines(T.spec_of(v))


def claim_b():
    res = {}
    for tid, deg, centre in (("NORTH_SEA", 0.0, (0.0, 0.0)), ("ATLANTIC", 70.0, (250.0, -90.0)),
                             ("STORM", 135.0, (-40.0, 600.0))):
        rows = rows_of(tid, deg)
        m, z = V.spec_motion(rows, L, B, centre)
        full = V.raw_rows(rows, L, B, centre, 11.0, z)
        tr = TR.straight(0.0, math.pi, 400.0, 30.0, x0=centre[0], y0=centre[1])
        info = {}
        h, r, p = travel.motion(rows, tr, L, B, info=info)              # the default "sea" damping
        s, f = m.sample(tr.t), full.sample(tr.t)
        e = {}
        for got, ch in ((h, "heave"), (r, "roll"), (p, "pitch")):
            e[ch] = {"vs_spec_motion_share_of_peak": float(np.abs(got - s[ch]).max() / np.abs(s[ch]).max()),
                     "vs_untrimmed_terms_share_of_peak": float(np.abs(got - f[ch] * GAIN[ch]).max() / np.abs(f[ch] * GAIN[ch]).max()),
                     "peak": float(np.abs(s[ch]).max())}
        res[f"{tid} from {deg:.0f} deg at {centre}"] = {"zeta_spec_motion": z, "zeta_travel_sea": info["zeta"], "errors": e}
    return res


# ---- (c) the frame rate -----------------------------------------------------------------------------------------------
def claim_c():
    res = {}
    rows = rows_of("ATLANTIC", 30.0)
    for label, mk in (("straight 12 kn bow quarter", lambda fps: TR.straight(12 * KN, 2.3, 300.0, fps, x0=5.0, y0=9.0)),
                      ("turn 90 deg at 10 kn", lambda fps: TR.turn(10 * KN, 0.4, 0.4 + math.pi / 2, math.radians(1.5),
                                                                  60.0, 120.0, fps)),
                      ("stop from 12 kn", lambda fps: TR.stop(12 * KN, 2.8, 60.0, 0.15, 120.0, fps))):
        got = {}
        for fps in (24.0, 30.0, 60.0, 240.0):
            tr = mk(fps)
            info = {}
            h, r, p = travel.motion(rows, tr, L, B, info=info)
            n = int(tr.t[-1] + 1e-9)
            idx = np.round(np.arange(n + 1) * fps).astype(int)            # whole seconds
            assert np.abs(tr.t[idx] - np.arange(n + 1)).max() < 1e-9
            got[fps] = dict(h=h[idx], r=r[idx], p=p[idx], x=tr.x[idx], y=tr.y[idx], psi=tr.psi[idx], z=info["zeta"],
                            n=n, peak=(np.abs(h).max(), np.abs(r).max(), np.abs(p).max()))
        ref = got[240.0]
        e = {}
        for fps in (24.0, 30.0, 60.0):
            g = got[fps]
            n = min(g["n"], ref["n"]) + 1
            e[f"{fps:.0f} fps vs 240 fps"] = {
                "heave_mm": float(np.abs(g["h"][:n] - ref["h"][:n]).max() * 1000),
                "roll_deg": float(np.degrees(np.abs(g["r"][:n] - ref["r"][:n]).max())),
                "pitch_deg": float(np.degrees(np.abs(g["p"][:n] - ref["p"][:n]).max())),
                "roll_share_of_peak": float(np.abs(g["r"][:n] - ref["r"][:n]).max() / ref["peak"][1]),
                "pitch_share_of_peak": float(np.abs(g["p"][:n] - ref["p"][:n]).max() / ref["peak"][2]),
                "track_place_mm": float(np.hypot(g["x"][:n] - ref["x"][:n], g["y"][:n] - ref["y"][:n]).max() * 1000),
                "track_heading_deg": float(np.degrees(np.abs(g["psi"][:n] - ref["psi"][:n]).max())),
                "zeta": float(g["z"]), "zeta_240": float(ref["z"]), "seconds_compared": n - 1,
                "track_seconds": g["n"], "track_seconds_240": ref["n"]}
        res[label] = e
        res[label]["peaks (heave m, roll deg, pitch deg)"] = [float(ref["peak"][0]), float(np.degrees(ref["peak"][1])),
                                                             float(np.degrees(ref["peak"][2]))]
    return res


# ---- (d) the keys' thinning -------------------------------------------------------------------------------------------
def claim_d():
    res = {}
    rows = rows_of("STORM", 20.0)
    fps = 25.0
    # my own run: out, a turn to port, a turn back, slow down – by controls
    t = np.arange(int(180 * fps) + 1) / fps
    u = 11 * KN * (0.6 + 0.4 * np.cos(2 * math.pi * t / 180.0))
    r = math.radians(2.0) * np.sin(2 * math.pi * t / 60.0) ** 3
    tr = TR.from_controls(t, u, np.zeros_like(t), r, 3.0, 4.0, 0.9)
    h, ro, p = travel.motion(rows, tr, L, B)
    ch = K.channels(tr, h, ro, p)
    # the same run at 50 fps: the true motion at the half frames
    t2 = np.arange(int(180 * 50) + 1) / 50.0
    u2 = 11 * KN * (0.6 + 0.4 * np.cos(2 * math.pi * t2 / 180.0))
    r2 = math.radians(2.0) * np.sin(2 * math.pi * t2 / 60.0) ** 3
    tr2 = TR.from_controls(t2, u2, np.zeros_like(t2), r2, 3.0, 4.0, 0.9)
    h2, ro2, p2 = travel.motion(rows, tr2, L, B)
    ch2 = K.channels(tr2, h2, ro2, p2)
    total = 0
    for name, v in ch.items():
        tol = K.TOL[name]
        keep = K.thin(t, v, tol)
        total += len(keep)
        lin = np.interp(t, t[keep], v[keep])
        lin2 = np.interp(t2, t[keep], v[keep])
        every2 = np.interp(t2, t, v)
        unit = 1000.0 if name.startswith("loc") else math.degrees(1.0)
        res[name] = {"unit": "mm" if name.startswith("loc") else "deg", "tolerance": tol * unit, "kept": int(len(keep)),
                     "of": int(len(v)), "first_last_kept": bool(keep[0] == 0 and keep[-1] == len(v) - 1),
                     "strictly_increasing": bool(np.all(np.diff(keep) > 0)),
                     "max_miss_at_frames": float(np.abs(lin - v).max() * unit),
                     "max_miss_at_half_frames_vs_50fps_run": float(np.abs(lin2 - ch2[name]).max() * unit),
                     "every_frame_keys_miss_at_half_frames": float(np.abs(every2 - ch2[name]).max() * unit),
                     "25_vs_50_fps_run_at_frames": float(np.abs(ch2[name][::2] - v).max() * unit)}
    res["keys_total"] = total
    res["keys_every_frame"] = 6 * len(t)
    # edge cases of thin(): a constant channel, two frames, one frame, a channel with a NaN
    res["edge"] = {"constant": K.thin(t, np.zeros_like(t), 0.001).tolist(),
                   "two_frames": K.thin(t[:2], np.array([0.0, 1.0]), 0.001).tolist()}
    try:
        res["edge"]["one_frame"] = K.thin(t[:1], np.array([0.0]), 0.001).tolist()
    except Exception as e:                                             # noqa: BLE001
        res["edge"]["one_frame"] = "ERROR " + repr(e)
    v = np.sin(t)
    v[100] = np.nan
    try:
        kk = K.thin(t, v, 0.001)
        res["edge"]["nan_in_channel"] = {"kept": int(len(kk)), "keeps_the_nan_frame": bool(100 in kk)}
    except Exception as e:                                             # noqa: BLE001
        res["edge"]["nan_in_channel"] = "ERROR " + repr(e)
    return res


# ---- (e) a current ----------------------------------------------------------------------------------------------------
def claim_e():
    res = {}
    # one swell only, in 30 m of water, with a current of 1.0 m/s along the waves' direction (towards +x)
    spec = S.Spec(hs=0.0, swells=(S.Swell(hs=1.0, tp=8.0, toward=0.0, spread=150.0, gamma=10.0),), depth=30.0,
                  current=(1.0, 0.0))
    rows = S.sines(spec, 8)
    cu = S.current_vector(spec)
    res["current_vector"] = list(cu)
    lst = []
    for r in rows:
        amp, dx, dy, k, ph, om = r
        sigma = float(S.omega_of(k, 30.0))                              # the wave's own frequency in the moving water
        lst.append({"k": k, "row_omega": om, "own_omega_sqrt(gk tanh kh)": sigma, "k.U": k * (dx * cu[0] + dy * cu[1]),
                    "row_omega - own - k.U": om - sigma - k * (dx * cu[0] + dy * cu[1])})
    res["rows"] = lst[:3]
    res["rows_doppler_residual_max"] = float(max(abs(x["row_omega - own - k.U"]) for x in lst))
    # one row, so periods can be read off the heave
    row = max(rows, key=lambda r: r[0])
    amp, dx, dy, k, ph, om = row
    sigma = float(S.omega_of(k, 30.0))
    still = TR.straight(0.0, math.pi, 400.0, 25.0)                        # standing still OVER THE GROUND
    h, _, _ = travel.motion([row], still, L, B, zeta=0.05)
    drift = TR.straight(math.hypot(*cu), math.atan2(cu[1], cu[0]), 400.0, 25.0)   # carried by the water (0 through water)
    h2, _, _ = travel.motion([row], drift, L, B, zeta=0.05)
    res["one_row"] = {"period_fixed_point_2pi/row_omega_s": 2 * math.pi / om, "period_in_the_water_2pi/own_omega_s": 2 * math.pi / sigma,
                      "measured_standing_still_over_ground_s": period_of(still.t, h),
                      "measured_drifting_with_the_water_s": period_of(drift.t, h2)}
    # what travel.py uses as "speed" for the planing flag and the speed part of the roll damping: track.u / v
    crew = TR.straight(13.0, 0.0, 10.0, 25.0)                              # 13 m/s over the ground
    res["speed_used"] = {"track_u_is": "speed over the ground (the track's own u, v)",
                         "planing(13 m/s over ground, 24 m hull)": bool(travel.planing(13.0, 24.0)),
                         "Fn_over_ground": travel.froude(13.0, 24.0),
                         "Fn_through_water_if_4kn_current_with_her": travel.froude(13.0 - 2.06, 24.0),
                         "Fn_through_water_if_4kn_current_against": travel.froude(13.0 + 2.06, 24.0)}
    # the Froude number that decides "planing": does travel.motion take a current at all?
    import inspect
    res["motion_signature"] = str(inspect.signature(travel.motion))
    return res


if __name__ == "__main__":
    which = sys.argv[1:] or ["a", "b", "c", "d", "e"]
    for w in which:
        out[w] = {"a": claim_a, "b": claim_b, "c": claim_c, "d": claim_d, "e": claim_e}[w]()
        print(w, json.dumps(out[w], indent=1, default=float), flush=True)
    json.dump(out, open(os.path.join(HERE, "out_travel_%s.json" % "".join(which)), "w"), indent=1, default=float)
