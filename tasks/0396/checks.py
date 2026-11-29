"""Study 0396: the "is it realistic" checks on the prototype seas (no Blender).

    ~/venv/bin/python tasks/0396/checks.py      -> results/checks.json

1. Hs and Tp measured back from the made sea vs typed in (5 %), every ocean type, three ways of making it:
   sines with 28 (today) and 64 components, FFT cascades (Medium: 256, 120 s loop).
2. Wave groups vs JONSWAP gamma (run length of high waves, groupiness factor).
3. Choppiness: the largest crest push that never folds, per type.
4. The occasional bigger wave: a designed focused group – its crest, and how rare such a wave is at sea.
5. Repeats: the FFT sea's correlation with itself one tile away; the loop.
6. Depth and current: wavelength, speed and period changes.
"""
from __future__ import annotations

import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import presets as P  # noqa: E402
import sea2 as S  # noqa: E402


def target_tp(spec: S.Spec) -> float:
    w = np.linspace(0.15, 12.0, 30000)
    tot = sum(S.jonswap(w, h, tp, g, spec.depth) for h, tp, g, *_ in S.systems(spec))
    return float(2 * math.pi / w[int(np.argmax(tot))])


def sines_back(spec, n, pts, dur=1800.0, dt=0.2):
    rows = S.sines(spec, n)
    t = np.arange(0.0, dur, dt)
    ser = np.array([S.sines_height(x, y, t, rows) for x, y in pts])
    return S.measure_series(ser, dt), rows


def fft_back(spec, pts, n=256, loop=120.0, sizes=None):
    sizes = sizes or S.sizes_for(spec)
    C = S.Cascades(spec, n=n, sizes=sizes, loop=loop, chop=0.0)
    dt = loop / 600
    ser = []
    for ti in np.arange(0.0, loop, dt):
        im = C.frame(ti, want=())
        ser.append(C.sample(im, pts[:, 0], pts[:, 1]))
    ser = np.array(ser).T
    # one whole loop of a periodic sea: no window needed (the periodogram's bins are the sea's own frequencies)
    s = ser - ser.mean(axis=1, keepdims=True)
    P_ = (np.abs(np.fft.rfft(s, axis=1)) ** 2).mean(axis=0)
    f = np.fft.rfftfreq(s.shape[1], dt)
    P_ = np.convolve(P_, np.ones(3) / 3, mode="same")
    i = int(np.argmax(P_[1:]) + 1)
    return dict(hs=round(4 * float(s.std()), 3), tp=round(1 / f[i], 2), hs_modes=round(C.hs_realised(), 3)), C


def check_types():
    rng = np.random.default_rng(3)
    pts = rng.uniform(0, 3000, (48, 2))
    out = []
    for tid in P.TYPES:
        sp = P.spec_of(tid)
        hs_t, tp_t = S.hs_total(sp), target_tp(sp)
        row = dict(id=tid, hs_typed=round(hs_t, 3), tp_typed=round(tp_t, 2))
        for n in (28, 64):
            m, rows = sines_back(sp, n, pts[:16])
            row[f"sines{n}"] = dict(m, hs_err=round(m["hs"] / hs_t - 1, 3), tp_err=round(m["tp"] / tp_t - 1, 3),
                                    components=len(rows))
        loop = 120.0
        m, C = fft_back(sp, pts, loop=loop)
        row["fft"] = dict(m, hs_err=round(m["hs"] / hs_t - 1, 3), tp_err=round(m["tp"] / tp_t - 1, 3),
                          sizes=list(C.sizes), loop=loop)
        print(tid, row, flush=True)
        out.append(row)
    return out


def check_groups():
    out = []
    for g in (1.0, 2.0, 3.3, 5.0, 7.0):
        sp = S.Spec(hs=2.0, tp=8.0, gamma=g, spread=10, seed=11)
        rows = S.sines(sp, 64)
        t = np.arange(0, 3 * 3600.0, 0.2)
        h = S.sines_height(0.0, 0.0, t, rows)
        gr = S.groupiness(h, 0.2)
        out.append(dict(gamma=g, **gr))
        print("groups", out[-1], flush=True)
    return out


