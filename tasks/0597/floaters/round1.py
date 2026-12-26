"""Round 1 on today's sea (study 0597, piece F): 0312's floater measurements re-run on today's main.

Runs 0312's own solver (copied: proto0312/floaters.py) three ways:
  old    – 0312's sea: the 28 rows of ``sea.components(4.0)`` (Beaufort 4) read as 0312 read them (deep water, no push);
  today  – today's sea at Beaufort 4: ``sea.from_wind(4.0)`` (64 rows, JONSWAP), chop 0.5 as the ocean types use it,
           read exactly as drawn (floaters2.Water, mode "exact": crest push undone by Newton steps);
and the same still-water checks. The tug runs a straight line at 7 kn (0312 drove it with its drive model along the
same straight line at a constant 7 kn: the same thing within its steering).
Writes results/round1.json. Timed parts: run as ``taskset -c 0 ~/venv/bin/python round1.py`` (median of 5).
"""
import json
import math
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from proto0312 import floaters as F  # noqa: E402
import floaters2 as F2  # noqa: E402
from fresing_render.core import sea as S  # noqa: E402

OLD = json.load(open(os.path.join(HERE, "proto0312", "floaters_0312.json")))
TUG = dict(length=32.0, beam=12.5, draught=5.0)       # 0312's preset "TUG"


def still_checks():
    out = []
    for name, size, mass, cg in (("container 20 ft empty", (6.06, 2.44, 2.59), 2300.0, 0.0),
                                 ("container 20 ft, 10 t inside", (6.06, 2.44, 2.59), 12300.0, -0.645),
                                 ("container 20 ft, 30 t inside", (6.06, 2.44, 2.59), 32300.0, -0.55),
                                 ("container 20 ft, 40 t (sinks)", (6.06, 2.44, 2.59), 40000.0, -0.5),
                                 ("pallet 1.2 x 0.8 (wood, 25 kg)", (1.2, 0.8, 0.144), 25.0, 0.0),
                                 ("person in a life jacket (lying, as a box)", (1.75, 0.45, 0.25), 85.0, -0.03)):
        f = F.Floater(name, size, mass, np.array([0.0, 0.0, 0.0]), np.zeros(3), cg=cg)
        w = F.World([], [f])
        for _ in range(60 * 40):
            w.step()
        bottom = f.pos[2] - cg - size[2] / 2 if abs(f.R[2, 2]) > 0.9 else float("nan")
        out.append({"what": name, "formula_draught": f.draught_still() if f.floats else None,
                    "solved_draught": -bottom if f.floats else None})
    return out


def drawn_reader(drawn):
    wat = F2.Water(drawn, "exact", stokes=False)

    def water(_comps, x, y, z, t):
        h, u, v, w = wat.read(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float), t)
        return h, np.column_stack([u, v, w])
    return water


def scene(comps, reader=None, seconds=60.0):
    t, x, y, psi = F2.straight_track(-160.0, -5.5, 0.0, 7.0, 120.0)
    track = np.column_stack([t, x, y, psi])
    hull = F.Hull(F.hull_outline(TUG["length"], TUG["beam"]), TUG["draught"], track)
    box = F.Floater("container", (6.06, 2.44, 2.59), 12300.0, np.array([0.0, 0.0, 0.0]), np.array([0, 0, 0.5]),
                    cg=-0.645)
    buoy = F.Floater("buoy", (1.6, 1.6, 2.2), 900.0, np.array([10.0, 14.0, 0.0]), np.zeros(3), cd=0.8)
    pal = F.Floater("pallet", (1.2, 0.8, 0.144), 25.0, np.array([20.0, -9.0, 0.0]), np.zeros(3))
    ves = F2.Vessel(F2.hull_outline(TUG["length"], TUG["beam"]), t, x, y, psi, TUG["length"])
    world = F.World(comps, [box, buoy, pal], [hull], current=(0.2, 0.05), wind=(6.0, 1.0),
                    extra_height=ves.waves)
    world.water = reader
    n = int(seconds / F.DT)
    rows = []
    t0 = time.perf_counter()
    for k in range(n):
        world.step()
        if k % 2 == 0:
            rows.append([world.t] + [v for b in world.f for v in (*b.pos, *b.rpy)])
    dt = time.perf_counter() - t0
    rows = np.array(rows)
    first = [h for h in world.hits if h[1] == "container"]
    return {"ms_per_floater_step": dt / n / 3 * 1000, "ms_per_floater_frame_30fps": dt / n / 3 * 1000 * 2,
            "container_first_hit": first[0] if first else None,
            "container_moved_m": float(np.hypot(*(rows[-1, 1:3] - rows[0, 1:3]))),
            "container_heave_m": float(rows[:, 3].max() - rows[:, 3].min()),
            "container_roll_deg_max": float(np.degrees(np.abs(rows[:, 4]).max())),
            "pallet_drift_m": float(np.hypot(*(rows[-1, 13:15] - rows[0, 13:15]))), "n_hits": len(world.hits)}


