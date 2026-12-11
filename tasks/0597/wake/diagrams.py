"""Study 0597 W: the three diagrams of the wake page (matplotlib, PNG into tasks/0597/wake/img/).

    ~/venv/bin/python tasks/0597/wake/diagrams.py

* diagram_map.png        the passage map of the turn: distance to the track and the time the stern passed
* diagram_lifetimes.png  foam, bubbles (the light turquoise) and the slick against the age of the trail, on the track
* diagram_angle.png      the wake's angle against the hull's Froude number, with the ship, a crew boat and the RIB

Colours: the validated default palette of the charts guide (blue / orange / aqua for series, blue <-> red round grey
for a signed value, one blue ramp for a magnitude); every line is named at its end, so no line is told by colour alone.
"""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scenarios  # noqa: E402
import wake2 as W  # noqa: E402

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
SEQ = LinearSegmentedColormap.from_list("seq", ["#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])
DIV = LinearSegmentedColormap.from_list("div", ["#1757ac", "#84b9f3", "#efefef", "#f4a0a0", "#dc3c3d"])
SHIP = W.Hull(length=119.84, hb=13.5, props=((5.5, 6.5, 3.4), (5.5, -6.5, 3.4)), foam_fade=4.0)
HL = 59.92
OUT = os.path.join(HERE, "img")


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=9, length=3, color=AXIS)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def passage_map():
    tr = scenarios.turn(HL)
    sx, sy = tr.stern(HL)
    m = W.passage_map(tr.t, sx, sy, tr.u, texel=2.0)
    h, w = m.shape
    ext = (m.x0, m.x0 + w * m.texel, m.y0, m.y0 + h * m.texel)
    d = np.where(np.abs(m.last[..., 0]) < m.reach, m.last[..., 0], np.nan)
    T = np.where(np.abs(m.last[..., 0]) < m.reach, m.last[..., 1], np.nan)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=150)
    for ax, img, cmap, lab, kw in ((axes[0], d, DIV, "Distance to the track (m, port side +)", dict(vmin=-150, vmax=150)),
                                   (axes[1], T / 60.0, SEQ, "Time the stern passed (minutes after the start)", {})):
        im = ax.imshow(img, origin="lower", extent=ext, cmap=cmap, interpolation="nearest", **kw)
        ax.plot(sx, sy, color=INK, linewidth=1.0)
        ax.set_aspect("equal")
        ax.set_title(lab, fontsize=10, color=INK, loc="left")
        ax.set_xlabel("m", fontsize=9, color=INK2)
        ax.tick_params(colors=INK2, labelsize=8, color=AXIS)
        for sp in ax.spines.values():
            sp.set_color(AXIS)
        cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
        cb.ax.tick_params(labelsize=8, colors=INK2)
        cb.outline.set_edgecolor(AXIS)
    for ax in axes:
        ax.annotate("start", (sx[0], sy[0]), (sx[0] + 10, sy[0] - 70), fontsize=9, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
        ax.annotate("she stops here\nand lies 2 min", (sx[-1], sy[-1]), (sx[-1] - 330, sy[-1] + 20), fontsize=9, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    fig.suptitle("The passage map of the turn: one still picture, %d x %d texels of 2 m (white: no passage within 150 m)"
                 % (w, h), fontsize=11, color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(OUT, "diagram_map.png"), facecolor="white")
    plt.close(fig)


def lifetimes():
    age = np.linspace(0.0, 600.0, 601)
    U = 10.0 * W.KNOT
    rows = (("White foam", W.foam(0.0, age, U, SHIP), BLUE),
            ("Bubbles (light turquoise)", W.bubbles(0.0, age, U, SHIP), ORANGE),
            ("Slick (calmer, glassier)", W.slick(0.0, age, U, SHIP), AQUA))
    fig, ax = plt.subplots(figsize=(8.4, 4.2), dpi=150)
    _style(ax)
    for name, y, col in rows:
        ax.plot(age / 60.0, y, color=col, linewidth=2.0)
    ax.text(0.62, 0.50, "White foam", color=INK, fontsize=9.5)
    ax.text(1.75, 0.27, "Bubbles (light turquoise)", color=INK, fontsize=9.5)
    ax.text(5.2, 0.47, "Slick (calmer, glassier)", color=INK, fontsize=9.5)
    for (x, y, col) in ((0.6, 0.515, BLUE), (1.72, 0.285, ORANGE), (5.16, 0.485, AQUA)):
        ax.plot([x - 0.18, x - 0.04], [y, y], color=col, linewidth=2.0)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 1.0)
    ax.set_xlabel("Age of the trail (minutes since the stern passed)", fontsize=9.5, color=INK2)
    ax.set_ylabel("Strength (1 = full)", fontsize=9.5, color=INK2)
    ax.set_title("How long each part of the wake lasts, on the track of a 27 m wide ship at 10 knots (Foam fade 4 s)",
                 fontsize=10.5, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "diagram_lifetimes.png"), facecolor="white")
    plt.close(fig)


def angle():
    fr = np.linspace(0.05, 2.0, 400)
    ang = np.degrees(W.wake_angle(fr))
    fig, ax = plt.subplots(figsize=(8.4, 4.2), dpi=150)
    _style(ax)
    ax.plot(fr, ang, color=BLUE, linewidth=2.0)
    ax.axhline(math.degrees(W.KELVIN), color=AXIS, linewidth=1.0, linestyle=(0, (4, 3)))
    ax.text(1.98, math.degrees(W.KELVIN) + 0.5, "Kelvin's 19.5°: today's app, any boat, any speed", fontsize=9, color=INK2,
            ha="right")
    g = W.G
    marks = (("The ship: 120 m, 10 kn", 10.0, 119.84, (0.10, -4.2)), ("Crew boat: 23 m on the water, 25 kn", 25.0, 22.7, (0.08, 1.6)),
             ("The RIB at 20 kn (the picture)", 20.0, 8.37, (0.05, 1.75)),
             ("RIB: 8.4 m on the water, 25 kn", 25.0, 8.37, (0.06, 1.3)))
    for name, kn, L, (dx, dy) in marks:
        f = kn * W.KNOT / math.sqrt(g * L)
        a = float(np.degrees(W.wake_angle(f)))
        ax.plot([f], [a], "o", color=BLUE, markersize=8, markeredgecolor="white", markeredgewidth=1.5)
        ax.text(f + dx, a + dy, "%s\nFr %.2f: %.1f°" % (name, f, a), fontsize=9, color=INK, va="center")
    ax.set_xlim(0, 2.0)
    ax.set_ylim(0, 24)
    ax.set_xlabel("Froude number of the hull = speed / sqrt(g x waterline length)", fontsize=9.5, color=INK2)
    ax.set_ylabel("Half angle of the wake (degrees)", fontsize=9.5, color=INK2)
    ax.set_title("The wake's V gets narrower when a boat is fast for its length (round 2; after Rabaud & Moisy 2013)",
                 fontsize=10.5, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "diagram_angle.png"), facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    passage_map()
    lifetimes()
    angle()
    print("3 diagrams in", OUT)