def check_chop():
    out = []
    for tid in P.TYPES:
        sp = P.spec_of(tid)
        C = S.Cascades(sp, n=128, sizes=S.sizes_for(sp), loop=60.0, chop=1.0)
        lam = C.lam
        # how far a crest is pushed at that lambda (the largest sideways displacement), and the Jacobian's minimum
        worst_j, push = 9.0, 0.0
        for t in np.linspace(0, 60, 8, endpoint=False):
            im = C.frame(t)
            js = C.jacobian(im)
            worst_j = min(worst_j, min(float(j.min()) for j in js))
            push = max(push, float(np.hypot(sum(d["dx"] for d in im[:1]), sum(d["dy"] for d in im[:1])).max()))
        out.append(dict(id=tid, lam_max=round(lam, 3), jacobian_min_per_cascade=round(worst_j, 3),
                        biggest_push_m=round(push, 2), hs=round(S.hs_total(sp), 2)))
        print("chop", out[-1], flush=True)
    return out


def check_rogue():
    sp = S.Spec(hs=2.0, tp=8.0, gamma=3.3, spread=10, seed=5, rogue=dict(height=2.0, x=0.0, y=0.0, t=60.0))
    grp = S.focused_group(sp)
    t = np.arange(0, 120, 0.1)
    h_grp = S.sines_height(0.0, 0.0, t, grp)
    Hg, _ = S.zero_up_waves(h_grp, 0.1)
    tot = []
    for seed in range(1, 21):
        base = S.sines(S.Spec(hs=2.0, tp=8.0, gamma=3.3, spread=10, seed=seed), 28)
        H, _T = S.zero_up_waves(S.sines_height(0.0, 0.0, np.arange(50, 70, 0.1), base + grp), 0.1)
        tot.append(float(H.max()) / 2.0)
    H = np.array([max(tot) * 2.0])
    # the group alone away from its focus: how much it adds elsewhere (rms over 1 km and 10 min)
    xs = np.linspace(-500, 500, 41)
    far = S.sines_height(xs[:, None], 0.0, np.arange(0, 600, 2.0)[None, :] + 200, grp)
    return dict(focus_crest_m=round(float(h_grp.max()), 2), group_alone_wave_over_hs=round(float(Hg.max()) / 2.0, 2),
                hs=2.0, with_the_sea_over_hs=dict(min=round(min(tot), 2), mean=round(float(np.mean(tot)), 2),
                                                  max=round(max(tot), 2), seeds=len(tot)),
                group_rms_elsewhere_m=round(float(far.std()), 3), base_rms_m=round(0.5, 3),
                rayleigh=S.rayleigh(2.0, 1000),
                waves_per_hour_at_8s=round(3600 / (8.0 / 1.28)),
                note="P(H > 2 Hs) = exp(-8) = 1 in 2,981 waves (Rayleigh, linear sea): at Tp 8 s (Tz ~6.3 s) one "
                     "such wave every ~5 h at one point")


def check_repeat():
    """Correlation of the sea with itself one tile away (1 = it repeats exactly) for three ways of making it."""
    sp = P.spec_of("NORTH_SEA")
    wp = 2 * math.pi / sp.tp
    out = {}
    hs = S.hs_total(sp)
    rows = S.sines(sp, 28)
    e_s = sum(r[0] ** 2 for r in rows)
    for label, big, k_from, with_sines in (("FFT only, big tile 6 x peak wavelength", 6.0, 0.0, False),
                                          ("FFT only, big tile 20 x peak wavelength", 20.0, 0.0, False),
                                          ("mix: sines up to 2.2 x peak frequency, FFT above", 6.0,
                                           float(S.k_of(2.2 * wp, sp.depth)), True)):
        lp = S.G * sp.tp ** 2 / (2 * math.pi)
        sizes = (big * lp, big * lp / 5.75, big * lp / 5.75 / 5.15)
        C = S.Cascades(sp, n=256, sizes=sizes, loop=120.0, k_from=k_from)
        e_f = sum(float(np.sum(np.abs(c.h0) ** 2)) * 2 for c in C.cascades)
        sines_rows = [r for r in rows if r[3] < k_from] if with_sines else []
        e_sin = sum(r[0] ** 2 / 2 for r in sines_rows)     # m0 of the sines
        corr = {}
        for name, shift in (("one big tile", sizes[0]), ("one middle tile", sizes[1]), ("one small tile", sizes[2])):
            cf = sum(float(np.sum(np.abs(c.h0) ** 2 * np.cos(c.kx * shift))) * 2 for c in C.cascades)
            cs = sum(r[0] ** 2 / 2 * math.cos(r[3] * r[1] * shift) for r in sines_rows)
            corr[name] = round((cf + cs) / (e_f + e_sin), 3)
        out[label] = dict(sizes=[round(v, 1) for v in sizes], correlation=corr,
                          fft_share_of_energy=round(e_f / (e_f + e_sin), 3),
                          sines=len(sines_rows), hs=round(4 * math.sqrt(e_f + e_sin), 2))
    out["today (28 sines)"] = dict(correlation={"124 m": round(_corr(rows, 124.0), 3), "1 km": round(_corr(rows, 1000.0), 3)})
    return dict(sea="NORTH_SEA", hs=round(hs, 2), ways=out,
                note="1 = the same sea one tile further (a visible repeat from above); below ~0.3 not seen")


