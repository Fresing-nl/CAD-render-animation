"""Task 0904a: the drawn sheet – what the track core works out, seen from above. ``~/venv/bin/python make_sheet.py``."""

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parents[2] / "tests"))
import rail_nets as R  # noqa: E402

from fresing_render.core import rail_fit as F  # noqa: E402
from fresing_render.core import rail_line as L  # noqa: E402
from fresing_render.core import rail_make as M  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_points as RP  # noqa: E402
from fresing_render.core import rail_types as RT  # noqa: E402
from fresing_render.core.rail_net import Net, Points, Track  # noqa: E402

STEEL, BLADE, WOOD, CONCRETE, CHECK, GROUND = "#1d2731", "#c8321e", "#a98f73", "#bdbdb6", "#2f6fb0", "#efece4"


def boxes(x, y, h, long, wide):
    u = np.stack([np.cos(h), np.sin(h)], -1)[:, None]
    n = np.stack([-u[..., 1], u[..., 0]], -1)
    c = np.stack([x, y], -1)[:, None]
    a = np.array([-1, 1, 1, -1])[None, :, None] * 0.5
    b = np.array([-1, -1, 1, 1])[None, :, None] * 0.5
    long = np.broadcast_to(long, np.shape(x))[:, None, None]
    return c + a * long * u + b * wide * n


def draw(ax, net, box, head=0.07, fine=True):
    """``box`` = (x0, y0, x1, y1). ``head``: a rail's head as wide as it is; None = lines."""
    w = net if isinstance(net, N.Worked) else N.work(net)
    x0, y0, x1, y1 = box
    ax.set_facecolor(GROUND)
    ax.set_xlim(x0, x1), ax.set_ylim(y0, y1), ax.set_aspect("equal")
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#cfcabd")
    # where a blade is drawn instead of the rail
    gone = {(i, s): [] for i in w.tracks for s in (1, -1)}
    if fine:
        for i, n in w.nodes.items():
            g = w.gear(i)
            if g is None or not g.ways:
                continue
            for name, (t, m0, d, *_more) in g.ways.items():
                if t not in w.tracks:
                    continue
                for b in g.blades:
                    if b.way == name:
                        gone[t, b.side * d].append(sorted((m0 + d * b.tip, m0 + d * b.heel)))
            if g.sleepers:
                q = np.array([(s.x, s.y, s.h, s.long) for s in g.sleepers])
                ax.add_collection(PolyCollection(boxes(q[:, 0], q[:, 1], q[:, 2], q[:, 3], 0.25), facecolor=WOOD, lw=0, zorder=2))
            gauge = w.tracks[n.track].gauge
            for b in g.blades:
                p = RP.blade_line(g, b, 0.0, gauge, 0.25)
                ax.plot(p[:, 0], p[:, 1], color=BLADE, lw=1.3, zorder=6, solid_capstyle="butt")
            for c in g.checks:
                p = g.ways[c.way][3].side(np.linspace(c.a, c.b, 12), c.side * (0.5 * gauge - c.groove - 0.03))
                ax.plot(p[:, 0], p[:, 1], color=CHECK, lw=1.2, zorder=6)
            if g.machine:
                mx, my, mh = g.machine
                ax.add_collection(PolyCollection(boxes(np.array([mx]), np.array([my]), np.array([mh]), 0.9, 0.5),
                                                 facecolor="#e0a030", edgecolor=STEEL, lw=0.4, zorder=7))
    for i, t in w.tracks.items():
        inner = "/" in i
        if fine and not inner and t.sleeper.long > 0:
            m = w.own_sleepers(i)
            p, _d, _k = t.line.at(m)
            col = CONCRETE if "concrete" in t.sleeper.id or t.sleeper.blocks == 2 else WOOD
            ax.add_collection(PolyCollection(boxes(p[:, 0], p[:, 1], t.line.heading(m) + math.pi / 2, t.sleeper.long, t.sleeper.wide),
                                             facecolor=col, lw=0, zorder=1))
        m = np.linspace(0, t.length, max(2, int(t.length / (0.25 if fine else 2.0)) + 1))
        if not fine:
            p = t.line.at(m)[0]
            ax.plot(p[:, 0], p[:, 1], color=STEEL, lw=1.1, zorder=5)
            continue
        for s in (1, -1):
            a, b = (t.line.side(m, s * (0.5 * t.gauge + q)) for q in (0.0, head))
            ok = np.ones(len(m) - 1, bool)
            for u, v in gone[i, s]:
                ok &= (m[1:] <= u) | (m[:-1] >= v)
            quad = np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1)[ok]
            ax.add_collection(PolyCollection(quad, facecolor=STEEL, edgecolor=STEEL, lw=0.7, zorder=4))
    return w


def title(ax, text, under=""):
    ax.set_title(text, loc="left", fontsize=10, fontweight="bold", color=STEEL, pad=4)
    if under:
        ax.text(1.0, 1.02, under, transform=ax.transAxes, ha="right", va="bottom", fontsize=7.5, color="#5b6670")


