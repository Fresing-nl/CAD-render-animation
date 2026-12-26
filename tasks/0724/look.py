"""Task 0724: what the runs found so far: python3 look.py <out dirs…> – crashes, hangs, projects that differ after undo /
redo / save, dangling pointers, Python errors. Reads steps.tsv, results.jsonl and the Blender logs."""
import collections
import glob
import json
import os
import re
import sys

n = collections.Counter()
rows, errs = [], collections.defaultdict(set)
for d in sys.argv[1:]:
    ids, lines = {}, collections.defaultdict(list)
    for ln in open(os.path.join(d, "steps.tsv"), errors="replace"):
        r = ln.rstrip("\n").split("\t")
        if len(r) < 4:
            continue
        if r[1] == "CASE":
            ids[int(r[2])] = r[3]
        elif r[1] == "DONE":
            lines[int(r[2])].append((int(r[3]), r[4], r[5] if len(r) > 5 else ""))
        elif r[1] == "ENDCASE":
            n["finished"] += 1
    for ci, ls in lines.items():
        op = next((t for _s, nm, t in ls if nm in ("op", "exec") and "maker" not in t), "")
        same = [(s, t) for s, nm, t in ls if nm == "same"]
        for s, nm, t in ls:
            if nm == "diag" and not t.startswith("0 bad"):
                rows.append(("DANGLING", ids[ci], t[:300]))
                break
        for s, nm, t in ls:
            if t.startswith("STEPERROR") or t == "TIMEOUT" or t.startswith("raised"):
                rows.append((t[:9], ids[ci], f"{nm} {t[:220]}"))
        if "#" not in ids[ci] and len(same) >= 3:
            names = ["did", "undo", "redo", "redo3"]
            for k, (s, t) in enumerate(same):
                if k and t != "SAME":
                    rows.append((names[min(k, 3)], ids[ci], t[:420]))
        elif "#save" in ids[ci]:
            for k, (s, t) in enumerate(same):
                if t != "SAME":
                    rows.append((["at save", "reopen"][min(k, 1)], ids[ci], t[:420]))
    for ln in open(os.path.join(d, "results.jsonl")) if os.path.exists(os.path.join(d, "results.jsonl")) else ():
        r = json.loads(ln)
        n[r["result"]] += 1
        if r["result"] not in ("ok", "quit-ok"):
            rows.append((r["result"].upper(), r["id"], f"exit {r.get('exit')} {r.get('last_steps', [''])[-1][:160]}"))
    for log in glob.glob(os.path.join(d, "blender_*.log")):
        for ch in re.split(r"^\[HUNT\] CASE\t", open(log, errors="replace").read(), flags=re.M)[1:]:
            ci = ch.split("\t", 2)[1].split("\n")[0]
            for m in re.finditer(r"Traceback \(most recent call last\):\n((?:[ ].*\n)+)(\S.*)", ch):
                fr = [x.strip() for x in m[1].splitlines() if x.strip().startswith("File ")]
                errs[(fr[-1].split("fresing_render/")[-1][:90] if fr else "", m[2][:170])].add(ci)
print(dict(n))
for k in sorted(rows):
    print(" · ".join(k))
print("Python errors:")
for (w, e), c in sorted(errs.items(), key=lambda x: -len(x[1])):
    print(f"[{len(c)}] {e} · {w} · {sorted(c)[:3]}")
