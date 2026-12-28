"""The pictures of task 0895a's report, drawn from the plans themselves, with the time each took to work out.

    ~/venv/bin/python tasks/0895/make_drawings.py [truck] [park] [garage] [ship]
"""

import math
import sys
import time
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                                                    # noqa: E402
from matplotlib.patches import Polygon                                                             # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parents[1] / "tests")]
import park_sites as S                                                                             # noqa: E402
from fresing_render.core import park_plan as K, park_slots as P, park_ways as W                    # noqa: E402

COLOURS = ("#c0392b", "#2471a3", "#b7950b", "#1e8449", "#7d3c98", "#34495e", "#ca6f1e", "#117a65")


def body(v, pose):
    """A vehicle's outline from above, its nose a little narrower."""
    a, b, w = v.model.ends[0], v.model.ends[1], v.width / 2
    q = np.array([(-b, -w), (a - 0.6, -w), (a, -0.7 * w), (a, 0.7 * w), (a - 0.6, w), (-b, w)])
    c, s = math.cos(pose[3]), math.sin(pose[3])
    return np.column_stack([pose[0] + c * q[:, 0] - s * q[:, 1], pose[1] + s * q[:, 0] + c * q[:, 1]])


def above(ax, plan, ways=True, start=True, states=None, names=()):
    site = plan.site
    st = states or plan.states
    for f in site.floors:
        ax.add_patch(Polygon(f.outline, fc="#eceae4", ec="none", zorder=0))
    for ln in site.lanes:
        p = site.points(ln, st)
        ax.plot(p[:, 0], p[:, 1], color="#ffffff" if ln.open else "#d5d8dc", lw=3 if ln.open else 1, zorder=1, solid_capstyle="butt")
    for q in site.slots:
        x, y, _z, h, _s = site.place(q, st)
        ax.add_patch(Polygon(W.rect((x, y, h), -q.length / 2, q.length / 2, q.width / 2), fc="none", ec="#a6acaf", lw=0.6, zorder=2))
    for b in site.blocks:
        f = site.transform(b.on, st)
        o = [(*p, 0) for p in b.outline]
        o = np.asarray(f(o) if f else o)[:, :2]
        if b.z1 - b.z0 > 0.1 or "kerb" in b.id or "island" in b.id:
            ax.add_patch(Polygon(o, fc="#7b7d7d", ec="#424949", lw=0.5, zorder=3))
    order = plan.order
    for k, s in enumerate([s for s in plan.steps if s.kind == "drive"]):
        c = COLOURS[k % len(COLOURS)]
        v = plan.vehicles[s.who]
        if ways:
            for a, b in K._stretches(s.way.rows):
                r = s.way.rows[a:b]
                ax.plot(r[:, 0] + v.middle * np.cos(r[:, 2]), r[:, 1] + v.middle * np.sin(r[:, 2]), color=c, lw=0.9, ls="-" if r[0, 5] > 0 else "--", zorder=6)
        if start:
            r = s.way.rows[0]
            ax.add_patch(Polygon(body(v, (r[0], r[1], 0, r[2])), fc="none", ec=c, lw=0.7, zorder=4))
    for n in plan.standing:
        p = plan.pose(n)
        c = COLOURS[order.index(n) % len(COLOURS)] if n in order else "#566573"
        ax.add_patch(Polygon(body(plan.vehicles[n], p), fc=c, ec="black", lw=0.4, alpha=0.8, zorder=5))
        if n in order and n in names:
            m = plan.vehicles[n].middle
            ax.text(p[0] + m * math.cos(p[3]), p[1] + m * math.sin(p[3]), str(order.index(n) + 1), color="white", ha="center", va="center", fontsize=7, zorder=7)
    ax.set_aspect("equal")
    ax.axis("off")