def timed(fn, reps=5):
    res, times = None, []
    for _ in range(reps):
        r = fn()
        times.append(r["ms_per_floater_step"])
        res = r
    res["ms_per_floater_step"] = statistics.median(times)
    res["ms_per_floater_frame_30fps"] = 2 * res["ms_per_floater_step"]
    res["timing"] = f"median of {reps} runs of the 60 s scene, 1 core (taskset -c 0) of the shared 4-core web machine"
    return res


def main():
    old_rows = S.components(4.0, 0.0)
    spec = S.from_wind(4.0, chop=0.5)
    drawn = S.drawn(spec)
    sea = {"old": {"rows": len(old_rows), "hs_m": S.hs(old_rows), "peak_wavelength_m": S.peak_wavelength(old_rows)},
           "today": {"rows": len(drawn.rows), "hs_m": spec.hs, "tp_s": spec.tp, "gamma": spec.gamma,
                     "crest_push_lam": drawn.lam, "peak_wavelength_m": S.wavelength(spec.tp)}}
    print(sea)
    still = still_checks()
    old_scene = timed(lambda: scene(old_rows))
    print("old", old_scene)
    today_scene = timed(lambda: scene(drawn.rows, drawn_reader(drawn)))
    print("today", today_scene)
    o = OLD["scene"]
    table = [
        {"what": "Bft 4 sea", "0312": f"28 rows, Hs {OLD['sea']['hs']:.2f} m (deep water, no crest push)",
         "today": f"64 rows, Hs {spec.hs:.2f} m, Tp {spec.tp:.1f} s, crest push {drawn.lam:.3f} (chop 0.5)",
         "why": "0401: a Spec's sea (JONSWAP, 64 rows, own omega per row); 0404: the crest push"},
    ]
    for a, b in zip(OLD["still"], still):
        if a["formula_draught"]:
            table.append({"what": "draught: " + a["what"], "0312": a["solved_draught"], "today": b["solved_draught"],
                          "formula": a["formula_draught"],
                          "why": "same solver, still water: the sea does not enter"})
    table += [
        {"what": "tug 7 kn glances the 10 t container: first hit speed (m/s)", "0312": o["hits"][0][2],
         "today_old_sea": old_scene["container_first_hit"][2] if old_scene["container_first_hit"] else None,
         "today": today_scene["container_first_hit"][2] if today_scene["container_first_hit"] else None,
         "why": "0312 drove the tug with its drive model; here a straight constant 7 kn track (same line)"},
        {"what": "container moved in 60 s (m)", "0312": o["container_moved_m"],
         "today_old_sea": old_scene["container_moved_m"], "today": today_scene["container_moved_m"]},
        {"what": "container roll max in the 60 s scene (deg)", "0312": o["container_roll_deg"],
         "today_old_sea": old_scene["container_roll_deg_max"], "today": today_scene["container_roll_deg_max"],
         "why": "0312's damping; see roll.py for 10 minutes and the calibrated damping"},
        {"what": "ms per floater per 1/60 s step (one at a time)", "0312": o["ms_per_floater_step"],
         "today_old_sea": old_scene["ms_per_floater_step"], "today": today_scene["ms_per_floater_step"],
         "why": "today: 64 rows instead of 28 and the Newton steps of the drawn height"},
    ]
    out = {"sea": sea, "still_today": still, "scene_old_sea_today_code": old_scene, "scene_today_sea": today_scene,
           "table": table,
           "note": "0312's numbers from its out/floaters.json (copied to proto0312/floaters_0312.json). 0312's "
                   "timing was on a 2-core chat machine (its report), today's on 1 core of the 4-core web machine."}
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "round1.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
