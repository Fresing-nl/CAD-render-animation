"""Task 0906a: the sheet – four invented places, what the map gives and what comes out of it, seen from above.

    ~/venv/bin/python tasks/0906_page/a/make_sheet.py [country station yard port]     # -> <n>_<name>.png beside this file
"""

import importlib.util
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT, ROOT / "tools"):
    sys.path.insert(0, str(p))
import make_test_rails as T  # noqa: E402

from fresing_render.core import mapdata as M  # noqa: E402
from fresing_render.core import rail_types as RT  # noqa: E402
from fresing_render.core import real_place as RP  # noqa: E402
from fresing_render.core import terrain as TT  # noqa: E402

spec = importlib.util.spec_from_file_location("sheet_0904", ROOT / "tasks" / "0904_page" / "a" / "make_sheet.py")
S4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S4)

COLOURS = {"grass": (0.68, 0.74, 0.55), "gravel": (0.70, 0.67, 0.62), "sand": (0.86, 0.80, 0.64), "asphalt": (0.55, 0.56, 0.58),
           "concrete": (0.76, 0.76, 0.74), "mud": (0.55, 0.50, 0.42), "rock": (0.62, 0.60, 0.57), "field": (0.76, 0.70, 0.52)}
ZOOM = {"country": (150, 20, 330, 150), "station": (-440, -60, -90, 60), "yard": (-300, -140, -60, 30), "port": (20, -250, 260, -150)}
WORDS = {"country": "A country line of two tracks, a loop, a branch line", "station": "A station of twelve tracks",
         "yard": "A yard with a turntable, a slip and a factory track", "port": "A port with quay tracks, and a tram"}


def place(name):
    m = M.read(json.dumps(T.made(name)).encode())
    w = T.SIZE[name]
    t = TT.Terrain.new(w, w, 1.0, (0.0, 0.0))
    X, Y = t.grid((slice(0, t.base.shape[0]), slice(0, t.base.shape[1])))
    return RP.make(m, T.LAT, T.LON, w, ground=T.ground(name, X, Y), rails=True, country="DE" if name == "yard" else "NL"), m


def ground(ax, pl):
    t = pl.terrain
    t.refresh() if hasattr(t, "refresh") else None
    z = t.h.astype(float)
    names = [n for n, _k in sorted(RP.PR.T_SLOTS.items(), key=lambda e: e[1])]
    rgb = np.zeros((*z.shape, 3))
    for k in range(min(len(t.paint), 8)):
        name = next((n for n in names if RP.PR.T_SLOTS[n] == k), "grass")
        rgb += t.paint[k][..., None] * np.array(COLOURS.get(name, (0.72, 0.70, 0.62)))
    gy, gx = np.gradient(z, t.step)
    shade = np.clip(1.0 + 1.1 * (-gx + gy) / np.sqrt(1 + gx * gx + gy * gy), 0.45, 1.5)
    rgb = np.clip(rgb * shade[..., None], 0, 1)
    x0, y0 = t.origin
    e = (x0, x0 + (z.shape[1] - 1) * t.step, y0, y0 + (z.shape[0] - 1) * t.step)
    ax.imshow(rgb, origin="lower", extent=e, interpolation="bilinear", zorder=-20)


def map_lines(ax, pl, m, light=False):
    loc = RP.geo.Local(T.LAT, T.LON)
    xy = RP._xy_all(m, loc)
    for th in m.things:
        a = xy[id(th)]
        if th.kind == "rail" and th.points is not None:
            ax.plot(*a[0].T, "-", color="#d2372c", lw=0.8 if light else 1.2, zorder=30, alpha=0.75 if light else 1)
            ax.plot(*a[0].T, "o", color="#d2372c", ms=1.8 if light else 1.3, zorder=30, alpha=0.75 if light else 1)
        elif light:
            continue
        elif th.kind == "rail_old":
            ax.plot(*a[0].T, ":", color="#a08080", lw=1)
        elif th.kind == "road":
            ax.plot(*a[0].T, "-", color="#b7b7b7", lw=1.6)
        elif th.points is None:
            for q in a:
                ax.fill(*np.asarray(q).T, color={"building": "#cdbfae", "water": "#a9c8dd"}.get(th.kind, "#e3e8d8"), zorder=-5)
        elif th.kind == "waterway":
            ax.plot(*a[0].T, "-", color="#7fb0d0", lw=2)
        elif th.kind == "rail_point":
            ax.plot(*a[0].T, "s", color="#274b8f", ms=2.4, zorder=31)


def sheet(n, name):
    pl, m = place(name)
    r = pl.rails
    half = T.SIZE[name] / 2
    x0, y0, x1, y1 = ZOOM[name]
    shape = (x1 - x0) / (y1 - y0)
    high = 9.4 + 16 / shape
    fig = plt.figure(figsize=(16, high))
    g = fig.add_gridspec(2, 2, height_ratios=[8, 16 / shape], hspace=0.06, wspace=0.03, left=0.01, right=0.99,
                         top=1 - 0.8 / high, bottom=0.01)
    a, b, c = fig.add_subplot(g[0, 0]), fig.add_subplot(g[0, 1]), fig.add_subplot(g[1, :])
    map_lines(a, pl, m)
    a.set_title("The map (invented): a line per track, points for switches, signals …", fontsize=11, loc="left")
    metres = sum(w.length for i, w in r.worked.tracks.items() if "/" not in i)
    far = max(d.off for d in r.drawn.values())
    b.set_title(f"What becomes of it: {len(r.net.tracks)} tracks, {metres / 1000:.1f} km, "
                f"{sum(RT.POINTS[p.row].shape in ('simple', 'three_way', 'wye') for p in r.net.points)} turnouts – {far:.1f} m "
                "from the map at most", fontsize=11, loc="left")
    c.set_title("Closer (red: the map's line)", fontsize=11, loc="left")
    ground(b, pl), ground(c, pl)
    S4.draw(b, r.worked, (-half, -half, half, half), None, False)
    S4.draw(c, r.worked, ZOOM[name], 0.07 if x1 - x0 < 260 else 0.12, True)
    map_lines(c, pl, m, True)
    for ax in (a, b):
        ax.set_xlim(-half, half), ax.set_ylim(-half, half), ax.set_aspect("equal")
    for ax in (b, c):
        for br in pl.bridges:
            q = np.array(br.points)
            ax.plot(*q.T, "-", color="#e08a1e", lw=5, alpha=0.6, zorder=12)
        for i, s, e in r.open:
            q = r.worked.tracks[i].line.at(np.linspace(s, e, 30))[0]
            ax.plot(*q.T, "-", color="#e08a1e", lw=5, alpha=0.6, zorder=12)
        for lc in r.level_crossings:
            ax.plot(*lc.at, "D", color="#1f6fb5", ms=5, zorder=32)
    for ax in (a, b, c):
        ax.set_xticks([]), ax.set_yticks([])
    fig.suptitle(WORDS[name] + "  (orange: bridges and tunnels, blue: level crossings)", fontsize=14, x=0.01, y=1 - 0.2 / high,
                 ha="left")
    fig.savefig(HERE / f"{n}_{name}.png", dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    for n, name in enumerate(T.NAMES, 1):
        if not sys.argv[1:] or name in sys.argv[1:]:
            sheet(n, name)
