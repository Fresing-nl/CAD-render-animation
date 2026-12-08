"""Task 0573: the clip of the prototype's upending (side view + plan view + shares + crane use + the master slider),
and the frames' geometry for the pick page (the page draws the same thing as SVG under its own slider).

    ~/venv/bin/python tasks/0573/experiments.py --clip    # img/upend.mp4, img/upend.gif, img/frame_*.png, frames.json
"""

from __future__ import annotations

import json
import os
import subprocess

import numpy as np

import multi_lift as M

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
C1, C2 = "Crane 1", "Crane 2"
BLUE, ORANGE, GREY = "#2f6db5", "#d07a1f", "#6b7280"


def _outline(Rt, col, r=1.0):
    pts = [(0.0, 0.0, -r), (col.length, 0.0, -r), (col.length, 0.0, r), (0.0, 0.0, r)]
    side = [M.world(Rt, p) for p in pts]
    top = [M.world(Rt, p) for p in [(0.0, -r, 0.0), (col.length, -r, 0.0), (col.length, r, 0.0), (0.0, r, 0.0)]]
    return side, top


def frames(lift, ms) -> list:
    out = []
    for m in ms:
        f = {"p": round(m["p"], 2), "tilt": round(m["tilt"], 2)}
        Rt = m["pose"]
        side, top = _outline(Rt, lift.col)
        f["side"] = [[round(q[0], 3), round(q[2], 3)] for q in side]
        f["top"] = [[round(q[0], 3), round(q[1], 3)] for q in top]
        for k, cr in ((C1, lift.main), (C2, lift.tail)):
            foot, head = cr.boom(m["values"][k])
            hook = m["hooks"][k]
            lugs = [lg.bottom for lg in m["hang"].legs if lg.name.startswith(k)]
            f[k] = {"base": [round(cr.place[0], 3), round(cr.place[1], 3)],
                    "foot": [round(v, 3) for v in foot], "head": [round(v, 3) for v in head],
                    "hook": [round(v, 3) for v in hook], "lugs": [[round(v, 3) for v in q] for q in lugs],
                    "share": round(m["share"][k] / 1000, 3), "angle": round(m["angle"][k], 2),
                    "use": round(next(r for r in m["rows"][k] if r.id == "C1").use or 0.0, 4)}
        f["clear"] = round(m["clear"]["m"], 2)
        out.append(f)
    return out


