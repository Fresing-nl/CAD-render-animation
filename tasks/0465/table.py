"""Study 0465: the runs' results.json side by side as a Markdown table (sizes x lines).

    python3 tasks/0465/table.py <run dir> [<run dir> ...]   (each holds results.json from run_stress.py)
"""
import json
import os
import sys

ROWS = [  # (label, line id, metric, unit)
    ("Parts placed / unique", "stress.model", ("parts placed", "unique parts"), ""),
    ("STEP file MB / made s", "stress.model", ("file", "make"), ""),
    ("Fasteners %", "stress.model", ("fasteners",), ""),
    ("Import Draft s", "stress.import_draft", ("import",), "s"),
    ("  triangles M (Draft)", "stress.import_draft", ("triangles",), ""),
    ("  peak MB app / +helpers", "stress.import_draft", ("peak memory", "peak memory with helper programs"), ""),
    ("Import Normal s", "stress.import_normal", ("import",), "s"),
    ("  from cache (build + sort) s", "stress.import_normal", ("from cache (build + sort)",), "s"),
    ("  triangles M placed / unique", "stress.import_normal", ("triangles", "triangles (unique)"), ""),
    ("  peak MB app / +helpers", "stress.import_normal", ("peak memory", "peak memory with helper programs"), ""),
    ("  reader parse / transfer / mesh s", "ship.stages", ("reader: seconds_parse", "reader: seconds_transfer", "reader: seconds_mesh"), ""),
    ("  Blender meshes / objects / sorting s", "ship.stages", ("Blender: meshes", "Blender: objects", "Blender: sorting"), ""),
    ("Lists: one redraw ms", "stress.lists", ("one redraw of the list",), "ms"),
    ("Hover ms mean / slowest", "stress.select", ("hover, mean", "hover, slowest"), ""),
    ("Solid view first picture s (software GL)", "stress.solid", ("first picture",), "s"),
    ("Live first picture s (CPU)", "stress.live", ("first picture",), "s"),
    ("Joints / make joints s / Build s", "stress.build", ("joints", "make joints", "build"), ""),
    ("Playback ms/frame", "stress.build", ("playback",), "ms"),
    ("Drag ms/step (slowest)", "stress.drag", ("per step", "slowest step"), ""),
    ("Clash s / moments / clashes", "stress.clash", ("clash check", "moments", "clashes"), ""),
    ("  clash peak MB", "stress.clash", ("peak memory",), ""),
    ("Sea: still / moving ms/frame", "ship.sea", ("still, no sea", "moving sea"), ""),
    ("Save s / open s / project MB", "stress.save", ("save", "open", "project file"), ""),
    ("Backup s", "stress.backup", ("backup",), "s"),
    ("Undo s", "stress.undo", ("undo",), "s"),
    ("Cycles still s (960x540 Draft, CPU) / peak MB", "stress.render", ("render", "peak memory"), ""),
    ("EEVEE still s (960x540, software GL) / peak MB", "ship.eevee", ("eevee still", "peak memory"), ""),
    ("Web 3D export s / MB", "stress.web3d", ("export", "file"), ""),
    ("Model update s / parts changed / reused", "stress.update", ("model update", "parts changed", "parts reused"), ""),
    ("  update peak MB app / +helpers", "stress.update", ("peak memory", "peak memory with helper programs"), ""),
]


def fmt(v):
    if isinstance(v, float):
        return f"{v:,.1f}" if abs(v) < 100 else f"{v:,.0f}"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v)


def main(dirs):
    runs = []
    for d in dirs:
        with open(os.path.join(d, "results.json"), encoding="utf-8") as fh:
            r = json.load(fh)
        r["by"] = {ln["id"]: ln for ln in r["lines"]}
        runs.append(r)
    print("| Line | " + " | ".join(r["model"] for r in runs) + " |")
    print("| --- |" + " --- |" * len(runs))
    for label, lid, keys, _u in ROWS:
        cells = []
        for r in runs:
            ln = r["by"].get(lid)
            if ln is None:
                cells.append("–")
            elif ln["status"] != "ok" and ln["status"] != "OK":
                cells.append(f"{ln['status']}: {ln['reason'][:60]}")
            else:
                cells.append(" / ".join(fmt(ln["metrics"].get(k, "–")) for k in keys))
        print(f"| {label} | " + " | ".join(cells) + " |")
    print("| Whole run, minutes | " + " | ".join(fmt(r["minutes"]) for r in runs) + " |")


if __name__ == "__main__":
    main(sys.argv[1:])
