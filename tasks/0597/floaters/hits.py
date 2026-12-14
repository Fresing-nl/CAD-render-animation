"""Hits (study 0597, piece F), with the batched solver.

A – 0312's glance again: a harbour tug (32 x 12.5 m) on a straight line at 7 kn passes 5.5 m beside a floating 20 ft
    container (10 t inside, turned 0.5 rad); a buoy and a pallet nearby; today's Beaufort 4 sea (chop 0.5), a current
    of 0.2 m/s and 6 m/s of wind as in 0312. 40 s; the tug starts 40 m off (0312: 160 m, 60 s – on today's solver the
    container drifts off the tug's line in that time).
B – floater <-> floater: 60 floaters packed close with random speeds, one hit pass: linear momentum before / after.
C – the tug's own Kelvin waves rock a container it passes 25 m off at 10 kn on flat water (no hit): with / without.
Writes results/hits.json and img/hit.png.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S  # noqa: E402

TUG_L, TUG_B = 32.0, 12.5
LOADED = dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645)


def scene_a():
    spec = S.from_wind(4.0, chop=0.5, current=(math.hypot(0.2, 0.05), math.degrees(math.atan2(0.05, 0.2))))
    w = F.Water(S.drawn(spec), "body", wind=(6.0, 1.0))
    b = F.make_bodies([dict(LOADED, uid=1), dict(size=(1.6, 1.6, 2.2), mass=900.0, cg_z=-0.7, cd=0.8, uid=2),
                       dict(size=(1.2, 0.8, 0.144), mass=25.0, uid=3)])
    s = F.start_state(b, np.array([[0.0, 0.0], [10.0, 14.0], [20.0, -9.0]]), yaw=np.array([0.5, 0.0, 0.0]),
                      water=w)
    # the tug starts 40 m off (0312: 160 m): the floaters drift on today's sea (drift.py), so it must arrive early
    t, x, y, psi = F.straight_track(-40.0, -5.5, 0.0, 7.0, 90.0)
    ves = [F.Vessel(F.hull_outline(TUG_L, TUG_B), t, x, y, psi, TUG_L)]
    log = []
    P, R, s = F.run(b, s, w, 40.0, vessels=ves, log=log)
    first = [h for h in log if h[0] == "vessel" and h[2] == 1]
    sp = np.hypot(*np.diff(P[:, 0, :2], axis=0).T) * 30.0
    i_hit = int(first[0][3] * 30) if first else 0
    roll = np.degrees(F.euler_of(R[:, 0])[0])
    res = {"first_hit_s": first[0][3] if first else None,
           "first_hit_speed_m_s": first[0][4] if first else None,
           "container_hits": len(first), "all_vessel_hits": sum(1 for h in log if h[0] == "vessel"),
           "container_speed_before_hit_m_s": float(sp[max(i_hit - 30, 0):i_hit].mean()) if first else None,
           "container_top_speed_after_hit_m_s": float(sp[i_hit:i_hit + 90].max()) if first else None,
           "container_moved_m": float(np.hypot(*(P[-1, 0, :2] - P[0, 0, :2]))),
           "container_turned_deg": float(np.degrees(F.euler_of(R[-1, 0])[2] - F.euler_of(R[0, 0])[2])),
           "container_roll_max_deg": float(np.abs(roll).max()),
           "0312": {"first_hit_speed_m_s": 0.63, "container_moved_m_60s": 23.8, "container_roll_max_deg": 28.9}}
    return res, P, R, (t, x, y, psi)


def scene_b():
    r = np.random.default_rng(4)
    n = 60
    kinds = [LOADED, dict(size=(1.2, 0.8, 0.144), mass=25.0), dict(size=(6.06, 2.44, 2.59), mass=2300.0)]
    b = F.make_bodies([dict(kinds[i % 3], uid=1000 - i) for i in range(n)])
    s = F.start_state(b, r.uniform(0, 30, (n, 2)), yaw=r.uniform(-3, 3, n))
    s.vel[:, :2] = r.normal(0, 1.0, (n, 2))
    s.wb[:, 2] = r.normal(0, 0.2, n)
    m = b.mass + F.CA_SIDE * F.RHO * b.v_still
    p0 = (m[:, None] * s.vel[:, :2]).sum(0)
    log = []
    s2 = F.hits(b, s, 0.0, log=log)
    p1 = (m[:, None] * s2.vel[:, :2]).sum(0)
    scale = np.abs(m[:, None] * s.vel[:, :2]).sum()
    return {"floaters": n, "pair_hits": sum(1 for h in log if h[0] == "pair"),
            "momentum_before_kg_m_s": p0.tolist(), "momentum_after_kg_m_s": p1.tolist(),
            "relative_change": float(np.abs(p1 - p0).max() / scale)}


def scene_c():
    out = {}
    for kel in (True, False):
        b = F.make_bodies([LOADED])
        s = F.start_state(b, np.zeros((1, 2)), yaw=np.array([0.0]))
        t, x, y, psi = F.straight_track(-150.0, -25.0, 0.0, 10.0, 90.0)
        ves = [F.Vessel(F.hull_outline(TUG_L, TUG_B), t, x, y, psi, TUG_L, kelvin=kel)]
        P, R, s = F.run(b, s, F.FlatWater(), 60.0, vessels=ves)
        roll = np.degrees(F.euler_of(R[:, 0])[0])
        out["with_kelvin" if kel else "without"] = {"heave_range_m": float(np.ptp(P[:, 0, 2])),
                                                    "roll_max_deg": float(np.abs(roll).max())}
    return out


def main():
    a, P, R, (t, x, y, psi) = scene_a()
    print("A", a)
    bres = scene_b()
    print("B", bres)
    cres = scene_c()
    print("C", cres)
    json.dump({"tug_glance": a, "floater_floater": bres, "kelvin_rocking": cres}, open(
        os.path.join(HERE, "results", "hits.json"), "w"), indent=1, default=float)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon
    fig, ax = plt.subplots(figsize=(13, 6))
    out = F.hull_outline(TUG_L, TUG_B)
    hit = a["first_hit_s"] or 40.0
    times = [hit - 6, hit - 2, hit + 2, hit + 6, hit + 12]
    b = F.make_bodies([LOADED])
    for k, tt in enumerate(times):
        f = int(round(tt * 30))
        al = 0.25 + 0.75 * k / (len(times) - 1)
        xs, ys = np.interp(tt, t, x), np.interp(tt, t, y)
        ax.add_patch(Polygon(out + [xs, ys], closed=True, fc="#9fb7cf", ec="#2b4c6f", alpha=al * 0.6))
        st = F.State(P[f, :1], R[f, :1], np.zeros((1, 3)), np.zeros((1, 3)))
        fp = F.footprints(b, st)[0]
        ax.add_patch(Polygon(fp, closed=True, fc="#e0a050", ec="#8a5a10", alpha=al))
        ax.text(fp[:, 0].mean(), fp[:, 1].max() + 1.0, f"{tt:.0f} s", ha="center", fontsize=8, color="#8a5a10")
        ax.text(xs - 4, ys, f"tug {tt:.0f} s", fontsize=8, color="#2b4c6f")
    ax.plot(P[:, 0, 0], P[:, 0, 1], color="#8a5a10", lw=1, label="container's path")
    ax.plot(P[:, 1, 0], P[:, 1, 1], color="#4f8f4f", lw=1, label="buoy's path")
    ax.plot(P[:, 2, 0], P[:, 2, 1], color="#888888", lw=1, label="pallet's path")
    ax.set_xlim(-45, 55)
    ax.set_ylim(-16, 22)
    ax.set_aspect("equal")
    ax.set_xlabel("metres (the tug sails to the right at 7 knots)")
    ax.set_ylabel("metres")
    ax.set_title(f"Seen from above: the tug glances the floating container at {a['first_hit_speed_m_s']:.1f} m/s; "
                 f"it moves {a['container_moved_m']:.0f} m in 40 s", loc="left")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "img", "hit.png"), dpi=110, facecolor="white")


if __name__ == "__main__":
    main()
