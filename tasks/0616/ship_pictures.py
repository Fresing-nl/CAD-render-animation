"""Task 0616: the study's pictures (matplotlib, 2560 px wide, fixed light colours) from ``data.json`` and the prototype.

    ~/venv/bin/python tasks/0616/experiments.py --pictures
"""

from __future__ import annotations

import math
import os

import numpy as np

import ship_cranes as S

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
INK, GREY, LIGHT = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, ORANGE, GREEN, RED, SEA, STEEL = "#2f6db5", "#d07a1f", "#15803d", "#b91c1c", "#bfdbfe", "#9ca3af"
OFF, PAS, ACT = "#b91c1c", "#d07a1f", "#15803d"
DPI = 200


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.edgecolor": GREY, "axes.labelcolor": INK, "text.color": INK,
                         "xtick.color": GREY, "ytick.color": GREY, "figure.facecolor": "white",
                         "axes.facecolor": "white", "savefig.facecolor": "white"})
    return plt


def _save(fig, name):
    os.makedirs(IMG, exist_ok=True)
    fig.savefig(os.path.join(IMG, name), dpi=DPI)
    import matplotlib.pyplot as plt
    plt.close(fig)


# ---------------------------------------------------------------------------------------------------------------------
# 1 · the kinds
# ---------------------------------------------------------------------------------------------------------------------

def _joint(ax, x, y, label=None, dx=0.3, dy=0.3):
    ax.plot(x, y, "o", color=ORANGE, ms=5, mec="white", mew=0.6, zorder=5)
    if label:
        ax.text(x + dx, y + dy, label, fontsize=6.3, color=ORANGE, zorder=6)


def _deck(ax, x0=-3.0, x1=9.0, sea=True, stern=None):
    if sea:
        ax.fill_between([-6, 14], -3.2, -1.2, color=SEA, lw=0)
    xs = [x0, x1] if stern is None else [x0, stern]
    ax.fill_between(xs, -2.2, 0.0, color="#d1d5db", lw=0)
    ax.plot(xs, [0, 0], color=INK, lw=1.2)


def _rope(ax, x, y0, y1, hook=True):
    ax.plot([x, x], [y0, y1], color=INK, lw=0.7)
    if hook:
        ax.plot(x, y1, marker="v", color=INK, ms=4)


def _kind_axes(ax, title, moves, rating):
    ax.set_aspect("equal")
    ax.set_xlim(-4.5, 12.5)
    ax.set_ylim(-3.2, 11.5)
    ax.axis("off")
    ax.set_title(title, fontsize=8.5, fontweight="bold", pad=3)
    ax.text(4.0, -3.9, "moves: " + moves, fontsize=6.6, ha="center", va="top", color=ORANGE)
    ax.text(4.0, -6.2, "rated by: " + rating, fontsize=6.6, ha="center", va="top", color=GREY)


