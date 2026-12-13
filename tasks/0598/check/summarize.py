"""Study 0598 – one line per break case from break_it.json, with the tester's flags.

    ~/venv/bin/python tasks/0598/check/summarize.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "break_it.json")))
TOL = {"car": 50, "truck": 100, "crane": 100, "tracked": 100, "tug": 960}
print(f"{'case':72s} pcs/mine  fit mm   form: line mm  apart m (mean/max)  time s (mean/max)  heading deg  seconds rec->form  flags")
for name, r in d.items():
    if name == "extra":
        continue
    tol = next((v for k, v in TOL.items() if k in name), 50)
    flags = [f.split(":")[0] + (": " + f.split(": ", 1)[1][:60] if "CRASH" in f or "HANG" in f else "") for f in r.get("faults", [])]
    f = r.get("form")
    if f:
        if "tug" not in name and f["line_mm_max"] > tol * 1.001 and r["rec"]["line_mm_max"] < 0.5 * tol:
            flags.append("form leaves the driven line")
        if (f.get("heading_same_moment_deg_max_moving") or 0) > 12:
            flags.append("heading wrong")
        if f.get("time_at_same_place_s_max_abs", 0) > 1.0:
            flags.append("timing off")
        if f["notes"] and "tug" not in name:
            flags.append("clamped follower used")
        print(f"{name[:72]:72s} {r['pieces']:2d}/{len(r['my_stretches']):<2d}  {max(r['fit_max_mm'] or [0]):7.1f}  {f['line_mm_max']:9.1f}     "
              f"{f['same_moment_m_mean']:6.2f} /{f['same_moment_m_max']:6.2f}     {f.get('time_at_same_place_s_mean_abs', 0):5.2f} /{f.get('time_at_same_place_s_max_abs', 0):6.2f}"
              f"     {f.get('heading_same_moment_deg_max_moving') or 0:6.1f}     {r['recorded_s']:6.1f} -> {f['seconds']:6.1f}   {'; '.join(sorted(set(flags))) or '-'}")
    else:
        print(f"{name[:72]:72s} {r.get('pieces', 0):2d}/{len(r.get('my_stretches', [])):<2d}  {'':60s}   {'; '.join(sorted(set(flags))) or '-'}")
print()
for name, r in d.get("extra", {}).items():
    print(f"{'FAULT' if r['fault'] else 'ok   '} {name}: {r['fault'] or r['result']}")
