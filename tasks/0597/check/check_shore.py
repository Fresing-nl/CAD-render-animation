"""Independent check of tasks/0597/shore (rays.py, shore2.py). Run from the repository root on core 1.

(a) Snell's law and (b) shoaling on MY straight beach (slope 1:50, a 10 s wave, 35 degrees; my own dispersion solver
by bisection); (c) where breaking starts; (d) edge cases; (e) Stockdon 2006 by hand.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "shore"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import coast as CO  # noqa: E402
import rays as RY  # noqa: E402
import shore2 as S2  # noqa: E402

G = 9.81
out = {}


def my_k(omega, h):
    """omega^2 = g k tanh(k h) by bisection (nothing shared with rays.disp)."""
    lo, hi = 1e-9, max(omega * omega / G, omega / math.sqrt(G * h)) * 4 + 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if G * mid * math.tanh(mid * h) < omega * omega:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def my_c_cg(omega, h):
    k = my_k(omega, h)
    c = omega / k
    n = 0.5 * (1 + 2 * k * h / math.sinh(2 * k * h)) if 2 * k * h < 600 else 0.5
    return k, c, c * n


def beach(slope, x_shore, h0=30.0, step=2.0):
    return CO.DepthField(CO.straight(step=step, slope=slope, x_shore=x_shore, h0=h0))


def along_ray(R, F, i_ray, depths):
    """The values of ray i at the given depths (linear between its samples)."""
    x, y = R.x[0, i_ray].astype(float), R.y[0, i_ray].astype(float)
    al = R.alive[0, i_ray]
    h = F.depth_at(x, y)
    th = np.arctan2(R.ky[0, i_ray].astype(float), R.kx[0, i_ray].astype(float))
    kk = np.hypot(R.kx[0, i_ray].astype(float), R.ky[0, i_ray].astype(float))
    K = R.K[0, i_ray].astype(float)
    res = []
    for d in depths:
        j = int(np.argmax((h <= d) & al))
        if j == 0:
            res.append(None)
            continue
        f = (h[j - 1] - d) / (h[j - 1] - h[j])
        res.append(dict(depth=d, x=float(x[j - 1] + f * (x[j] - x[j - 1])), theta=float(th[j - 1] + f * (th[j] - th[j - 1])),
                        k=float(kk[j - 1] + f * (kk[j] - kk[j - 1])), K=float(K[j - 1] + f * (K[j] - K[j - 1]))))
    return res


# ---- (a) Snell, (b) shoaling ------------------------------------------------------------------------------------------
def claim_ab():
    res = {}
    for label, slope, x_shore, T, deg in (("slope 1:50, T 10 s, 35 deg", 1 / 50, 200.0, 10.0, 35.0),
                                          ("slope 1:50, T 10 s, 0 deg", 1 / 50, 200.0, 10.0, 0.0),
                                          ("slope 1:20, T 6 s, 60 deg", 1 / 20, 150.0, 6.0, 60.0),
                                          ("slope 1:80, T 14 s, 20 deg", 1 / 80, 300.0, 14.0, 20.0)):
        F = beach(slope, x_shore)
        om = 2 * math.pi / T
        th0 = math.radians(deg)
        h_edge = float(F.depth_at(np.array([-500.0]), np.array([0.0]))[0])
        k0, c0, cg0 = my_c_cg(om, h_edge)
        lo = -600.0 - 1200.0 * math.tan(th0)
        R = RY.trace(F, [om], [k0], [th0], x0=-500.0, y_lo=lo, y_hi=600.0, dy=2.0, ds=2.0)
        # the ray that reaches the beach nearest y = 0
        end_y = R.y[0, :, -1]
        i_ray = int(np.argmin(np.abs(end_y)))
        rows = []
        for got in along_ray(R, F, i_ray, [10.0, 5.0, 2.0, 1.0]):
            if got is None:
                continue
            k, c, cg = my_c_cg(om, got["depth"])
            th_snell = math.asin(math.sin(th0) * c / c0)
            K_theory = math.sqrt(cg0 * math.cos(th0) / (cg * math.cos(th_snell)))
            rows.append({"depth_m": got["depth"], "ray_theta_deg": math.degrees(got["theta"]),
                         "snell_theta_deg": math.degrees(th_snell),
                         "sin_theta_over_c_rel_error": (math.sin(got["theta"]) / c) / (math.sin(th0) / c0) - 1 if deg else 0.0,
                         "ray_k_over_my_k": got["k"] / k, "ray_K": got["K"], "theory_K (shoaling x refraction)": K_theory,
                         "theory_Ks_only": math.sqrt(cg0 / cg), "K_rel_error": got["K"] / K_theory - 1})
        res[label] = {"edge_depth_m": h_edge, "k0": k0, "c0_m_s": c0, "cg0_m_s": cg0, "ray_index": i_ray, "at": rows}
    return res


# ---- (c) breaking ------------------------------------------------------------------------------------------------------
def claim_c():
    res = {"rule_in_code": "shore2.GAMMA = %.2f: Hs (significant height of all rows, unbroken) <= GAMMA x depth, the "
                           "running minimum along the peak row's rays" % S2.GAMMA}
    # 1. the table's own numbers: breaker Hs / breaker depth per cut
    d = json.load(open(os.path.join(HERE, "..", "shore", "results", "breaking.json")))
    ratios = {}
    for tid, v in d["types"].items():
        for cut, c in v["cuts"].items():
            if "breaker_hs_m" in c:
                ratios[f"{tid} / {cut}"] = round(c["breaker_hs_m"] / c["breaker_depth_m"], 3)
    res["table_breaker_hs_over_depth"] = ratios
    res["table_min_max"] = [min(ratios.values()), max(ratios.values())]
    # 2. my own beach, one wave: where does saturation() start, against my own shoaling?
    for slope, T, amp in ((1 / 50, 10.0, 0.5), (1 / 30, 7.0, 0.35)):
        F = beach(slope, 200.0)
        om = 2 * math.pi / T
        h_edge = float(F.depth_at(np.array([-500.0]), np.array([0.0]))[0])
        k0, c0, cg0 = my_c_cg(om, h_edge)
        M = S2.make_maps(F, [om], [k0], [0.0], step=4.0, keep=(0,))
        dep = F.depth_at(M.X, M.Y)
        hs_unb = S2.hs_unbroken(np.array([amp]), M.K)
        sat, s_past = S2.saturation(dep, hs_unb, M.kept[0], 4.0, F.half)
        i = sat.shape[0] // 2
        j = int(np.argmax((sat[i] < 0.999) & (dep[i] > 0.05)))
        # mine: the depth where 4 sqrt(a^2/2) Ks(h) = 0.78 h
        hs0 = 4 * math.sqrt(amp * amp / 2)
        lo, hi = 0.05, h_edge
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            ks = math.sqrt(cg0 / my_c_cg(om, mid)[2])
            if hs0 * ks > 0.78 * mid:
                lo = mid
            else:
                hi = mid
        res[f"my beach 1:{1 / slope:.0f}, T {T} s, a {amp} m"] = {
            "code_first_broken_node_x_m": float(M.g[j]), "code_depth_there_m": float(dep[i, j]),
            "code_depth_one_node_before_m": float(dep[i, j - 1]),
            "code_hs_unbroken_over_depth_there": float(hs_unb[i, j] / dep[i, j]),
            "my_breaking_depth_m": 0.5 * (lo + hi), "my_breaker_hs_m": 0.78 * 0.5 * (lo + hi),
            "hs_after_breaking_over_depth_min_max_in_surf": [
                float(np.min((hs_unb * sat / np.maximum(dep, 1e-9))[i, j:][dep[i, j:] > 0.3])),
                float(np.max((hs_unb * sat / np.maximum(dep, 1e-9))[i, j:][dep[i, j:] > 0.3]))]}
    return res


# ---- (d) edge cases ------------------------------------------------------------------------------------------------------
def claim_d():
    res = {}
    F = beach(1 / 30, 100.0)
    om = 2 * math.pi / 8.0
    k0 = my_k(om, 30.0)

    def run(name, fn):
        t0 = time.perf_counter()
        try:
            r = fn()
        except Exception as e:                                           # noqa: BLE001
            r = "ERROR " + type(e).__name__ + ": " + str(e)[:200]
        res[name] = {"result": r, "seconds": round(time.perf_counter() - t0, 2)}
        print(name, json.dumps(res[name], default=float)[:600], flush=True)

    def maps_stats(field, deg, T=8.0, kref=None, **kw):
        w = 2 * math.pi / T
        kr = my_k(w, 30.0) if kref is None else kref
        M = S2.make_maps(field, [w], [kr], [math.radians(deg)], step=4.0, **kw)
        dep = field.depth_at(M.X, M.Y)
        wet = dep > 0.5
        K = M.K[0]
        return {"K_finite": bool(np.isfinite(K).all()), "dphi_finite": bool(np.isfinite(M.dphi[0]).all()),
                "K_max": float(np.nanmax(K)), "K_min_in_wet": float(np.nanmin(K[wet])) if wet.any() else None,
                "share_of_wet_nodes_with_no_wave (K = 0)": float((K[wet] == 0).mean()) if wet.any() else None,
                "share_of_wet_nodes_marked_crossing": float(M.multi[0][wet].mean()) if wet.any() else None,
                "dphi_abs_max_rad": float(np.nanmax(np.abs(M.dphi[0])))}

    for deg in (80.0, 85.0, 87.0, 89.0, 90.0, 120.0, 180.0, -89.0):
        run(f"straight beach, wave direction {deg:g} deg from the shore normal", lambda deg=deg: maps_stats(F, deg))
    # a vertical cliff: 20 m of water up to x = 100, then land 5 m high
    t = CO.straight()
    t.h = np.where(t.X < 100.0, -20.0, 5.0)
    cliff = CO.DepthField(t)
    for deg in (0.0, 40.0, 75.0):
        run(f"cliff (20 m deep to the wall), {deg:g} deg", lambda deg=deg: maps_stats(cliff, deg, kref=my_k(om, 20.0)))
    # all land; all deep flat water; land at the offshore edge
    t = CO.straight()
    t.h = np.full_like(t.h, 3.0)
    run("all land", lambda: maps_stats(CO.DepthField(t), 10.0))
    t = CO.straight()
    t.h = np.full_like(t.h, -30.0)
    run("flat 30 m everywhere, 30 deg", lambda: maps_stats(CO.DepthField(t), 30.0))
    t = CO.straight()
    t.h = np.where(t.X < -400.0, 2.0, -10.0)                              # a wall of land along the offshore edge
    run("land along the offshore edge", lambda: maps_stats(CO.DepthField(t), 0.0))
    run("1 s wave (deep everywhere)", lambda: maps_stats(F, 20.0, T=1.0))
    run("25 s swell", lambda: maps_stats(F, 20.0, T=25.0))
    # Stockdon with odd input
    for args in ((0.0, 8.0, 0.03), (2.0, 8.0, 0.0), (2.0, 0.0, 0.03), (-1.0, 8.0, 0.03)):
        run(f"stockdon{args}", lambda args=args: {k: v for k, v in S2.stockdon(*args).items()})
    return res


# ---- (e) Stockdon by hand ---------------------------------------------------------------------------------------------
def claim_e():
    d = json.load(open(os.path.join(HERE, "..", "shore", "results", "breaking.json")))
    res = {}
    for tid, cut in (("NORTH_SEA", "plain beach (~1:32)"), ("ATLANTIC", "headland (1:15)"), ("NORTH_SEA", "bay (1:60, sandbar)")):
        v = d["types"][tid]
        c = v["cuts"][cut]
        H0, Tp, beta = v["hs_total_m"], v["tp_main_s"], c["foreshore_slope"]
        L0 = G * Tp * Tp / (2 * math.pi)
        r2 = 1.1 * (0.35 * beta * math.sqrt(H0 * L0) + 0.5 * math.sqrt(H0 * L0 * (0.563 * beta * beta + 0.004)))
        xi = beta / math.sqrt(H0 / L0)
        res[f"{tid} / {cut}"] = {"H0": H0, "Tp": Tp, "beta": beta, "L0": L0, "my_R2_m": r2, "table_R2_m": c["runup_r2_m"],
                                 "iribarren": xi,
                                 "stockdon_dissipative_form_0.043sqrt(H0L0)_m (for iribarren < 0.3)": 0.043 * math.sqrt(H0 * L0)}
    return res


if __name__ == "__main__":
    which = sys.argv[1:] or ["ab", "c", "d", "e"]
    for w in which:
        out[w] = {"ab": claim_ab, "c": claim_c, "d": claim_d, "e": claim_e}[w]()
        if w != "d":
            print(w, json.dumps(out[w], indent=1, default=float), flush=True)
    json.dump(out, open(os.path.join(HERE, "out_shore_%s.json" % "_".join(which)), "w"), indent=1, default=float)