def kinds():
    plt = _plt()
    fig, axs = plt.subplots(2, 5, figsize=(12.8, 7.4))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.14, wspace=0.02, hspace=0.5)
    fig.suptitle("Cranes and lifting frames on a ship's deck – what moves (orange) and how each is rated. "
                 "Sketches, invented shapes.", fontsize=10)
    bw = dict(color=BLUE, lw=4, solid_capstyle="round")

    ax = axs[0, 0]                                   # knuckle boom
    _deck(ax)
    ax.plot([0, 0], [0, 2.5], color=STEEL, lw=7)
    ax.plot([0, 5.5], [2.5, 7.0], **bw)
    ax.plot([5.5, 9.5], [7.0, 4.6], **bw)
    ax.plot([0.6, 2.6], [1.2, 4.6], color=GREY, lw=2)
    ax.plot([4.0, 7.0], [5.8, 6.1], color=GREY, lw=2)
    _rope(ax, 9.5, 4.6, -2.4)
    _joint(ax, 0, 1.2, "slew", -2.6, -0.2)
    _joint(ax, 0, 2.5, "luff", -2.3, 0.3)
    _joint(ax, 5.5, 7.0, "knuckle", -0.6, 0.6)
    _joint(ax, 9.5, 4.6, "hoist", 0.3, 0.2)
    _kind_axes(ax, "Knuckle-boom crane", "slew · luff · knuckle (cylinders) ·\n(telescope) · hoist",
               "radius chart per wave height;\nsubsea duty with AHC")

    ax = axs[0, 1]                                   # stiff boom, ram luffed
    _deck(ax)
    ax.plot([0, 0], [0, 3.0], color=STEEL, lw=7)
    ax.plot([0, 9.0], [3.0, 8.5], **bw)
    ax.plot([0.5, 3.4], [1.2, 5.0], color=GREY, lw=2)
    _rope(ax, 9.0, 8.5, -2.4)
    _joint(ax, 0, 1.5, "slew", -2.6, -0.2)
    _joint(ax, 0, 3.0, "luff (cylinder)", -3.6, 0.5)
    _joint(ax, 9.0, 8.5, "hoist", 0.3, 0.2)
    _kind_axes(ax, "Stiff-boom pedestal crane", "slew · luff by a cylinder · hoist\n(a telescopic boom: + telescope)",
               "radius chart per wave height")

    ax = axs[0, 2]                                   # lattice boom, wire luffed
    _deck(ax)
    ax.plot([0, 0], [0, 3.0], color=STEEL, lw=7)
    for o in (-0.18, 0.18):
        ax.plot([0, 10.0], [3.0 + o, 9.5 + o], color=BLUE, lw=1.4)
    for i in range(10):
        a, b = i / 10, (i + 0.5) / 10
        ax.plot([10 * a, 10 * b], [3.0 - 0.18 + 6.5 * a, 3.0 + 0.18 + 6.5 * b], color=BLUE, lw=0.6)
    ax.plot([0, -1.4], [3.0, 6.4], color=STEEL, lw=3)
    ax.plot([-1.4, 10.0], [6.4, 9.5], color=INK, lw=0.7)
    _rope(ax, 10.0, 9.5, -2.4)
    _joint(ax, 0, 1.5, "slew", -2.6, -0.2)
    _joint(ax, -1.4, 6.4, "luff (wire)", -2.4, 0.5)
    _joint(ax, 10.0, 9.5, "hoist", 0.3, 0.2)
    _kind_axes(ax, "Lattice-boom crane, wire-luffed", "slew · luff by a luffing winch ·\nmain + auxiliary hoist",
               "radius chart per wave height;\nlong reach, heavy lifts")

    ax = axs[0, 3]                                   # mast crane / round a leg
    _deck(ax)
    ax.plot([0.6, 0.6], [0, 10.6], color=STEEL, lw=9)
    ax.plot([0.6, 0.6], [-3.2, 11.3], color="#4b5563", lw=3, ls=(0, (1, 1.2)))
    ax.plot([0.6, 10.5], [2.0, 9.0], **bw)
    ax.plot([0.6, 10.5], [10.6, 9.0], color=INK, lw=0.7)
    _rope(ax, 10.5, 9.0, -2.4)
    _rope(ax, 8.2, 7.4, 1.0)
    _joint(ax, 0.6, 2.0, "slew + luff", 0.6, -1.0)
    _joint(ax, 10.5, 9.0, "main hoist", -3.2, 0.7)
    _joint(ax, 8.2, 7.4, "aux", -1.6, -0.9)
    _kind_axes(ax, "Heavy-lift crane: on a mast\nor round a jack-up leg", "slew · luff (wire) · two hooks",
               "chart per wave height, off-lead and\nside-lead limits, hook speed")

    ax = axs[0, 4]                                   # deck gantry
    _deck(ax, -3.5, 11.5, sea=False)
    for x in (0.0, 8.0):
        ax.plot([x, x], [0.15, 6.5], color=BLUE, lw=4)
        ax.plot([x - 0.8, x + 0.8], [0.15, 0.15], color=INK, lw=3)
    ax.plot([-0.6, 8.6], [6.5, 6.5], **bw)
    ax.add_patch(plt.Rectangle((2.6, 6.0), 1.6, 1.0, fc=STEEL, ec=INK, lw=0.6))
    _rope(ax, 3.4, 6.0, 1.6)
    ax.add_patch(plt.Circle((3.4, 1.0), 0.6, fc="#d1d5db", ec=INK, lw=0.6))
    _joint(ax, 0.0, 0.15, "travel along the deck rails", 0.4, -1.4)
    _joint(ax, 3.4, 6.5, "trolley", -0.6, 0.8)
    _joint(ax, 3.4, 5.0, "hoist", 0.4, -0.3)
    _kind_axes(ax, "Gantry crane on deck rails", "travel · trolley · hoist\n(pipe, hatch-cover, monopile gantries)",
               "one SWL; the sea state the rails,\nbrakes and clamps allow")

    ax = axs[1, 0]                                   # A-frame
    _deck(ax, -3.5, 9.0, stern=5.0)
    ax.plot([4.2, 7.4], [0, 8.2], **bw)
    ax.plot([4.2, 1.0], [0, 8.2], color=BLUE, lw=1.2, ls="--")
    ax.plot([1.2, 5.6], [0.3, 3.6], color=GREY, lw=2.4)
    ax.add_patch(plt.Circle((-1.6, 1.0), 0.9, fc=STEEL, ec=INK, lw=0.6))
    ax.plot([-1.6, 7.4], [1.9, 8.2], color=INK, lw=0.7)
    _rope(ax, 7.4, 8.2, -2.7)
    _joint(ax, 4.2, 0, "tilt (2 cylinders)", -3.3, -1.3)
    _joint(ax, 7.4, 8.2, "sheave", 0.3, 0.3)
    _joint(ax, -1.6, 1.0, "winch on deck", -2.4, 1.2)
    _kind_axes(ax, "A-frame (stern or side)", "tilt in / out by cylinders ·\nhoist by a winch on deck – no slew",
               "SWL static and moving, per tilt;\nline pull at the sheave")

    ax = axs[1, 1]                                   # davit
    _deck(ax, -3.5, 9.0, stern=4.5)
    ax.plot([3.4, 3.4, 7.0], [0, 5.0, 6.4], **bw)
    ax.plot([2.2, 3.4], [0.2, 3.2], color=GREY, lw=2)
    _rope(ax, 7.0, 6.4, 1.6, hook=False)
    ax.add_patch(plt.Polygon([[5.4, 1.6], [8.8, 1.6], [8.3, 0.5], [5.9, 0.5]], fc=ORANGE, ec=INK, lw=0.6, alpha=0.5))
    _joint(ax, 3.4, 0, "pivot or slew", -3.3, -1.3)
    _joint(ax, 7.0, 6.4, "fall winch", 0.3, 0.3)
    _kind_axes(ax, "Davit (boat, rescue boat, ROV)", "swing out (pivot or slew) · hoist",
               "one SWL; boats: lifesaving rules\n(list 20°, trim 10°) – named only")

    ax = axs[1, 2]                                   # LARS
    _deck(ax, -3.5, 9.0, stern=5.0)
    ax.plot([4.2, 7.6], [0, 7.6], **bw)
    ax.plot([1.2, 5.7], [0.3, 3.4], color=GREY, lw=2.4)
    ax.add_patch(plt.Rectangle((7.1, 5.6), 1.0, 1.6, fc=STEEL, ec=INK, lw=0.6))
    ax.add_patch(plt.Rectangle((6.7, 3.6), 1.8, 2.0, fc="#fde68a", ec=INK, lw=0.6))
    ax.add_patch(plt.Circle((-1.6, 1.0), 0.9, fc=STEEL, ec=INK, lw=0.6))
    ax.plot([-1.6, 7.6], [1.9, 7.6], color=INK, lw=0.7)
    _joint(ax, 4.2, 0, "tilt", -1.6, -1.3)
    _joint(ax, 7.6, 7.3, "docking head: latch, turn, damp", -3.6, 1.2)
    _joint(ax, -1.6, 1.0, "umbilical winch", -2.6, 1.2)
    ax.text(7.6, 4.5, "ROV", fontsize=6.3, ha="center")
    _kind_axes(ax, "Launch and recovery system", "tilt · snubber / docking head ·\numbilical winch (often with AHC)",
               "SWL at the docking head per\nsea state; line pull")

    ax = axs[1, 3]                                   # moonpool tower
    ax.fill_between([-6, 14], -3.2, -1.2, color=SEA, lw=0)
    for a, b in ((-3.5, 2.4), (5.6, 11.5)):
        ax.fill_between([a, b], -2.2, 0.0, color="#d1d5db", lw=0)
        ax.plot([a, b], [0, 0], color=INK, lw=1.2)
    for x in (2.4, 5.6):
        ax.plot([x, x], [-3.2, 9.5], color=BLUE, lw=3)
    ax.plot([2.0, 6.0], [9.5, 9.5], **bw)
    ax.add_patch(plt.Rectangle((2.7, 3.2), 2.6, 0.5, fc=STEEL, ec=INK, lw=0.6))
    ax.add_patch(plt.Rectangle((3.1, 1.0), 1.8, 2.2, fc="#fde68a", ec=INK, lw=0.6))
    _rope(ax, 4.0, 9.5, 3.7, hook=False)
    ax.add_patch(plt.Rectangle((7.4, 0.1), 2.2, 1.6, fc="#fde68a", ec=INK, lw=0.6, alpha=0.6))
    _joint(ax, 4.0, 9.5, "main hoist (AHC)", 0.5, 0.5)
    _joint(ax, 2.4, 3.45, "cursor on rails", -4.4, 0.6)
    _joint(ax, 8.5, 0.1, "skid pallets", -0.6, 2.0)
    _kind_axes(ax, "Moonpool / module-handling tower", "hoist · a cursor guiding the load\nthrough the hull · skidding",
               "SWL of the hoist and of the cursor")

    ax = axs[1, 4]                                   # what the app has today
    ax.axis("off")
    ax.set_title("In the app today", fontsize=8.5, fontweight="bold", pad=3)
    rows = [("Knuckle-boom", "library KB-20 … 200 (truck cranes)\n+ a kind in Set up a crane", GREEN),
            ("Stiff boom", "Set up a crane > Other\n(slew, luff, hoist)", GREEN),
            ("Lattice boom", "crawler kind's joints fit;\nno pedestal, no Hs chart", ORANGE),
            ("Mast / leg crane", "planned as HV-800 … 3000 (L9)", ORANGE),
            ("Gantry on rails", "the overhead crane of L8", ORANGE),
            ("A-frame", "joints + cylinders + a cable:\nyes as motion, no as a crane", RED),
            ("Davit, LARS, tower", "motion only", RED),
            ("Riding a vessel", "the model rides (0085);\nthe crane's checks do not know", RED),
            ("AHC, off-lead, Hs", "the chart format takes Hs;\nnothing else yet", RED)]
    for i, (a, b, col) in enumerate(rows):
        y = 0.99 - i * 0.158
        ax.plot(0.035, y - 0.028, "o", color=col, ms=6, transform=ax.transAxes, clip_on=False)
        ax.text(0.08, y, a, fontsize=7.2, fontweight="bold", transform=ax.transAxes, va="top")
        ax.text(0.08, y - 0.052, b, fontsize=6.4, color=GREY, transform=ax.transAxes, va="top")
    _save(fig, "kinds.png")