def bends():
    net = Net("NL", (Track("a", ((0, 0), (260, 0), (520, 130), (900, 130), (1180, -60)), (0, 0, 0), use="side"),
                     Track("b", beside=("a", 4.0))))
    fig = plt.figure(figsize=(15, 10), facecolor="white")
    gs = fig.add_gridspec(3, 2, height_ratios=(1.15, 0.8, 1.0), hspace=0.38, wspace=0.12)
    w = N.work(net)
    t = w.tracks["a"]
    ax = fig.add_subplot(gs[0, :])
    draw(ax, w, (-20, -90, 1200, 190), fine=False)
    title(ax, "Straights, true arcs, transitions – a side line at 80 km/h, two tracks 4.00 m apart",
          "red = arc, blue = transition")
    for b in t.bends:
        for u, v, c in ((b.a, b.a + b.into, CHECK), (b.a + b.into, b.b - b.out, BLADE), (b.b - b.out, b.b, CHECK)):
            p = t.line.at(np.linspace(u, v, 60))[0]
            ax.plot(p[:, 0], p[:, 1], color=c, lw=3.0, zorder=6)
        p, d, _k = t.line.at(0.5 * (b.a + b.b))
        n = np.array([-d[1], d[0]]) * (-34 if b.turn > 0 else 40)
        cant = abs(float(t.at(np.array([0.5 * (b.a + b.b)])).cant[0]))
        ax.annotate(f"R {b.r:.0f} m\nouter rail {cant:.0f} mm up", p, p + n, ha="center", va="center", fontsize=9)
    m = np.linspace(0, t.length, 1500)
    ax = fig.add_subplot(gs[1, 0])
    ax.plot(m, np.abs(t.at(m).k) * 1000, color=BLADE, lw=1.8)
    ax.set_ylabel("bend (1 / km)"), ax.set_xlabel("metres along the track")
    title(ax, "How sharp it bends")
    ax2 = fig.add_subplot(gs[1, 1])
    at = t.at(m)
    ax2.plot(m, (at.left_rail[:, 2] - at.right_rail[:, 2]) * 1000, color=CHECK, lw=1.8)
    ax2.set_ylabel("left rail above right (mm)"), ax2.set_xlabel("metres along the track")
    title(ax2, "How far it leans: grows evenly along the transition")
    for q in (ax, ax2):
        q.grid(color="#e3e0d8", lw=0.6)
        for s in ("top", "right"):
            q.spines[s].set_visible(False)
    ax = fig.add_subplot(gs[2, 0])
    r = np.random.default_rng(20)
    true = R.zigzag(r, 6)
    s = np.sort(np.concatenate([[0, true.length], r.uniform(0, true.length, int(true.length / 25))]))
    p = true.at(s)[0] + r.normal(0, 0.4, (len(s), 2))
    f = F.fit(p, 1.5)
    q = f.line.at(np.linspace(0, f.line.length, 900))[0]
    ax.plot(p[:, 0], p[:, 1], "o", ms=3, color="#8a8f94")
    ax.plot(q[:, 0], q[:, 1], color=BLADE, lw=1.5)
    ax.set_aspect("equal", adjustable="datalim"), ax.set_xticks([]), ax.set_yticks([]), ax.set_facecolor(GROUND)
    title(ax, "A line found through a map's points", f"{len(p)} points -> {len(f.radii)} bends, farthest {f.off:.1f} m")
    ax = fig.add_subplot(gs[2, 1])
    b = t.bends[0]
    p = t.line.at(b.a + b.into + 10)[0]
    draw(ax, w, (p[0] - 13, p[1] - 5, p[0] + 13, p[1] + 9))
    title(ax, "The same two tracks near by")
    fig.savefig(HERE / "1_bends.png", dpi=110, bbox_inches="tight")


