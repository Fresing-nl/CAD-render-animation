"""Task 0670: sums up hunt_run.py output folders – per case ok / crash / hang / stopped, the Python tracebacks the app
printed during the case (deduplicated by their last line) and the operators that raised.

    python3 tasks/0670/analyze.py <out dir> [<out dir> ...] [--json summary.json]
Works from steps.tsv and the Blender logs, so a run stopped from outside (no results.jsonl lines) still counts.
"""
import collections
import glob
import json
import os
import re
import sys


def tracebacks(text):
    found = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("Traceback (most recent call last)"):
            j = i + 1
            while j < len(lines) and (lines[j].startswith(" ") or lines[j].startswith("Traceback")):
                j += 1
            block = lines[i:j + 1]
            frames = [b.strip() for b in block if b.strip().startswith("File ")]
            last = block[-1][:240] if block else ""
            found.append({"where": frames[-1][:200] if frames else "", "error": last})
    return found


def one(out):
    res = {}
    rj = os.path.join(out, "results.jsonl")
    if os.path.exists(rj):
        for line in open(rj):
            r = json.loads(line)
            res[r["case"]] = r
    steps = [ln.rstrip("\n").split("\t") for ln in open(os.path.join(out, "steps.tsv"), errors="replace")]
    cases, notes, ended = {}, collections.defaultdict(list), set()
    for r in steps:
        if len(r) < 3:
            continue
        if r[1] == "CASE":
            cases[int(r[2])] = r[3]
        elif r[1] == "DONE":
            notes[int(r[2])].append((r[4], r[5] if len(r) > 5 else ""))
        elif r[1] == "ENDCASE":
            ended.add(int(r[2]))
    tbs = collections.defaultdict(list)
    for log in sorted(glob.glob(os.path.join(out, "blender_*.log"))):
        text = open(log, errors="replace").read()
        for ch in re.split(r"^\[HUNT\] CASE\t", text, flags=re.M)[1:]:
            ci = int(ch.split("\t", 1)[0])
            tbs[ci] += tracebacks(ch)
    rows = []
    for ci, cid in sorted(cases.items()):
        r = res.get(ci, {})
        result = r.get("result") or ("ok" if ci in ended else "stopped")
        rows.append({"out": out, "case": ci, "id": cid, "result": result, "exit": r.get("exit"),
                     "last_steps": r.get("last_steps"), "crash": [p for p, _ in r.get("crash", [])],
                     "notes": notes.get(ci, []), "tracebacks": tbs.get(ci, [])})
    return rows


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rows = []
    for out in args:
        rows += one(out)
    # a case run again later (after a stop) counts once: the last
    by = {}
    for r in rows:
        by[r["id"]] = r if r["result"] != "stopped" or r["id"] not in by else by[r["id"]]
    rows = list(by.values())
    c = collections.Counter(r["result"] for r in rows)
    print("cases:", len(rows), dict(c))
    for r in rows:
        if r["result"] not in ("ok", "quit-ok"):
            print(f"  {r['result'].upper():8} {r['id']}  exit={r['exit']}  last={r['last_steps'][-2:] if r['last_steps'] else ''}")
    errs = collections.defaultdict(list)
    for r in rows:
        for t in r["tracebacks"]:
            errs[(t["where"], t["error"])].append(r["id"])
    print("python errors (distinct):", len(errs))
    for (where, err), ids in sorted(errs.items(), key=lambda kv: -len(kv[1])):
        print(f"  [{len(ids)}x] {err[:200]}\n        at {where[:160]}\n        e.g. {', '.join(ids[:4])}")
    raised = collections.Counter()
    for r in rows:
        for name, note in r["notes"]:
            if note.startswith("raised") or note.startswith("STEPERROR"):
                raised[(r["id"].split("@")[0], note[:160])] += 1
    print("operators that raised (an error report or an exception):", len(raised))
    for (op, note), n in sorted(raised.items()):
        print(f"  {op}: {note}")
    if "--json" in sys.argv:
        json.dump(rows, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