# ---------------------------------------------------------------------------------------------------------------------
# 2 · heave compensation over a minute
# ---------------------------------------------------------------------------------------------------------------------

def series(sea="ROUGH", strength=1.0, seconds=600.0):
    import experiments as E
    c = E.crane_over_the_side()
    t = np.arange(0.0, seconds, E.DT)
    z = S.Ship(state=sea, strength=strength).world(tuple(c.head()), t)[:, 2]
    m = E.modes(z)
    return t, m["_series"], m


def compensation(d):
    plt = _plt()
    import experiments as E
    fig, axs = plt.subplots(3, 2, figsize=(12.8, 7.6), sharex="col",
                            gridspec_kw={"height_ratios": [2.2, 1.2, 1.2]})
    fig.subplots_adjust(left=0.055, right=0.985, top=0.9, bottom=0.07, hspace=0.12, wspace=0.13)
    fig.suptitle("Heave compensation on the deck crane (invented vessel CV-95, the app's vessel motion, boom head 11 m "
                 f"outside the side, {d['compensation']['load'] / 1000:.0f} t on the hook) – prototype", fontsize=10)
    for col, (name, st, k) in enumerate((("Rough", "ROUGH", 1.0), ("Rough × 1.5 – past the winch's limits", "ROUGH", 1.5))):
        t, s, m = series(st, k)
        lo, hi = (280.0, 350.0)
        w = (t >= lo) & (t <= hi)
        ax = axs[0, col]
        ax.plot(t[w], s["tip"][w], color=OFF, lw=1.3, label=f"Off – the hook goes with the boom head: ±{m['off']['hook']:.2f} m")
        ax.plot(t[w], s["passive"][w], color=PAS, lw=1.3,
                label=f"Passive (gas spring, {E.PASSIVE_T:.0f} s, stroke {E.PASSIVE_STROKE:.0f} m): ±{m['passive']['hook']:.2f} m"
                      + (" – ON ITS END STOPS" if m["passive"]["at_end"] > 0 else ""))
        ax.plot(t[w], s["active"][w], color=ACT, lw=1.5,
                label=f"Active (AHC): ±{m['active']['hook']:.2f} m at worst, {m['active']['taken_out'] * 100:.0f} % taken out")
        ax.axhline(0, color=LIGHT, lw=0.8)
        ax.set_title(name, fontsize=9)
        ax.set_ylabel("hook height, m")
        ax.legend(fontsize=7, loc="upper left", frameon=False)
        ax.set_ylim(-5.6, 7.2)
        ax = axs[1, col]
        ax.plot(t[w], s["speed"][w], color=BLUE, lw=1.2)
        for sgn in (1, -1):
            ax.axhline(sgn * E.LINE_SPEED, color=RED, lw=0.9, ls="--")
        ax.text(lo + 0.5, E.LINE_SPEED + 0.12, f"the winch's limit {E.LINE_SPEED:.1f} m/s", fontsize=7, color=RED)
        ax.set_ylabel("rope speed, m/s")
        ax.set_ylim(-2.9, 2.9)
        ax = axs[2, col]
        ax.plot(t[w], s["line"][w], color=BLUE, lw=1.2)
        ax.set_ylabel("rope paid out, m")
        ax.set_xlabel("time, s")
        ax.text(0.01, 0.06, f"{m['active']['line_per_hour']:.0f} m of rope over the drum an hour, "
                            f"{m['active']['reversals_per_hour']:.0f} reversals an hour", fontsize=7, color=GREY,
                transform=ax.transAxes)
    _save(fig, "compensation.png")