def kinds():
    def one(row, use="side", type="", bent=False, country="NL", hand="left"):
        pts = ((-100, 0), (20, 0), (140, -16)) if bent else ((-100, 0), (100, 0))
        n = Net(country, (Track("a", pts, (420,) if bent else (), use=use, type=type),), (Points("w1", row, "a", 100.0, 1, hand),))
        r = RT.POINTS[row]
        s, c = L.sc(RP.angle(r))
        far = (90.0, 90.0 * s / c * (1 if hand == "left" else -1) - (8.0 if bent else 0.0))
        return n.put(Track("t", (far,), use=use, type=type, start="w1"))

    def pair(maker, *a, **k):
        n = Net("NL", (Track("a", ((-60, 0), (140, 0)), use="side"), Track("b", ((-60, 4), (140, 4)), use="side")))
        return maker(n, "a", "b", *a, **k)[0]

    legs = (Track("l", ((90, 9.4),), start="w1:left"), Track("r", ((90, -9.4),), start="w1:right"))
    wye = Net("NL", (Track("a", ((-60, 0), (0, 0)), use="yard"), *legs), (Points("w1", "wye 1:9", "a"),))
    three = Net("NL", (Track("a", ((-60, 0), (100, 0)), use="yard"), *legs), (Points("w1", "three-way", "a", 60.0),))
    end = Net("NL", (Track("a", ((-60, 0), (0, 0)), use="yard"), Track("b", ((-60, 4.5), (8, 4.5)), use="yard")),
              (Points("b1", "buffer", "a"), Points("b2", "buffer", "b"), Points("d1", "derailer", "a", 35.0)))
    long = (-4, -2.6, 46, 6.4)
    plate = (
        ("Turnout 1:9, Netherlands", one("NL 1:9"), long, "R 195 · 40 km/h"),
        ("Turnout 1:15, Netherlands", one("NL 1:15"), (-4, -4.5, 66, 8.1), "R 725 · 80 km/h"),
        ("The same 1:9 on a bent track", one("NL 1:9", bent=True), (-4, -4.5, 46, 4.5), "the main track itself bends, R 420"),
        ("Turnout 1:8, United Kingdom", one("UK 1:8", country="GB", hand="right"), (-4, -6.4, 46, 2.6), ""),
        ("Turnout No. 10, United States", one("US 10", country="US"), long, "timber, sleepers closer together"),
        ("Tram turnout, 50 m radius", one("tram 50", use="tram"), (-3, -2, 22, 2.5), "in the street: no sleepers"),
        ("Wye 1:9", wye, (-4, -4.5, 46, 4.5), "both ways bend"),
        ("Three-way turnout", three, (-4, -4.5, 46, 4.5), "four blades, three frogs"),
        ("Crossing 1:9", R.crossed("diamond 1:9"), (-20, -3.4, 20, 3.4), "no blades"),
        ("Single slip 1:9", R.crossed("single slip 1:9"), (-20, -3.4, 20, 3.4), "changes over on one side"),
        ("Double slip 1:9", R.crossed("double slip 1:9"), (-20, -3.4, 20, 3.4), "eight blades, all four ways"),
        ("Crossing at 27°", R.crossed("diamond", ratio=2.0), (-20, -3.6, 20, 3.6), "any angle"),
        ("Crossover", pair(M.crossover, 5.0), (-60, -2.2, 10, 6.4), "from track to track, 1:9"),
        ("Scissors crossing", pair(M.scissors, 5.0), (-60, -2.2, 10, 6.4), "both ways on the shortest length"),
        ("Buffers and a derailer", end, (-34, -2.2, 12, 6.7), ""),
    )
    fig, ax = plt.subplots(8, 2, figsize=(17, 17.5), facecolor="white", gridspec_kw=dict(hspace=0.12, wspace=0.05))
    ax = ax.ravel()
    for a, (name, net, box, under) in zip(ax, plate):
        w = draw(a, net, box)
        title(a, name, under)
        for q in w.net.points:
            if q.row in ("buffer", "derailer"):
                p = w.tracks[q.on].line.at(w.nodes[q.id].m)[0]
                a.add_collection(PolyCollection(boxes(np.array([p[0]]), np.array([p[1]]), np.array([math.pi / 2]),
                                                      2.6 if q.row == "buffer" else 1.0, 0.5), facecolor=BLADE, zorder=8))
    a = ax[15]
    n = R.table("turntable", 5)
    w = draw(a, N.work(n), (-55, -24, 55, 24))
    r = 0.5 * RT.POINTS["turntable"].long
    a.add_patch(plt.Circle((0, 0), r, fill=False, color=STEEL, lw=1.2, zorder=8))
    title(a, "Turntable", "its bridge drawn at every track it can stand at")
    fig.savefig(HERE / "2_turnouts.png", dpi=95, bbox_inches="tight")


def yard():
    n = Net("NL", (Track("a", ((0, 0), (760, 0)), use="side"), Track("b", ((0, 4), (760, 4)), use="side")))
    n, ids, _p = M.yard(n, "a", 110.0, 10, 200.0, "right")
    n, *_ = M.crossover(n, "b", "a", 8.0, 1)
    w = N.work(n)
    fig, ax = plt.subplots(2, 1, figsize=(17, 5.4), facecolor="white", gridspec_kw=dict(height_ratios=(1.0, 1.9), hspace=0.12))
    draw(ax[0], w, (0, -56, 760, 12), fine=False)
    way = w.route(N.Place("b", 0, 1), N.Place(ids[6], w.tracks[ids[6]].length - 40, 0))
    p = way.at(np.linspace(0, way.length, 600)).mid
    ax[0].plot(p[:, 0], p[:, 1], color=BLADE, lw=2.6, zorder=8)
    said = f"{len(way.sets)} turnouts passed, {sum(1 for s in way.sets if s[3])} set to the side"
    title(ax[0], "A yard of ten tracks, 4.50 m apart, made with one call; red = the way into its seventh track", said)
    draw(ax[1], w, (0, -20, 160, 8))
    title(ax[1], "Where it begins, near by", f"{len(w.problems)} problems found")
    fig.savefig(HERE / "3_yard.png", dpi=110, bbox_inches="tight")


if __name__ == "__main__":
    for fn in (bends, kinds, yard):
        if len(sys.argv) < 2 or fn.__name__ in sys.argv[1:]:
            fn()
