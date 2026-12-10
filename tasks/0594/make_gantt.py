"""Task 0594: the prototype cell's timetable as one SVG (and a PNG of it) – a lane per machine, a bar per piece of
work (coloured by the block it is for; grey = no block), a thin line where the machine waits for a signal.

usage: python3 tasks/0594/make_gantt.py <timetable.json> <out folder>
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from html import escape

LANES = ["INFEED", "ROBOT", "MILL", "OUTFEED"]
NAMES = {"INFEED": "Infeed belt", "ROBOT": "Robot", "MILL": "Mill", "OUTFEED": "Outfeed belt"}
COL = {1: "#257de0", 2: "#f47230", 0: "#9c9c9c"}     # slot 1, slot 2 of the reference palette; grey = no block
SHORT = {"PICK_IN": "pick", "LOAD_A": "load", "LOAD_B": "out", "UNLOAD_A": "in", "UNLOAD_B": "unload",
         "PLACE_OUT": "place", "HOME_OUT": "home"}


def block_of(rows):
    """Which block each row works for: named in its text, else by the robot's / mill's cycle."""
    out, cyc = [], {"ROBOT": 0, "MILL": 0}
    for r in rows:
        m = re.search(r"block (\d)", r["what"])
        if m:
            out.append(int(m.group(1)))
            continue
        if r["machine"] == "ROBOT" and r["what"] == "PICK_IN":
            cyc["ROBOT"] += 1
        if r["machine"] == "MILL" and r["what"] == "vise closes":
            cyc["MILL"] += 1
        out.append(cyc.get(r["machine"], 0))
    return out


def svg(tt, W=1000):
    end = tt["end_s"]
    L, R, top, lane_h, bar_h = 110, 20, 46, 46, 22
    H = top + lane_h * len(LANES) + 50
    x = lambda t: L + (W - L - R) * t / end  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         'font-family="IBM Plex Sans, Segoe UI, sans-serif" font-size="12">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{L}" y="18" font-size="14" fill="#191919" font-weight="600">Prototype cell, two blocks: who does '
         f'what when (seconds, {end:.1f} s in all)</text>']
    # legend
    lx = L
    for k, name in ((1, "work for block 1"), (2, "work for block 2")):
        o.append(f'<rect x="{lx}" y="27" width="12" height="10" rx="2" fill="{COL[k]}"/>'
                 f'<text x="{lx + 16}" y="36" fill="#666666">{name}</text>')
        lx += 16 + 7 * len(name) + 24
    o.append(f'<line x1="{lx}" y1="32" x2="{lx + 18}" y2="32" stroke="#666666" stroke-width="2" '
             'stroke-dasharray="3 3"/>'
             f'<text x="{lx + 24}" y="36" fill="#666666">waits for a signal</text>')
    for t in range(0, int(end) + 1, 20):
        o.append(f'<line x1="{x(t):.1f}" y1="{top}" x2="{x(t):.1f}" y2="{top + lane_h * len(LANES)}" '
                 'stroke="#e6e6e6" stroke-width="1"/>'
                 f'<text x="{x(t):.1f}" y="{top + lane_h * len(LANES) + 16}" fill="#666666" '
                 f'text-anchor="middle">{t}</text>')
    for i, m in enumerate(LANES):
        y = top + i * lane_h + (lane_h - bar_h) / 2
        o.append(f'<text x="{L - 10}" y="{y + bar_h / 2 + 4}" fill="#191919" text-anchor="end">{NAMES[m]}</text>')
        for w in tt["waits"]:
            if w["machine"] == m and w["t1"] - w["t0"] > 0.05:
                o.append(f'<line x1="{x(w["t0"]):.1f}" y1="{y + bar_h / 2}" x2="{x(w["t1"]):.1f}" '
                         f'y2="{y + bar_h / 2}" stroke="#666666" stroke-width="2" stroke-dasharray="3 3">'
                         f'<title>{NAMES[m]} waits for "{w["signal"]}": {w["t0"]:.1f}–{w["t1"]:.1f} s</title></line>')
    for r, k in zip(tt["rows"], block_of(tt["rows"])):
        i = LANES.index(r["machine"])
        y = top + i * lane_h + (lane_h - bar_h) / 2
        x0, x1 = x(r["t0"]), x(r["t1"])
        o.append(f'<rect x="{x0 + 1:.1f}" y="{y}" width="{max(x1 - x0 - 2, 1.5):.1f}" height="{bar_h}" rx="3" '
                 f'fill="{COL[k]}"><title>{escape(NAMES[r["machine"]])}: {escape(r["what"])}, '
                 f'{r["t0"]:.1f}–{r["t1"]:.1f} s</title></rect>')
        label = SHORT.get(r["what"], r["what"].replace(" (G-code)", ""))
        if x1 - x0 > 6.5 * len(label) + 8:
            o.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{y + bar_h / 2 + 4}" fill="#ffffff" text-anchor="middle">'
                     f'{escape(label)}</text>')
    o.append(f'<text x="{L}" y="{H - 8}" fill="#666666">Worked out by the cell clock from the robot program, the '
             'G-code program and the belts; the robot has one gripper, so the mill waits while it swaps.</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    tt = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    s = svg(tt)
    p = os.path.join(out, "gantt.svg")
    open(p, "w").write(s)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
          "const pg=await b.newPage({viewport:{width:1000,height:300},deviceScaleFactor:2});"
          f"await pg.goto('file://{os.path.abspath(p)}');"
          f"await pg.locator('svg').screenshot({{path:'{os.path.abspath(os.path.join(out, 'gantt.png'))}'}});"
          "await b.close();})();")
    subprocess.run(["node", "-e", js], check=True)
    print("written", p)


if __name__ == "__main__":
    main()