def side(ax, site, cars, states, title, ground=True, ramps=(), only=None):
    """From the right side: x across, height up. ``cars`` = [(vehicle, pose, colour)]."""
    for b in site.blocks:
        if only and not only(b):
            continue
        f = site.transform(b.on, states)
        o = np.asarray(b.outline)
        x0, x1 = o[:, 0].min(), o[:, 0].max()
        q = [(x0, 0, b.z0), (x1, 0, b.z0), (x1, 0, b.z1), (x0, 0, b.z1)]
        q = np.asarray(f(q) if f else q)
        ax.add_patch(Polygon(q[:, [0, 2]], fc="#99a3a4" if "post" in b.id else "#616a6b", ec="none", zorder=2 if "post" in b.id else 3))
    for i in ramps:
        p = site.points(site.lane(i), states)
        ax.plot(p[:, 0], p[:, 2], color="#616a6b", lw=2, zorder=3)
    for v, p, c in cars:
        a, b = v.model.ends
        x = np.linspace(-b, a, 60)
        lo, hi = v.under(x), v.over(x)
        ch, sh, d = math.cos(p[4]), math.sin(p[4]), math.cos(p[3])
        xx, zz = np.r_[x, x[::-1]], np.r_[lo, hi[::-1]]
        ax.add_patch(Polygon(np.column_stack([p[0] + d * (xx * ch - zz * sh), p[2] + xx * sh + zz * ch]), fc=c, ec="black", lw=0.5, alpha=0.9, zorder=5))
        f, r, rad = v.axles
        for w in (f, r):
            ax.add_patch(plt.Circle((p[0] + d * (w * ch - rad * sh), p[2] + w * sh + rad * ch), rad, fc="#1c2833", zorder=6))
    if ground:
        ax.axhline(0, color="#424949", lw=1, zorder=1)
    ax.set_title(title, fontsize=9, loc="left")
    ax.set_aspect("equal")
    ax.axis("off")


def done(fig, name):
    fig.savefig(HERE / f"{name}.jpg", dpi=130, bbox_inches="tight", pil_kwargs={"quality": 85})
    print("  ", HERE / f"{name}.jpg")


def timed(site, cars, wishes=None):
    t = time.perf_counter()
    p = K.load(site, cars, wishes)
    dt = time.perf_counter() - t
    print(f"{site.name or 'site'}: {len(p.standing)} of {len(cars)} in {dt:.2f} s; film {p.seconds:.0f} s; {p.refused or ''} {p.notes or ''}")
    return p, dt


def truck():
    p, dt = timed(S.truck_yard(), S.eight_cars())
    site, order = p.site, p.order
    colour = {n: COLOURS[order.index(n)] for n in order}
    fig, ax = plt.subplots(5, 1, figsize=(12, 13), gridspec_kw={"height_ratios": [3.4, 2, 2, 2, 2]})
    above(ax[0], p, names=order)
    ax[0].set_xlim(-62, 3)
    ax[0].set_ylim(-9, 9)
    ax[0].set_title(f"Eight cars onto a truck and trailer: from above, numbered in the order found (worked out in {dt:.1f} s, film {p.seconds:.0f} s)", fontsize=9, loc="left")
    states, stand = site.states(), {}
    shots, n = [], 0
    for s in p.steps:
        if s.kind == "deck":
            states = {**states, s.who: s.to}
            continue
        n += 1
        if n in (1, 4, 7):
            r = s.way.rows
            up = np.nonzero(r[:, 8] > 0.5)[0]
            k = up[int(len(up) * (0.42 if n == 1 else 0.40 if n == 4 else 0.30))]
            shots.append((n, dict(states), dict(stand), s.who, (r[k, 0], r[k, 1], r[k, 6], r[k, 2], r[k, 7])))
        stand[s.who] = p.standing[s.who]
    for a, (n, st, full, who, pose) in zip(ax[1:4], shots):
        cars = [(p.vehicles[m], site.stand(i, p.vehicles[m], e == "backwards", st), colour[m]) for m, (i, e) in full.items()]
        side(a, site, [*cars, (p.vehicles[who], pose, colour[who])], st, f"From the side: number {n} drives up; decks: " + ", ".join(f"{k} {v}" for k, v in st.items()),
             ramps=("ramps",) if st["ramps"] == "out" else ())
    side(ax[4], site, [(p.vehicles[m], p.pose(m), colour[m]) for m in p.standing], p.states, "On the road: every deck back; the dashed line is 4.00 m")
    ax[4].plot([-20, 3], [4, 4], color="#c0392b", lw=1, ls="--")
    for a in ax[1:]:
        a.set_xlim(-31, 3)
        a.set_ylim(-0.2, 4.4)
    done(fig, "truck")