# ---------------------------------------------------------------------------------------------------------------------
# 3 · what decides it: winch speed, falls, reaction time, the passive unit's period
# ---------------------------------------------------------------------------------------------------------------------

def limits(d):
    plt = _plt()
    c = d["compensation"]
    fig, axs = plt.subplots(1, 4, figsize=(12.8, 3.5))
    fig.subplots_adjust(left=0.05, right=0.99, top=0.82, bottom=0.2, wspace=0.3)
    fig.suptitle("What decides how much is taken out (Rough: the boom head moves ±2.17 m, asks 1.5 m/s) – prototype",
                 fontsize=10)

    def bars(ax, xs, vals, title, xlabel, col):
        ax.bar(range(len(xs)), [max(0.0, v * 100) for v in vals], color=col, width=0.62)
        for i, v in enumerate(vals):
            ax.text(i, max(0.0, v * 100) + 2, f"{v * 100:.0f} %" if v > 0 else "worse\nthan off", ha="center", fontsize=7)
        ax.set_xticks(range(len(xs)))
        ax.set_xticklabels(xs)
        ax.set_ylim(0, 115)
        ax.set_title(title, fontsize=8.5)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("taken out")
    bars(axs[0], [f"{r['line_speed']:g}" for r in c["speeds"]], [r["taken_out"] for r in c["speeds"]],
         "Active: the winch's speed", "rope speed limit, m/s", ACT)
    bars(axs[1], list(c["falls"]), [c["falls"][k]["taken_out"] for k in c["falls"]],
         "Active: falls (same winch, 2 m/s)", "falls of rope to the hook", ACT)
    bars(axs[2], [f"{r['delay']:g}" for r in c["delays"]], [r["taken_out"] for r in c["delays"]],
         "Active: reaction time", "sensor + control + drive, s", ACT)
    bars(axs[3], [f"{r['period']:g}" for r in c["periods"]], [r["taken_out"] for r in c["periods"]],
         "Passive: the gas spring's own period", "natural period, s (free stroke)", PAS)
    _save(fig, "limits.png")


