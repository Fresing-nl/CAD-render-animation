"""Study 0597, piece R: the four pictures (img/*.png) from results/*.npy (run round1.py and measure_model.py first)."""
from __future__ import annotations

import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive_standin as DS  # noqa: E402
from vessels_proto import presets as P  # noqa: E402

RES, IMG, OUT0312 = (os.path.join(HERE, d) for d in ("results", "img", os.path.join("vessels_proto", "out")))
SBEND = np.array([(0, 0), (120, 0), (200, 40), (230, 120), (200, 190), (120, 210), (60, 260)], float)
COL = {"TUG": "#d1495b", "CTV": "#2e86ab", "PSV": "#3c8d2f", "path": "#555555"}
DPI = 120


def hull(x, y, psi, L, B, x_ref):
    """The outline (a box with a pointed bow) of a hull whose reference point is x_ref ahead of midship."""
    u = np.array([-L / 2, L / 2 - 0.2 * L, L / 2, L / 2 - 0.2 * L, -L / 2, -L / 2]) - x_ref
    v = np.array([-B / 2, -B / 2, 0, B / 2, B / 2, -B / 2])
    c, s = math.cos(psi), math.sin(psi)
    return x + u * c - v * s, y + u * s + v * c


def drive_path():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 6.2))
    rec0 = np.load(os.path.join(OUT0312, "drive_rec.npy"))
    pts0 = np.load(os.path.join(OUT0312, "drive_points.npy"))
    rec1 = np.load(os.path.join(RES, "ctv_drive_model.npy"))
    pts1 = np.load(os.path.join(RES, "ctv_drive_points.npy"))
    a1.plot(rec0[:, 1], rec0[:, 2], color="#999999", lw=4, alpha=0.6, label="driven by keys, 0312's model (today's run)")
    a1.plot(pts0[:, 0], pts0[:, 1], "o", ms=5, mfc="white", mec="#777777", label=f"its fitted path points ({len(pts0)})")
    a1.plot(rec1[:, 1], rec1[:, 2], color=COL["CTV"], lw=1.6, label="the same keys, new vessel model (DRIVE-API)")
    a1.plot(pts1[:, 0], pts1[:, 1], "s", ms=4, color=COL["CTV"], label=f"its fitted path points ({len(pts1)})")
    a1.set_title("A crew transfer vessel driven with the keyboard for 80 s", fontsize=11)
    a1.set_aspect("equal")
    a1.set_xlabel("metres")
    a1.set_ylabel("metres")
    a1.legend(fontsize=8, loc="best", frameon=False)
    cv = DS.Curve(SBEND, "spline")
    a2.plot(cv.dense[:, 0], cv.dense[:, 1], color=COL["path"], lw=1.2, ls="--", label="the path as drawn")
    a2.plot(SBEND[:, 0], SBEND[:, 1], "o", color=COL["path"], ms=5)
    for key, kn in (("TUG", 9), ("CTV", 20), ("PSV", 11)):
        tr = np.load(os.path.join(RES, f"sbend_{key}.npy"))
        a2.plot(tr[:, 1], tr[:, 2], color=COL[key], lw=2, label=f"{key} at {kn} kn – where it really goes")
        old = os.path.join(OUT0312, f"follow_{key}.npy")
        if os.path.exists(old):
            o = np.load(old)
            a2.plot(o[:, 1], o[:, 2], color=COL[key], lw=0.8, ls=":", alpha=0.8)
    a2.plot([], [], color="#777777", lw=0.8, ls=":", label="dotted: 0312's follower (today's run)")
    a2.set_title("Following a drawn S-bend: the real line beside the path", fontsize=11)
    a2.set_aspect("equal")
    a2.set_xlabel("metres")
    a2.legend(fontsize=8, loc="lower right", frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "drive_path.png"), dpi=DPI)
    plt.close(fig)


