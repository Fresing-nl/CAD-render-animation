"""Study 0598 – the two pictures of the curve comparison (run ``measure.py`` first: the labels read its numbers).

    ~/venv/bin/python tasks/0598/curves/plots.py      -> out/curves.png, out/vessel.png
"""

import json
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                          # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import curves as C                                       # noqa: E402
import measure as M                                      # noqa: E402
from spec import CAR                                     # noqa: E402

OUT = os.path.join(HERE, "out")
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e4e4e4"
COL = {"catmull": "#257de0", "c2": "#f47230", "quintic": "#00b894", "c2_guard": "#6a4ce2"}
NAME = {"catmull": "Catmull-Rom (camera path, C1)", "c2": "C2 cubic spline", "quintic": "local C2 (quintic)",
        "c2_guard": "C2 spline + helper points"}
plt.rcParams.update({"font.size": 13, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": "DejaVu Sans"})


def curves_picture():
    res = json.load(open(os.path.join(OUT, "curves.json")))["A drawn car paths"]["nasty corner"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(16, 7.4), dpi=100, gridspec_kw={"width_ratios": [1.0, 1.15]})
    fig.patch.set_facecolor("white")
    P = np.array(M.NASTY)
    lock = math.degrees(math.atan(CAR.wheelbase / CAR.min_radius))
    for name in ("catmull", "c2", "quintic", "c2_guard"):
        ln = C.line(name, M.NASTY)
        r = res[name]
        style = dict(color=COL[name], lw=2.2 if name != "c2_guard" else 1.8, ls="-" if name != "c2_guard" else (0, (5, 3)))
        a.plot(ln.xy[:, 0], ln.xy[:, 1], label=f"{NAME[name]}: {r['straight_overshoot_m'] * 100:.0f} cm off the straights",
               **style)
        d = M.steer_deg(ln, CAR.wheelbase)
        b.plot(ln.ss, d, label=f"{NAME[name]}: jumps {r['car']['jump_10cm_deg']:.1f}° within 10 cm", **style)
        b.plot(ln.click_s, np.interp(ln.click_s, ln.ss, d), "o", ms=6, color=COL[name], mec="white", mew=1.2)
    a.plot(P[:, 0], P[:, 1], "o", ms=9, color=INK, mec="white", mew=1.5, zorder=5, label="the five clicks")
    a.plot(P[:, 0], P[:, 1], color=MUTED, lw=0.8, ls=":", zorder=1)
    a.set_aspect("equal")
    a.set_xlim(-2, 52)
    a.set_ylim(-5, 48)
    a.set_xlabel("m")
    a.set_ylabel("m")
    a.grid(color=GRID, lw=0.8)
    a.legend(loc="upper left", bbox_to_anchor=(0.0, 0.93), frameon=False, fontsize=12)
    a.set_title("A long straight, a street corner (R 6 m) clicked three times, a long straight", loc="left", fontsize=13.5)
    b.axhline(lock, color=MUTED, lw=1, ls="--")
    b.text(27.3, lock + 0.7, f"the test car's full lock ({lock:.0f}°)", color=MUTED, fontsize=12)
    b.axhline(0, color=GRID, lw=1)
    b.set_xlim(27, 63)
    b.set_ylim(-7, 55)
    b.set_xlabel("distance along the path (m) – the corner; dots = clicks")
    b.set_ylabel("steering angle of the test car's front wheels (°)")
    b.grid(color=GRID, lw=0.8)
    b.legend(loc="upper right", frameon=False, fontsize=12)
    b.set_title("The steering it asks for", loc="left", fontsize=13.5)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "curves.png"), facecolor="white")
    plt.close(fig)


def vessel_picture():
    res = json.load(open(os.path.join(OUT, "curves.json")))["D vessels"]["drawn S-bend, piloted"]
    lines = {n: M.vessel_line(n, M.VESSEL_S) for n in ("catmull", "c2")}
    tr = {}
    for key in ("PSV", "CTV"):                           # the same follows as measure.py's part D2
        mm = M.VD.Model.of(M.VP.BY_KEY[key])
        for n in ("catmull", "c2"):
            tr[f"{key}_{n}"] = M.follow_line(mm, lines[n].dense, res[key]["knots"])[0][:, 1:3]
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.8), dpi=100, sharey=True)
    fig.patch.set_facecolor("white")
    for ax, key in zip(axes, ("PSV", "CTV")):
        row = res[key]
        for n in ("catmull", "c2"):
            ax.plot(lines[n].xy[:, 0], lines[n].xy[:, 1], color=COL[n], lw=1.2, ls=(0, (2, 2)),
                    label=f"drawn path as {NAME[n]}")
        for n in ("catmull", "c2"):
            t = tr[f"{key}_{n}"]
            ax.plot(t[:, 0], t[:, 1], color=COL[n], lw=2.4 if n == "catmull" else 1.6,
                    label=f"the track it sails on that path (up to {row[n]['xte_max_m']:.0f} m off it)")
        ax.plot(M.VESSEL_S[:, 0], M.VESSEL_S[:, 1], "o", ms=9, color=INK, mec="white", mew=1.5, zorder=5,
                label="the seven clicks")
        ax.set_aspect("equal")
        ax.set_xlim(-25, 310)
        ax.set_ylim(-45, 300)
        ax.grid(color=GRID, lw=0.8)
        ax.set_xlabel("m")
        ax.legend(loc="upper right", frameon=False, fontsize=11.5)
        ax.set_title(f"{key}, {row['knots']} kn, {row['length_m']:.0f} m long, turns R {row['r_min_m']:.0f} m – the two tracks"
                     f" are at most {row['c2']['track_vs_catmull_max_m']:.1f} m apart", loc="left", fontsize=13)
    axes[0].set_ylabel("m")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "vessel.png"), facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    curves_picture()
    vessel_picture()
    print("wrote out/curves.png, out/vessel.png")
