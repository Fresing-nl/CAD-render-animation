"""Drift (study 0597, piece F): a container (10 t inside), a pallet and a buoy on the North Sea type – its current
(0.6 m/s), its Beaufort 5 wind (along the wind sea) and the Stokes drift of its waves – 10 minutes; the mean drift over
minutes 2–10, split by running the parts on their own (waves only, + current, + wind). Beside it the simple sum:
current + Stokes drift at half the draught + the wind's share by windage, sqrt(rho_air Cd A_air / (rho Cd A_wet)) U.
Writes results/drift.json and img/drift.png.
"""
import json
from dataclasses import replace
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

BODIES = {"container (10 t inside)": dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645),
          "pallet (wood, 25 kg)": dict(size=(1.2, 0.8, 0.144), mass=25.0),
          "buoy (900 kg, ballast low)": dict(size=(1.6, 1.6, 2.2), mass=900.0, cg_z=-0.7, cd=0.8)}
SECONDS = 600.0


def run(spec, wind, stokes):
    w = F.Water(S.drawn(spec), "body", wind=wind, stokes=stokes)
    b = F.make_bodies([dict(v, uid=i) for i, v in enumerate(BODIES.values())])
    s = F.start_state(b, np.array([[0.0, 0.0], [0.0, 40.0], [0.0, -40.0]]), water=w)
    P, R, s = F.run(b, s, w, SECONDS, with_hits=False)
    i0 = int(120 * 30)
    v = (P[-1, :, :2] - P[i0, :, :2]) / (SECONDS - 120.0)
    return P, v, w


def main():
    spec = T.type_spec("NORTH_SEA")
    toward = math.radians(spec.toward)
    U = S.bft_to_ms(spec.wind_bft)
    wind = (U * math.cos(toward), U * math.sin(toward))
    cur = np.array(S.current_vector(spec))
    calm = replace(spec, current=(0.0, 0.0))
    parts = {}
    # round 2: the Stokes term is dropped (a body that follows the water gets the waves' drift by itself; the term
    # counted it twice) – run once more with it only to show the difference
    todo = (("waves only", calm, (0.0, 0.0), False),
            ("waves + the dropped Stokes term (for comparison)", calm, (0.0, 0.0), True),
            ("waves + current", spec, (0.0, 0.0), False),
            ("all: waves + current + wind", spec, wind, False))
    # one run per call stays under 3 min on one core: ``drift.py part 0`` … ``part 2`` keep their numbers in
    # results/drift_parts.json; ``drift.py`` then runs the last ("all", for the picture) and writes everything
    store = os.path.join(HERE, "results", "drift_parts.json")
    kept = json.load(open(store)) if os.path.exists(store) else {}
    only = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "part" else None
    for i, (label, sp, wnd, st) in enumerate(todo):
        if only is not None and i != only:
            continue
        if only is None and label in kept and not label.startswith("all"):
            parts[label] = kept[label]
            continue
        P, v, w = run(sp, wnd, st)
        parts[label] = {name: {"drift_m_s": v[i].tolist(), "speed_m_s": float(np.hypot(*v[i]))}
                        for i, name in enumerate(BODIES)}
        if label.startswith("all"):
            P_all = P
        print(label, parts[label])
    if only is not None:
        kept.update(parts)
        json.dump(kept, open(store, "w"), indent=1)
        return
    b = F.make_bodies(list(BODIES.values()))
    simple = {}
    w = F.Water(S.drawn(spec), "body")
    for i, name in enumerate(BODIES):
        sx, sy, sz = b.size[i]
        draught = min(b.mass[i] / (F.RHO * sx * sy), sz)
        st = np.array([a[0] for a in w.stokes_at(np.array([0.5 * draught]))])
        # windage: the side seen by the wind (the wind along x of the body as it lies: the mean of its two sides)
        side = 0.5 * (sx + sy)
        share = math.sqrt(F.RHO_AIR * 1.0 * side * (sz - draught) / (F.RHO * float(b.cd[i]) * side * draught))
        simple[name] = {"current_m_s": cur.tolist(), "stokes_m_s": st.tolist(), "wind_share": share,
                        "wind_part_m_s": [share * wind[0], share * wind[1]],
                        "sum_m_s": (cur + st + share * np.array(wind)).tolist(),
                        "sum_speed_m_s": float(np.hypot(*(cur + st + share * np.array(wind))))}
    out = {"sea": {"type": "North Sea", "hs_m": S.hs_total(spec), "current_m_s": cur.tolist(),
                   "wind_m_s": list(wind), "wind_bft": spec.wind_bft, "waves_toward_deg": spec.toward},
           "measured_minutes_2_to_10": parts, "simple_sum": simple,
           "note": "round 2: measured = floaters2 (pressure with each row falling off with depth, drag, damping, added "
                   "mass in momentum form; no Stokes term); the simple sum is what a drift table would say "
                   "(current + Stokes drift at half the draught + the wind's share)."}
    json.dump(out, open(os.path.join(HERE, "results", "drift.json"), "w"), indent=1, default=float)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11, 7))
    cols = ["#8a5a10", "#888888", "#4f8f4f"]
    for i, name in enumerate(BODIES):
        p = P_all[:, i, :2]
        ax.plot(p[:, 0], p[:, 1], color=cols[i], lw=1.2,
                label=f"{name}: {parts['all: waves + current + wind'][name]['speed_m_s']:.2f} m/s")
        ax.plot(*p[0], "o", color=cols[i])
        for m in range(1, 11):
            ax.plot(*p[m * 60 * 30], ".", color=cols[i])
    for k, (vec, lab, col) in enumerate(((wind, f"wind {U:.1f} m/s blows this way", "#5b7fb0"),
                                         (cur, f"current {np.hypot(*cur):.1f} m/s flows this way", "#2b9a8f"),
                                         ((math.cos(toward), math.sin(toward)), "the waves run this way", "#555555"))):
        v = np.array(vec) / max(np.hypot(*vec), 1e-9) * 0.06
        x0, y0 = 0.70, 0.30 - 0.09 * k
        ax.annotate("", xy=(x0 + v[0], y0 + v[1] * 1.6), xytext=(x0, y0), xycoords="axes fraction",
                    textcoords="axes fraction", arrowprops=dict(arrowstyle="->", color=col, lw=2))
        ax.text(x0 + 0.08, y0, lab, color=col, fontsize=10, va="center", transform=ax.transAxes)
    ax.set_aspect("equal")
    ax.set_xlabel("metres")
    ax.set_ylabel("metres")
    ax.set_title("Drifting for 10 minutes on the North Sea type (a dot every minute)", loc="left")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "img", "drift.png"), dpi=110, facecolor="white")


if __name__ == "__main__":
    main()
