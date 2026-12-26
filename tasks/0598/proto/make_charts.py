"""Study 0598 – the charts of the pick page, from the measured files in tasks/0598/out (and one quick re-run for the
"round 1's way" line).  ~/venv/bin/python tasks/0598/proto/make_charts.py [img_dir]"""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drivecore as DC                           # noqa: E402
import ride_terrain as RT                        # noqa: E402
import terrain_site as TS                        # noqa: E402
from spec import CAR                             # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "out")
IMG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(HERE)), "0598_page", "img")
os.makedirs(IMG, exist_ok=True)
BLUE, ORANGE, AQUA, INK, GREY, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#999999", "axes.labelcolor": GREY, "xtick.color": GREY,
                     "ytick.color": GREY, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 12, "axes.titlecolor": INK, "axes.titlelocation": "left",
                     "legend.frameon": False, "figure.dpi": 100})


def done(fig, name):
    fig.savefig(os.path.join(IMG, name), dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


T, road, track = TS.make_site()
stamps = TS.site_stamps(T, road, track)
S = TS.Surface(T, stamps)

# ---- 1. a 0.5 m grid cannot hold a short hump ------------------------------------------------------------------------
short = next(s for s in stamps if s["kind"] == "hump_short")
u = np.linspace(-1.5, 1.5, 601)
hx, hy = short["x"] + u * math.cos(short["dir"]), short["y"] + u * math.sin(short["dir"])
true = TS.stamps_height([short], hx, hy) * 1000
worst, w_err = None, -1
for shift in np.linspace(0, 0.5, 11):
    xs = np.arange(-2 + shift, 2.01, 0.5)
    g = np.interp(u, xs, TS.stamps_height([short], short["x"] + xs * math.cos(short["dir"]),
                                           short["y"] + xs * math.sin(short["dir"])) * 1000)
    e = np.abs(g - true).max()
    if e > w_err:
        worst, w_err, wx = g, e, xs
xs5 = np.arange(-1.5, 1.501, 0.05)
t5 = np.interp(u, xs5, TS.stamps_height([short], short["x"] + xs5 * math.cos(short["dir"]),
                                         short["y"] + xs5 * math.sin(short["dir"])) * 1000)
fig, ax = plt.subplots(figsize=(7.2, 3.4))
ax.plot(u, true, color=INK, lw=2, label="the hump as made (70 mm high, 0.9 m long)")
ax.plot(u, worst, color=ORANGE, lw=2, label=f"on the terrain's 0.5 m grid: up to {w_err:.0f} mm wrong")
ax.plot(u, t5, color=BLUE, lw=2, ls=(0, (4, 2)), label=f"on a 5 cm tile: {np.abs(t5 - true).max():.1f} mm wrong")
ax.set_xlabel("metres along the road")
ax.set_ylabel("height (mm)")
ax.set_title("A short speed hump on a 0.5 m terrain grid and on a fine tile")
ax.grid(color=GRID, lw=0.8)
ax.legend(loc="upper left", fontsize=9.5)
ax.set_ylim(-4, 100)
done(fig, "chart_grid.png")

# ---- 2. the ride on a slope: round 1's way against the carrying plane ------------------------------------------------
lane = TS.lane_line(road, 1.75)
pts, _ = DC.reduce_path(lane, 0.02, r_min=0.0, gap=2.0, first=40.0)
cv = DC.Curve(pts)
model = DC.WheeledModel(CAR)
tiles = TS.FineTiles(T.half, coarse=S.coarse)
tiles.fill(tiles.tiles_for(cv.xy[::20], 2.2), S.height)
slope = np.gradient(S.coarse(cv.xy[:, 0], cv.xy[:, 1]), cv.ss)
v = DC.speed_profile(cv, model.limits(), np.full(len(cv.ss), 45 / 3.6), 0.0, 0.0, grip=S.grip(cv.xy[:, 0], cv.xy[:, 1]),
                     slope=slope)
new = RT.ride_on(CAR, cv, v, tiles, 0.55)
old = RT.ride_on(CAR, cv, v, tiles, 0.55, split=False)
fig, axs = plt.subplots(2, 1, figsize=(7.2, 5.0), sharex=True, gridspec_kw={"height_ratios": [1, 1.5]})
zr = S.coarse(new.ref[:, 0], new.ref[:, 1])
axs[0].plot(new.t, zr, color=INK, lw=1.8)
axs[0].set_ylabel("road height (m)")
axs[0].set_title("The Test car on the road with grades up to 6 % and two humps")
axs[0].grid(color=GRID, lw=0.8)
axs[1].plot(old.t, np.degrees(old.pitch), color=ORANGE, lw=1.6, label="round 1's ride fed with the terrain's heights")
axs[1].plot(new.t, np.degrees(new.pitch), color=BLUE, lw=1.6, label="ride on top of the carrying plane (round 2)")
axs[1].set_ylabel("pitch against the ground (°)")
axs[1].set_xlabel("seconds")
axs[1].grid(color=GRID, lw=0.8)
axs[1].legend(loc="lower right", fontsize=9.5)
done(fig, "chart_ride.png")

# ---- 3. one recorder for every kind: driven line and the replay of the fitted form -----------------------------------
tr = np.load(os.path.join(OUT, "drive_tracks.npz"))
names = [("car", "Test car – keys, forward and reverse"), ("crane_crab", "Crane carrier – crab steering"),
         ("tracked", "Tracked machine – spins on the spot"), ("harbour_tug", "Harbour tug – helm and thrusters")]
fig, axs = plt.subplots(1, 4, figsize=(15, 4.2))
for ax, (k, title) in zip(axs, names):
    d, p, q = tr[f"{k}_driven"], tr[f"{k}_plan"], tr[f"{k}_points"]
    ax.plot(d[:, 0], d[:, 1], color=INK, lw=3.2, alpha=0.25, label="driven (the recording)")
    ax.plot(p[:, 0], p[:, 1], color=BLUE, lw=1.3, label="the editable form, played back")
    ax.plot(q[:, 0], q[:, 1], "o", color=ORANGE, ms=3.5, label="path points")
    step = max(len(d) // 14, 1)
    for x, y, h in d[::step]:                      # which way it faces
        ax.plot([x, x + math.cos(h) * 0.035 * np.ptp(d[:, :2])], [y, y + math.sin(h) * 0.035 * np.ptp(d[:, :2])],
                color=INK, lw=1.0)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=10)
    ax.grid(color=GRID, lw=0.8)
    ax.set_xlabel("m")
axs[0].legend(loc="best", fontsize=9)
done(fig, "chart_kinds.png")

# ---- 4. re-drive a stretch -------------------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9.5, 2.9))
o, nw, dr = tr["redrive_1_old"], tr["redrive_1_new"], tr["redrive_1_driven"]
ax.plot(o[:, 0], o[:, 1], color=INK, lw=3.2, alpha=0.25, label="the path before")
ax.plot(dr[:, 0], dr[:, 1], color=ORANGE, lw=1.6, label="driven again from the cut (round something, back to the path)")
ax.plot(nw[:, 0], nw[:, 1], color=BLUE, lw=1.4, ls=(0, (5, 2)), label="the path after: old – new stretch – old")
ax.set_title("Driving a stretch again: the rest of the path stays")
ax.set_xlabel("m")
ax.set_ylabel("m")
ax.grid(color=GRID, lw=0.8)
ax.legend(loc="lower left", fontsize=9.5, ncol=1)
ax.set_ylim(-14, 10)
done(fig, "chart_redrive.png")

# ---- 5. the site from above ------------------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 9))
ext = [-T.half, T.half, -T.half, T.half]
ax.imshow(T.h, extent=ext, origin="lower", cmap="Greys", alpha=0.55)
ax.contour(T.X, T.Y, T.h, levels=np.arange(-6, 8, 1.0), colors="#888888", linewidths=0.4)
for nm, col in (("mud", "#7a5a3a"), ("gravel", "#9a9a9a"), ("concrete", "#c8c8c8")):
    ax.contourf(T.X, T.Y, T.layers[nm], levels=[0.5, 2], colors=[col], alpha=0.55)
ax.plot(road[:, 0], road[:, 1], color="#333333", lw=5, solid_capstyle="butt")
paths = (("car_km", GREY, "a 1.08 km round (cost of a long drive)", 1.2), ("car_road", ORANGE, "the road's lane as a ready path", 2.0),
         ("car_track", BLUE, "a path drawn along the off-road track", 2.0), ("car_yard", AQUA, "driven with the keys in the yard", 2.0))
for nm, col, lab, lw in paths:
    d = np.load(os.path.join(OUT, f"ride_{nm}.npz"))
    ax.plot(d["path_xy"][:, 0], d["path_xy"][:, 1], color=col, lw=lw, label=lab)
for s in stamps:
    if s["kind"].startswith("hump"):
        ax.plot(s["x"], s["y"], marker="s", color="#f2a600", ms=8, mec=INK)
        ax.annotate("long hump" if s["kind"] == "hump_long" else "short hump (a prop)", (s["x"], s["y"]),
                    textcoords="offset points", xytext=(8, -16), fontsize=9.5, color=INK)
ph = np.array([(s["x"], s["y"]) for s in stamps if s["kind"] == "pothole"])
ax.plot(ph[:, 0], ph[:, 1], ".", color=INK, ms=3.5, label=f"{len(ph)} potholes (stamps)")
ax.set_xlim(-130, 130)
ax.set_ylim(-70, 125)
ax.set_aspect("equal")
ax.set_title("0571's site (260 × 260 m, height lines every metre) with the Vehicles additions")
ax.set_xlabel("m")
ax.legend(loc="upper left", fontsize=9.5, framealpha=0.9, frameon=True, edgecolor="#dddddd")
done(fig, "map.png")
