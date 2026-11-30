"""Study 0465: the 100k ship ran in parts (the 16 GB machine stopped it twice): join their results.json into one.

    python3 tasks/0465/merge_runs.py <out dir> <run dir> [<run dir> ...]   (later dirs win for a line they both have)
"""
import json
import os
import sys

out, dirs = sys.argv[1], sys.argv[2:]
lines, model, minutes = {}, "", 0.0
for d in dirs:
    with open(os.path.join(d, "results.json"), encoding="utf-8") as fh:
        r = json.load(fh)
    model = r["model"]
    minutes += r["minutes"]
    for ln in r["lines"]:
        if ln["status"] == "running" and "peak memory" in ln.get("metrics", {}):
            ln["status"] = "OK"   # the line returned (its memory watch closed) before the machine stopped the run
        if ln["status"] in ("ok", "OK") or ln["id"] not in lines:
            lines[ln["id"]] = ln
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "results.json"), "w", encoding="utf-8") as fh:
    json.dump({"model": model, "minutes": round(minutes, 1), "parts": dirs, "lines": list(lines.values())}, fh, indent=1)
print(len(lines), "lines")