# ---------------------------------------------------------------------------------------------------------------------
# 4 · off-lead, side-lead, the swing
# ---------------------------------------------------------------------------------------------------------------------

def leads(d):
    plt = _plt()
    L = d["leads"]
    fig, axs = plt.subplots(1, 3, figsize=(12.8, 3.9), gridspec_kw={"width_ratios": [1.1, 1.25, 1.0]})
    fig.subplots_adjust(left=0.03, right=0.985, top=0.84, bottom=0.17, wspace=0.2)
    fig.suptitle("The rope in the crane's own frame: a ship that rolls makes a plumb rope lean – prototype", fontsize=10)
    ax = axs[0]
    ax.set_aspect("equal")
    ax.axis("off")
    a = math.radians(8.0)
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    hull = np.array([[-5, -2.0], [5, -2.0], [5, 1.0], [-5, 1.0]]) @ R.T
    ax.fill_between([-9, 13], -4.2, -0.9, color=SEA, lw=0)
    ax.add_patch(plt.Polygon(hull, fc="#d1d5db", ec=INK, lw=1))
    ped, foot, head = (np.array(p) @ R.T for p in ([3.5, 1.0], [3.5, 3.0], [10.5, 7.5]))
    ax.plot([ped[0], foot[0]], [ped[1], foot[1]], color=STEEL, lw=6)
    ax.plot([foot[0], head[0]], [foot[1], head[1]], color=BLUE, lw=4)
    ax.plot([head[0], head[0]], [head[1], -3.2], color=INK, lw=1)
    ax.plot(head[0], -3.2, "s", color=INK, ms=7)
    own = np.array([0.0, -6.0]) @ R.T
    ax.plot([head[0], head[0] + own[0]], [head[1], head[1] + own[1]], color=ORANGE, lw=1, ls="--")
    ax.text(head[0] + own[0] + 0.4, head[1] + own[1] + 2.2, "the crane's own\n“straight down”", fontsize=6.8, color=ORANGE)
    ax.text(head[0] - 0.4, -1.6, "the rope hangs plumb:\nfor the crane it leans\noutwards = off-lead", fontsize=6.8, ha="right",
            va="top")
    ax.text(-4.5, 3.6, "seen from astern,\nroll drawn at 8°", fontsize=6.8, color=GREY)
    ax.set_xlim(-9, 16)
    ax.set_ylim(-4.2, 10)
    ax = axs[1]
    names = ["over the starboard side", "over the quarter", "over the stern"]
    seas = ["Calm", "Rough", "Rough × 1.5"]
    x = np.arange(len(names))
    for i, sea in enumerate(seas):
        rows = {r["boom"]: r for r in L["rows"] if r["sea"] == sea}
        off = [rows[n]["off_lead"] for n in names]
        side = [rows[n]["side_lead"] for n in names]
        ax.bar(x + (i - 1) * 0.27 - 0.065, off, width=0.13, color=BLUE, alpha=0.45 + 0.25 * i)
        ax.bar(x + (i - 1) * 0.27 + 0.065, side, width=0.13, color=ORANGE, alpha=0.45 + 0.25 * i)
        for j in range(3):
            ax.text(x[j] + (i - 1) * 0.27, max(off[j], side[j]) + 0.15, sea.replace("Rough × 1.5", "R × 1.5"), fontsize=6,
                    ha="center", color=GREY)
    ax.set_xticks(x)
    ax.set_xticklabels(["boom " + n.replace("starboard ", "") for n in names], fontsize=7.5)
    ax.set_ylabel("largest lean, degrees")
    ax.set_title("Off-lead (blue) and side-lead (orange) from roll and pitch alone", fontsize=8.5)
    ax.set_ylim(0, 7.5)
    ax = axs[2]
    sw = L["swing"]
    ax.bar(range(len(sw)), [min(r["angle"], 32) for r in sw], color=[RED if r["angle"] > 15 else BLUE for r in sw],
           width=0.6)
    for i, r in enumerate(sw):
        ax.text(i, min(r["angle"], 32) + 0.6, f"{r['angle']:.0f}°" if r["angle"] < 15 else "in step:\nruns away", ha="center",
                fontsize=6.8)
    ax.set_xticks(range(len(sw)))
    ax.set_xticklabels([f"{r['rope']:g} m\n{r['period']:.1f} s" for r in sw], fontsize=7)
    ax.set_xlabel("rope in air and its swing period (the ship: roll 11 s, heave 8 s)")
    ax.set_ylabel("swing, degrees (linear estimate)")
    ax.set_title("The swing on top of it, in air, Rough", fontsize=8.5)
    ax.set_ylim(0, 40)
    _save(fig, "leads.png")


