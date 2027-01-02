#!/usr/bin/env python3
"""Read one or compare two Fresing speed recordings. No Blender needed."""
import argparse
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fresing_render.core.speed import MOVES, summary  # noqa: E402


def read(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            with z.open("speed.json") as f:
                raw = f.read(64_000_001)
    else:
        with open(path, "rb") as f:
            raw = f.read(64_000_001)
    if len(raw) > 64_000_000:
        raise ValueError("too large")
    d = json.loads(raw)
    if d["format"] != 1:
        raise ValueError("unknown format")
    return d


def metrics(d):
    s = d.get("summary") or summary(d)
    m = {"Seconds": d["seconds"], "Pictures": len(d["frames"]), "Waits over 50 ms": len(d["waits"]),
         "Longest wait (ms)": max((w[1] for w in d["waits"]), default=0),
         "Redraw requests": sum(row[2] for row in d["redraws"])}
    if d["frames"]:
        m["Views"] = len({row[1] for row in d["frames"]})
        m["Peak draw (ms)"] = max(row[2] for row in d["frames"])
        m["Live pictures"] = sum(row[6] == "live" for row in d["frames"])
        m["Likely Live restarts"] = sum(row[9] for row in d["frames"])
    for k, title in MOVES.items():
        if k in s["fps"]:
            m[title + " (pictures/s)"] = s["fps"][k]
    for key in sorted({k for t, r in d["resources"] for k in r}):
        m["Peak " + key] = max(r.get(key, 0) for t, r in d["resources"])
    m.update(d.get("project", {}))
    return m


def table(files):
    a, *rest = map(metrics, files)
    b = rest[0] if rest else {}
    print(f"{'Measure':32} {'First':>12}" + (f"{'Second':>12}{'Change':>12}" if rest else ""))
    for name in dict.fromkeys([*a, *b]):
        delta = f"{b[name]-a[name]:+.2f}" if name in a and name in b else "-"
        print(f"{name:32} {a.get(name, '-'):>12}" + (f"{b.get(name, '-'):>12}{delta:>12}" if rest else ""))
    for i, d in enumerate(files, 1):
        s = d.get("summary") or summary(d)
        print(f"\n{i}  {d.get('version', '')}  {s['line']}")
        for view, width, height, mode, device in sorted({(f[1], *f[3:5], *f[6:8]) for f in d["frames"]})[:20]:
            print(f"View {view}  {width} × {height}  {mode}  {device}")
        print("    At (s)    Wait (ms)  Longest share")
        for t, ms, title, parts in s["worst"]:
            print(f"{t/1000:10.2f} {ms:12.2f}  {title} ({parts[title]:g} ms)")
        for area, caller, n in d["redraws"][:10]:
            print(f"{n:10} redraws      {area}  {caller}")
        for key in ("at_capacity", "frame_stride", "shares_trimmed"):
            if d.get(key):
                print(key, d[key])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first")
    p.add_argument("second", nargs="?")
    args = p.parse_args()
    try:
        table([read(path) for path in (args.first, args.second) if path])
    except (OSError, KeyError, ValueError, TypeError, zipfile.BadZipFile) as exc:
        p.error(f"Cannot read recording ({exc})")
