"""Task 0616: the clip of the prototype's heave compensation (the ship seen from astern, the hook near the seabed with
the winch Off / Passive / Active, the winch's speed against its limit), and ``frames.json`` for the pick page (the page
draws the same thing as SVG under its own switch).

    ~/venv/bin/python tasks/0616/experiments.py --clip    # img/ahc.mp4, img/ahc_frame.png, frames.json
"""

from __future__ import annotations

import json
import os
import subprocess

import numpy as np

import ship_cranes as S

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
INK, GREY, LIGHT = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, ORANGE, GREEN, RED, SEA, STEEL = "#2f6db5", "#d07a1f", "#15803d", "#b91c1c", "#bfdbfe", "#9ca3af"
T0, T1 = 300.0, 330.0                 # the half minute shown (it holds the 10 minutes' largest wave but one)
FPS = 25                              # two of the prototype's 0.02 s steps a frame: real time
SEAS = (("Calm", "CALM", 1.0), ("Rough", "ROUGH", 1.0), ("Rough × 1.5", "ROUGH", 1.5))


def run(state="ROUGH", strength=1.0, seconds=600.0) -> dict:
    """The series of one sea: time, the ship's roll and its rise at the crane's station, the boom head, the three hooks
    (about their mean), the rope's speed and what is paid out, and the peaks over the whole 10 minutes."""
    import experiments as E
    c = E.crane_over_the_side()
    ship = S.Ship(state=state, strength=strength)
    t = np.arange(0.0, seconds, E.DT)
    head = tuple(c.head())
    z = ship.world(head, t)[:, 2]
    m = E.modes(z)
    s = m.pop("_series")
    h, r, p = ship.channels(t)
    return {"t": t, "roll": r, "rise": h - head[0] * p, "tip": s["tip"], "passive": s["passive"], "active": s["active"],
            "speed": s["speed"], "line": s["line"], "modes": m, "head": head, "foot": c.boom_foot(),
            "pedestal": tuple(c.foot), "limit": E.LINE_SPEED, "load": E.LOAD}


def frames(step=0.2, t0=T0, seconds=60.0) -> dict:
    """What the pick page draws: one minute of each sea at ``step`` seconds."""
    import experiments as E
    out = {"dt": step, "t0": t0, "limit": E.LINE_SPEED, "accel": E.LINE_ACCEL, "delay": E.DELAY,
           "passive": {"period": E.PASSIVE_T, "stroke": E.PASSIVE_STROKE}, "seas": {}}
    n = int(round(step / E.DT))
    for name, st, k in SEAS:
        d = run(st, k)
        w = (d["t"] >= t0 - 1e-9) & (d["t"] < t0 + seconds - 1e-9)
        pick = np.flatnonzero(w)[::n]

        def col(key, nd=3):
            return [round(float(v), nd) for v in d[key][pick]]
        out["seas"][name] = {"roll": [round(float(np.degrees(v)), 3) for v in d["roll"][pick]], "rise": col("rise"),
                             "tip": col("tip"), "passive": col("passive"), "active": col("active"),
                             "speed": col("speed"), "line": col("line"),
                             "peaks": {"off": d["modes"]["off"]["hook"], "passive": d["modes"]["passive"]["hook"],
                                       "active": d["modes"]["active"]["hook"],
                                       "passive_out": d["modes"]["passive"]["taken_out"],
                                       "active_out": d["modes"]["active"]["taken_out"],
                                       "passive_at_end": d["modes"]["passive"]["at_end"],
                                       "at_limit": d["modes"]["active"]["at_limit"],
                                       "speed": d["modes"]["active"]["line_speed"]}}
        out["head"] = [round(float(v), 3) for v in d["head"]]
        out["foot"] = [round(float(v), 3) for v in d["foot"]]
        out["pedestal"] = [round(float(v), 3) for v in d["pedestal"]]
    return out


def _ship(ax, roll, rise, d, plt):
    """The hull's section at the crane, seen from astern (starboard to the right), rolled and lifted."""
    c, s = np.cos(roll), np.sin(roll)

    def w(y, z):
        return (y * c - z * s, y * s + z * c + rise)
    hull = [w(-11, 5), w(11, 5), w(11, -2), w(8, -5), w(-8, -5), w(-11, -2)]
    ax.add_patch(plt.Polygon(hull, fc="#d1d5db", ec=INK, lw=1.0, zorder=3))
    py, pz = d["pedestal"][1], d["pedestal"][2]
    fy, fz = d["foot"][1], d["foot"][2]
    ax.plot(*zip(w(py, 5), w(fy, fz)), color=STEEL, lw=6, zorder=4)
    hy, hz = d["head"][1], d["head"][2]
    ky, kz = fy + 0.45 * (hy - fy), fz + 0.45 * (hz - fz) + 4.5
    ax.plot(*zip(w(fy, fz), w(ky, kz), w(hy, hz)), color=BLUE, lw=3.5, solid_capstyle="round", zorder=5)
    ax.plot(*zip(w(-6, 5), w(-6, 11), w(2, 11), w(2, 5)), color=GREY, lw=1.0, zorder=2)
    return w(hy, hz)