# ---------------------------------------------------------------------------------------------------------------------
# 5 · the A-frame
# ---------------------------------------------------------------------------------------------------------------------

def a_frame(d):
    plt = _plt()
    af = S.AFrame()
    A = d["a_frame"]
    fig, axs = plt.subplots(1, 2, figsize=(12.8, 4.6), gridspec_kw={"width_ratios": [1.5, 1.0]})
    fig.subplots_adjust(left=0.03, right=0.985, top=0.88, bottom=0.12, wspace=0.12)
    fig.suptitle("The invented stern A-frame AF-25: tilt by two cylinders, a sheave at the top, its winch on deck – "
                 "prototype", fontsize=10)
    ax = axs[0]
    ax.set_aspect("equal")
    ax.fill_between([24, 58], -4, 0, color=SEA, lw=0)
    ax.add_patch(plt.Polygon([[24, -2.5], [47.5, -2.5], [47.5, 5], [24, 5]], fc="#d1d5db", ec=INK, lw=1))
    H, B, W = np.array(af.hinge), np.array(af.cyl_base), np.array(af.winch)
    ax.add_patch(plt.Circle((W[0], W[1] - 0.2), 1.0, fc=STEEL, ec=INK, lw=0.6))
    for tilt, col, lw in ((-20.0, "#93c5fd", 2.5), (0.0, "#60a5fa", 2.5), (30.0, BLUE, 4.5)):
        s_, p_ = af.sheave(tilt), af.rod_pin(tilt)
        ax.plot([H[0], s_[0]], [H[1], s_[1]], color=col, lw=lw, solid_capstyle="round")
        ax.plot([B[0], p_[0]], [B[1], p_[1]], color=GREY, lw=1.6 if tilt != 30.0 else 2.6)
        ax.plot([W[0], s_[0]], [W[1] + 0.8, s_[1]], color=INK, lw=0.5 if tilt != 30.0 else 0.9)
        ax.plot([s_[0], s_[0]], [s_[1], -3.4 if s_[0] > 47.5 else 6.2], color=INK, lw=0.5 if tilt != 30.0 else 0.9)
        ax.text(s_[0], s_[1] + 0.5, f"{tilt:+.0f}°", fontsize=7.5, ha="center", color=INK)
    ax.plot(*H, "o", color=ORANGE, ms=6)
    ax.plot(*B, "o", color=ORANGE, ms=4)
    ax.text(H[0] + 0.4, H[1] - 1.3, "hinge", fontsize=7, color=ORANGE)
    ax.text(B[0] - 0.3, B[1] - 1.3, "cylinders", fontsize=7, color=ORANGE, ha="right")
    ax.text(W[0], W[1] + 1.6, "winch", fontsize=7, ha="center")
    ax.text(51.9, -3.2, "the rope hangs 4.0 m\nbehind the stern", fontsize=7)
    ax.set_xlim(24, 58)
    ax.set_ylim(-4, 17.5)
    ax.set_xlabel("m from midship (stern to the right)")
    ax.set_ylabel("m above the water")
    ax = axs[1]
    rows = A["rows"]
    tl = [r["tilt"] for r in rows]
    ax.plot(tl, [r["moved_by_rams_t"] for r in rows], color=BLUE, lw=2, marker="o", ms=3,
            label="what the cylinders can move, t (never above the 25 t on paper)")
    ax.plot(tl, [r["force_per_10t_kN"] / 10 for r in rows], color=GREY, lw=1.4, marker="o", ms=3,
            label="force in each cylinder per 10 t, ×10 kN (below 0 = pulling)")
    ax.plot(tl, [r["hook_rise"] for r in rows], color=ORANGE, lw=1.4, marker="o", ms=3,
            label="the hook rises by, m, when the frame tilts and the winch stands still")
    ax.plot(tl, [r["outreach"] for r in rows], color=GREEN, lw=1.4, marker="o", ms=3, label="rope behind the stern, m")
    ax.axhline(0, color=LIGHT, lw=0.8)
    ax.set_xlabel("tilt, degrees (− over the deck, + over the stern)")
    ax.legend(fontsize=6.8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.0))
    ax.set_ylim(-8, 40)
    _save(fig, "a_frame.png")


