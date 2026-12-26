"""Task 0674: the report's tables from ``results/imports.jsonl`` (``time_import.py``'s lines).

    python3 tasks/0674/table.py [results/imports.jsonl]

Stage seconds are summed by name (a stage cut in pieces by a nested clock counts once), Blender's small stages and
"rest of finish_import" go together as "Blender: other". Memory: the stage's peak, Blender alone / with the reader and
its helpers (MB, resident).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results", "imports.jsonl")

ROWS = [
    ("reader: start (Blender's Python starts the reader)", "reader starts"),
    ("reader: parse", "parse (one core)"),
    ("reader: transfer", "transfer: shapes, names, colours (one core)"),
    ("reader: names, tree, part keys", "names, tree, part keys (one core)"),
    ("reader: meshing", "meshing (helpers)"),
    ("reader: write cache", "write cache"),
    ("reader: process ends, cache moved into place", "reader ends, cache in place"),
    ("Blender: cache read + meshes + objects", "Blender: cache read, meshes, objects"),
    ("Blender: sorting rules", "Blender: sorting"),
    ("Blender: welds from the file", "Blender: welds"),
    ("Blender: surroundings", "Blender: surroundings"),
    ("Blender: other", "Blender: other (lock, structure, bounds, camera …)"),
]
MODELS = ["stress", "ship25k", "ship100k", "nurbs200"]


def load():
    out = {}
    with open(SRC) as fh:
        for line in fh:
            d = json.loads(line)
            out[d["label"]] = d          # the last run of a label wins
    return out


def stage_sums(d):
    s: dict = {}
    for name, _a, _b, dur in d["stages"]:
        if name.startswith("Blender") and name not in dict(ROWS):
            name = "Blender: other"
        s[name] = s.get(name, 0.0) + dur
    return s


def main():
    runs = load()
    for mdl in MODELS:
        labels = [f"{mdl}_{c}" for c in ("1core", "2cores", "4cores") if f"{mdl}_{c}" in runs]
        if not labels:
            continue
        first = runs[labels[0]]
        print(f"\n#### {mdl} – {first['step MB']} MB, {first['parts']:,} placed parts, "
              f"{first['reader'].get('unique_parts', 0):,} unique, "
              f"{first['reader'].get('triangles_unique', 0) / 1e6:.2f} M unique triangles, {first['objects']:,} objects\n")
        print("| Stage (s) | " + " | ".join(l.split("_")[1] for l in labels) + " |")
        print("|---|" + "---|" * len(labels))
        sums = [stage_sums(runs[l]) for l in labels]
        for key, name in ROWS:
            vals = [s.get(key, 0.0) for s in sums]
            if max(vals) < 0.05:
                continue
            print(f"| {name} | " + " | ".join(f"{v:.1f}" for v in vals) + " |")
        print("| **whole import** | " + " | ".join(f"**{runs[l]['import s']:.1f}**" for l in labels) + " |")
        print("| helpers used | " + " | ".join(str(runs[l]['reader'].get('mesh_helpers', 0)) for l in labels) + " |")
        print("| part-seconds of meshing / biggest part | " + " | ".join(
            f"{runs[l]['reader'].get('seconds_part_total', 0):.0f} / {runs[l]['reader'].get('seconds_biggest_part', 0):.2f}"
            for l in labels) + " |")
        print("| joints-ready: click boxes + first ray | " + " | ".join(
            f"{runs[l].get('hover', {}).get('boxes s', 0):.2f} + {runs[l].get('hover', {}).get('ray s', 0):.3f}"
            for l in labels) + " |")
        last = runs[labels[-1]]
        print(f"\nMemory peak per stage, {labels[-1].split('_')[1]} (MB: Blender alone / with reader + helpers):\n")
        print("| Stage | Blender | with reader + helpers | programs |")
        print("|---|---|---|---|")
        for key, name in ROWS:
            e = last["memory"].get(key)
            if e:
                print(f"| {name} | {e['own MB']:,} | {e['with reader MB']:,} | {e['programs']} |")
        print(f"| **whole import** | **{last['peak MB']:,}** | **{last['peak MB with reader']:,}** | |")


if __name__ == "__main__":
    main()