def park():
    p, dt = timed(S.car_park(), S.forty_cars())
    q, dq = timed(S.car_park(), S.forty_cars(), {v.name: K.Wish(enter="backwards") for v in S.forty_cars() if v.name != "Car 40" and int(v.name[4:]) < 35})
    fig, ax = plt.subplots(1, 2, figsize=(14, 9))
    for a, r, d, t in ((ax[0], p, dt, "forwards or backwards, whichever is less work"), (ax[1], q, dq, "the bays at 90° and 60° backwards, as set by the user")):
        above(a, r, start=False)
        a.set_xlim(-10, 44)
        a.set_ylim(-10, 48)
        a.set_title(f"40 bays, {t}\n(worked out in {d:.1f} s; dashed = driven backwards)", fontsize=9, loc="left")
    done(fig, "park")


def garage():
    site = S.garage()
    van = P.vehicle("Van", "car", "Van", at=(-9, -5.5, 0))
    fig, ax = plt.subplots(1, 3, figsize=(14, 6))
    for a, w, t in ((ax[0], K.Wish(), "as it finds best"), (ax[1], K.Wish(enter="backwards"), "backwards"),
                    (ax[2], K.Wish(enter="backwards", via=((6.0, -4.0),)), "backwards, through a point dragged by the user")):
        p, dt = timed(site, [van], {"Van": w})
        above(a, p)
        for s in p.steps:
            for r in s.way.rows[::12]:
                a.add_patch(Polygon(body(van, (r[0], r[1], 0, r[2])), fc="none", ec=COLOURS[1] if r[5] > 0 else COLOURS[0], lw=0.35, zorder=4))
        for x, y in w.via:
            a.plot(x, y, "o", color="#c0392b", ms=6, zorder=9)
        n = sum(s.way.changes for s in p.steps)
        a.set_xlim(-15, 15)
        a.set_ylim(-9.5, 7.5)
        a.set_title(f"A van into a garage, {t}\n({dt:.2f} s; {n} change{'' if n == 1 else 's'} of gear; blue forwards, red backwards)", fontsize=9, loc="left")
    done(fig, "garage")


def ship():
    p, dt = timed(S.ship(), S.two_hundred())
    fig, ax = plt.subplots(3, 1, figsize=(14, 8), gridspec_kw={"height_ratios": [3, 3, 1.4]})
    above(ax[0], p, start=False)
    ax[0].set_xlim(-60, 142)
    ax[0].set_ylim(-14, 14)
    ax[0].set_title(f"A ship's deck with {len(p.standing)} cars in eight lanes, over the stern ramp (worked out in {dt:.0f} s)", fontsize=9, loc="left")
    half = K.load(S.ship(), S.two_hundred()[:90])
    above(ax[1], half, start=False)
    for v in S.two_hundred()[90:]:
        g = K._ground_pose(v)
        ax[1].add_patch(Polygon(body(v, (g[0], g[1], 0, g[3])), fc="#aab7b8", ec="black", lw=0.3, zorder=5))
    ax[1].set_xlim(-150, 142)
    ax[1].set_ylim(-14, 14)
    ax[1].set_title("The quay in five rows, with the first ninety on board", fontsize=9, loc="left")
    v, cars = p.vehicles["Car 1"], []
    r = p.steps[0].way.rows
    for x, c in ((-29, 0), (-21.0, 1), (-11.0, 2), (-1.2, 3), (8, 4)):
        k = int(np.abs(r[:, 0] - x).argmin())
        cars.append((v, (r[k, 0], r[k, 1], r[k, 6], r[k, 2], r[k, 7]), COLOURS[c]))
    side(ax[2], p.site, cars, p.states, "Over the ramp, from the side", ramps=("stern ramp",), only=lambda b: False)
    ax[2].plot([0, 16], [1.6, 1.6], color="#616a6b", lw=2)
    ax[2].set_xlim(-34, 14)
    ax[2].set_ylim(-0.2, 3.6)
    done(fig, "ship")


if __name__ == "__main__":
    for q in sys.argv[1:] or ("truck", "park", "garage", "ship"):
        {"truck": truck, "park": park, "garage": garage, "ship": ship}[q]()