def frame(d, i, plt, fig=None):
    fig = fig or plt.figure(figsize=(12.8, 7.2))
    fig.clf()
    t = d["t"][i]
    ax = fig.add_axes([0.03, 0.08, 0.42, 0.84])
    ax.set_aspect("equal")
    ax.fill_between([-30, 40], -14, 0, color=SEA, lw=0, zorder=1)
    head = _ship(ax, d["roll"][i], d["rise"][i], d, plt)
    ax.plot([head[0], head[0]], [head[1], -14], color=INK, lw=0.8, zorder=6)
    ax.plot([d["head"][1] - 3, d["head"][1] + 3], [d["head"][2]] * 2, color=GREY, lw=0.6, ls=":")
    ax.text(d["head"][1] + 3.3, d["head"][2], "its place\nin still water", fontsize=7, color=GREY, va="center")
    ax.text(head[0] + 0.6, -12.6, "the rope goes on down\nto the load, near the seabed", fontsize=7.5)
    ax.text(-28, 26.5, "Invented vessel CV-95, seen from astern · the app's vessel motion, Rough", fontsize=8.5)
    ax.text(-28, 24.4, f"roll {np.degrees(d['roll'][i]):+.1f}° · the boom head {d['tip'][i]:+.2f} m", fontsize=8.5,
            color=BLUE)
    ax.set_xlim(-30, 40)
    ax.set_ylim(-14, 28)
    ax.axis("off")

    lo = np.searchsorted(d["t"], T0)
    names = (("Off", "tip", RED, "the hook goes with the boom head"),
             ("Passive", "passive", ORANGE, "a gas spring in the line"),
             ("Active (AHC)", "active", GREEN, "the winch pays out and hauls in"))
    for k, (name, key, col, what) in enumerate(names):
        a = fig.add_axes([0.49 + k * 0.17, 0.42, 0.155, 0.5])
        a.fill_between([-3, 3], -4.6, -3.4, color="#d6c7a1", lw=0)
        a.add_patch(plt.Rectangle((-1.6, -3.4), 3.2, 0.35, fc=STEEL, ec=INK, lw=0.6))
        a.axhline(-2.0, color=GREY, lw=0.6, ls=":")
        z = d[key][i]
        a.plot([0, 0], [z + 0.2, 4.6], color=INK, lw=0.8)
        a.add_patch(plt.Rectangle((-1.2, z - 2.0), 2.4, 2.2, fc="#fde68a", ec=INK, lw=0.8))
        a.plot(d[key][lo:i + 1] * 0 + 2.3, d[key][lo:i + 1] - 0.9, color=col, lw=2.0, alpha=0.5)
        a.set_xlim(-3, 3)
        a.set_ylim(-4.6, 4.6)
        a.set_xticks([])
        a.set_yticks([])
        for sp in a.spines.values():
            sp.set_color(col)
            sp.set_linewidth(1.6)
        a.set_title(name, fontsize=10, color=col, fontweight="bold", pad=4)
        a.text(0, 4.0, what, fontsize=7, ha="center", color=GREY)
        a.text(0, -4.25, f"{z:+.2f} m", fontsize=11, ha="center", color=col, fontweight="bold")
        peak = d["modes"]["off" if key == "tip" else key]["hook"]
        fig.text(0.49 + k * 0.17 + 0.0775, 0.385, f"±{peak:.2f} m at worst in 10 min", fontsize=7.5, ha="center",
                 color=GREY)

    a = fig.add_axes([0.52, 0.08, 0.455, 0.24])
    w = slice(lo, i + 1)
    a.plot(d["t"][lo:np.searchsorted(d["t"], T1)], d["speed"][lo:np.searchsorted(d["t"], T1)], color=LIGHT, lw=1.0)
    a.plot(d["t"][w], d["speed"][w], color=BLUE, lw=1.6)
    for sgn in (1, -1):
        a.axhline(sgn * d["limit"], color=RED, lw=0.9, ls="--")
    a.text(T0 + 0.3, d["limit"] + 0.12, f"the winch's limit {d['limit']:.1f} m/s", fontsize=7.5, color=RED)
    a.plot(t, d["speed"][i], "o", color=BLUE, ms=5)
    a.set_xlim(T0, T1)
    a.set_ylim(-2.8, 2.8)
    a.set_ylabel("Active: rope speed, m/s", fontsize=8)
    a.set_xlabel(f"time, s      ·      rope paid out now {d['line'][i]:+.2f} m", fontsize=8)
    a.tick_params(labelsize=7)
    fig.text(0.49, 0.955, f"{d['load'] / 1000:.0f} t just above its landing frame – the same wave, three winch modes "
                          "(prototype of task 0616)", fontsize=9)
    return fig


def make():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.edgecolor": GREY, "text.color": INK, "xtick.color": GREY,
                         "ytick.color": GREY, "figure.facecolor": "white", "axes.facecolor": "white"})
    os.makedirs(IMG, exist_ok=True)
    tmp = os.path.join(HERE, "_frames")
    os.makedirs(tmp, exist_ok=True)
    d = run()
    import experiments as E
    every = int(round(1.0 / FPS / E.DT))
    idx = range(int(np.searchsorted(d["t"], T0)), int(np.searchsorted(d["t"], T1)), every)
    fig = plt.figure(figsize=(12.8, 7.2))
    for n, i in enumerate(idx):
        frame(d, i, plt, fig).savefig(os.path.join(tmp, f"f_{n:04d}.png"), dpi=100)
    still = int(np.searchsorted(d["t"], 318.6))
    frame(d, still, plt, fig).savefig(os.path.join(IMG, "ahc_frame.png"), dpi=200)
    plt.close(fig)
    mp4 = os.path.join(IMG, "ahc.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "f_%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-movflags", "+faststart", mp4], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    with open(os.path.join(HERE, "frames.json"), "w", encoding="utf-8") as fh:
        json.dump(frames(), fh, separators=(",", ":"))
    print("clip:", mp4, os.path.getsize(mp4) // 1024, "kB · frames.json",
          os.path.getsize(os.path.join(HERE, "frames.json")) // 1024, "kB")