def _corr(rows, shift):
    e = sum(r[0] ** 2 for r in rows)
    return sum(r[0] ** 2 * math.cos(r[3] * r[1] * shift) for r in rows) / e


def check_depth_current():
    out = []
    for tp in (5.5, 8.0, 12.0):
        w = 2 * math.pi / tp
        L0 = S.G * tp * tp / (2 * math.pi)
        for h in (8.0, 15.0, 30.0):
            k = float(S.k_of(w, h))
            c = w / k
            out.append(dict(tp=tp, depth=h, wavelength=round(2 * math.pi / k, 1), deep_wavelength=round(L0, 1),
                            speed=round(c, 2), deep_speed=round(S.G * tp / (2 * math.pi), 2),
                            tma_factor_at_peak=round(float(S.tma(w, h)), 3)))
    cur = []
    for u in (-1.5, 0.0, 1.5):
        tp = 5.5
        w = 2 * math.pi / tp
        k = float(S.k_of(w, 0))
        cur.append(dict(current_along_waves=u, period_seen_from_a_fixed_point=round(2 * math.pi / (w + k * u), 2),
                        period_in_the_water=tp))
    # TMA: a wind sea from Bft 5 over 80 km at 8 m vs deep (keep_hs False: the bottom takes energy)
    hs, tp_, g = S.wind_sea(5, 80_000)
    w = np.linspace(0.2, 8, 8000)
    deep = float(np.trapezoid(S.jonswap(w, hs, tp_, g, 0.0), w))
    shallow = float(np.trapezoid(S.jonswap(w, hs, tp_, g, 8.0, keep_hs=False), w))
    return dict(depth=out, current=cur, tma_bft5_8m=dict(hs_deep=round(hs, 2), hs_8m=round(4 * math.sqrt(shallow), 2),
                                                          ratio=round(math.sqrt(shallow / deep), 3)))


def check_cost():
    """NumPy cost of the two ways (one core): sines per point per wave; FFT per frame per cascade."""
    out = {}
    x = np.random.default_rng(0).uniform(0, 500, 85_000)
    rows = S.sines(S.Spec(hs=2, tp=8), 28)
    t0 = time.perf_counter()
    for _ in range(3):
        S.sines_height(x, x * 0.3, 10.0, rows)
    dt = (time.perf_counter() - t0) / 3
    out["sines_numpy_ns_per_point_per_wave"] = round(dt / len(x) / len(rows) * 1e9, 2)
    for n in (128, 256, 512):
        C = S.Cascades(S.Spec(hs=2, tp=8, chop=0.5), n=n, sizes=(400.0, 70.0, 13.6), loop=120.0)
        t0 = time.perf_counter()
        for i in range(4):
            C.frame(i * 0.04)
        out[f"fft_frame_ms_n{n}_3_cascades_8_fields"] = round((time.perf_counter() - t0) / 4 * 1000, 1)
    return out


if __name__ == "__main__":
    which = sys.argv[1:] or ["types", "groups", "chop", "rogue", "repeat", "depth", "cost"]
    path = os.path.join(common.RESULTS, "checks.json")
    import json
    data = json.load(open(path)) if os.path.isfile(path) else {}
    fns = dict(types=check_types, groups=check_groups, chop=check_chop, rogue=check_rogue, repeat=check_repeat,
               depth=check_depth_current, cost=check_cost)
    for w in which:
        data[w] = fns[w]()
        print(w, "done", flush=True)
    data.pop("machine", None)
    common.save("checks", data)
