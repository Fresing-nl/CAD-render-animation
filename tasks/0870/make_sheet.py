"""Pictures of the laid cable worked out by core/land_lay.py (task 0870a): the numbers only, no Blender.
    ~/venv/bin/python tasks/0870/make_sheet.py        -> tasks/0870/lay_sheet.png
The machine is an invented one: a box on the ground, a quadrant per cable, a guide behind it."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fresing_render.core import land_lay as L                       # noqa: E402
from tests.test_land_lay import cables, guide, hills, poses, turned_way     # noqa: E402

COLOURS = ("#c0392b", "#d98e04", "#2e7d32", "#1565c0", "#6a1b9a")


def side(ax, lay, f, M, title, ground):
    for c, col in zip(lay.cables, COLOURS):
        p, _ = c.at(f)
        ax.plot(p[:, 0], p[:, 2], color=col, lw=1.3)
    x = np.linspace(-15, 75, 600)
    ax.plot(x, ground(x, 0 * x), color="#7a5c3a", lw=0.8)
    ax.plot(lay.mouth[: f + 1, 0], lay.mouth[: f + 1, 2], color="#999", lw=0.8, ls="--")
    a = np.linspace(0, np.pi, 40)
    q = np.stack([4 + 2.5 * np.cos(a), 0 * a, 2 + 2.5 * np.sin(a), 1 + 0 * a])
    q = M[f] @ q
    ax.plot(q[0], q[2], color="#555", lw=0.8)
    ax.set_xlim(M[f, 0, 3] - 16, M[f, 0, 3] + 20)
    ax.set_ylim(-9, 6)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9)


def main():
    flat = lambda x, y: 0.0 * x
    fig, ax = plt.subplots(3, 2, figsize=(15, 13))
    x = np.linspace(0, 60, 500)
    M = poses(x)
    lay = L.lay(M, cables(), guide(), depth=2.0)
    side(ax[0, 0], lay, 300, M, "2 m deep, flat ground", flat)
    depth = np.interp(x, [20, 32], [0, 8])
    lay = L.lay(M, cables(), guide(), depth=depth)
    side(ax[0, 1], lay, 215, M, "depth 0 to 8 m within 12 m of way, half way", flat)
    side(ax[1, 0], lay, 330, M, "the same, further on", flat)
    M2 = poses(x, 0, 0, hills(x, 0 * x))
    lay = L.lay(M2, cables(), guide(), hills, depth=1.5)
    side(ax[1, 1], lay, 260, M2, "over a hill, 1.5 m deep", hills)
    X, Y, A = turned_way(500, .13, 14.)
    M = poses(X, Y, A)
    lay = L.lay(M, cables(), guide(), depth=2.0)
    for k, (every, title) in enumerate((((230, 330, 499), "a bend of 14 m radius, from above: three pictures"), ((280,), "one picture, nearer"))):
        a = ax[2, k]
        for f in every:
            for c, col in zip(lay.cables, COLOURS):
                p, _ = c.at(f)
                a.plot(p[:, 0], p[:, 1], color=col, lw=0.9)
        a.set_aspect("equal")
        a.set_title(title, fontsize=9)
    c = M[280, :2, 3]
    ax[2, 1].set_xlim(c[0] - 14, c[0] + 14)
    ax[2, 1].set_ylim(c[1] - 9, c[1] + 11)
    fig.tight_layout()
    fig.savefig(Path(__file__).with_name("lay_sheet.png"), dpi=75)


main()
