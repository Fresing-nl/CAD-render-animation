"""Study 0635 prototype: the numbers of the report (plain Python, no Blender) -> ../data/measure.json.

    ~/venv/bin/python measure.py        (web machine: 4 cores; run it while nothing else runs)
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import area_gen as A  # noqa: E402
import build as B  # noqa: E402
import checks as C  # noqa: E402
import dock as K  # noqa: E402
import workshop_gen as G  # noqa: E402
from kinds import KINDS, ORDER  # noqa: E402


def leaves(x) -> int:
    if isinstance(x, dict):
        return sum(leaves(v) for v in x.values())
    if isinstance(x, list):
        return sum(leaves(v) for v in x)
    return 1


def best(fn, n=5):
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        r = fn()
        ts.append(time.perf_counter() - t)
    return min(ts), r


def main():
    out = {"machine": "web machine, 4 cores, plain Python 3.13 + NumPy, no Blender", "workshops": [], "kinds": {}}
    seeds = range(1, 101)
    bad = 0
    for kind in ORDER:
        row = {"dicts": 0, "openings": [], "things": [], "cranes": 0, "mezzanines": 0, "annex": 0, "big_doors": [],
               "bytes": [], "settings": [], "gen_ms": [], "check_ms": []}
        for size in "SML":
            for seed in seeds:
                t = time.perf_counter()
                d = G.generate(kind, size, seed)
                row["gen_ms"].append((time.perf_counter() - t) * 1000)
                t = time.perf_counter()
                pr = C.problems(d)
                row["check_ms"].append((time.perf_counter() - t) * 1000)
                bad += bool(pr)
                row["dicts"] += 1
                row["openings"].append(len(d["openings"]))
                row["things"].append(len(d["things"]))
                row["cranes"] += bool(d["cranes"])
                row["mezzanines"] += bool(d["mezzanines"])
                row["annex"] += len(d["rooms"]) > 1
                row["big_doors"].append(sum(o["kind"] not in ("window", "door") for o in d["openings"]))
                row["bytes"].append(len(json.dumps(d)))
                row["settings"].append(leaves(d))
        out["kinds"][kind] = {
            "title": KINDS[kind]["title"], "dicts": row["dicts"],
            "openings_mean": round(statistics.mean(row["openings"]), 1),
            "things_mean": round(statistics.mean(row["things"]), 1),
            "with_crane_share": round(row["cranes"] / row["dicts"], 2),
            "with_mezzanine_share": round(row["mezzanines"] / row["dicts"], 2),
            "with_annex_share": round(row["annex"] / row["dicts"], 2),
            "big_doors_mean": round(statistics.mean(row["big_doors"]), 1),
            "json_bytes_mean": round(statistics.mean(row["bytes"])), "json_bytes_max": max(row["bytes"]),
            "settings_mean": round(statistics.mean(row["settings"])),
            "generate_ms_median": round(statistics.median(row["gen_ms"]), 2),
            "generate_ms_max": round(max(row["gen_ms"]), 2),
            "check_ms_median": round(statistics.median(row["check_ms"]), 2)}
        for size in "SML":
            d = G.generate(kind, size, 1)
            tf, pf = best(lambda: B.parts(d, "full"))
            ts, ps = best(lambda: B.parts(d, "simple"))
            xs = [n[0] for n in d["nodes"].values()]
            ys = [n[1] for n in d["nodes"].values()]
            out["workshops"].append({"kind": kind, "size": size, "seed": 1, "length": max(xs) - min(xs),
                                     "width": max(ys) - min(ys), "eaves": d["rooms"][0]["eaves"],
                                     "triangles_full": B.triangles(pf), "triangles_simple": B.triangles(ps),
                                     "build_full_ms": round(tf * 1000, 1), "build_simple_ms": round(ts * 1000, 1),
                                     "parts_full": len(pf), "parts_simple": len(ps)})
    out["workshop_dicts_checked"] = len(ORDER) * 3 * len(seeds)
    out["workshop_dicts_with_problems"] = bad
    out["docks"] = []
    dbad = 0
    for size in "SML":
        for seed in seeds:
            dbad += bool(K.problems(K.generate(size, seed)))
        d = K.generate(size, 1)
        tf, pf = best(lambda: (K.parts(d, "full"), K.vessel_part(d["vessel"], "full")))
        ts, ps = best(lambda: (K.parts(d, "simple"), K.vessel_part(d["vessel"], "simple")))
        out["docks"].append({"size": size, "seed": 1, "basin": d["basin"], "gate": d["gate"]["kind"],
                             "vessel": [d["vessel"]["length"], d["vessel"]["beam"], d["vessel"]["depth"]],
                             "cranes": len(d["cranes"]),
                             "triangles_full": K.triangles(pf[0]) + pf[1].tris(),
                             "triangles_simple": K.triangles(ps[0]) + ps[1].tris(),
                             "build_full_ms": round(tf * 1000, 1), "build_simple_ms": round(ts * 1000, 1),
                             "json_bytes": len(json.dumps(d)), "settings": leaves(d)})
    out["dock_dicts_checked"] = 3 * len(seeds)
    out["dock_dicts_with_problems"] = dbad
    out["areas"] = []
    abad = 0
    n_area = 0
    for kind in A.KINDS:
        for seed in range(1, 21):
            a = A.generate(kind, "M", seed)
            T, info = A.replay(a)
            abad += bool(A.problems(a, T, info))
            n_area += 1
        for size in "SML":
            tg, a = best(lambda: A.generate(kind, size, 1), 3)
            tr, (T, info) = best(lambda: A.replay(a), 3)
            out["areas"].append({"kind": kind, "size": size, "seed": 1, "side_m": 2 * a["ground"]["half"],
                                 "grid_points": int(T.h.size), "strokes": len(a["strokes"]),
                                 "buildings": len(a["buildings"]), "props": len(a["props"]),
                                 "generate_ms": round(tg * 1000, 1), "replay_ms": round(tr * 1000, 1),
                                 "json_bytes": len(json.dumps(a)), "pads": info["pads"],
                                 "left_out": a["generated"].get("left_out", [])})
    out["area_dicts_checked"] = n_area
    out["area_dicts_with_problems"] = abad
    os.makedirs(os.path.join(HERE, "..", "data"), exist_ok=True)
    with open(os.path.join(HERE, "..", "data", "measure.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k.endswith(("checked", "problems"))}))


if __name__ == "__main__":
    main()
