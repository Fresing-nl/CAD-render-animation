"""The clip of what moves on the eight kinds of task 0894f: <out>/clip.mp4. It goes to the private repository of clips, never into this one (tasks/CLIP-REVIEW.md).

    ~/venv/bin/python tasks/0894/clip_f.py --out <scratch> [--jobs 4] [--every 1] [--only cp,hr]      # the pictures, then the clip
    ~/venv/bin/python tasks/0894/clip_f.py --out <scratch> --join

Every picture is made from the body itself, drawn as it stands at that moment (``stance`` of each body), so rams, ropes and hoses go along.
"""
import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
FPS = 12
LOOK = "cab=day !colour level=close"
# shot: (seconds, body and choices, what is written in the picture, {module: [(second, stance), …]})
SHOTS = {
    "cp": (9, f"cherry_picker axles=6x2 length=6.4 ready=yellow @cam=30,22,4,3.5,0,11.5,24 {LOOK}", "Cherry picker: legs out, boom up, turned, arm and basket out",
           {"cherry_picker": [(.4, (0,) * 9), (1.8, (0, 0, 0, 0, 0, 0, 0, 1, 0)), (2.6, (0, 0, 0, 0, 0, 0, 0, 1, 1)), (4.6, (0, 62, 0, 60, 0, 40, 0, 1, 1)), (6.6, (152, 62, 0, 205, 0, 150, 0, 1, 1)), (8.4, (152, 62, .25, 205, .3, 150, 0, 1, 1))]}),
    "sb": (6, f"slide_bed axles=4x2 length=6.2 ready=yellow @cam=15,6.5,2.6,6.2,0,.2,30 {LOOK}", "Sliding bed: back, then down to the road",
           {"slide_bed": [(.4, (0, 0, 0, 0, 0)), (2.9, (1, 0, .4, 0, 0)), (3.4, (1, 0, 1, 0, 0)), (5.4, (1, 1, 1, 0, 0))]}),
    "sbf": (4, f"slide_bed axles=4x2 length=6.2 ready=yellow @cam=12.4,4.4,1.4,6.6,0,.0,34 {LOOK}", "Its fork for a second car",
            {"slide_bed": [(.4, (0, 0, 0, 0, 0)), (2.0, (0, 0, 0, 1, 0)), (3.4, (0, 0, 0, 1, .75))]}),
    "hr": (8, f"heavy_recovery axles=8x4 length=6.8 ready=white_red @cam=14.5,6.4,2.4,5.6,0,.6,30 {LOOK}", "Heavy recovery: underlift down and out, legs, boom up and out",
           {"heavy_recovery": [(.4, (0, 0, 0, 0, .16, 90, 0, 0, 0, 0)), (2.2, (0, 0, 0, 0, .16, 0, 0, 0, 0, 0)), (3.6, (0, 0, 0, 0, .16, 0, .30, .82, 0, 0)), (4.8, (0, 0, 0, 0, .16, 0, .30, .82, 1, 1)), (7.4, (0, 22, .5, 0, 1.7, 0, .30, .82, 1, 1))]}),
    "hrt": (8, f"heavy_recovery boom=turning axles=8x4 length=7.6 ready=orange @cam=16,10,3.4,5,-.5,2.0,25 {LOOK}", "The turning boom: legs to the side, up, round, out",
            {"heavy_recovery": [(.4, (0, 0, 0, 0, .16, 90, 0, 0, 0, 0)), (1.8, (0, 0, 0, 0, .16, 90, 0, 0, 1, 1)), (3.4, (0, 38, 0, 0, .5, 90, 0, 0, 1, 1)), (5.6, (68, 38, 0, 0, .5, 90, 0, 0, 1, 1)), (7.4, (68, 38, .7, 0, 2.4, 90, 0, 0, 1, 1))]}),
    "tt": (6, f"tow_truck axles=4x2 length=4.4 ready=blue_yellow @cam=8.8,-3.4,1.9,4.4,0,.0,34 {LOOK}", "Tow truck: wheel lift down, out, its arms close round the tyres",
           {"tow_truck": [(.4, (0, 0, .10, 90, 0, 0)), (2.6, (0, 0, .10, -3, 0, 0)), (4.0, (0, 0, .10, -3, .55, 0)), (5.4, (0, 0, .10, -3, .55, 1))]}),
    "ttb": (4, f"tow_truck axles=4x2 length=4.4 ready=blue_yellow @cam=9.6,5.6,2.4,3.8,0,.9,32 {LOOK}", "Its boom",
            {"tow_truck": [(.4, (0, 0, .10, 90, 0, 0)), (2.0, (17, 0, .4, 90, 0, 0)), (3.5, (17, 1.0, 1.7, 90, 0, 0))]}),
    "rw": (7, f"road_works axles=4x2 length=5.4 ready=orange board=left rear=crash_cushion @cam=15.4,6,3.2,6.0,0,1.0,31 {LOOK}", "Road works: the board up, the arrow on, the cushion down",
           {"road_works": [(.4, (0, 0)), (2.2, (1, 0)), (2.3, (1, 0)), (2.31, (1, 1))], "crash_cushion": [(2.8, (0,)), (6.4, (1,))]}),
    "rww": (5, f"road_works axles=4x2 length=5.4 ready=orange board=left rear=crash_cushion:kind~whole @cam=15.4,6,3.2,6.0,0,1.0,31 {LOOK}", "The other cushion comes down whole",
            {"road_works": [(0, (1, 1))], "crash_cushion": [(.5, (0,)), (4.4, (1,))]}),
    "hb": (6, f"hot_box axles=4x2 length=4.6 ready=orange @cam=9.0,4.4,3.0,3.5,0,.4,32 {LOOK}", "Pothole mender: lids open, chute and plate down",
           {"hot_box": [(.4, (0, 90, 0, 0, 0, 0)), (2.2, (1, 90, 0, 0, 0, 0)), (4.2, (1, 0, 0, 0, 0, 0)), (5.5, (1, 0, 0, 1, 0, 0))]}),
    "ts": (5, f"tar_sprayer axles=4x2 length=5.6 ready=alu_orange @cam=11,-5.4,2.0,5.0,0,.3,32 {LOOK}", "Tar sprayer: bar down, its ends out",
           {"tar_sprayer": [(.4, (0, 0)), (2.0, (1, 0)), (4.2, (1, 1))]}),
    "rm": (5, f"road_marking axles=6x2 length=6.6 ready=white left=marking_guns front=sight_arm @cam=-5.6,7.4,1.8,1.0,0,.1,34 {LOOK}", "Road marking: the spray unit down, the sighting arm out",
           {"marking_guns": [(.5, (0,)), (2.2, (1,))], "sight_arm": [(2.4, (0,)), (4.2, (1,))]}),
}


