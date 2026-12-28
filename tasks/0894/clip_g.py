"""The clip of what moves on the three trucks of task 0894g: <out>/clip.mp4. It goes to the private repository of clips, never into this one (tasks/CLIP-REVIEW.md).

    ~/venv/bin/python tasks/0894/clip_g.py --out <scratch> [--jobs 4] [--every 1] [--only drums]      # the pictures, then the clip
    ~/venv/bin/python tasks/0894/clip_g.py --out <scratch> --join

Every picture is made from the body itself, drawn as it stands at that moment (so rams and chains go along); what only turns goes about its own hinge.
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
FPS = 12
ease = lambda t: (1 - math.cos(math.pi * min(1, max(0, t)))) / 2                                   # noqa: E731
LOOK = "guards=metal !colour level=close"
# shot: (seconds, body and choices, what is written in the picture)
SHOTS = {
    "drums_fetch": (6, f"cable_drums drum=2.2 machine=grey pose=lift @cam=11.8,7.4,1.2,4.5,0,1.0,27 {LOOK}", "The arms take a drum of 2.20 m from the ground"),
    "drums_pay": (4, f"cable_drums pose=work carries=one sheath=red @cam=10.4,5.6,1.5,5.0,0,.85,32 {LOOK}", "Paying out: the drum turns"),
    "winch_work": (6, f"winch pose=work @cam=9.3,3.9,1.3,3.6,0,-.10,36 {LOOK}", "Spade down, then the capstans pull and the rope is stored"),
    "winch_guide": (4, f"winch pose=work @cam=3.6,-2.6,1.7,2.3,0,.6,34 {LOOK}", "The guide lays the rope turn beside turn (three times as fast)"),
    "workshop_open": (5, f"workshop style=flaps doors=open @cam=11.5,8.0,.9,2.1,0,.95,34 {LOOK}", "Flaps up, steps down"),
    "workshop_lockers": (4, f"workshop style=lockers doors=open @cam=5.2,7.8,1.3,2.5,.4,1.1,32 {LOOK}", "Lockers and rear doors"),
}


def turned(m, node, amount):
    """Every part of ``node`` taken ``amount`` (degrees or a share of its slide) about its hinge, further than it is drawn."""
    import numpy as np
    h = m.doors[node]
    out = []
    for p in m.parts:
        if p.node == node:
            if h.how == "slide":
                p = p.moved(t=tuple(np.asarray(h.far, float) * amount))
            else:
                a = np.asarray({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[h.how] if isinstance(h.how, str) else h.how, float)
                K, t = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]), math.radians(amount)
                R = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
                c = np.asarray(h.pivot, float)
                p = p.moved(R, c - R @ c)
        out.append(p)
    m.parts = out


def one(shot, k, out, width):
    import bpy  # noqa: F401
    import truck_special_sheet as sheet
    from fresing_render.core.vehicles import truck_frame as F
    from fresing_render.core.vehicles.bodies import cable_drums as C, winch as W, workshop as S
    seconds, text, _said = SHOTS[shot]
    t = k / (seconds * FPS - 1)
    first = F.make

    def make(sp, level="close", *a, **kw):
        m = first(sp, level, *a, **kw)
        s = t * seconds
        if shot == "drums_pay":
            turned(m, "drum_1", -28 * s)
        elif shot.startswith("winch"):
            pull = max(0.0, s - 2.2) if shot == "winch_work" else 3 * s
            if shot == "winch_work":
                turned(m, "anchor", ease(s / 2.0) - 1)
                left = (1 - ease(s / 2.0)) * abs(m.doors["anchor"].far[2])                              # how far the spade still has to go: its teeth are 0.28 m in the ground at the end
                grown = min(1.0, max(0.0, 1 - left / .28))
                m.parts = [p.moved(t=(0, 0, -.16 * (1 - grown))) if p.name.startswith("HEAP") else p for p in m.parts if grown > 0 or not p.name.startswith("HEAP")]
            for n in [n for n in m.doors if n.startswith("capstan")]:
                turned(m, n, 40 * pull)
            turned(m, "sheave_wheel", 60 * pull)
            turned(m, "rope_drum", 30 * pull)
        return m
    F.make = make
    if shot.startswith("winch"):                                                                  # guide and rope go along: one rope's width for each turn of the drum
        stood = W.slack
        W.slack = lambda g: (stood(g)[0] - (3 if shot == "winch_guide" else 1) * t * seconds * 30 / 360 * g.dia, stood(g)[1])
    if shot == "drums_fetch":
        C.turned = lambda v, g: -g.angle * (1 - ease((t * seconds - .5) / (seconds - 1.2)))
    if shot.startswith("workshop"):
        S.opened = lambda v: max(.02, ease((t * seconds - .4) / (seconds - 1.2)))
    sheet.picture(text, str(out / f"{shot}_{k:03d}.jpg"), width, 6)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--width", type=int, default=800)
    a.add_argument("--every", type=int, default=1)
    a.add_argument("--only", default="")
    a.add_argument("--part", default="")
    a.add_argument("--join", action="store_true")
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    todo = [(s, k) for s, (sec, *_r) in SHOTS.items() if not o.only or any(s.startswith(q) for q in o.only.split(",")) for k in range(0, sec * FPS, o.every)]
    if o.part:
        i, n = map(int, o.part.split("/"))
        for s, k in todo[i::n]:
            if not (out / f"{s}_{k:03d}.jpg").is_file():
                import bpy  # noqa: F401  (brings mathutils)
                import fresing_render.core.vehicles.truck_frame as F
                from fresing_render.core.vehicles.bodies import cable_drums as C, winch as W, workshop as S
                kept = (F.make, C.turned, S.opened, W.slack)
                one(s, k, out, o.width)
                F.make, C.turned, S.opened, W.slack = kept
        return 0
    if not o.join:
        ps = [subprocess.Popen([sys.executable, __file__, "--out", str(out), "--width", str(o.width), "--every", str(o.every), "--only", o.only, "--part", f"{i}/{o.jobs}"], stdout=subprocess.DEVNULL) for i in range(o.jobs)]
        if any([p.wait() for p in ps]):
            return 1
        if o.every > 1:
            return 0
    clip = out / "clip.mp4"
    parts = []
    for s, (_sec, _t, said) in SHOTS.items():
        q = out / f"{s}.mp4"
        said = said.replace(":", r"\:").replace(",", r"\,")
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(out / f"{s}_%03d.jpg"), "-vf",
                               f"drawtext=text='{said}':x=16:y=h-40:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8", "-pix_fmt", "yuv420p", "-crf", "24", str(q)])
        parts.append(q)
    (out / "list.txt").write_text("".join(f"file '{q}'\n" for q in parts))
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(out / "list.txt"), "-c", "copy", "-movflags", "+faststart", str(clip)])
    print(clip, clip.stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
