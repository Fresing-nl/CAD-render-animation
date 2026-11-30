"""Study 0465: the owner's-PC estimate (Ryzen 9 9900X, 24 cores, 47 GB, RTX 3090 24 GB) from this machine's runs.

    python3 tasks/0465/estimate.py <run dir topside> <run dir> ...       -> a Markdown table

Each line's time here x the ratio owner / this machine, taken from the same model (the 0315 topside) on both:
the owner's Stress run 25 Nov (0.2.257) against the 4-core web machine's run of 0315 (0.2.234, Intel Xeon 2.3 GHz,
16 GB, no graphics card) – the nearest pair of versions. Lines he has no number for take the drag line's ratio (one core,
Blender's own work). Memory is taken as the same (the same data in the same program). A size whose run stopped is
extrapolated from 25k -> 50k (a power law per line) and marked "~".
"""
import json
import math
import os
import sys

RATIO = {  # owner (0.2.257) / web machine (0.2.234), stress topside
    "import_draft": 48.8 / 55.9, "import_normal": 55.3 / 100.0, "from_cache": 16.3 / 12.6, "update": 70.2 / 131.0,
    "web3d": 46.8 / 75.2, "drag": 51.4 / 78.0, "clash": 37.9 / 53.7,
}
ONE_CORE = RATIO["drag"]
ROWS = [  # label, line, metric, ratio key, unit, limit for a mark (a user waits / it stutters)
    ("Import Normal", "stress.import_normal", "import", "import_normal", "s", 120),
    ("Open from the import cache (build + sort)", "stress.import_normal", "from cache (build + sort)", "from_cache", "s", 60),
    ("Drag a joint", "stress.drag", "per step", "drag", "ms", 40),
    ("Playback of a built animation", "stress.build", "playback", "drag", "ms/frame", 40),
    ("Hover highlight", "stress.select", "hover, mean", "drag", "ms", 40),
    ("Clash check (10 s animation)", "stress.clash", "clash check", "clash", "s", 300),
    ("Save / open", "stress.save", "open", "drag", "s", 30),
    ("Web 3D export", "stress.web3d", "export", "web3d", "s", 300),
    ("Model update (~1 % changed)", "stress.update", "model update", "update", "s", 120),
]
MEM = [("Memory after import (app)", "stress.import_normal"), ("Memory, clash check", "stress.clash"),
       ("Memory, model update (+ helpers)", "stress.update")]


def load(d):
    with open(os.path.join(d, "results.json"), encoding="utf-8") as fh:
        r = json.load(fh)
    return r["model"], {ln["id"]: ln for ln in r["lines"]}


def main(dirs):
    runs = [load(d) for d in dirs]
    names = [n for n, _ in runs]
    by = dict(runs)

    def val(model, line, metric):
        ln = by.get(model, {}).get(line)
        if ln and metric in ln["metrics"] and ln["status"] in ("ok", "OK"):
            return ln["metrics"][metric], ""
        a, b = by.get("ship:25k", {}).get(line), by.get("ship:50k", {}).get(line)
        if model == "ship:100k" and a and b and metric in a["metrics"] and metric in b["metrics"]:
            x0, x1 = a["metrics"][metric], b["metrics"][metric]
            k = math.log(x1 / x0) / math.log(48503 / 23840) if x0 > 0 and x1 > 0 else 1.0
            return x1 * (98933 / 48503) ** k, "~"
        return None, ""

    print("| Line (owner's PC, expected) | " + " | ".join(names) + " |")
    print("| --- |" + " --- |" * len(names))
    for label, line, metric, rk, unit, limit in ROWS:
        cells = []
        for n in names:
            v, mark = val(n, line, metric)
            if v is None:
                cells.append("–")
                continue
            e = v * RATIO.get(rk, ONE_CORE)
            flag = " **!**" if e > limit else ""
            cells.append(f"{mark}{e:,.0f} {unit}{flag}" if e >= 10 else f"{mark}{e:.1f} {unit}{flag}")
        print(f"| {label} | " + " | ".join(cells) + " |")
    for label, line in MEM:
        cells = []
        for n in names:
            key = "peak memory with helper programs" if "update" in line else "peak memory"
            v, mark = val(n, line, key)
            if v is None:
                v, mark = val(n, line, "peak memory")
            cells.append("–" if v is None else f"{mark}{v / 1000:.1f} GB" + (" **!**" if v > 40000 else ""))
        print(f"| {label} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main(sys.argv[1:])
