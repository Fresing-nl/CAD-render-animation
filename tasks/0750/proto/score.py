"""Task 0750: the score table from the runs' JSON (round 1 = tools v1, round 2 = tools v2)."""
import glob
import json
import os
import statistics
import sys

OUT = os.environ.get("FR750_OUT", "/tmp/fr750/out")
MODELS = {"h": "Haiku", "s": "Sonnet", "o": "Opus"}
V = ("right", "wrong", "refused", "asked")


def load():
    rows = []
    for p in sorted(glob.glob(os.path.join(OUT, "r[12]*.json"))):
        d = json.load(open(p))
        r = os.path.basename(p)[:-5]
        rows.append({"run": r, "round": int(r[1]), "model": r[2], "req": int(r[3:5]), "rep": int(r[5:]),
                     "verdict": d["verdict"], "note": d["note"], "calls": d["calls"], "steps": d["steps"],
                     "refused_calls": d["refused_calls"], "seconds": d["seconds"] or 0,
                     "answered": bool(d.get("answer"))})
    return rows


def table(rows, md=False):
    out = []
    for rnd in (1, 2):
        for m in "hso":
            rs = [r for r in rows if r["round"] == rnd and r["model"] == m]
            if not rs:
                continue
            n = {v: sum(1 for r in rs if r["verdict"] == v) for v in V}
            calls = statistics.median(r["calls"] for r in rs)
            secs = statistics.median(r["seconds"] for r in rs)
            wrong = ",".join(str(r["req"]) for r in rs if r["verdict"] == "wrong")
            out.append((rnd, MODELS[m], len(rs), n["right"], n["wrong"], n["refused"], n["asked"], calls, secs, wrong))
    if md:
        lines = ["| tools | model | runs | right | wrong | refused | asked | calls (median) | s (median) | wrong on |",
                 "|---|---|---|---|---|---|---|---|---|---|"]
        lines += [f"| v{a} | {b} | {c} | {d} | {e} | {f} | {g} | {h:g} | {i:g} | {j or '–'} |" for a, b, c, d, e, f, g, h, i, j
                  in out]
        return "\n".join(lines)
    return "\n".join(" ".join(str(x) for x in t) for t in out)


if __name__ == "__main__":
    rows = load()
    print(table(rows, md="--md" in sys.argv))
    if "--wrong" in sys.argv:
        for r in rows:
            if r["verdict"] != "right":
                print(r["run"], r["verdict"], r["note"][:120])