def curve_vessel():
    c = json.load(open(os.path.join(RES, "curve.json")))
    fig, axes = plt.subplots(3, 1, figsize=(12, 9.5))
    for ax, name, title in ((axes[0], "sbend", "The drawn S-bend (7 points)"),
                            (axes[1], "ctv_drive", "The CTV's driven line, fitted (18 points)")):
        for kind, col, lab in (("catmull", "#d1495b", "today's camera-path curve (Catmull–Rom)"),
                               ("spline", "#2e86ab", "smooth spline (C2 cubic)")):
            k = np.load(os.path.join(RES, f"curve_{name}_{kind}_kappa.npy"))
            ax.plot(k[:, 0], 1000 * k[:, 1], color=col, lw=1.4, label=lab)
        for s in np.load(os.path.join(RES, f"curve_{name}_spline_atpoint.npy")):
            ax.axvline(s, color="#bbbbbb", lw=0.6)
        j = c[name]["catmull"]["kappa_jump_max_1_per_m"] * 1000
        ax.set_title(f"{title}: how sharply the path bends (grey lines = path points; jumps up to {j:.1f} per km)",
                     fontsize=10)
        ax.set_ylabel("bend, 1 per km\n(+ left, − right)")
        ax.legend(fontsize=8, frameon=False, loc="upper right")
    ax = axes[2]
    for kind, col in (("catmull", "#d1495b"), ("spline", "#2e86ab")):
        d = np.load(os.path.join(RES, f"curve_sbend_{kind}_CTV.npy"))
        ax.plot(d[:, 5], np.degrees(d[:, 4]), color=col, lw=1.4,
                label=f"the CTV's turn rate when it sails it ({'camera-path curve' if kind == 'catmull' else 'spline'})")
    for s in np.load(os.path.join(RES, "curve_sbend_spline_atpoint.npy")):
        ax.axvline(s, color="#bbbbbb", lw=0.6)
    ax.set_title("What the vessel does on the S-bend: the two lines are almost the same – the helm smooths the jumps",
                 fontsize=10)
    ax.set_ylabel("turn rate, ° per s")
    ax.set_xlabel("metres along the path")
    ax.legend(fontsize=8, frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "curve_vessel.png"), dpi=DPI)
    plt.close(fig)


