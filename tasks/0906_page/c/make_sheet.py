"""Task 0906c: the invented railway of ``tools/make_test_prorail.py`` from above – as the map alone gives it, and with the owner's
own data. ``~/venv/bin/python tasks/0906_page/c/make_sheet.py`` -> invented.png beside this file."""

import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT, ROOT / "tools"):
    sys.path.insert(0, str(p))
import json  # noqa: E402

import make_test_prorail as T  # noqa: E402

from fresing_render.core import geo, mapdata  # noqa: E402
from fresing_render.core import place_prorail as PR  # noqa: E402
from fresing_render.core import real_place as RP  # noqa: E402
from fresing_render.core import real_rails as RR  # noqa: E402

INK, BAND, MAST, SIGNAL, WALK = "#17324d", "#e4572e", "#2a7f62", "#c89400", "#cfd6dc"


def main():
    answers, the_map = T.made()[:2]
    railway = PR.read({k: PR.pack(v["features"]) for k, v in answers.items()}, T.LAT, T.LON)
    m = mapdata.read(json.dumps(the_map).encode() if not isinstance(the_map, bytes) else the_map)
    xy, by = RP._xy_all(m, geo.Local(T.LAT, T.LON)), defaultdict(list)
    for th in m.things:
        a = xy[id(th)]
        by[th.kind].append((th, a[0] if th.points is not None else a[:len(th.rings)]))
    rect = RP.rect_of(1000.0, 1000.0)
    old = RR.make(by["rail"], by["rail_point"], rect, T.LAT, T.LON, "NL", None, by["road"], by["rail_old"])
    lines, points, known, _notes = PR.with_map(railway, by["rail"], by["rail_point"], rect)
    new = RR.make(lines, points, rect, T.LAT, T.LON, "NL", None, by["road"], by["rail_old"], known)
    fig, axes = plt.subplots(2, 1, figsize=(16, 9.6), dpi=100, facecolor="white")
    for ax, r, words in ((axes[0], old, "From the map alone"), (axes[1], new, "With ProRail's data")):
        for t in railway.tracks:
            q = t.given.points()[0]
            ax.plot(q[:, 0], q[:, 1], color=BAND, lw=6, alpha=0.35, solid_capstyle="round", zorder=1)
        for i, w in r.worked.tracks.items():
            if "/" not in i:
                q = w.line.at(np.linspace(0.0, w.length, int(w.length) + 2))[0]
                ax.plot(q[:, 0], q[:, 1], color=INK, lw=1.2, zorder=3)
        for b in r.beside:
            q = np.array(b.points)
            if b.what == "mast":
                ax.plot(*q[0], "s", ms=4, color=MAST, zorder=4)
            elif b.what == "mast_beam":
                ax.plot(q[:, 0], q[:, 1], color=MAST, lw=1, zorder=2)
            elif b.what == "platform" and b.area:
                for j, ring in enumerate(b.rings):
                    ax.fill(*np.array(ring).T, color="white" if j else WALK, zorder=0.01 * j)
            elif b.what == "signal":
                ax.plot(*q[0], "^", ms=6, color=SIGNAL, zorder=5)
        for p in r.net.points:
            if p.row != "buffer" and p.on in r.worked.tracks and p.m is not None:
                ax.plot(*r.worked.tracks[p.on].line.at(p.m)[0], "o", ms=5, mfc="white", mec=INK, zorder=6)
        ax.set_xlim(-480, 480)
        ax.set_ylim(-190, 70)
        ax.set_aspect("equal")
        ax.set_title(words, loc="left", fontsize=15)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.text(0.02, 0.015, "An invented railway. Orange band: where it really lies. Dark: the app's track. White dots: turnouts. "
             "Green: masts and beams. Yellow: signals. Grey: platforms.", fontsize=11)
    fig.subplots_adjust(0.02, 0.05, 0.98, 0.95, 0.02, 0.1)
    fig.savefig(HERE / "invented.png")


if __name__ == "__main__":
    main()
