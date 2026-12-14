"""Task 0680: the report's charts from the runs. usage: ~/venv/bin/python plots.py <runs dir> <img dir>"""
from __future__ import annotations

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

R, IMG = sys.argv[1], sys.argv[2]
os.makedirs(IMG, exist_ok=True)
S = json.load(open(os.path.join(R, "summary.json")))

# 1. the loop's latency, step by step: PLC (OPC UA test server) vs own logic
steps = [("panel_to_sim", "page → simulator"), ("panel_to_plc_scan", "→ PLC scan has it"),
         ("panel_to_answer_back", "→ PLC answer back"), ("panel_to_joints_set", "→ joints set (frame)"),
         ("panel_to_panel_lamp", "→ panel lamp")]
fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=150)
w = 0.38
for j, (run, label, col) in enumerate((("gantry_plc", "simulated PLC (OPC UA, 10 ms scan)", "#3b6ea5"),
                                       ("gantry_own", "own logic in the simulator", "#9a7b2f"))):
    med = [S[run][k]["median"] for k, _ in steps]
    p95 = [S[run][k]["p95"] for k, _ in steps]
    xs = [i + (j - 0.5) * w for i in range(len(steps))]
    ax.bar(xs, med, w, color=col, label=label + " – median")
    ax.scatter(xs, p95, color="black", marker="_", s=180, zorder=3, label="95 %" if j == 0 else None)
ax.set_xticks(range(len(steps)), [s for _, s in steps], fontsize=8)
ax.set_ylabel("ms after the click")
ax.set_title("Button on the panel → PLC → model (test gantry, this web machine)", fontsize=10)
ax.legend(fontsize=7, frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "latency.png"))

# 2. the crane: trolley speed, the swing, the rope's pull
L = json.load(open(os.path.join(R, "crane_plc", "log.json")))
fr = L["frames"]
t = [r["t"] for r in fr]
fig, axs = plt.subplots(3, 1, figsize=(7.2, 5.0), dpi=150, sharex=True)
axs[0].plot(t, [r["v"][1] for r in fr], color="#3b6ea5", lw=1)
axs[0].set_ylabel("trolley\nmm/s", fontsize=8)
axs[1].plot(t, [r["angle"] for r in fr], color="#c0392b", lw=1)
axs[1].set_ylabel("rope angle\n°", fontsize=8)
axs[2].plot(t, [r["tension_kN"] for r in fr], color="#555", lw=1)
axs[2].set_ylabel("rope pull\nkN", fontsize=8)
axs[2].set_ylim(12, 17)
axs[2].set_xlabel("s")
pics = L.get("pictures", [])
for a in axs:
    for p in pics:
        a.axvline(p, color="#999", lw=0.6, ls=":")
    a.spines[["top", "right"]].set_visible(False)
presses = L["presses"]
t0e = fr[0]["te"] - fr[0]["t"]
for p in presses:
    if p["what"] == "EStop_OK" and p["down"] is False:
        axs[0].annotate("E-stop", (p["t0"] - t0e, 0), fontsize=7, color="#c0392b")
axs[0].set_title("Test crane, 1.5 t on 1.1–1.7 m of rope: the load swings on when the trolley stops", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "crane_swing.png"))
print("charts written")