def current_crab():
    m = json.load(open(os.path.join(RES, "model.json")))
    d = np.load(os.path.join(RES, "current_ctv.npy"))
    p = P.BY_KEY["CTV"]
    x_ref = 0.25 * p.length / 2
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(13.2, 5.2), gridspec_kw={"width_ratios": [1.15, 1.1, 0.9]})
    a1.plot([0, 1500], [0, 0], color=COL["path"], ls="--", lw=1.2, label="the path")
    a1.plot(d[:, 1], d[:, 2], color=COL["CTV"], lw=1.6, label="where the CTV's turning point goes")
    for t in np.arange(0, d[-1, 0], 3.0):
        i = np.searchsorted(d[:, 0], t)
        if 560 < d[i, 1] < 760:
            hx, hy = hull(d[i, 1], d[i, 2], d[i, 3], p.length, p.beam, x_ref)
            a1.fill(hx, hy, color=COL["CTV"], alpha=0.22, lw=0.8, ec=COL["CTV"])
    for x in (600, 660, 720):
        a1.annotate("", xy=(x, 40), xytext=(x, 22), arrowprops=dict(arrowstyle="->", color="#888888"))
    a1.text(575, 44, "current 0.6 m/s (1.2 kn)", fontsize=8, color="#666666")
    cc = m["cross_current_0_6"]["CTV"]
    a1.set_title(f"CTV at 10 kn, current from the side:\nnose {abs(cc['crab_deg_mid']):.1f}° into the current, "
                 f"on the line within {max(cc['off_max_mid_m'] * 1000, 1):.0f} mm", fontsize=10)
    a1.set_aspect("equal")
    a1.set_xlim(560, 760)
    a1.set_ylim(-35, 55)
    a1.set_xlabel("metres")
    a1.legend(fontsize=8, frameon=False, loc="lower right")
    cv = DS.Curve(SBEND, "spline")
    a2.plot(cv.dense[:, 0], cv.dense[:, 1], color=COL["path"], ls="--", lw=1.2, label="the path")
    for f, col, lab in (("sbend_CTV.npy", "#999999", "no current"), ("sbend_ctv_current.npy", COL["CTV"],
                                                                   "0.6 m/s current to +y")):
        e = np.load(os.path.join(RES, f))
        a2.plot(e[:, 1], e[:, 2], color=col, lw=1.6, label=f"CTV at 20 kn, {lab}")
        if "current" in f:
            for t in np.arange(0, e[-1, 0], 6.0):
                i = np.searchsorted(e[:, 0], t)
                hx, hy = hull(e[i, 1], e[i, 2], e[i, 3], p.length, p.beam, x_ref)
                a2.fill(hx, hy, color=COL["CTV"], alpha=0.15, lw=0.6, ec=COL["CTV"])
    sc = m["sbend_CTV_current_0_6"]
    a2.set_title(f"The S-bend in the current: off the path {sc['off_mean_m']:.1f} m on average\n"
                 f"(without current {m['sbend_CTV']['off_mean_m']:.1f} m)", fontsize=10)
    a2.set_aspect("equal")
    a2.set_xlabel("metres")
    a2.legend(fontsize=8, frameon=False, loc="lower right")
    rows = m["cross_current_0_6"]
    keys = list(rows)
    a3.bar(np.arange(len(keys)) - 0.18, [abs(rows[k]["crab_deg_mid"]) for k in keys], 0.36, color="#2e86ab",
           label="measured on the path")
    a3.bar(np.arange(len(keys)) + 0.18, [abs(rows[k]["crab_deg_expected"]) for k in keys], 0.36, color="#bbbbbb",
           label="what the current asks\n(atan of current / speed)")
    a3.set_xticks(np.arange(len(keys)), [f"{k}\n{rows[k]['knots']:g} kn" for k in keys])
    a3.set_ylabel("nose into the current, degrees")
    a3.set_title("Crab angle, 0.6 m/s cross current", fontsize=10)
    a3.legend(fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "current_crab.png"), dpi=DPI)
    plt.close(fig)


def reference_point():
    r = json.load(open(os.path.join(RES, "reference.json")))
    p = P.BY_KEY["PSV"]
    cv = DS.Curve(SBEND, "spline")
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.4))
    for ax, ref, title in ((axes[0], "midship", "Path through the middle of the hull"),
                           (axes[1], "pivot", "Path through the turning point (3/8 L from the bow)")):
        d = np.load(os.path.join(RES, f"ref_PSV_{ref}.npy"))
        x_ref = 0.25 * p.length / 2 if ref == "pivot" else 0.0
        ax.plot(cv.dense[:, 0], cv.dense[:, 1], color=COL["path"], ls="--", lw=1.2, label="the path")
        ax.plot(d[:, 1], d[:, 2], color=COL["PSV"], lw=1.4, label="the reference point's track")
        for t in np.arange(0, d[-1, 0], 18):
            i = np.searchsorted(d[:, 0], t)
            hx, hy = hull(d[i, 1], d[i, 2], d[i, 3], p.length, p.beam, x_ref)
            ax.fill(hx, hy, color=COL["PSV"], alpha=0.12, ec=COL["PSV"], lw=0.7)
            ax.plot(d[i, 1], d[i, 2], "o", color="black", ms=2.5)
        rr = r[f"PSV_{ref}"]
        ax.set_title(f"{title}\nheading off the path: {rr['heading_off_path_rms_deg']:.0f}° on average "
                     f"(largest {rr['heading_off_path_max_deg']:.0f}°)", fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlabel("metres")
        ax.legend(fontsize=8, frameon=False, loc="lower right")
    fig.suptitle("An 85 m supply vessel on the S-bend, its hull every 18 s (black dot = the point the path goes "
                 "through)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "reference_point.png"), dpi=DPI)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(IMG, exist_ok=True)
    drive_path()
    curve_vessel()
    current_crab()
    reference_point()
    print("pictures in img/")
