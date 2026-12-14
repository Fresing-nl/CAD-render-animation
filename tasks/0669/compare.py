"""Task 0669: 0552's medians next to today's, per action and model (s; d = the window draw after it).

    python3 tasks/0669/compare.py [--md]

Reads ``tasks/0552/results/everyday_*/everyday_*.json`` and ``tasks/0669/results/{everyday,newfeatures}_*/everyday_*.json``
(a later folder of the same size – ``_b``, ``_drag`` – fills in or replaces what an earlier one has: ``_drag`` is the
stress drag / Build run again alone, it wins over the first stress run for those rows).
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "0552", "results")
NEW = os.path.join(HERE, "results")
SIZES = ("stress", "25k", "100k")


def size_of(parts):
    return "stress" if parts < 15000 else "25k" if parts < 50000 else "100k"


def read(d, pattern="everyday_*"):
    rows, order = {}, []
    paths = sorted(glob.glob(os.path.join(d, pattern, "everyday_*.json")), key=lambda p: (len(p), p))
    for path in paths:
        a = json.load(open(path))
        sz = size_of(int(a.get("parts", 0)))
        for name, row in a["actions"].items():
            name = name.replace("0669", "0552")
            if name not in rows:
                rows[name] = {}
                order.append(name)
            if sz in rows[name] and not row.get("median s"):
                continue                   # a profile run's stand-in (0.0): the timed row of an earlier folder stays
            rows[name][sz] = row
    return rows, order


def fmt(a):
    if not a or a.get("median s") is None:
        return "–"
    s = a["median s"]
    return f"{s:.3f}" if s < 1 else f"{s:.2f}" if s < 10 else f"{s:.1f}"


def main():
    old, _ = read(OLD)
    new, order = read(NEW, "everyday_*")
    nf, nf_order = read(NEW, "newfeatures_*")
    print("| action | " + " | ".join(f"{s} 0552 → today" for s in SIZES) + " |")
    print("| --- | " + " | ".join("---" for _ in SIZES) + " |")
    for name in order:
        cells = []
        for s in SIZES:
            o, n = fmt(old.get(name, {}).get(s)), fmt(new[name].get(s))
            ratio = ""
            try:
                r = float(n) / float(o)
                ratio = f" ({r:.1f}×)" if (r > 1.3 or r < 0.7) and float(o) > 0.005 else ""
            except (ValueError, ZeroDivisionError):
                pass
            cells.append(f"{o} → {n}{ratio}")
        print(f"| {name} | " + " | ".join(cells) + " |")
    print()
    print("| new feature (0669) | " + " | ".join(SIZES) + " | peak MB (100k) |")
    print("| --- | " + " | ".join("---" for _ in SIZES) + " | --- |")
    for name in nf_order:
        pk = nf[name].get("100k", {}).get("peak MB") or "–"
        print(f"| {name} | " + " | ".join(fmt(nf[name].get(s)) + (f" (d {nf[name][s]['median draw s']:.2f})"
                                                                  if nf[name].get(s, {}).get("median draw s") else "")
                                          for s in SIZES) + f" | {pk} |")


if __name__ == "__main__":
    main()