# ---------------------------------------------------------------------------------------------------------------------
# 6 · two cranes on one load
# ---------------------------------------------------------------------------------------------------------------------

def two_cranes(d):
    plt = _plt()
    tc = d["two_cranes"]
    fig, axs = plt.subplots(2, 3, figsize=(12.8, 5.2), sharex=True)
    fig.subplots_adjust(left=0.055, right=0.985, top=0.86, bottom=0.1, wspace=0.2, hspace=0.12)
    fig.suptitle(f"One {tc['load_t']:.0f} t spool on two hooks {tc['lugs']:.0f} m apart, Rough sea – the share of hook 1 and "
                 "the load's tilt (prototype, slow statics: no swing, no snatch)", fontsize=10)
    names = (("along", "Two cranes of the ship, along the side"), ("across", "Two cranes of the ship, across the stern"),
             ("ship_and_quay", "One crane on the ship, one on the quay"))
    for i, (key, title) in enumerate(names):
        s, c = tc["series"][key], tc["cases"][key]
        ax = axs[0, i]
        ax.plot(s["t"], s["a"], color=BLUE, lw=1.1)
        ax.axhline(tc["load_t"] / 2, color=LIGHT, lw=0.8)
        ax.set_ylim(5.8, 6.2)
        ax.set_title(title, fontsize=8.8)
        ax.text(0.02, 0.9, f"share {c['share_a'][0]:.2f} … {c['share_a'][1]:.2f} t (± {c['share_swing_pct']:.1f} % of the load)",
                transform=ax.transAxes, fontsize=7.2)
        if i == 0:
            ax.set_ylabel("hook 1's share, t")
        ax = axs[1, i]
        ax.plot(s["t"], s["tilt"], color=ORANGE, lw=1.1)
        ax.axhline(0, color=LIGHT, lw=0.8)
        ax.set_ylim(-10, 10)
        ax.text(0.02, 0.88, f"tilt up to {c['tilt']:.1f}° · ropes up to {c['rope_angle']:.1f}° off plumb · hooks "
                            f"{c['hooks_apart'][0]:.2f} … {c['hooks_apart'][1]:.2f} m apart", transform=ax.transAxes,
                fontsize=7.2)
        ax.set_xlabel("time, s")
        if i == 0:
            ax.set_ylabel("the load's tilt, degrees")
    _save(fig, "two_cranes.png")


