"""The floating container's roll (study 0597, piece F): why 0312's rolled ±29° on Bft 4, and the calibrated damping.

A 20 ft container with 10 t inside (0312's: 6.06 x 2.44 x 2.59 m, 12.3 t, centre of gravity 0.645 m below its middle)
floats 20 minutes (round 2; 10 in round 1) alone on today's Beaufort 4 sea (``sea.from_wind(4)``, chop 0.5) and on the North Sea type:
  before – 0312's solver (proto0312), its damping 0.4 (2 pi / 3) (0.2 + wet share) x inertia;
  none   – floaters2 without the roll damping (only the patches' drag);
  after  – floaters2 with the calibrated damping (linear 3 % of critical + eddies at the sharp bilges, Cd_eddy 4).
Also the natural roll period (formula and a free decay in still water). Writes results/roll.json, img/roll_before_after.png
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from proto0312 import floaters as F  # noqa: E402
import floaters2 as F2  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

SIZE, MASS, CG = (6.06, 2.44, 2.59), 12300.0, -0.645
SECONDS = 1200.0          # round 2: 20 minutes, two seeds (the sea's own 107 and 7)
SEEDS = (107, 7)
VARIANTS = ("before_0312", "floaters2_no_roll_damping", "floaters2_calibrated", "floaters2_cd_eddy_8_sensitivity")
SERIES = os.path.join(HERE, "results", "roll_series")


def seas(seed=107):
    from dataclasses import replace
    bft4 = S.from_wind(4.0, chop=0.5, seed=seed)
    ns = replace(T.type_spec("NORTH_SEA"), seed=seed)
    return {"Beaufort 4 (today's sea)": S.drawn(bft4), "North Sea type": S.drawn(ns)}


def piece(sea_i, seed, variant):
    """One 20-minute run (<= 3 min on one core): the roll series every frame, float32, to results/roll_series/."""
    name, drawn = list(seas(seed).items())[sea_i]
    if variant == "before_0312":
        r = before(drawn)
    elif variant == "floaters2_no_roll_damping":
        r = after(drawn, "none")
    elif variant == "floaters2_calibrated":
        r = after(drawn, "new")
    else:
        r = after(drawn, "new", cd_eddy=8.0)
    os.makedirs(SERIES, exist_ok=True)
    np.save(os.path.join(SERIES, "%d_%d_%s.npy" % (sea_i, seed, variant)), np.asarray(r, np.float32))
    print(name, seed, variant, stats(r), flush=True)


def before(drawn, seconds=SECONDS):
    wat = F2.Water(drawn, "exact", stokes=False)

    def water(_c, x, y, z, t):
        h, u, v, w = wat.read(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float), t)
        return h, np.column_stack([u, v, w])
    f = F.Floater("container", SIZE, MASS, np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, math.pi / 2]), cg=CG)
    w = F.World(drawn.rows, [f])
    w.water = water
    out = []
    for k in range(int(seconds * 60)):
        w.step()
        if k % 2 == 1:
            out.append(f.rpy[0])
    return np.degrees(np.array(out))


def body(cd_eddy=4.0):
    return F2.make_bodies([dict(size=SIZE, mass=MASS, cg_z=CG, cd_eddy=cd_eddy)])


def after(drawn, damping, seconds=SECONDS, cd_eddy=4.0):
    b = body(cd_eddy)
    s = F2.start_state(b, np.zeros((1, 2)), yaw=np.array([math.pi / 2]))      # beam on to the waves (they run +x)
    wat = F2.Water(drawn, "exact")
    P, R, s = F2.run(b, s, wat, seconds, damping=damping, with_hits=False)
    return np.degrees(F2.euler_of(R[1:, 0])[0])


def decay(damping):
    """Free roll in still water from 10 degrees: the period (zero up-crossings) and the roll after 3 periods."""
    b = body()
    s = F2.start_state(b, np.zeros((1, 2)), roll=np.array([math.radians(10.0)]))
    P, R, s = F2.run(b, s, F2.FlatWater(), 30.0, damping=damping, with_hits=False)
    r = np.degrees(F2.euler_of(R[:, 0])[0])
    t = np.arange(len(r)) / 30.0
    up = [t[i] - r[i] * (t[i + 1] - t[i]) / (r[i + 1] - r[i]) for i in range(len(r) - 1) if r[i] < 0 <= r[i + 1]]
    per = float(np.median(np.diff(up))) if len(up) > 2 else float("nan")
    peaks = [abs(r[i]) for i in range(1, len(r) - 1) if abs(r[i]) >= abs(r[i - 1]) and abs(r[i]) > abs(r[i + 1])]
    return {"period_s": per, "roll_peaks_deg": [round(float(p), 2) for p in peaks[:8]]}


def stats(r):
    r = np.asarray(r)[len(r) // 20:]          # the first 30 s left out (start)
    return {"two_sigma_deg": float(2.0 * r.std()), "max_deg": float(np.abs(r).max())}


def main():
    b = body()
    I = b.inertia[0, 0]
    c44 = b.c44[0, 0]
    t_n = 2 * math.pi * math.sqrt(I * (1 + F2.CA_TURN) / c44)
    gm = c44 / (F2.RHO * F2.G * MASS / F2.RHO)
    # 0312's damping as a share of critical: c = 0.4 (2 pi / 3) (0.2 + wet share) I, wet share = draught / height
    share = (MASS / (F2.RHO * SIZE[0] * SIZE[1])) / SIZE[2]
    c0312 = 0.4 * (2 * math.pi / 3.0) * (0.2 + share) * I
    t_n_0312 = 2 * math.pi * math.sqrt(I / c44)
    zeta_0312 = c0312 / (2 * math.sqrt(I * c44))
    # the calibrated damping as an equivalent share of critical at a roll of 5 and 10 degrees (B2: 8/(3 pi) w phi B2)
    w_n = 2 * math.pi / t_n
    eq = {}
    for deg in (5.0, 10.0, 20.0):
        phi = math.radians(deg)
        b_eq = b.b1[0, 0] + 8.0 / (3.0 * math.pi) * w_n * phi * b.b2[0, 0]
        eq[f"{deg:.0f} deg"] = b_eq / (2 * math.sqrt(I * (1 + F2.CA_TURN) * c44))
    out = {"container": {"size_m": SIZE, "mass_kg": MASS, "cg_below_middle_m": -CG, "GM_m": gm, "C44_Nm_per_rad": c44,
                         "roll_inertia_kgm2": I, "natural_period_formula_s": t_n,
                         "natural_period_0312_no_added_inertia_s": t_n_0312},
           "damping": {"0312_share_of_critical": zeta_0312,
                       "new_linear_share_of_critical": float(b.zeta[0]),
                       "new_B1_Nms": float(b.b1[0, 0]), "new_B2_Nms2": float(b.b2[0, 0]),
                       "new_cd_eddy": float(b.cd_eddy[0]),
                       "new_equivalent_share_of_critical": eq,
                       "where_numbers_come_from": {
                           "zeta 0.03": "ours: wave-making roll damping of a small box, low end of the few percent "
                                        "usually quoted for barges",
                           "Cd_eddy 4": "ours, from the commonly quoted rule that a sharp-edged plate in oscillating "
                                        "flow has Cd ~ 8 KC^-1/3 (Graham 1980 – not checked at its source here): at "
                                        "the container's bilge (edge 1.4 m from the roll axis, length = the draught 0.8 m) KC ~ 1–4 for 5–20 deg "
                                        "of roll -> Cd ~ 5–8; we take 4, below that (less damping, on the safe side for "
                                        "a lively picture)",
                           "strip formula": "B2 = 0.5 rho Cd L (B^4/32 + 2 int |z - zg|^3 dz): a plate's drag turned "
                                            "about the centre of gravity, over the wetted bottom and sides (derived)",
                           "added inertia 20 %": "ours"}},
           "free_decay": {"after": decay("new"), "none": decay("none")}}
    print(out)
    runs = {}
    for sea_i, name in enumerate(seas()):
        runs[name] = {}
        for seed in SEEDS:
            got = {v: np.load(os.path.join(SERIES, "%d_%d_%s.npy" % (sea_i, seed, v))) for v in VARIANTS}
            runs[name]["seed %d" % seed] = {v: stats(r) for v, r in got.items()}
            if seed == SEEDS[0]:
                runs[name]["_series"] = (got["before_0312"], got["floaters2_no_roll_damping"],
                                         got["floaters2_calibrated"])
        print(name, {k: v for k, v in runs[name].items() if k != "_series"})
    out["roll_20_min"] = {k: {kk: vv for kk, vv in v.items() if kk != "_series"} for k, v in runs.items()}
    out["roll_runs"] = ("20 minutes each, beam on at the start (the heading is free and wanders), the sea's own seed "
                        "107 and seed 7; round 2 (Froude-Krylov pressure, added mass in momentum form, slow damping)")
    out["why_29_deg"] = (
        "The container's natural roll period (%.1f s; %.1f s without added inertia) sits inside the Beaufort 4 sea's "
        "wave periods (Tp %.1f s): it rolls in resonance, and its largest swings come with the bigger wave groups. "
        "0312's damping is linear, about %.0f %% of critical at any roll: the swing grows in proportion to the group. "
        "Eddies shed at a box's sharp bilges damp with the square of the roll rate: little at small rolls, much at "
        "large ones, so the peaks are cut." % (t_n, t_n_0312, S.from_wind(4.0).tp, 100 * zeta_0312))
    json.dump(out, open(os.path.join(HERE, "results", "roll.json"), "w"), indent=1, default=float)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 1, figsize=(14, 7.5), sharex=True)
    for ax, (name, v) in zip(axs, runs.items()):
        rb, rn, ra = v["_series"]
        t = np.arange(len(rb)) / 30.0
        ax.plot(t, rb, color="#c0504d", lw=0.7, label="before (study 0312's damping)")
        ax.plot(np.arange(len(ra)) / 30.0, ra, color="#1f5f9f", lw=0.8, label="after (calibrated damping)")
        ax.set_ylabel("roll (degrees)")
        a, b2 = v["seed %d" % SEEDS[0]]["before_0312"], v["seed %d" % SEEDS[0]]["floaters2_calibrated"]
        ax.set_title(f"{name}: before ±{a['two_sigma_deg']:.0f}° (largest {a['max_deg']:.0f}°) – "
                     f"after ±{b2['two_sigma_deg']:.0f}° (largest {b2['max_deg']:.0f}°)", fontsize=11, loc="left")
        ax.grid(alpha=0.3)
        ax.legend(loc="upper right", fontsize=9)
    axs[-1].set_xlabel("time (seconds)")
    fig.suptitle("A floating 20 ft container with 10 t inside, beam on to the waves at the start, 20 minutes", fontsize=13)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "img", "roll_before_after.png"), dpi=110, facecolor="white")


if __name__ == "__main__":
    # python roll.py piece <0|1> <seed> <variant>   (each <= 3 min) ... then: python roll.py
    if len(sys.argv) > 1 and sys.argv[1] == "piece":
        piece(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else:
        main()
