"""Task 0680: the latency numbers from one run. usage: python summarize.py <run dir> [<run dir> …] → JSON per run.

Per panel event (a press or a release): t0 the page's click → t1 the simulator has it → t2 the OPC UA write answered
→ t3 the PLC's scan saw it (server log / own logic) → t4 the PLC's answer (Probe_Echo) is back in the simulator →
t5 the first 60 Hz frame that set the joints from that answer; t_panel = the panel's lamp has the answer.
Per limit switch hit: how long until the PLC's set-point for that axis was 0 back in the simulator, and how far the
axis ran past the switch (the drive's own braking included).
"""
from __future__ import annotations

import json
import os
import statistics
import sys


def q(xs):
    xs = sorted(xs)
    if not xs:
        return None
    return {"n": len(xs), "median": round(statistics.median(xs), 2), "p95": round(xs[min(len(xs) - 1,
                                                                                       int(0.95 * len(xs)))], 2),
            "max": round(xs[-1], 2)}


def one(d):
    L = json.load(open(os.path.join(d, "log.json")))
    seen = {}
    srv = os.path.join(d, "server.jsonl")
    if os.path.exists(srv):
        for line in open(srv):
            r = json.loads(line)
            seen[r["seq"]] = r["plc_seen"]
    P = [p for p in L["presses"] if p.get("written")]
    for p in P:
        if p["seq"] in seen:
            p["t3"] = seen[p["seq"]]
    ms = lambda a, b: [(p[b] - p[a]) * 1000 for p in P if a in p and b in p]  # noqa: E731
    res = {"model": L["model"], "logic": L["logic"], "guard": L["guard"], "events": len(L["presses"]),
           "written": len(P),
           "panel_to_sim": q(ms("t0", "t1")), "write_call": q(ms("t1", "t2")),
           "panel_to_plc_scan": q(ms("t0", "t3")), "panel_to_answer_back": q(ms("t0", "t4")),
           "panel_to_joints_set": q(ms("t0", "t5")), "panel_to_panel_lamp": q(ms("t0", "t_panel"))}
    # limit switches
    outs = L.get("outlog", [])
    fr = L["frames"]
    sw = []
    for e in L["switches"]:
        if not e["hit"]:
            continue
        ax = int(e["switch"][2])
        zero = next((t for t, k, v in outs if k == f"Speed{ax}" and t >= e["t"] and abs(v) < 1e-9), None)
        idx = e["frame"]
        sign = 1 if e["switch"].endswith("Max") else -1
        later = [r["pos"][ax - 1] for r in fr[idx:idx + 120]]
        stop = max(later) if sign > 0 else min(later)
        sw.append({"switch": e["switch"], "speed_at_hit": round(e["v"], 1),
                   "to_setpoint_zero_ms": round((zero - e["t"]) * 1000, 1) if zero else None,
                   "ran_past_switch_mm": round(abs(stop - e.get("at", e["pos"])), 1)})
    res["switches"] = sw
    keys = ["drives_ms", "joints_ms", "swing_ms", "sensors_ms"]
    res["frame_cost_ms"] = {k: q([r[k] for r in fr]) for k in keys}
    res["frame_total_ms"] = q([sum(r[k] for k in keys) for r in fr])
    if fr and "swing_us" in fr[0]:
        res["swing_model_us"] = q([r["swing_us"] for r in fr if r["swing_us"] > 0])
    gaps = [(fr[i + 1]["t"] - fr[i]["t"]) * 1000 for i in range(len(fr) - 1)]
    res["frame_interval_ms"] = q(gaps)
    res["frames"] = len(fr)
    res["cpu_pct_of_one_core"] = round(100 * L["cpu_s"] / L["wall_s"], 1)
    return res


if __name__ == "__main__":
    out = {os.path.basename(d.rstrip("/")): one(d) for d in sys.argv[1:]}
    print(json.dumps(out, indent=1))
