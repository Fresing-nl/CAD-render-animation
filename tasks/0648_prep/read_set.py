"""Prep P0648: the reader on the invented set (prep branch): made -> read for every shape, turned and moved.
    ~/venv/bin/python tasks/0648_prep/read_set.py   (writes results/read_set.json)"""
import sys, time, json
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, ROOT)
import numpy as np
import make_test_soft as M
from fresing_render.core import soft_parts as S
out = {}
for name in M.SET:
    v, f, n, facts, mat = M.placed(name)
    t = time.perf_counter()
    kind = S.classify(v, f)
    t1 = time.perf_counter()
    row = {"made": facts, "class": kind, "classify_s": round(t1 - t, 2)}
    try:
        t = time.perf_counter()
        r = S.spring(v, f) if facts["kind"] in ("compression", "extension") else (S.bellows(v, f) if facts["kind"] == "bellows" else None)
        row["read_s"] = round(time.perf_counter() - t, 2)
        if r: row["read"] = {k: (round(x, 5) if isinstance(x, float) else x) for k, x in r.items() if k not in ("axis","origin","ref")}
        if r: row["axis_err_deg"] = round(float(np.degrees(np.arccos(min(1, abs(np.dot(r["axis"], mat[:3,2])))))), 3)
    except Exception as e:
        row["error"] = repr(e)
    out[name] = row
    rd = row.get("read", {})
    keys = ["od","od_top","wire","radial","free","turns","active","dead","pitch","solid"] if facts["kind"]!="bellows" else ["od","id","free","folds"]
    print(f"{name:14s} class={kind:8s} {row.get('classify_s')}s axis {row.get('axis_err_deg')}°  {row.get('error','')}")
    for k in keys:
        a = facts.get(k if k!="free" else ("free" if facts['kind']!="bellows" else "length")); b = rd.get(k)
        print(f"    {k:7s} made {a!s:>10.10s}  read {b!s:>10.10s}")
    if rd: print("    ", {k: rd[k] for k in ("kind","ends","section","hand") if k in rd})
json.dump(out, open(os.path.join(os.path.dirname(__file__), "results", "read_set.json"),"w"), indent=1, default=float)