# ---------------------------------------------------------------------------------------------------------------------
# 7 · the deck from above: where each crane may slew
# ---------------------------------------------------------------------------------------------------------------------

def deck_plan(d):
    plt = _plt()
    from matplotlib.patches import Wedge, Polygon, Rectangle, Circle
    fig, ax = plt.subplots(figsize=(12.8, 5.0))
    fig.subplots_adjust(left=0.03, right=0.99, top=0.88, bottom=0.04)
    fig.suptitle("Several cranes on one ship: each with its own place, slew range and the sectors it may not slew over\n"
                 "(invented vessel CV-95 from above, bow to the left) – a mock-up of what the plan would draw", fontsize=10)
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((-70, -30), 150, 60, fc=SEA, ec="none"))
    hull = [(-47.5, 0), (-40, -8), (-30, -11), (47.5, -11), (47.5, 11), (-30, 11), (-40, 8)]
    ax.add_patch(Polygon(hull, fc="#e5e7eb", ec=INK, lw=1.2))
    ax.add_patch(Rectangle((-36, -8), 16, 16, fc="#cbd5e1", ec=INK, lw=0.8))
    ax.text(-28, 0, "accommodation\n+ bridge", ha="center", va="center", fontsize=7.5)
    ax.add_patch(Circle((-42.5, 0), 5.5, fc="#fef3c7", ec=INK, lw=0.8))
    ax.text(-42.5, 0, "H", ha="center", va="center", fontsize=12, fontweight="bold")
    cranes = (("Crane 1 · KB-200", (11.0, 8.0), 16.0, (-150.0, 200.0), [(150.0, 200.0, "bridge")], BLUE),
              ("Crane 2 · KB-200", (25.0, 8.0), 16.0, (-200.0, 160.0), [], ORANGE),
              ("Crane 3 · provision crane", (-14.0, -8.5), 9.0, (215.0, 420.0), [(150.0, 215.0, "bridge")], GREEN))
    for name, (x, y), reach, (a0, a1), nogo, col in cranes:
        ax.add_patch(Wedge((x, y), reach, a0, a1, fc=col, alpha=0.13, ec=col, lw=0.8))
        for b0, b1, what in nogo:
            ax.add_patch(Wedge((x, y), reach, b0, b1, fc="none", ec=RED, lw=0.9, hatch="////"))
        ax.add_patch(Circle((x, y), 1.1, fc=col, ec=INK, lw=0.6))
        if y > 0:
            ax.text(x, y - 2.6, name, fontsize=7.2, ha="center", color=col, fontweight="bold")
        else:
            ax.text(x + 2.0, y + 1.6, name, fontsize=7.2, ha="left", color=col, fontweight="bold")
    ax.plot([11, 11], [8, 22], color=BLUE, lw=3)
    ax.plot([25, 25], [8, 22], color=ORANGE, lw=3)
    ax.add_patch(Rectangle((10.0, 21.6), 16, 0.8, fc="#fde68a", ec=INK, lw=0.6))
    ax.text(18, 24.2, "one 12 t spool on both hooks: a multi-crane lift (0573) – both cranes ride the same ship",
            fontsize=7.2, ha="center")
    ax.add_patch(Rectangle((45.6, -5.5), 1.2, 11, fc=BLUE, ec=INK, lw=0.6))
    ax.add_patch(Rectangle((45.6, -5.5), 6.0, 11, fc="none", ec=BLUE, lw=0.8, ls="--"))
    ax.text(52.5, 0, "A-frame AF-25\ntilts −20° … +45°:\nno slew", fontsize=7.2, va="center", color=BLUE)
    ax.add_patch(Circle((30, -5.5), 1.6, fc=STEEL, ec=INK, lw=0.6))
    ax.plot([31.6, 46.2], [-5.5, 0], color=INK, lw=0.6)
    ax.text(30, -8.4, "its winch", fontsize=7, ha="center")
    ax.add_patch(Wedge((60, -22), 3.2, 0, 360, fc="none", ec=RED, lw=0.9, hatch="////"))
    ax.text(64.5, -22, "may not slew over", fontsize=7.2, va="center")
    ax.text(-66, -27, "Overlap of crane 1 and crane 2: only one at a time, or one planned lift with both (their distance "
                      "is a check row).", fontsize=7.2, color=GREY)
    ax.set_xlim(-70, 80)
    ax.set_ylim(-30, 30)
    ax.axis("off")
    _save(fig, "deck_plan.png")


def make(d):
    kinds()
    compensation(d)
    limits(d)
    leads(d)
    a_frame(d)
    two_cranes(d)
    deck_plan(d)
    print("pictures written to", IMG)
