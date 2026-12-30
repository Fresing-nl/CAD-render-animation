"""Six lines before and after (task 0879a): the numbers of core/cable_run.py, no Blender.
    ~/venv/bin/python tasks/0879/make_sheet.py        -> tasks/0879/sheet.png
The machine, its tool and the lines are invented."""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fresing_render.core import cable_run as C                      # noqa: E402
from fresing_render.core.drive_car import TrackedSpec               # noqa: E402

TOOL = C.Tool([C.Blade("chain", [(-5.0, 1), (-5.8, 1), (-6.8, -6), (-6.0, -6)], 0.7, cuts=1.0),
               C.Blade("cable guide", [(-6.0, 1), (-7.6, 1), (-8.4, -6), (-7.0, -6)], 0.7)], mouth=(-8.4, 0.0))
M = C.Machine(TrackedSpec("Invented", 7.0, 11.0, 9.0, 1.2, top=0.4, acc=0.1, spin=math.radians(4)), TOOL,
              cables=[C.Cable(3.0, f"cable {i + 1}", 0.1, 0.12 * (i - 2)) for i in range(5)], outlines=[C.Outline("machine", C.box(7, 9, 5))])
DEEP = [C.Section(depth=4.0, gives=0.05)]
FENCE = [C.Thing("fence", [(95, -11), (135, -11)])]


def lines():
    t = np.linspace(0, 1, 9)[1:]
    a = np.linspace(0, 1.72 * math.pi, 40)
    loop = np.vstack([[(-90, 0), (-60, 0), (-30, 0)], np.stack([95 * np.sin(a), 95 - 95 * np.cos(a)], axis=1)])
    e = np.array([math.cos(a[-1]), math.sin(a[-1])])
    return (("A corner: rounded", C.Route([(0, 0), (60, 0), (118, 0), (124, 6), (124, 64), (124, 130)], DEEP), "round", {"beside": 40}, ()),
            ("The same: tool up, turn on the spot, tool down; a fence", C.Route([(0, 0), (60, 0), (118, 0), (124, 6), (124, 64), (124, 130)], DEEP),
             "lift", {}, FENCE),
            ("An S-bend: rounded", C.Route([(0, 0), (60, 0), (100, 12), (130, 50), (170, 62), (240, 62)], DEEP), "round", {}, ()),
            ("The S-bend, the drawn points stay (slot gives 15 cm)", C.Route([(0, 0), (70, 0), (120, 6), (160, 40), (215, 62), (290, 62)],
                                                                      [C.Section(depth=4.0, gives=0.15)]), "round", {"keep_points": True}, ()),
            ("From the sea inland: four sections, two bends", C.Route([(0, 0), (70, 4), (130, 0), (160, 22), (180, 60), (215, 75), (300, 80)],
                                                                      [C.Section(0, "In the water", 2.0, gives=0.05), C.Section(90, "Beach", 4.0, gives=0.05),
                                                                       C.Section(180, "Dune gap", 5.0, gives=0.05), C.Section(250, "Inland", 3.0)]), "round", {}, ()),
            ("It crosses its own cables: said, not mended", C.Route(np.vstack([loop, loop[-1] + t[:, None] * 190 * e]), DEEP), "round", {}, ()))


def one(ax, run, title):
    ax.plot(*run.xy.T, color="#555", lw=0.9, label="driven line")
    for sp in run.spans:
        ax.plot(*sp.slot.T, color="#b5651d", lw=2.4, alpha=0.55, label="slot")
        ax.plot(*sp.cables.T, color="#1565c0", lw=0.8, label="cables")
    for f in run.findings:
        if not f.fault:
            continue
        k = (run.s >= f.s0) & (run.s <= f.s1)
        if f.tight:
            ax.plot(*run.xy[k].T, color="#d32f2f", lw=3.0, alpha=0.8, label="too tight")
        else:
            ax.plot(*f.at, "x", color="#d32f2f", ms=9, mew=2, label="over or through something")
    own = run.route.own
    ax.plot(*run.route.points[own].T, "o", color="#222", ms=3.5, label="drawn points")
    for g in run.gaps:
        xy, _h = run.place(g.s0)
        ax.plot(*xy, "s", color="#6a1b9a", ms=7, mfc="none", label="turns on the spot")
    ax.set_title(title, fontsize=8.5)
    ax.set_aspect("equal", adjustable="datalim")
    ax.tick_params(labelsize=6)


def main():
    fig, ax = plt.subplots(6, 4, figsize=(20, 22), gridspec_kw={"width_ratios": (1.2, 1.2, 0.8, 1)})
    seen = {}
    for row, (title, route, how, more, things) in zip(ax, lines()):
        run = C.work_out(route, M, things)
        done = C.mend(route, M, things, how=how, **more)
        one(row[0], run, title + " – before")
        one(row[1], done.run, "after")
        for t in things:
            for a in row[:3]:
                a.plot(*t.points.T, color="#2e7d32", lw=1.5, label="fence")
        # the close-up: where the first bend was too tight, else what is still wrong
        bad = [f for f in run.findings if f.fault]
        still = [f for f in done.run.faults if not f.tight]
        at = np.asarray(still[0].at) if still else done.run.place(done.run.gaps[0].s0)[0] if done.run.gaps else \
            done.run.xy[np.argmin(np.hypot(*(done.run.xy - np.asarray(bad[0].at)).T))]
        one(row[2], done.run, "after, close by: driven line, slot and cables")
        row[2].set_aspect("equal", adjustable="box")
        row[2].set_xlim(at[0] - 11, at[0] + 11)
        row[2].set_ylim(at[1] - 11, at[1] + 11)
        v = done.run.speeds()
        row[3].plot(v.t / 60, v.left, color="#c0392b", lw=1.0, label="left track")
        row[3].plot(v.t / 60, v.right, color="#1565c0", lw=1.0, ls="--", label="right track")
        row[3].set_title("after: track speeds, m/min, over the minutes", fontsize=8.5)
        row[3].tick_params(labelsize=6)
        row[3].set_ylim(-18, 27)
        text = [f.words for f in done.run.faults[:2]] or done.done[:2]
        print(title, "|", len(run.faults), "->", len(done.run.faults), "|", *done.done, *done.left, *[f.words for f in done.run.faults], sep="\n   ")
        row[1].set_xlabel("\n".join(t if len(t) < 100 else t[:t.rfind(" ", 0, 100)] + "\n" + t[t.rfind(" ", 0, 100) + 1:] for t in text), fontsize=6.5)
        for a in row:
            for h, w in zip(*a.get_legend_handles_labels()):
                seen.setdefault(w, h)
    fig.legend(seen.values(), seen.keys(), loc="lower center", ncol=6, fontsize=8)
    fig.suptitle("One machine, five cables, a slot 4 m deep (invented). It looks at shapes. It is no calculation of forces, grip or strength.", fontsize=10)
    fig.tight_layout(rect=(0, 0.03, 1, 0.98))
    fig.savefig(Path(__file__).with_name("sheet.png"), dpi=62)


main()
