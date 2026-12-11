"""Study 0590 – run the finder on the test models' caches and score it against their known joints.

    ~/venv/bin/python tasks/0590/proto/score.py <cache root> [model …] [--names] [--json out.json]

<cache root>/<model>/ = the importer's cache (``step_reader.py <step> <dir> --quality draft``). Prints one table row
per model: joints found / wrong kind / wrong / extra (harmless) / missed, axis errors, parts in a wrong body, times.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finder  # noqa: E402
import model as model_mod  # noqa: E402
import truth as truth_mod  # noqa: E402

ANGLE = 3.0      # degrees
OFFSET = 15.0    # mm: a turn axis this close to the truth's line


def link_of(uid: str, links: dict) -> str:
    got = "base"
    for name, rx in links.items():
        if re.search(rx, uid + "#"):
            got = name
    return got


def score(m, res, tr):
    links, either = tr["links"], re.compile(tr["either"])
    part_link = []
    for p in m.parts:
        part_link.append("either" if either.search(p.name) else link_of(p.uid, links))
    body_link = []
    wrong_parts = 0
    for b in res.bodies:
        ls = [part_link[i] for i in b if part_link[i] != "either"]
        if not ls:
            body_link.append("either")
            continue
        best = max(set(ls), key=ls.count)
        body_link.append(best)
        wrong_parts += sum(1 for x in ls if x != best)
    # per link: how many of its parts sit in a body that is not mapped to it
    per_link = {}
    for i, p in enumerate(m.parts):
        L = part_link[i]
        if L == "either":
            continue
        per_link.setdefault(L, [0, 0])
        per_link[L][1] += 1
    body_of = {}
    for k, b in enumerate(res.bodies):
        for i in b:
            body_of[i] = k
    misplaced = 0
    for i in range(len(m.parts)):
        L = part_link[i]
        if L != "either" and body_link[body_of[i]] != L:
            misplaced += 1
            per_link[L][0] += 1
    T = [dict(a=a, b=b, kind=k, o=np.array(o, float), d=np.array(d, float) / np.linalg.norm(d), hit=None)
         for a, b, k, o, d in tr["joints"]]
    rows = []
    for j_i, j in enumerate(res.joints):
        la, lb = body_link[j.a], body_link[j.b]
        row = dict(kind=j.kind, a=la, b=lb, why=j.why, loop=j.loop, status="wrong", angle=None, offset=None,
                   moving=len(j.moving))
        d = j.d / np.linalg.norm(j.d)
        if "either" in (la, lb):
            row["status"] = "extra"
        elif la == lb:
            row["status"] = "wrong"
        else:
            for t in T:
                if {t["a"], t["b"]} != {la, lb}:
                    continue
                ang = math.degrees(math.acos(min(1.0, abs(float(d @ t["d"])))))
                off = None
                if j.kind == "turn" and j.o is not None:
                    w = j.o - t["o"]
                    off = float(np.linalg.norm(w - (w @ t["d"]) * t["d"]))
                ok_axis = ang <= ANGLE and (off is None or off <= OFFSET)
                if t["kind"] != j.kind:
                    if ok_axis and t["hit"] is None:
                        row.update(status="wrong kind", angle=ang, offset=off)
                        t["hit"] = ("wrong kind", j_i)
                    continue
                if not ok_axis:
                    row.update(status="axis off", angle=ang, offset=off)
                    continue
                if t["hit"] is not None and t["hit"][0] == "found":
                    row.update(status="duplicate", angle=ang, offset=off)
                    continue
                row.update(status="found", angle=ang, offset=off)
                if not j.loop and not tr.get("loops"):
                    row["flipped"] = (lb == t["a"])          # moving side named the other way round
                t["hit"] = ("found", j_i)
                break
        rows.append(row)
    found = sum(1 for t in T if t["hit"] and t["hit"][0] == "found")
    out = dict(
        parts=len(m.parts), bodies=len(res.bodies), truth=len(T), found=found,
        wrong_kind=sum(1 for t in T if t["hit"] and t["hit"][0] == "wrong kind"),
        missed=sum(1 for t in T if not t["hit"]),
        wrong=sum(1 for r in rows if r["status"] in ("wrong", "axis off", "duplicate")),
        extra=sum(1 for r in rows if r["status"] == "extra"),
        angle_max=max([r["angle"] for r in rows if r["status"] == "found"] or [0.0]),
        offset_max=max([r["offset"] for r in rows if r["status"] == "found" and r["offset"] is not None] or [0.0]),
        flipped=sum(1 for r in rows if r.get("flipped")),
        misplaced=misplaced, parts_scored=sum(v[1] for v in per_link.values()),
        loops=[l["kind"] for l in res.loops], floating=res.floating,
        missed_list=[f"{t['a']}–{t['b']} {t['kind']}" for t in T if not t["hit"]],
        wrong_list=[f"{r['a']}–{r['b']} {r['kind']} ({r['status']}; {r['why']})" for r in rows
                    if r["status"] in ("wrong", "axis off", "duplicate", "wrong kind")],
        per_link={k: v for k, v in per_link.items() if v[0]},
        times={k: round(v, 3) for k, v in res.times.items()}, pairs=res.pairs, contacts=res.contacts)
    return out, rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("models", nargs="*", default=["gantry", "mill", "cylinder_a", "linkage_a", "sequence",
                                                  "sequence_frame"])
    ap.add_argument("--names", action="store_true")
    ap.add_argument("--json", default="")
    ap.add_argument("--stress-joints", default="")
    a = ap.parse_args(argv)
    results = {}
    for name in a.models:
        m = model_mod.load(os.path.join(a.root, name), name)
        tr = truth_mod.get(name, a.stress_joints)
        res = finder.find(m, names=a.names)
        s, rows = score(m, res, tr)
        s["read_s"] = round(m.read_s, 3)
        results[name] = dict(score=s, rows=rows)
        print(f"{name:15s} parts {s['parts']:5d} bodies {s['bodies']:4d}  truth {s['truth']:2d}  found {s['found']:2d}"
              f"  wrong-kind {s['wrong_kind']}  missed {s['missed']}  wrong {s['wrong']}  extra {s['extra']}"
              f"  angle≤{s['angle_max']:.2f}°  offset≤{s['offset_max']:.2f} mm  flipped {s['flipped']}"
              f"  misplaced {s['misplaced']}/{s['parts_scored']}  loops {s['loops']}  t {s['times']['total']:.2f}s")
        for x in s["missed_list"]:
            print("    missed:", x)
        for x in s["wrong_list"]:
            print("    wrong :", x)
        if s["per_link"]:
            print("    misplaced per link:", s["per_link"])
    if a.json:
        def clean(o):
            if isinstance(o, dict):
                return {k: clean(v) for k, v in o.items()}
            if isinstance(o, list):
                return [clean(v) for v in o]
            if isinstance(o, (np.floating,)):
                return float(o)
            if isinstance(o, (np.bool_,)):
                return bool(o)
            return o
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(clean(results), fh, indent=1)


if __name__ == "__main__":
    main()
