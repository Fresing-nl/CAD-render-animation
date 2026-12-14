"""Cost of the batched solver (study 0597, piece F): ms per 30 fps frame (2 steps of 1/60 s, hits included) for
N = 1, 10, 100, 1,000 floaters (54 patches each, a mix of containers, pallets, people, buoys) on the North Sea type
(64 rows), reading the water "exact" (4 Newton steps per patch) and "body" (one Newton solve per body); where the time
goes (reading the water vs the rest). Timed: ``taskset -c 0 ~/venv/bin/python cost.py`` – median of 5 repeats.
Writes results/cost.json and img/cost.png (0312's 1.2 ms per floater per frame, one at a time, beside it).
"""
import json
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

KINDS = [dict(size=(6.06, 2.44, 2.59), mass=2300.0), dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645),
         dict(size=(1.2, 0.8, 0.144), mass=25.0), dict(size=(1.75, 0.45, 0.25), mass=85.0, cg_z=-0.03),
         dict(size=(1.6, 1.6, 2.2), mass=900.0, cg_z=-0.7)]
NS = [1, 10, 100, 1000]
REPS = 5


def bodies(n):
    b = F.make_bodies([dict(KINDS[i % 5], uid=i) for i in range(n)])
    side = int(np.ceil(np.sqrt(n)))
    xy = np.column_stack([(np.arange(n) % side) * 12.0, (np.arange(n) // side) * 12.0])
    return b, F.start_state(b, xy, yaw=np.linspace(0, 3, n))


def one(n, mode, frames):
    b, s = bodies(n)
    spec = T.type_spec("NORTH_SEA")
    w = F.Water(S.drawn(spec), mode, wind=(S.bft_to_ms(spec.wind_bft), 0.0))
    F.run(b, s.copy(), w, 2.0 / 30.0, t0=0.0)            # warm up
    w.time_reading = 0.0
    t0 = time.perf_counter()
    F.run(b, s.copy(), w, frames / 30.0, t0=5.0)
    total = (time.perf_counter() - t0) / frames * 1000
    return total, w.time_reading / frames * 1000


def main():
    out = {"timing": f"median of {REPS} repeats, 1 core (round 2: taskset -c 1) of the shared 4-core web machine; 30 fps, "
                     "2 steps of 1/60 s per frame, hits included; North Sea type, 64 rows; 54 patches a floater",
           "0312_ms_per_floater_per_frame": 1.2, "runs": {}}
    for mode in ("body", "exact"):
        for n in NS:
            frames = {1: 60, 10: 30, 100: 6, 1000: 2}[n]
            tots, reads = [], []
            for _ in range(REPS):
                a, r = one(n, mode, frames)
                tots.append(a)
                reads.append(r)
            tot, rd = statistics.median(tots), statistics.median(reads)
            out["runs"][f"{mode} N={n}"] = {"mode": mode, "n": n, "ms_per_frame": tot,
                                             "ms_per_floater_per_frame": tot / n, "of_which_reading_water_ms": rd,
                                             "reading_share": rd / tot}
            print(mode, n, out["runs"][f"{mode} N={n}"])
    json.dump(out, open(os.path.join(HERE, "results", "cost.json"), "w"), indent=1)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for mode, col, lab in (("body", "#1f5f9f", "new, all at once (water read once per floater: the fast way)"),
                           ("exact", "#7aa6d6", "new, all at once (water read exactly at every patch)")):
        ms = [out["runs"][f"{mode} N={n}"]["ms_per_frame"] for n in NS]
        ax.plot(NS, ms, "o-", color=col, label=lab)
    ax.plot(NS, [1.2 * n for n in NS], "s--", color="#c0504d", label="study 0312, one at a time (1.2 ms each)")
    ax.axhline(33.3, color="grey", lw=0.8, ls=":")
    ax.text(1.1, 36, "one frame of a 30 fps video lasts 33 ms", color="grey", fontsize=9)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("number of floating things")
    ax.set_ylabel("milliseconds of work per video frame (at Build)")
    ax.set_title("Working out floating things: time per frame (one processor core)", loc="left")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "img", "cost.png"), dpi=110, facecolor="white")


if __name__ == "__main__":
    main()
