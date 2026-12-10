"""T: what speed and heading do to the motion. 124 x 28 m at 0 / 6 / 12 kn and 64 x 16 m at 10 kn, five headings, three
ocean types, 10 minutes at 25 fps; and a 90° turn from head sea to beam sea at 10 kn.
~/venv/bin/python tasks/0597/travel/encounter.py -> results/encounter.json, img/encounter.png, img/turning.png"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import rows, psi_of, RESULTS, IMG, HEADINGS, TYPES, T
import track as TR, travel, vm0403 as V

SECS, FPS = 600.0, 25.0
TITLE = {t: T.TYPES[t].title for t in TYPES}
HULLS = (("124 x 28 m", 124.0, 28.0, (0.0, 6.0, 12.0)), ("64 x 16 m", 64.0, 16.0, (0.0, 10.0)))


def stats(h, r, p, dt):
    return {"roll_deg": round(math.degrees(V.peak(r)), 2), "pitch_deg": round(math.degrees(V.peak(p)), 2),
            "heave_m": round(V.peak(h), 2), "roll_s": round(V.mean_period(r, dt), 1),
            "pitch_s": round(V.mean_period(p, dt), 1), "heave_s": round(V.mean_period(h, dt), 1)}


res = {"rule": "travel.motion, zeta='sea', gains " + str(V.SPEC_GAINS) + ", roll period 11 s, peaks over 10 min at 25 "
       "fps; heading = where the type's wind sea comes from, seen from the bow (its swells keep their own angles)",
       "planing_check": {}, "table": {}}
for tid in TYPES:
    R = rows(tid)
    res["table"][tid] = {}
    for hname, L, B, speeds in HULLS:
        for kn in speeds:
            for name, beta in HEADINGS:
                tr = TR.straight(kn * TR.KNOT, psi_of(beta), SECS, FPS)
                info = {}
                h, r, p = travel.motion(R, tr, L, B, info=info)
                st = stats(h, r, p, 1 / FPS)
                st["zeta"] = round(info["zeta"], 3)
                res["table"][tid][f"{hname} | {kn:g} kn | {name}"] = st
    print(tid, "done")
for hname, L, B, speeds in HULLS:
    for kn in speeds + (20.0, 30.0):
        res["planing_check"][f"{hname} {kn:g} kn"] = {"froude": round(travel.froude(kn * TR.KNOT, L), 3),
                                                       "planing": travel.planing(kn * TR.KNOT, L)}
for L in (12.0, 20.0):
    for kn in (10.0, 20.0, 30.0):
        tr_, rise = travel.planing_trim(kn * TR.KNOT, L)
        res["planing_check"][f"{L:g} m boat {kn:g} kn"] = {"froude": round(travel.froude(kn * TR.KNOT, L), 2),
                                                          "planing": travel.planing(kn * TR.KNOT, L),
                                                          "trim_deg_table": round(float(tr_), 1),
                                                          "rise_m_table": round(float(rise), 2)}

# highlights: which speed / heading rolls most, against 0 kn at that heading
hl = {}
for tid in TYPES:
    tab = res["table"][tid]
    best = max((k for k in tab if k.startswith("124")), key=lambda k: tab[k]["roll_deg"])
    head = best.split(" | ")[2]
    zero = tab[f"124 x 28 m | 0 kn | {head}"]
    hl[tid] = {"most_roll": best, "roll_deg": tab[best]["roll_deg"], "roll_deg_at_0kn_same_heading": zero["roll_deg"],
               "roll_period_on_board_s": tab[best]["roll_s"], "heave_period_on_board_s": tab[best]["heave_s"]}
    for kn in (0.0, 6.0, 12.0):
        hl[tid][f"heave period on board, head / following, {kn:g} kn"] = (
            tab[f"124 x 28 m | {kn:g} kn | head"]["heave_s"], tab[f"124 x 28 m | {kn:g} kn | following"]["heave_s"])
res["highlights"] = hl
json.dump(res, open(os.path.join(RESULTS, "encounter.json"), "w"), indent=1)
print(json.dumps(hl, indent=1))

# ---- encounter.png
names = [n for n, _b in HEADINGS]
x = np.arange(len(names))
cols = {0.0: "#4a4a4a", 6.0: "#2b7bba", 12.0: "#d0592b", 10.0: "#3a9a5b"}
fig, ax = plt.subplots(3, 3, figsize=(15, 11), dpi=100)
for i, tid in enumerate(TYPES):
    tab = res["table"][tid]
    for kn in (0.0, 6.0, 12.0):
        get = lambda q: [tab[f"124 x 28 m | {kn:g} kn | {n}"][q] for n in names]
        ax[i, 0].plot(x, get("roll_deg"), "o-", color=cols[kn], label=f"124 m ship, {kn:g} knots")
        ax[i, 1].plot(x, get("pitch_deg"), "o-", color=cols[kn], label=f"124 m ship, {kn:g} knots")
        ax[i, 2].plot(x, get("heave_s"), "o-", color=cols[kn], label=f"124 m ship, {kn:g} knots")
    get = lambda q: [tab[f"64 x 16 m | 10 kn | {n}"][q] for n in names]
    ax[i, 0].plot(x, get("roll_deg"), "s--", color=cols[10.0], label="64 m vessel, 10 knots")
    ax[i, 1].plot(x, get("pitch_deg"), "s--", color=cols[10.0], label="64 m vessel, 10 knots")
    ax[i, 2].plot(x, get("heave_s"), "s--", color=cols[10.0], label="64 m vessel, 10 knots")
    ax[i, 0].set_ylabel(f"{TITLE[tid]}\nlargest roll in 10 min (°)")
    ax[i, 1].set_ylabel("largest pitch in 10 min (°)")
    ax[i, 2].set_ylabel("time between waves felt on board (s)")
    for a in ax[i]:
        a.set_xticks(x, ["waves from\nahead", "from the\nbow quarter", "from the\nside", "from the\nstern quarter",
                         "from\nbehind"] if i == 2 else [""] * 5)
        a.grid(alpha=0.3)
ax[0, 0].set_title("Roll (side to side)")
ax[0, 1].set_title("Pitch (bow up and down)")
ax[0, 2].set_title("How often the waves come by (heave period)")
ax[0, 2].legend(fontsize=9)
fig.suptitle("A vessel that sails through the waves: the same sea feels different with speed and heading "
             "(study 0597, prototype numbers)", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.97))
fig.savefig(os.path.join(IMG, "encounter.png"))

# ---- turning.png: 90° from head sea to beam sea at 10 kn, North Sea
R = rows("NORTH_SEA")
tr = TR.turn(10 * TR.KNOT, psi_of(0.0), psi_of(90.0), math.radians(1.0), 120.0, 240.0, FPS)
h, r, p = travel.motion(R, tr, 124.0, 28.0)
_h, r2, _p = travel.motion(R, tr, 124.0, 28.0, zeta="sliding", info=(inf := {}))
tt = tr.t
fig, ax = plt.subplots(4, 1, figsize=(15, 10), dpi=100, sharex=True)
beta = np.degrees(math.pi - tr.psi)
ax[0].plot(tt, beta, color="#4a4a4a")
ax[0].set_ylabel("waves come from\n(° off the bow)")
ax[0].set_yticks([0, 45, 90], ["ahead", "bow quarter", "side"])
ax[1].plot(tt, np.degrees(r), color="#d0592b", label="roll, one damping for the whole run (recommended)")
ax[1].plot(tt, np.degrees(r2), color="#2b7bba", lw=0.8, label="roll, damping that follows the moment (sliding)")
ax[1].set_ylabel("roll (°)")
ax[1].legend(fontsize=9, loc="upper left")
ax[2].plot(tt, np.degrees(p), color="#3a9a5b")
ax[2].set_ylabel("pitch (°)")
ax[3].plot(tt, h, color="#7a4fb0")
ax[3].set_ylabel("heave (m)")
ax[3].set_xlabel("time (s)")
t1 = tt[-1] - 240.0
for a in ax:
    a.axvspan(120.0, t1, color="#f0d060", alpha=0.25)
    a.grid(alpha=0.3)
ax[0].set_title("A 124 m ship turns 90° at 10 knots on the North Sea (1° a second; the turn is shaded): "
                "head sea → beam sea, no jump", fontsize=12)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "turning.png"))
before, after = tt < 120.0, tt > t1 + 60
turn_res = {"roll_deg_before": round(math.degrees(V.peak(r[before])), 2),
            "roll_deg_after": round(math.degrees(V.peak(r[after])), 2),
            "roll_deg_after_sliding": round(math.degrees(V.peak(r2[after])), 2),
            "roll_deg_before_sliding": round(math.degrees(V.peak(r2[before])), 2),
            "pitch_deg_before": round(math.degrees(V.peak(p[before])), 2),
            "pitch_deg_after": round(math.degrees(V.peak(p[after])), 2),
            "zeta_sea_one": round(travel.sea_zeta(R, tr, 124, 28, 11.0, V.SPEC_GAINS["roll"]), 3),
            "zeta_sliding_range": [round(float(np.min(inf["zeta"])), 3), round(float(np.max(inf["zeta"])), 3)],
            "largest_frame_step_deg": {"roll": round(math.degrees(np.max(np.abs(np.diff(r)))), 4),
                                       "pitch": round(math.degrees(np.max(np.abs(np.diff(p)))), 4)}}
res["turning"] = turn_res
json.dump(res, open(os.path.join(RESULTS, "encounter.json"), "w"), indent=1)
print(turn_res)