def at(keys, s):
    """The stance at second ``s``: each move starts and stops softly."""
    if s <= keys[0][0]:
        return tuple(keys[0][1])
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if s < b:
            t = (1 - math.cos(math.pi * (s - a) / (b - a))) / 2
            return tuple(x + (y - x) * t for x, y in zip(p, q))
    return tuple(keys[-1][1])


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
    todo = [(s, k) for s, (sec, *_r) in SHOTS.items() if not o.only or s in o.only.split(",") for k in range(0, sec * FPS, o.every)]
    if o.part:
        import bpy  # noqa: F401  (brings mathutils)
        import truck_special_sheet as sheet
        from fresing_render.core.vehicles import modular
        i, n = map(int, o.part.split("/"))
        now = {}
        sheet.keep(but=("cherry_picker", "slide_bed", "heavy_recovery", "tow_truck", "road_works", "crash_cushion", "hot_box", "tar_sprayer", "marking_guns", "sight_arm"))
        read = {"road_works": lambda p: (p[0], "left" if p[1] else "off"), **{q: lambda p: p[0] for q in ("crash_cushion", "marking_guns", "sight_arm")}}
        modular.Values.stand = property(lambda v: v.__dict__.get("stand") or now.get(v._module.id))
        stood = lambda s, k: [at(keys, k / FPS) for keys in SHOTS[s][3].values()]                     # noqa: E731
        todo = [(s, k) for s, k in todo if not k or o.every > 1 or stood(s, k) != stood(s, k - 1)]     # what stands still is drawn once (``main`` copies it)
        for s, k in todo[i::n]:
            if not (out / f"{s}_{k:03d}.jpg").is_file():
                now.clear()
                now.update({m: read.get(m, tuple)(at(keys, k / FPS)) for m, keys in SHOTS[s][3].items()})
                sheet.picture(SHOTS[s][1], str(out / f"{s}_{k:03d}.jpg"), o.width, 6)
        return 0
    if not o.join:
        ps = [subprocess.Popen([sys.executable, __file__, "--out", str(out), "--width", str(o.width), "--every", str(o.every), "--only", o.only, "--part", f"{i}/{o.jobs}"], stdout=subprocess.DEVNULL) for i in range(o.jobs)]
        if any([p.wait() for p in ps]):
            return 1
        if o.every > 1:
            return 0
    for s, (sec, *_r) in SHOTS.items():
        for k in range(1, sec * FPS):
            q = out / f"{s}_{k:03d}.jpg"
            if not q.is_file():
                shutil.copy(out / f"{s}_{k - 1:03d}.jpg", q)
    parts = []
    for s, (_sec, _t, said, _k) in SHOTS.items():
        q = out / f"{s}.mp4"
        said = said.replace(":", r"\:").replace(",", r"\,")
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(out / f"{s}_%03d.jpg"), "-vf",
                               f"drawtext=text='{said}':x=16:y=16:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8", "-pix_fmt", "yuv420p", "-crf", "24", str(q)])
        parts.append(q)
    (out / "list.txt").write_text("".join(f"file '{q}'\n" for q in parts))
    clip = out / "clip.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(out / "list.txt"), "-c", "copy", "-movflags", "+faststart", str(clip)])
    print(clip, clip.stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
