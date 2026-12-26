"""Task 0573: the prototype's numbers for the report and the pick page – run:

    ~/venv/bin/python tasks/0573/experiments.py            # data.json + img/*.png (+ the clip with --clip)

* the curves over the master slider (shares planned / played, crane use, rope angles, tilt, clearance),
* events found, each crane's worst moment per check (0348's search),
* how many keys per crane keep the ropes plumb (the "hooks drive the load" side of the comparison),
* timings: values() of the Sequence, the planar hang, the app's 3-D hang, one crane's checks.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import multi_lift as M          # noqa: E402

IMG = os.path.join(HERE, "img")
C1, C2 = "Crane 1", "Crane 2"


def _ms(f, n=20):
    t = time.perf_counter()
    for _ in range(n):
        f()
    return (time.perf_counter() - t) / n * 1000.0


def curves(lift, ps):
    ms = lift.play(ps)
    out = []
    for m in ms:
        row = {"p": round(float(m["p"]), 3), "tilt": round(m["tilt"], 3)}
        pm, pt = lift.share_planned(m["p"])
        row["plan"] = [round(pm / 1000, 4), round(pt / 1000, 4)]
        row["share"] = [round(m["share"][C1] / 1000, 4), round(m["share"][C2] / 1000, 4)]
        row["planar"] = [round(m["planar"]["share"][C1] / 1000, 4), round(m["planar"]["share"][C2] / 1000, 4)]
        row["angle"] = [round(m["angle"][C1], 3), round(m["angle"][C2], 3)]
        for k, key in ((C1, "c1"), (C2, "c2")):
            rows = {r.id: r for r in m["rows"][k]}
            row[key] = {i: [round(r.use, 4) if r.use is not None else None, r.status] for i, r in rows.items()
                        if i in ("C1", "C5", "C6", "C10")}
            ro = getattr(lift, "main" if k == C1 else "tail").readout(m["values"][k], m["share"][k])
            row[key]["radius"] = round(ro.radius, 3)
            row[key]["boom"] = round(ro.boom, 2)
        row["clear"] = round(m["clear"]["m"], 3)
        row["between"] = m["clear"]["between"]
        out.append(row)
    return ms, out


def keys_experiment(counts=(2, 4, 8, 16, 32)):
    """Fewer keys = the cranes' joints move linearly over longer stretches = the hooks leave the planned (plumb)
    points between keys. The played hang shows how far the ropes go off plumb and the shares off the plan."""
    res = []
    ps = np.linspace(10.0, 84.0, 149)
    for n in counts:
        lift = M.Lift(keys=n)
        lift.build()
        worst_a, worst_d, worst_dm = 0.0, 0.0, 0.0
        for p in ps:
            m = lift.moment(float(p))
            worst_a = max(worst_a, *m["angle"].values())
            pm, pt = lift.share_planned(float(p))
            worst_d = max(worst_d, abs(m["share"][C2] - pt) / lift.col.mass)
            hk = lift.planned(float(p))
            worst_dm = max(worst_dm, float(np.linalg.norm(m["hooks"][C1] - hk[2])),
                           float(np.linalg.norm(m["hooks"][C2] - hk[3])))
        res.append({"keys": n, "rows": sum(len(lm.rows) for v in lift.machines.values() for lm in v.values()),
                    "rope_deg": round(worst_a, 2), "share_off_pct": round(100 * worst_d, 2),
                    "hook_off_m": round(worst_dm, 3)})
    return res


def sensitivity(lift):
    """Near the hand-over the share is a lever with a short arm: how many tonnes the tail's share moves per 0.1 m of
    hook place (the planned pose, the tail hook moved 0.1 m along x) at several tilts."""
    out = []
    c = lift.col
    for th in (0.0, 30.0, 60.0, 80.0, 85.0, 88.0, 90.0):
        a, b = M.upend_shares(c.mass, c.a, c.b, c.tail_lug[2], c.cog[2], th)
        # the same lever rule with the tail rope's foot 0.1 m further out (x_B - 0.1): F_tail = W (xA - xG)/(xA - xB)
        t = math.radians(th)
        xa, xg = c.a * math.cos(t), -c.cog[2] * math.sin(t)
        xb = -c.b * math.cos(t) - c.tail_lug[2] * math.sin(t)
        tail_moved = c.mass * (xa - xg) / (xa - (xb - 0.1))
        out.append({"tilt": th, "tail_t": round(b / 1000, 3), "per_0_1m_t": round((b - tail_moved) / 1000, 3),
                    "lever_m": round(xa - xb, 3)})
    return out


def worst(lift):
    out = {}
    t = time.perf_counter()
    w = M.worst_per_crane(lift)
    secs = time.perf_counter() - t
    for k, f in w.items():
        out[k] = {"evaluations": f.evaluations,
                  "worst": {i: {"t": round(r.t, 2) if r.t is not None else None,
                                "use": round(r.use, 4) if r.use is not None else None,
                                "status": r.status, "words": r.words} for i, r in f.worst.items()}}
    out["seconds"] = round(secs, 2)
    return out


def timings(lift):
    p = 47.3
    vals = lift.joint_values(p)
    hooks = {C1: lift.main.hook(vals[C1]), C2: lift.tail.hook(vals[C2])}
    th = lift.planned(p)[0]
    pl = lift.planar(hooks, th)
    start = M.pose(pl["theta"], pl["bottom"])
    share = {C1: 10e3, C2: 10e3}
    return {
        "values_ms": round(_ms(lambda: M.LC.values(lift.seq, p, lift.look), 200), 3),
        "hooks_ms": round(_ms(lambda: (lift.main.hook(vals[C1]), lift.tail.hook(vals[C2])), 100), 3),
        "planar_hang_ms": round(_ms(lambda: lift.planar(hooks, th), 50), 3),
        "hang_3d_ms": round(_ms(lambda: lift.hang(hooks, start), 5), 1),
        "checks_ms_per_crane": round(_ms(lambda: lift.main.rows(vals[C1], share[C1]), 20), 2),
        "moment_ms": round(_ms(lambda: lift.moment(p), 5), 1),
        "machine": "Claude Code web session, 4 cores, Python 3.13 (no graphics card)",
    }


def figures(data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(IMG, exist_ok=True)
    cv = data["curves"]
    p = [r["p"] for r in cv]
    fig, ax = plt.subplots(2, 1, figsize=(8, 6), sharex=True, dpi=110)
    ax[0].plot(p, [r["share"][0] for r in cv], color="#2f6db5", lw=2, label="Crane 1 (CC-300) – played")
    ax[0].plot(p, [r["share"][1] for r in cv], color="#d07a1f", lw=2, label="Crane 2 (AT-100) – played")
    ax[0].plot(p, [r["plan"][0] for r in cv], color="#2f6db5", lw=1, ls="--", label="planned (plumb ropes)")
    ax[0].plot(p, [r["plan"][1] for r in cv], color="#d07a1f", lw=1, ls="--")
    ax[0].set_ylabel("share of the load (t)")
    ax[0].legend(fontsize=8, loc="center left")
    ax[1].plot(p, [100 * (r["c1"]["C1"][0] or 0) for r in cv], color="#2f6db5", lw=2, label="Crane 1 use")
    ax[1].plot(p, [100 * (r["c2"]["C1"][0] or 0) for r in cv], color="#d07a1f", lw=2, label="Crane 2 use")
    ax[1].axhline(75, color="#b9a000", lw=1, ls=":", label="amber from 75 %")
    ax[1].set_ylabel("crane use (% of chart)")
    ax[1].set_xlabel("master slider (%)")
    ax[1].legend(fontsize=8, loc="upper left")
    for a in ax:
        for e in data["events"]:
            a.axvline(e["at"], color="#888", lw=0.8)
        a.grid(alpha=0.3)
    for e in data["events"]:
        ax[0].text(e["at"], ax[0].get_ylim()[1], " " + e["name"], fontsize=7, rotation=90, va="top", color="#555")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "shares.png"))
    plt.close(fig)


def main(clip=False):
    lift = M.Lift()
    lift.build()
    ps = np.linspace(0.0, 100.0, 101)
    ms, cv = curves(lift, ps)
    ev = M.find_events(lift, ms)
    data = {
        "load": {"name": lift.col.name, "mass_t": lift.col.mass / 1000, "length_m": lift.col.length,
                 "cog": lift.col.cog, "a": lift.col.a, "b": lift.col.b, "e": lift.col.tail_lug[2],
                 "handover_deg": round(lift.theta_end, 3)},
        "cranes": {C1: {"item": lift.main.item, "place": lift.main.place}, C2: {"item": lift.tail.item,
                                                                               "place": lift.tail.place}},
        "machines": {k: {n: {"rows": len(lm.rows), "joints": sorted({r.joint for r in lm.rows}),
                             "seconds": lm.seconds} for n, lm in v.items()} for k, v in lift.machines.items()},
        "sequence": [{"child": list(r.child), "start": r.start, "end": r.end} for r in lift.seq.rows],
        "events": [{"at": float(e.at), "name": e.name} for e in ev],
        "curves": cv,
        "keys": keys_experiment(),
        "sensitivity": sensitivity(lift),
        "worst": worst(lift),
        "timings": timings(lift),
        "warnings": {"overlaps": [list(map(str, o)) for o in M.LC.overlaps(lift.seq, lift.look)],
                     "jumps": [list(map(str, j)) for j in M.LC.jumps(lift.seq, lift.look)],
                     "problems_with_a_lookup": M.LC.problems(lift.seq, lift.look)[:2]},
    }
    with open(os.path.join(HERE, "data.json"), "w") as f:
        json.dump(data, f, indent=1)
    figures(data)
    if clip:
        import clip as CL
        CL.make(lift, ms, ev)
    return data


if __name__ == "__main__":
    d = main(clip="--clip" in sys.argv)
    print(json.dumps({k: d[k] for k in ("events", "keys", "sensitivity", "timings", "warnings")}, indent=1))
    for k in (C1, C2):
        print(k, {i: (w["t"], w["use"], w["status"]) for i, w in d["worst"][k]["worst"].items()},
              d["worst"][k]["evaluations"])
    print("worst search s", d["worst"]["seconds"])
