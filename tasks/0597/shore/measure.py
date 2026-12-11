"""Study 0597, piece S: the measurements (results/*.json). Run each part on one core:

    taskset -c 1 ~/venv/bin/python tasks/0597/shore/measure.py --part round1|straight|eikonal|maps|breaking|cost|scale

Timings are medians of 5 repeats on one core of the web machine (4 cores shared with other work at the time).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import coast as CO  # noqa: E402
import rays as RY  # noqa: E402
import shore as S312  # noqa: E402  (0312's shore.py, copied unchanged)
import shore2 as S2  # noqa: E402
from fresing_render.core import sea as SEA  # noqa: E402
from fresing_render.core import sea_types as ST  # noqa: E402

OUT = os.path.join(HERE, "results")
TYPES = ("NORTH_SEA", "ATLANTIC", "TROPICAL", "SHALLOW")
TIMES = (0.0, 3.3, 7.1, 11.9)
STEP = 4.0


def med(fn, n=5):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        r = fn()
        ts.append(time.perf_counter() - t0)
    return float(np.median(ts)), r


def dump(name, data):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(data, f, indent=1, default=lambda o: float(o) if isinstance(o, np.floating) else int(o))
    print("wrote", name)


# ---------------------------------------------------------------------------------------------------------------
# 1. round 1: 0312's tables on today's sea
# ---------------------------------------------------------------------------------------------------------------


class ShoreRows(S312.Shore):
    """0312's Shore, its code unchanged, fed today's rows with ONE change: the fourth number of each row is
    omega^2 / g of the row's own omega in the water (0312 works out omega = sqrt(g k) from it), not the row's k."""

    def __init__(self, rows, omegas, **kw):
        self.omegas = [float(w) for w in omegas]
        comps = [(r[0], r[1], r[2], w * w / 9.81, r[4]) for r, w in zip(rows, self.omegas)]
        super().__init__(comps, **kw)


def _shore_numbers(sh, comps_amp):
    tb = sh.tables()
    xs, Phi, A, KX, foam, q, hs = tb
    surf = xs[foam > 0.05]
    return tb, {"hs_at_far_edge": float(hs[0]), "surf_zone_m": float(sh.x_shore - surf.min()) if len(surf) else 0.0,
                "breaks_at_depth_m": float(sh.depth(surf.min())) if len(surf) else 0.0}


def part_round1():
    old = json.loads(os.popen("git -C '%s' show origin/task/0312-study-vessels-on-the-sea:tools/vessels_proto/out/"
                              "shore.json" % HERE).read() or "{}")
    res = {"what": "0312's shore tables (tools/vessels_proto/shore.py, copied unchanged as shore.py) re-run on "
                   "today's main; Calm-type seas = core/sea.components(bft, 20 deg) (still the 28 deep-water rows), and "
                   "today's Spec rows (64, each with its own omega) of the ocean types", "rows": {}}
    X, Y = np.meshgrid(np.linspace(-200, 0, 400), np.linspace(-50, 50, 200), indexing="ij")
    for bft in (3.0, 5.0):
        comps = SEA.components(bft, 20.0)
        sh = S312.Shore(comps)
        t_tab, tb = med(sh.tables)
        _, n = _shore_numbers(sh, None)
        t_s, _ = med(lambda: sh.surface(X, Y, 10.0, tb))
        n.update(hs_open=SEA.hs(comps), tables_ms=t_tab * 1e3, surface_ms=t_s * 1e3, points=X.size,
                 ns_per_point_per_comp=t_s / X.size / len(comps) * 1e9, flux_spread_outside_surf=S312.flux_check(sh),
                 rows=len(comps))
        o = old.get(f"bft{bft:g}", {})
        res["rows"][f"bft{bft:g}"] = {"0312": {k: o.get(k) for k in ("hs_open", "surf_zone_m", "breaks_at_depth_m",
                                                                      "tables_ms", "ns_per_point_per_comp",
                                                                      "flux_spread_outside_surf")},
                                      "today": n}
    # today's Spec rows: unchanged code vs the row's own omega
    for tid in ("NORTH_SEA", "SHALLOW", "ATLANTIC"):
        spec = ST.type_spec(tid)
        d = SEA.drawn(spec)
        rows = [r for r in d.rows]
        R = S2.rows_of(spec)
        sel = R["dx"] > 0.05
        h0 = spec.depth
        # unchanged: 0312 takes omega = sqrt(g k) of the row's k (deep water) – wrong for finite depth and a current
        om_0312 = np.sqrt(9.81 * R["k_ref"])
        per_err = np.abs(2 * math.pi / om_0312 - 2 * math.pi / R["omega"]) / (2 * math.pi / R["omega"])
        drift = np.abs(om_0312 - R["omega"]) * 60.0
        # with the row's own omega in the water: k_far = the row's own k again?
        kf = np.array([float(S312.wavenumber(w, h0)) for w in R["omega_w"]])
        k_back = float(np.max(np.abs(kf - R["k_ref"]) / R["k_ref"]))
        sh = ShoreRows(rows, R["omega_w"], h0=h0, slope=1 / 30, x_shore=0.0, x_far=-600.0)
        t_tab, tb = med(sh.tables)
        _, n = _shore_numbers(sh, None)
        t_s, _ = med(lambda: sh.surface(X, Y, 10.0, tb))
        n.update(hs_open=SEA.hs_total(spec), tables_ms=t_tab * 1e3, surface_ms=t_s * 1e3, rows=len(rows),
                 shoreward_rows=int(sel.sum()), ns_per_point_per_comp=t_s / X.size / len(rows) * 1e9,
                 flux_spread_outside_surf=_flux_rows(sh))
        res["rows"][tid] = {
            "today_row_omega": n,
            "unchanged_code_period_error_max": float(per_err.max()),
            "unchanged_code_period_error_longest_row": float(per_err[np.argmin(R["k_ref"])]),
            "unchanged_code_phase_drift_rad_per_min_max": float(drift.max()),
            "row_k_back_from_row_omega_max_rel": k_back,
        }
    res["change"] = ("0312's per-wave tables fit today's rows with ONE change: omega from the row (core/sea.row_omega, "
                     "less k (d . U) for the current) instead of sqrt(g k); its k at the sea's depth then comes back as "
                     "the row's own k. Unchanged code mis-times finite-depth rows (period error and phase drift above).")
    dump("round1.json", res)


def _flux_rows(sh):
    xs, Phi, A, KX, foam, q, hs = sh.tables()
    h = sh.depth(xs)
    worst = 0.0
    for c, w in enumerate(sh.omegas):
        a = sh.comps[c][0]
        k = S312.wavenumber(w, np.maximum(h, 1e-3))
        cg = S312.group_speed(w, k, np.maximum(h, 1e-3))
        cos = KX[c] / k
        fl = (a * A[c]) ** 2 * cg * cos
        ok = (foam == 0) & (h > 0.5) & (A[c] > 0)
        if ok.sum() > 2:
            worst = max(worst, float(np.ptp(fl[ok]) / max(fl[ok].mean(), 1e-12)))
    return worst


# ---------------------------------------------------------------------------------------------------------------
# 2. straight beach: rays vs 0312's tables (and the exact answer), flux, eikonal
# ---------------------------------------------------------------------------------------------------------------


def straight_check(T, deg, step=STEP, ds=4.0, dy=2.0, h0=30.0):
    t = CO.straight()
    F = CO.DepthField(t)
    w = 2 * math.pi / T
    th = math.radians(deg)
    kref = RY.k_of(w, h0)
    M = S2.make_maps(F, [w], [kref], [th], step=step, dy=dy, ds=ds, keep=(0,))
    X, Y = M.X, M.Y
    dep = F.depth_at(X, Y)
    phi = M.dphi[0] + kref * (math.cos(th) * X + math.sin(th) * Y)
    K = M.K[0]
    # 0312's tables for the same wave (tiny amplitude: no breaking), its far field at h0 = the band's reference
    comp = (1e-4, math.cos(th), math.sin(th), w * w / 9.81, 0.0)
    sh = S312.Shore([comp], h0=h0, slope=1 / 30, x_shore=100.0, x_far=-500.0, n=2048)
    xs, Phi, A, KX, foam, q, hs = sh.tables()
    ky = float(S312.wavenumber(w, h0)) * math.sin(th)
    phi_0312 = np.interp(X, xs, Phi[0]) + ky * Y + kref * math.cos(th) * (-500.0)
    A0 = np.interp(X, xs, A[0]) / A[0][0]
    m = (dep > 0.5) & (np.abs(Y) < 300) & (M.cover[0] > 0)
    dphase = np.abs(phi - phi_0312)[m]
    dK = np.abs(K / A0 - 1)[m]
    # energy flux across x = const: mean over y of (K)^2 cg cos(theta), theta from the phase map
    k, c, cg, _ = RY.disp(w, np.maximum(dep, 0.05))
    gy, gx = np.gradient(phi, step)
    cos = gx / np.maximum(np.hypot(gx, gy), 1e-9)
    flux = K.astype(float) ** 2 * cg * cos
    cols = [j for j in range(flux.shape[1]) if np.all(dep[:, j][np.abs(M.g) < 300] > 0.5)]
    fl = np.array([flux[np.abs(M.g) < 300, j].mean() for j in cols])
    return dict(period_s=T, angle_deg=deg, phase_vs_0312_max_rad=float(dphase.max()),
                phase_vs_0312_rms_rad=float(np.sqrt(np.mean(dphase ** 2))), K_vs_0312_max_rel=float(dK.max()),
                K_vs_0312_rms_rel=float(np.sqrt(np.mean(dK ** 2))),
                flux_spread_across_shore=float(np.ptp(fl) / fl.mean()),
                checked_to_depth_m=0.5, nodes=int(m.sum()))


def tube_flux(R, F, wave=0, m=10, h_min=2.0):
    """Energy flux between ray i and ray i + m (a tube m rays wide), relative to the edge: (K^2 cg b_m) / (K0^2 cg0
    b_m0) along the tube, where b_m is measured between the two rays (not from the neighbours K came from).
    Returns the worst spread (max - min) over tubes that stay outside caustics, and how many tubes."""
    x, y, al, cr = R.x[wave].astype(float), R.y[wave].astype(float), R.alive[wave], R.cross[wave]
    K, cg = R.K[wave].astype(float), R.cg[wave].astype(float)
    th = np.arctan2(R.ky[wave], R.kx[wave])
    worst, n = 0.0, 0
    spreads = []
    for i in range(0, x.shape[0] - m, m):
        a, b = i, i + m
        ok = al[a] & al[b] & ~cr[a:b + 1].any(0) & np.isfinite(K[a:b + 1]).all(0)
        ok &= (F.depth_at(x[a], y[a]) > h_min) & (F.depth_at(x[b], y[b]) > h_min)
        ok &= (np.abs(x[a]) < 500) & (np.abs(y[a]) < 500) & (np.abs(y[b]) < 500)
        if ok.sum() < 20:
            continue
        mid = (a + b) // 2
        nx, ny = -np.sin(th[mid]), np.cos(th[mid])
        bm = (x[b] - x[a]) * nx + (y[b] - y[a]) * ny
        Kt = np.sqrt(np.mean(K[a:b + 1] ** 2, 0))
        f = Kt ** 2 * cg[mid] * bm
        f = f[ok] / f[ok][0]
        spreads.append(float(np.ptp(f)))
        n += 1
    spreads = np.array(spreads)
    return dict(tubes=n, flux_spread_median=float(np.median(spreads)) if n else None,
                flux_spread_p90=float(np.percentile(spreads, 90)) if n else None)


def part_straight():
    res = {"what": "0312's straight beach (1:30, depth 20 m at the edge x = -500 m, waterline x = 100 m): our rays "
                   "gridded at 4 m vs 0312's tables (2048 samples) of the same wave, tiny amplitude (no breaking); "
                   "checked where the water is deeper than 0.5 m and |y| < 300 m", "waves": []}
    for T, deg in ((4.0, 0.0), (8.0, 0.0), (8.0, 30.0), (13.0, 20.0), (9.0, 60.0)):
        res["waves"].append(straight_check(T, deg))
    # the eikonal on the same straight beach against the exact answer (phase = ky y + integral of kx dx)
    res["eikonal_straight"] = []
    t = CO.straight()
    F = CO.DepthField(t)
    for step in (4.0, 2.0):
        T, deg = 8.0, 30.0
        w, th = 2 * math.pi / T, math.radians(deg)
        kref = RY.k_of(w, 30.0)
        phi, K, dep, tm, X, Y, k = _eik_maps(F, w, kref, th, step, (900 * math.tan(th) + 40, 40))
        M = S2.make_maps(F, [w], [kref], [th], step=step, dy=min(2.0, step / 2), ds=min(4.0, step))
        phr = M.dphi[0] + kref * (math.cos(th) * M.X + math.sin(th) * M.Y)
        ky = kref * math.sin(th)
        kx = np.sqrt(np.maximum(k ** 2 - ky ** 2, 0))
        n = kx.shape[1]
        ex = ky * Y + kref * math.cos(th) * (-500) + np.concatenate(
            [np.zeros((kx.shape[0], 1)), np.cumsum(0.5 * (kx[:, 1:] + kx[:, :-1]) * step, axis=1)], 1)
        m = (dep > 0.5) & (np.abs(Y) < 300)
        res["eikonal_straight"].append(dict(grid_m=step, period_s=T, angle_deg=deg,
                                            eikonal_phase_err_max_rad=float(np.nanmax(np.abs(phi - ex)[m])),
                                            rays_phase_err_max_rad=float(np.nanmax(np.abs(phr - ex)[m & np.isfinite(phr)]))))
    # flux between rays on the curved coast (outside caustics, on the grid, deeper than 2 m)
    t = CO.make()
    F = CO.DepthField(t)
    res["coast_tube_flux"] = []
    for T, deg in ((8.0, 0.0), (13.0, -20.0)):
        w = 2 * math.pi / T
        R = RY.trace(F, [w], [RY.k_of(w, 30.0)], [math.radians(deg)], y_lo=-560 - 500 * max(0, math.tan(math.radians(deg))),
                     y_hi=560 + 500 * max(0, -math.tan(math.radians(deg))), dy=2.0, ds=4.0)
        res["coast_tube_flux"].append(dict(period_s=T, angle_deg=deg, **tube_flux(R, F)))
    dump("straight.json", res)


# ---------------------------------------------------------------------------------------------------------------
# 3. rays vs eikonal on the coast
# ---------------------------------------------------------------------------------------------------------------


def _eik_maps(F, w, kref, th, step, pad):
    half = F.half
    gx = np.arange(-half, half + 1e-9, step)
    gy = np.arange(-half - pad[0], half + pad[1] + 1e-9, step)
    X, Y = np.meshgrid(gx, gy)
    dep = F.depth_at(X, Y)
    k, c, cg, _ = RY.disp(w, np.maximum(dep, 0.05))
    kmap = np.where(dep > RY.H_STOP, k, np.inf)
    he = dep[:, 0]
    ke = k[:, 0]
    sin_t = kref * math.sin(th) / ke
    phi_left = kref * math.sin(th) * gy + kref * math.cos(th) * (-half)
    t0 = time.perf_counter()
    phi, nsw = RY.eikonal(kmap, step, phi_left)
    t1 = time.perf_counter()
    L = RY.transport(phi, cg, step, np.log(cg[:, 0]))
    t2 = time.perf_counter()
    K = np.sqrt(np.exp(L) / cg)
    sl = slice(int(round(pad[0] / step)), int(round(pad[0] / step)) + len(gx))
    return phi[sl], K[sl], dep[sl], (t1 - t0, t2 - t1, nsw), X[sl], Y[sl], k[sl]


def part_eikonal():
    t = CO.make()
    F = CO.DepthField(t)
    res = {"what": "one wave on the invented coast: rays (dy 2 m, ds 4 m, gridded) vs the eikonal (fast sweeping, "
                   "second-order slowness, the grid widened sideways so oblique waves come in) + transport; times on "
                   "1 core (median of 5); differences where the water is deeper than 0.5 m", "waves": []}
    for T, deg in ((6.7, 0.0), (13.0, -20.0), (9.0, -60.0)):
        w = 2 * math.pi / T
        th = math.radians(deg)
        kref = RY.k_of(w, 30.0)
        pad = (900 * max(0, math.tan(th)) + 40, 900 * max(0, -math.tan(th)) + 40)
        for step in (4.0, 2.0):
            def run_rays():
                return S2.make_maps(F, [w], [kref], [th], step=step, dy=min(2.0, step / 2), ds=min(4.0, step))
            t_r, M = med(run_rays, 3 if step == 2.0 else 5)
            phi_r = M.dphi[0] + kref * (math.cos(th) * M.X + math.sin(th) * M.Y)

            def run_eik():
                return _eik_maps(F, w, kref, th, step, pad)
            t_e, (phi_e, K_e, dep, (te, tt, nsw), X, Y, k) = med(run_eik, 3 if step == 2.0 else 5)
            wet = dep > 0.5
            both = wet & (M.cover[0] > 0) & np.isfinite(phi_e)
            d = (phi_r - phi_e)[both]
            # where the eikonal is "kinked": first arrivals of two families meet; |grad| differs from k there
            gy_, gx_ = np.gradient(phi_e, step)
            grad_err = np.abs(np.hypot(gx_, gy_) / k - 1)
            kinks = wet & (grad_err > 0.2)
            Kr = M.K[0]
            mK = both & (dep > 1.0) & np.isfinite(K_e)
            eik_K_nan = float((wet & ~np.isfinite(K_e)).sum() / wet.sum())
            res["waves"].append(dict(
                period_s=T, angle_deg=deg, grid_m=step,
                rays_s=t_r, rays_trace_s=M.times["trace_s"], rays_grid_s=M.times["grid_s"],
                eikonal_s=t_e, eikonal_sweeps=nsw,
                phase_diff_rms_rad=float(np.sqrt(np.mean((d - np.median(d)) ** 2))),
                phase_diff_p99_rad=float(np.percentile(np.abs(d - np.median(d)), 99)),
                rays_holes_share_of_wet=float(((M.cover[0] == 0) & wet).sum() / wet.sum()),
                rays_crossing_share_of_wet=float((M.multi[0] & wet).sum() / wet.sum()),
                eikonal_kink_share_of_wet=float(kinks.sum() / wet.sum()),
                K_rel_diff_median=float(np.median(np.abs(K_e[mK] / np.maximum(Kr[mK], 1e-6) - 1))),
                K_rel_diff_p90=float(np.percentile(np.abs(K_e[mK] / np.maximum(Kr[mK], 1e-6) - 1), 90)),
                eikonal_K_missing_share=eik_K_nan,
                eikonal_K_over_3_share=float(((K_e > 3) & wet).sum() / wet.sum()),
                rays_K_over_3_share=float(((Kr > 3) & wet).sum() / wet.sum()),
            ))
            print(res["waves"][-1])
    dump("rays_vs_eikonal.json", res)


# ---------------------------------------------------------------------------------------------------------------
# 4. how many maps
# ---------------------------------------------------------------------------------------------------------------


def _setup(tid, step=STEP):
    t = CO.make()
    F = CO.DepthField(t)
    spec = ST.type_spec(tid)
    R = S2.rows_of(spec)
    n = int(round(2 * CO.HALF / step)) + 1
    g = np.linspace(-CO.HALF, CO.HALF, n)
    X, Y = np.meshgrid(g, g)
    dep = F.depth_at(X, Y)
    return t, F, spec, R, X, Y, dep


def truth(F, R, dep, step=STEP):
    sel = S2.shoreward(R)
    idx = np.where(sel)[0]
    wet = dep > RY.H_STOP
    peak = idx[np.argmax(R["amp"][idx])]
    t0 = time.perf_counter()
    M = S2.make_maps(F, R["omega_w"][idx], R["k_ref"][idx], R["theta"][idx], step=step, wet=wet,
                     keep=(int(np.argmax(R["amp"][idx])),))
    t_all = time.perf_counter() - t0
    n = dep.shape[0]
    dphi = np.zeros((len(R["amp"]), n, n), np.float32)
    K = np.ones((len(R["amp"]), n, n), np.float32)
    dphi[idx] = M.dphi
    K[idx] = M.K
    # rows running out to sea: no maps; near the land they fade with the breaking like every row
    hs_unb = S2.hs_unbroken(R["amp"], K)
    sat, s_past = S2.saturation(dep, hs_unb, M.kept[int(np.argmax(R["amp"][idx]))], step, CO.HALF)
    return dict(M=M, idx=idx, dphi=dphi, K=K, sat=sat, s_past=s_past, hs_unb=hs_unb, t_all=t_all, peak=peak)


def band_mask(dep, X, Y, cover_any, h_band=10.0):
    return (dep > RY.H_STOP) & (dep <= h_band) & (np.abs(Y) < 450) & cover_any


def eta(R, X, Y, t, dphi, K, sat, rows=None):
    rows = range(len(R["amp"])) if rows is None else rows
    return S2.surface(R, list(rows), X, Y, t, [dphi[r] for r in rows], [K[r] for r in rows], sat)


def err(R, X, Y, band, tru, dphi, K, sat):
    num = den = 0.0
    for t in TIMES:
        a = eta(R, X, Y, t, tru["dphi"], tru["K"], sat)[band]
        b = eta(R, X, Y, t, dphi, K, sat)[band]
        num += np.sum((a - b) ** 2)
        den += np.sum(a ** 2)
    return float(math.sqrt(num / den))


def visual_err(R, X, Y, band, tru, dphi, K, step=STEP):
    """What the eye sees of a row: its local wavelength and direction (the phase's gradient) and its height. Returns
    the relative error of the wave vector |grad (phase - true phase)| / |k| as energy-weighted quantiles over the band
    (median, 90 %) and the energy share of the band where it is above 10 %, and the rms relative error of the
    unbroken Hs. A constant phase offset of a row is invisible in a random sea; a wrong wave vector or height is not."""
    es, ws = [], []
    for r in range(len(R["amp"])):
        d = dphi[r].astype(float) - tru["dphi"][r]
        w = ((R["amp"][r] * tru["K"][r]) ** 2)[band]
        if not np.any(d[band]):
            es.append(np.zeros(w.shape))
            ws.append(w)
            continue
        gy, gx = np.gradient(d, step)
        pt = tru["dphi"][r] + R["k_ref"][r] * (R["dx"][r] * X + R["dy"][r] * Y)
        ty, tx = np.gradient(pt, step)
        e = (np.hypot(gx, gy) / np.maximum(np.hypot(tx, ty), 1e-6))[band]
        es.append(np.nan_to_num(e, nan=1.0))
        ws.append(w)
    e = np.concatenate(es)
    w = np.concatenate(ws)
    o = np.argsort(e)
    c = np.cumsum(w[o]) / w.sum()
    med_, p90 = float(np.interp(0.5, c, e[o])), float(np.interp(0.9, c, e[o]))
    above = float(w[e > 0.1].sum() / w.sum())
    hs_a = S2.hs_unbroken(R["amp"], K)
    hs_t = tru["hs_unb"]
    hs_e = float(np.sqrt(np.mean(((hs_a - hs_t) / np.maximum(hs_t, 1e-6))[band] ** 2)))
    return dict(wave_vector_error_median=med_, wave_vector_error_p90=p90, share_above_10pct=above, hs_error=hs_e)


def looks_ok(v):
    return v["wave_vector_error_median"] <= 0.03 and v["hs_error"] <= 0.05


def grouped(F, R, tru, dep, G_n, how, Lc, step=STEP, M=None, labels=None):
    sel = S2.shoreward(R) & (R["L0"] >= Lc)
    if M is None:
        labels, om, th = S2.group_rows(R, sel, G_n)
        kref = np.array([RY.k_of(o, R["depth"]) for o in om])
        wet = dep > RY.H_STOP
        M = S2.make_maps(F, om, kref, th, step=step, wet=wet)
    n = dep.shape[0]
    dphi = np.zeros((len(R["amp"]), n, n), np.float32)
    K = np.ones((len(R["amp"]), n, n), np.float32)
    for r in np.where(sel)[0]:
        g = labels[r]
        dphi[r], K[r] = S2.row_maps_from_group(R, r, M, g, dep, how)
    return dphi, K, M, labels


def part_maps(types=TYPES):
    res = {"what": "the sea over the invented coast (1 km x 1 km, maps on a 4 m grid): 'truth' = every shoreward row "
                   "traced on its own; the error = rms of (approximation - truth) of the surface over the shore band "
                   "(wet, depth <= 10 m, |y| < 450 m) at 4 moments, relative to the truth's rms; the same breaking "
                   "(saturation from the truth) in both", "types": {}}
    for tid in types:
        t, F, spec, R, X, Y, dep = _setup(tid)
        tru = truth(F, R, dep)
        band = band_mask(dep, X, Y, (tru["M"].cover > 0).any(0))
        sat = tru["sat"]
        out = {"rows": len(R["amp"]), "shoreward_rows": int(len(tru["idx"])), "truth_make_s_1core": tru["t_all"],
               "hs_total": SEA.hs_total(spec), "band_nodes": int(band.sum())}
        # rows too short to need maps (drawn as the open sea, only the breaking applied)
        cut = []
        for Lc in (0, 2, 5, 10, 20, 40, 80):
            sel = S2.shoreward(R) & (R["L0"] >= Lc)
            dphi = np.where(sel[:, None, None], tru["dphi"], 0.0)
            K = np.where(sel[:, None, None], tru["K"], 1.0)
            c = dict(L0_min_m=Lc, rows_with_maps=int(sel.sum()), surface_error=err(R, X, Y, band, tru, dphi, K, sat))
            c.update(visual_err(R, X, Y, band, tru, dphi, K))
            cut.append(c)
            print(tid, c)
        out["length_cut"] = cut
        Lc = max([c["L0_min_m"] for c in cut if looks_ok(c)] or [0])
        out["chosen_L0_min_m"] = Lc
        sel = S2.shoreward(R) & (R["L0"] >= Lc)
        sweep = []
        for G_n in (1, 2, 4, 8, 16, 24, 32):
            dphi_l, K_l, M, labels = grouped(F, R, tru, dep, G_n, "local", Lc)
            c = dict(scheme="k-means groups", maps=G_n, surface_error=err(R, X, Y, band, tru, dphi_l, K_l, sat),
                     make_s_1core=M.times["trace_s"] + M.times["grid_s"])
            c.update(visual_err(R, X, Y, band, tru, dphi_l, K_l))
            sweep.append(c)
            print(tid, c)
        for nt, na in ((2, 3), (3, 3), (3, 5), (4, 5), (4, 7), (6, 7)):
            lt, la, om, th = S2.lattice(R, sel, nt, na)
            kref = np.array([RY.k_of(o, R["depth"]) for o in om])
            M = S2.make_maps(F, om, kref, th, step=STEP, wet=dep > RY.H_STOP)
            n = dep.shape[0]
            dphi = np.zeros((len(R["amp"]), n, n), np.float32)
            K = np.ones_like(dphi)
            for r in np.where(sel)[0]:
                dphi[r], K[r] = S2.row_maps_from_lattice(R, r, M, lt, la)
            c = dict(scheme="lattice %d periods x %d directions" % (nt, na), maps=nt * na,
                     surface_error=err(R, X, Y, band, tru, dphi, K, sat), make_s_1core=M.times["trace_s"] + M.times["grid_s"])
            c.update(visual_err(R, X, Y, band, tru, dphi, K))
            sweep.append(c)
            print(tid, c)
        out["sweep"] = sweep
        ok = [c["maps"] for c in sweep if c["surface_error"] <= 0.10]
        out["maps_for_10pct_surface"] = min(ok) if ok else "none of the tried (needs a map per row: %d)" % sel.sum()
        ok = [(c["maps"], c["scheme"]) for c in sweep if looks_ok(c)]
        out["maps_for_looks"] = min(ok) if ok else None
        res["types"][tid] = out
    # texel: the North Sea's groups for 10 %, traced at 2 m, stored at 2 / 4 / 8 / 16 m
    res["texel"] = texel_study(4, 5)
    # MB
    sizes = []
    for G_n in (6, 20, 42, 56):
        for tex in (2, 4, 8):
            nodes = (1000 / tex + 1) ** 2
            sizes.append(dict(groups=G_n, texel_m=tex, area="1 km x 1 km",
                              mb_16bit=G_n * 2 * nodes * 2 / 1e6, mb_float32=G_n * 2 * nodes * 4 / 1e6))
    res["sizes"] = sizes
    dump("maps.json", res)


def texel_study(nt, na, tid="NORTH_SEA"):
    """The lattice's maps traced at 2 m, stored every 2 / 4 / 8 / 16 m and read back bilinear at the 2 m nodes."""
    t, F, spec, R, X2, Y2, dep2 = _setup(tid, 2.0)
    tru = truth(F, R, dep2, 2.0)
    band = band_mask(dep2, X2, Y2, (tru["M"].cover > 0).any(0))
    sel = S2.shoreward(R)
    lt, la, om, th = S2.lattice(R, sel, nt, na)
    kref = np.array([RY.k_of(o, R["depth"]) for o in om])
    M2 = S2.make_maps(F, om, kref, th, step=2.0, ds=2.0, wet=dep2 > RY.H_STOP)
    out = []
    base = None
    n = dep2.shape[0]
    for tex in (2, 4, 8, 16):
        s = int(tex / 2)
        Mx = M2
        if s > 1:
            sub_d = M2.dphi[:, ::s, ::s]
            sub_K = M2.K[:, ::s, ::s]
            Mx = S2.Maps(2.0, CO.HALF, M2.omegas, M2.k_refs, M2.thetas,
                         np.stack([S2.sample(a, CO.HALF, tex, X2, Y2) for a in sub_d]).astype(np.float32),
                         np.stack([S2.sample(a, CO.HALF, tex, X2, Y2) for a in sub_K]).astype(np.float32),
                         M2.multi, M2.cover, {}, {})
        dphi = np.zeros((len(R["amp"]), n, n), np.float32)
        K = np.ones_like(dphi)
        for r in np.where(sel)[0]:
            dphi[r], K[r] = S2.row_maps_from_lattice(R, r, Mx, lt, la)
        c = dict(texel_m=tex, maps=nt * na)
        c.update(visual_err(R, X2, Y2, band, tru, dphi, K, step=2.0))
        if base is None:
            base = {"dphi": dphi, "K": K, "hs_unb": S2.hs_unbroken(R["amp"], K)}
        else:
            v = visual_err(R, X2, Y2, band, base, dphi, K, step=2.0)
            c.update({k + "_vs_2m": v[k] for k in v})
        out.append(c)
        print("texel", c)
    return out


# ---------------------------------------------------------------------------------------------------------------
# 5. breaking, run-up
# ---------------------------------------------------------------------------------------------------------------

CUTS = {"bay (1:60, sandbar)": -80.0, "plain beach (~1:32)": 150.0, "headland (1:15)": 330.0}


def breaking_numbers(tid, tru=None):
    t, F, spec, R, X, Y, dep = _setup(tid)
    if tru is None:
        tru = truth(F, R, dep)
    sat, s_past, hs_unb = tru["sat"], tru["s_past"], tru["hs_unb"]
    g = X[0]
    systems = SEA.systems(spec)
    tp = max(systems, key=lambda s: s[0])[1]
    H0 = SEA.hs_total(spec)
    out = {"hs_total_m": H0, "tp_main_s": tp, "cuts": {}}
    for name, yc in CUTS.items():
        i = int(np.argmin(np.abs(g - yc)))
        d = dep[i]
        wet = d > RY.H_STOP
        xw = g[wet].max()                                   # the waterline
        broke = (sat[i] < 0.98) & wet
        jb = int(np.argmax(broke)) if broke.any() else None
        cut = {"waterline_x_m": float(xw)}
        if jb is not None:
            cut.update(breaks_at_x_m=float(g[jb]), breaker_hs_m=float(hs_unb[i, jb]), breaker_depth_m=float(d[jb]),
                       surf_zone_m=float(xw - g[jb]))
            # re-forming behind the bar: sat recovers? (it cannot: the running minimum) – Hs shoreward of the bar
            hs_b = hs_unb[i] * sat[i]
            if "sandbar" in name:
                cut["hs_on_bar_crest_m"] = float(hs_b[np.argmin(np.where((g > g[jb] - 1) & (g < xw - 30) & wet, d, 99))])
                cut["bar_crest_depth_m"] = float(np.min(np.where((g > g[jb] - 1) & (g < xw - 30) & wet, d, 99)))
            # actively breaking (the height still falling as the wave goes in) vs re-formed (a trough behind a bar)
            falling = np.r_[False, np.diff(hs_b) < -0.002] & wet & (g >= g[jb])
            cut["actively_breaking_m"] = float(falling.sum() * (g[1] - g[0]))
        # foreshore slope at the waterline (over +-1 m of height)
        hrow = t.h[int(np.argmin(np.abs(t.xs - yc)))]
        xs = t.xs
        jw = int(np.argmin(np.abs(hrow)))
        lo = int(np.argmin(np.abs(hrow + 1.0)))
        hi = int(np.argmin(np.abs(hrow - 1.0)))
        beta = float(2.0 / max(abs(xs[hi] - xs[lo]), 1e-6))
        st = S2.stockdon(H0, tp, beta)
        cut.update(foreshore_slope=beta, runup_r2_m=st["r2"], setup_m=st["setup"], swash_m=st["swash"],
                   runup_reach_up_beach_m=st["r2"] / beta, iribarren=st["iribarren"],
                   hunt_regular_runup_m=S2.hunt(H0, tp, beta))
        out["cuts"][name] = cut
    out["surf_area_share_of_wet"] = float(((sat < 0.98) & (dep > RY.H_STOP)).sum() / (dep > RY.H_STOP).sum())
    return out, tru


def part_breaking():
    res = {"what": "breaking (Hs <= 0.78 h, carried along the peak row's rays), run-up (Stockdon et al. 2006 with the "
                   "type's whole Hs and its main system's Tp; Hunt 1959 beside it) on three cross-shore cuts of the "
                   "invented coast", "types": {}}
    for tid in ("NORTH_SEA", "ATLANTIC", "TROPICAL", "SHALLOW"):
        res["types"][tid], _ = breaking_numbers(tid)
        print(tid, json.dumps(res["types"][tid], indent=0)[:800])
    dump("breaking.json", res)


# ---------------------------------------------------------------------------------------------------------------
# 6. cost
# ---------------------------------------------------------------------------------------------------------------


def part_cost():
    t, F, spec, R, X, Y, dep = _setup("NORTH_SEA")
    res = {"what": "times on one core of the web machine (taskset -c 1); making maps: median of 3 over 8 waves of the "
                   "North Sea type; the surface: median of 5", "make": {}, "surface": {}}
    sel = S2.shoreward(R)
    idx = np.where(sel)[0][:8]
    for step in (8.0, 4.0, 2.0):
        n = int(round(2 * CO.HALF / step)) + 1
        g = np.linspace(-CO.HALF, CO.HALF, n)
        Xs, Ys = np.meshgrid(g, g)
        wet = F.depth_at(Xs, Ys) > RY.H_STOP
        tm, M = med(lambda: S2.make_maps(F, R["omega_w"][idx], R["k_ref"][idx], R["theta"][idx], step=step,
                                         dy=min(2.0, step / 2), ds=min(4.0, step), wet=wet), 3)
        res["make"][f"rays_grid_{step:g}m_per_wave_s"] = tm / len(idx)
    # eikonal per wave from part_eikonal's numbers are in rays_vs_eikonal.json
    # surface: open sea (plain sines) vs the shore band (group maps read bilinear + the local scale)
    G_n = 16
    labels, om, th = S2.group_rows(R, sel, G_n)
    kref = np.array([RY.k_of(o, R["depth"]) for o in om])
    M = S2.make_maps(F, om, kref, th, step=4.0, wet=dep > RY.H_STOP)
    P = np.random.default_rng(1).uniform([-200, -400], [250, 400], (80000, 2))
    px, py = P[:, 0], P[:, 1]
    rows = list(np.where(sel)[0])
    nrow = len(rows)

    def open_sea():
        e = np.zeros(len(px))
        for r in rows:
            e += R["amp"][r] * np.sin(R["k_ref"][r] * (R["dx"][r] * px + R["dy"][r] * py) + R["phase"][r] - R["omega"][r] * 3.0)
        return e

    hp = F.depth_at(px, py)

    def band():
        e = np.zeros(len(px))
        gd = S2.sample(M.dphi, CO.HALF, 4.0, px, py)        # [G, points]: the maps read once per group
        gK = S2.sample(M.K, CO.HALF, 4.0, px, py)
        h = np.maximum(hp, 0.05)
        kg = [RY.disp(om[g], h)[0] for g in range(G_n)]
        for r in rows:
            g = labels[r]
            kr = RY.disp(R["omega_w"][r], h)[0]          # the row's own k at the depth (a shader: an approximation)
            s = (kr - R["k_ref"][r]) / np.where(np.abs(kg[g] - kref[g]) > 1e-6, kg[g] - kref[g], 1.0)
            p = R["k_ref"][r] * (R["dx"][r] * px + R["dy"][r] * py) + gd[g] * s + R["phase"][r] - R["omega"][r] * 3.0
            e += R["amp"][r] * gK[g] * np.sin(p)
        return e

    def band_omega():
        e = np.zeros(len(px))
        gd = S2.sample(M.dphi, CO.HALF, 4.0, px, py)
        gK = S2.sample(M.K, CO.HALF, 4.0, px, py)
        for r in rows:
            g = labels[r]
            p = R["k_ref"][r] * (R["dx"][r] * px + R["dy"][r] * py) + gd[g] * (R["omega_w"][r] / om[g]) + \
                R["phase"][r] - R["omega"][r] * 3.0
            e += R["amp"][r] * gK[g] * np.sin(p)
        return e

    t_o, _ = med(open_sea)
    t_b, _ = med(band)
    t_w, _ = med(band_omega)
    res["surface"]["shore_band_omega_scale_ns_per_point_per_row"] = t_w / len(px) / nrow * 1e9
    res["surface"].update(points=len(px), rows=nrow, groups=G_n,
                          open_sea_ns_per_point_per_row=t_o / len(px) / nrow * 1e9,
                          shore_band_ns_per_point_per_row=t_b / len(px) / nrow * 1e9,
                          note="'shore_band' = each row's residual scaled by its own k at the local depth (Eckart + 4 "
                               "Newton steps per row and point); 'omega_scale' = scaled by the frequency ratio (no "
                               "Newton); both include reading 16 groups x 2 maps bilinear once per point. 0312 measured "
                               "75–97 ns (its tables, 28 rows) on 23 Nov; its same code measures 155–161 ns today "
                               "(round1.json): the machine was slower / shared today")
    dump("cost.json", res)




def part_scale():
    """The row's residual phase from its group's: scaled by its own k at the local depth ('local', a Newton per row
    and point) or by the frequency ratio ('omega', nothing per point) – 16 k-means groups, rows >= 20 m."""
    res = {"what": part_scale.__doc__, "types": {}}
    for tid in ("NORTH_SEA", "ATLANTIC"):
        t, F, spec, R, X, Y, dep = _setup(tid)
        tru = truth(F, R, dep)
        band = band_mask(dep, X, Y, (tru["M"].cover > 0).any(0))
        out = {}
        M = labels = None
        for how in ("local", "omega", "none"):
            dphi, K, M, labels = grouped(F, R, tru, dep, 16, how, 20.0, M=M, labels=labels)
            v = visual_err(R, X, Y, band, tru, dphi, K)
            v["surface_error"] = err(R, X, Y, band, tru, dphi, K, tru["sat"])
            out[how] = v
            print(tid, how, v)
        res["types"][tid] = out
    dump("scale.json", res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True)
    a = ap.parse_args()
    globals()["part_" + a.part]()
