"""Task 0724: the "one" cases look.py flags, once more and slowly: Ctrl+Z until the project is as it was, the same number of
Ctrl+Shift+Z back.   python3 confirm.py <jobs folder> <out.json> <out dirs…>"""
import json
import subprocess
import sys

jobs, dest, dirs = sys.argv[1], sys.argv[2], sys.argv[3:]
txt = subprocess.run([sys.executable, __file__.replace("confirm.py", "look.py"), *dirs], capture_output=True, text=True).stdout
ids = {ln.split(" · ")[1] for ln in txt.splitlines() if ln.split(" · ")[0] in ("undo", "redo", "redo3")}
import glob  # noqa: E402

cases = {c["id"]: c for f in glob.glob(jobs + "/*one*.json") for c in json.load(open(f))}
out = []
for i in sorted(ids):
    if i not in cases:
        continue
    st = cases[i]["steps"]
    k = next(n for n, s in enumerate(st) if s == ["same", "A"])
    head = [x for s in st[:k] for x in ([s, ["wait", 1.0]] if s[0] in ("click", "op") or s in ("enter", "esc") else [s])]
    out.append({"id": i, "project": cases[i]["project"],
                "steps": head + [["wait", 1], ["sum", "B"], ["undoto", "A"], ["redoto", "B"], ["undoto", "A"], "diag", "walk"]})
json.dump(out, open(dest, "w"))
print(len(out), sorted(ids))