def _draw(ax_side, ax_top, ax_bar, f, events, lift):
    for ax in (ax_side, ax_top):
        ax.clear()
        ax.set_aspect("equal")
        ax.grid(alpha=0.25)
    ax_side.set_xlim(-10, 40)
    ax_side.set_ylim(-1, 62)
    ax_side.set_title("Side view (x – up)", fontsize=9)
    ax_top.set_xlim(-8, 32)
    ax_top.set_ylim(-20, 6)
    ax_top.set_title("From above", fontsize=9)
    ax_side.axhline(0, color="#8b7355", lw=2)
    ax_side.add_patch(__import__("matplotlib").patches.Polygon(f["side"], closed=True, fc="#c9ced6", ec="#333"))
    ax_top.add_patch(__import__("matplotlib").patches.Polygon(f["top"], closed=True, fc="#c9ced6", ec="#333"))
    for k, col in ((C1, BLUE), (C2, ORANGE)):
        c = f[k]
        foot, head, hook = (np.array(c[n]) for n in ("foot", "head", "hook"))
        ax_side.plot([foot[0], head[0]], [foot[2], head[2]], color=col, lw=3)
        ax_side.plot([head[0], hook[0]], [head[2], hook[2]], color=col, lw=0.8)
        for q in c["lugs"]:
            ax_side.plot([hook[0], q[0]], [hook[2], q[2]], color="#222", lw=0.8)
        ax_side.plot(hook[0], hook[2], "o", color=col, ms=4)
        ax_top.plot([c["base"][0], head[0]], [c["base"][1], head[1]], color=col, lw=3)
        ax_top.add_patch(__import__("matplotlib").patches.Rectangle((c["base"][0] - 2, c["base"][1] - 2), 4, 4,
                                                                    fc=col, alpha=0.35, ec=col))
        ax_top.plot(hook[0], hook[1], "o", color=col, ms=4)
        ax_top.text(c["base"][0], c["base"][1] - 3.5, f"{k} · {lift.main.item if k == C1 else lift.tail.item}",
                    ha="center", fontsize=8, color=col)
    ax_bar.clear()
    ax_bar.set_xlim(0, 100)
    ax_bar.set_ylim(0, 4)
    ax_bar.axis("off")
    ax_bar.add_patch(__import__("matplotlib").patches.Rectangle((0, 3.2), 100, 0.35, fc="#e5e7eb"))
    ax_bar.add_patch(__import__("matplotlib").patches.Rectangle((0, 3.2), f["p"], 0.35, fc="#374151"))
    for e in events:
        ax_bar.plot([e["at"], e["at"]], [3.05, 3.7], color="#b45309", lw=1.5)
        ax_bar.text(e["at"], 3.8, e["name"], fontsize=6.5, ha="center", color="#b45309")
    ax_bar.text(0, 2.65, f"Master slider {f['p']:.0f} %   ·   tilt {f['tilt']:.1f}°   ·   clearance booms "
                         f"{f['clear']:.1f} m", fontsize=8.5)
    for i, (k, col) in enumerate(((C1, BLUE), (C2, ORANGE))):
        c = f[k]
        y = 1.7 - i * 1.0
        ax_bar.text(0, y + 0.25, f"{k}: share {c['share']:.1f} t · rope {c['angle']:.1f}° off plumb", fontsize=8,
                    color=col)
        ax_bar.add_patch(__import__("matplotlib").patches.Rectangle((50, y), 50, 0.45, fc="#f3f4f6", ec="#d1d5db"))
        u = min(1.2, c["use"])
        ax_bar.add_patch(__import__("matplotlib").patches.Rectangle((50, y), 50 * min(1.0, u), 0.45,
                                                                    fc="#16a34a" if u < 0.75 else
                                                                    ("#d97706" if u <= 1 else "#dc2626")))
        ax_bar.plot([50 + 37.5, 50 + 37.5], [y - 0.05, y + 0.5], color="#92400e", lw=0.8)
        ax_bar.text(101, y + 0.1, f"{c['use'] * 100:.0f} %", fontsize=8)


def make(lift, ms, events):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(IMG, exist_ok=True)
    fr = frames(lift, ms)
    ev = [{"at": float(e.at), "name": e.name} for e in events]
    with open(os.path.join(HERE, "frames.json"), "w") as f:
        json.dump({"frames": fr, "events": ev}, f, separators=(",", ":"))
    tmp = os.path.join(IMG, "_frames")
    os.makedirs(tmp, exist_ok=True)
    fig = plt.figure(figsize=(9.6, 6.4), dpi=100)
    gs = fig.add_gridspec(2, 2, height_ratios=[3, 1.25], width_ratios=[1.15, 1])
    a1, a2, a3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])
    fig.suptitle("Task 0573 prototype – Column C-24 (20 t, invented) upended: CC-300 main + AT-100 tailing (SAMPLE "
                 "charts)", fontsize=9)
    for i, f in enumerate(fr):
        _draw(a1, a2, a3, f, ev, lift)
        fig.savefig(os.path.join(tmp, f"f{i:03d}.png"))
        if round(f["p"]) in (0, 30, 60, 85, 100):
            fig.savefig(os.path.join(IMG, f"frame_{round(f['p']):03d}.png"))
    plt.close(fig)
    mp4 = os.path.join(IMG, "upend.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12", "-i", os.path.join(tmp, "f%03d.png"),
                    "-vf", "scale=960:-2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "28", mp4], check=True)
    gif = os.path.join(IMG, "upend.gif")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "10", "-i", os.path.join(tmp, "f%03d.png"),
                    "-vf", "fps=10,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=48[p];[b][p]paletteuse",
                    gif], check=True)
    for n in os.listdir(tmp):
        os.remove(os.path.join(tmp, n))
    os.rmdir(tmp)
    return fr
