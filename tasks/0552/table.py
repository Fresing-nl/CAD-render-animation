"""Task 0552: the results as one markdown table (medians; s = the action, d = the window draw after it).

    python3 tasks/0552/table.py <results dir>

Reads ``<dir>/everyday_*/everyday_*.json`` (stress, 25k, 100k – later runs of the same size fill in what earlier ones
lack) and ``<dir>/imports.jsonl``.
"""
import glob
import json
import os
import sys

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
SIZES = {"stress": "stress 11k", "25k": "ship 25k", "100k": "ship 100k"}


def size_of(parts):
    return "stress" if parts < 15000 else "25k" if parts < 50000 else "100k"


rows: dict = {}
order: list = []
for path in sorted(glob.glob(os.path.join(D, "everyday_*", "everyday_*.json"))):
    d = json.load(open(path))
    sz = size_of(int(d.get("parts", 0)))
    for name, a in d["actions"].items():
        if name not in rows:
            rows[name] = {}
            order.append(name)
        if sz not in rows[name] or "b" in os.path.basename(os.path.dirname(path)).split("_")[-1]:
            rows[name][sz] = a


def cell(a):
    if not a:
        return "–"
    s, d = a.get("median s"), a.get("median draw s")
    out = f"{s:.3f}" if s is not None and s < 1 else (f"{s:.2f}" if s is not None and s < 10 else f"{s:.1f}" if s is not None else "–")
    if d is not None:
        out += f" (d {d:.2f})"
    return out


print("| action | " + " | ".join(SIZES.values()) + " |")
print("| --- | " + " | ".join("---" for _ in SIZES) + " |")
for name in order:
    print(f"| {name} | " + " | ".join(cell(rows[name].get(k)) for k in SIZES) + " |")

imp = os.path.join(D, "imports.jsonl")
if os.path.isfile(imp):
    print()
    print("| import / update | parts | s | peak MB (with helpers) |")
    print("| --- | --- | --- | --- |")
    for ln in open(imp):
        r = json.loads(ln)
        what = f"{r['mode']} {r.get('quality', '')}{' (cache kept)' if r['mode'] == 'import' and not r.get('cache cleared') else ''}"
        print(f"| {what} | {r.get('parts')} | {r.get('import s', r.get('update s'))} | {r.get('peak MB (with helpers)')} |")
