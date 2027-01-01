"""The clip of what moves on the trucks of task 0894e: <out>/clip.mp4. It goes to the private repository of clips, never into this one (tasks/CLIP-REVIEW.md).

    ~/venv/bin/python tasks/0894/clip_e.py --out <scratch> [--jobs 4] [--every 1] [--only side,front]      # the pictures, then the clip

Every picture is the body itself, drawn as it stands at that moment: the angles its nodes are drawn with are taken from the shot's times instead, so rams, hoses and nested parts go along.
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
FPS = 10
LOOK = "guards=metal !colour"
UP = 88.0
# shot: (seconds, body and choices, what is written, {node: [(second, value) …]}, {an angle the body works its rams out with: the node it belongs to})
SHOTS = {
    "side": (6, f"refuse_side pose=grab livery=band @cam=-7.5,-11.0,2.6,1.4,-.6,1.3,46 {LOOK}", "Side loader: a bin from the kerb into the hopper, and back",
             {"arm_turn": [(0, -101), (.4, -101), (2.2, -15), (3.4, -15), (5.2, -101)], "arm_out": [(0, 1), (6, 1)], "hand": [(0, 101), (.4, 101), (2.0, 20), (2.7, 146), (3.2, 146), (3.8, 20), (5.2, 101)]}, {}),
    "side_tip": (4, f"refuse_side pose=tipped livery=band @cam=13.0,-10.0,2.4,4.0,0,2.2,38 {LOOK}", "Side loader: the whole container tips",
                 {"body_tip": [(0, 0), (.8, 0), (3.6, -40)], "rear_door": [(0, 0), (1.4, 66), (4, 66)]}, {-40.0: "body_tip"}),
    "front": (7, f"refuse_front pose=grab livery=arms @cam=-13.5,13.0,2.6,.6,0,2.9,38 {LOOK}", "Front loader: a container over the cab, and back",
              {"front_arms": [(0, 0), (.4, 0), (3.0, -92), (4.0, -92), (6.6, 0)], "forks": [(0, 0), (.4, 0), (3.0, 20), (3.5, -46), (3.8, -46), (4.3, 20), (6.6, 0)],
               "dumpster_lid.L": [(0, 0), (2.9, 0), (3.5, -152), (3.8, -152), (4.5, 0)], "dumpster_lid.R": [(0, 0), (2.9, 0), (3.5, -152), (3.8, -152), (4.5, 0)]}, {0.0: "front_arms"}),
    "drum": (4, f"refuse_drum pose=tipped livery=ring @cam=14.0,11.0,2.2,4.6,0,2.0,42 {LOOK}", "Turning drum: tail up, the drum turns the waste out",
             {"tailgate": [(0, 0), (2.4, UP), (4, UP)], "drum": [(0, 0), (1.6, 0), (4, 90)]}, {UP: "tailgate"}),
    "suction": (4, f"suction_dig pose=tip @cam=13.0,-10.0,2.6,4.0,-.4,1.3,46 {LOOK}", "Suction excavator: emptying to the side", None, {}),
    "sweeper": (4, f"sweeper pose=tipped @cam=10.0,8.0,2.0,2.8,0,1.6,38 {LOOK}", "Road sweeper: tipping", None, {}),
    "vacuum": (4, f"vacuum pose=suck @cam=14.0,-9.0,2.6,5.4,0,1.0,44 {LOOK}", "Sewer truck: boom and reel swing out", {"suction_boom": [(0, -14), (.4, -14), (3.4, -38), (4, -38)], "boom_out": [(0, 0), (.4, 0), (3.4, 1), (4, 1)], "reel_frame": [(0, 0), (.6, 0), (3.0, -100), (4, -100)]}, {}),
    "silo": (4, f"silo style=tipping pose=tipped axles=8x4 @cam=15.5,14.0,2.4,4.0,0,2.7,42 {LOOK}", "Tipping silo", None, {}),
    "food": (4, f"food_waste pose=lift @cam=11.0,8.0,2.2,2.2,0,1.4,46 {LOOK}", "Food waste: two bins", None, {}),
    "food_tip": (3, f"food_waste pose=tipped carries=empty @cam=9.0,6.5,1.6,2.2,0,1.7,32 {LOOK}", "Food waste: tipping", None, {}),
    "feed": (4, f"feed pose=work @cam=17.0,13.0,3.0,5.6,-1.0,2.9,38 {LOOK}", "Animal feed: the auger swings over the silo", None, {}),
    "glass": (3, f"glass_bank pose=tipped carries=empty @cam=12.0,9.0,2.4,4.0,0,2.0,32 {LOOK}", "Glass banks: tipping", None, {}),
    "gritter": (3, f"gritter @cam=7.7,1.1,-.18,4.6,0,-.42,95 {LOOK}", "Gritter: the disc turns", {"disc": [(0, 0), (3, 1080)]}, {}),
}
ease = lambda t: (1 - math.cos(math.pi * min(1, max(0, t)))) / 2                                   # noqa: E731


def at(keys, s):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if s <= b:
            return x + (y - x) * ease((s - a) / (b - a))
    return keys[-1][1]


def one(shot, k, out, width):
    import contextlib
    import importlib
    import bpy  # noqa: F401
    import truck_special_sheet as sheet
    from fresing_render.core.vehicles.bodies import _works as K
    seconds, text, _said, keys, rams = SHOTS[shot]
    s = k / (seconds * FPS - 1) * seconds
    share = ease((s - .4) / (seconds - 1.0))                                                    # a shot without times: everything goes from rest to its place at once
    body = text.split()[0]
    mod = importlib.import_module("fresing_render.core.vehicles.bodies." + ("refuse_more" if body.startswith("refuse_") else body))
    move, turn, rest = K.Works.move, K.turn, {}

    @contextlib.contextmanager
    def noted(self, node, pivot, axis, far, now=0.0):
        rest[node] = now
        with move(self, node, pivot, axis, far, now):
            yield
    if keys is None:                                                                            # how every part lies on the road: that is where it starts from
        from fresing_render.core.vehicles import truck_frame as F
        road = " ".join(w for w in text.split() if not w.startswith(("pose=", "@", "!")))
        K.Works.move = noted
        try:
            F.module("body", body).make(F.FRAME.layout(sheet.spec(road)[0]).body_values())
        finally:
            K.Works.move = move

    def angle(node, now):
        if keys is None:
            return rest.get(node, 0.0) + (now - rest.get(node, 0.0)) * share
        return at(keys[node], s) if node in keys else now

    @contextlib.contextmanager
    def moved(self, node, pivot, axis, far, now=0.0):
        with move(self, node, pivot, axis, far, angle(node, now)):
            yield

    def turned(axis, deg):
        if keys is None:                                                                        # rams are worked out with the angle of what they push
            return turn(axis, deg * share if abs(deg) > 1e-9 and round(float(deg), 6) in tips else deg)
        node = rams.get(round(float(deg), 6))
        return turn(axis, at(keys[node], s) if node else deg)
    tips = {-float(getattr(mod, "TIP", 1e9)), float(getattr(mod, "TILT", 1e9))} | {"feed": {34.0, -34.0}, "sweeper": {78.0}}.get(shot, set())
    K.Works.move = moved
    if hasattr(mod, "turn"):
        mod.turn = turned
    try:
        sheet.picture(text, str(out / f"{shot}_{k:03d}.jpg"), width, 5)
    finally:
        K.Works.move = move
        if hasattr(mod, "turn"):
            mod.turn = turn


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--width", type=int, default=720)
    a.add_argument("--every", type=int, default=1)
    a.add_argument("--only", default="")
    a.add_argument("--part", default="")
    a.add_argument("--join", action="store_true")
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    todo = [(s, k) for s, (sec, *_r) in SHOTS.items() if not o.only or s in o.only.split(",") for k in range(0, sec * FPS, o.every)]
    if o.part:
        i, n = map(int, o.part.split("/"))
        for s, k in todo[i::n]:
            if not (out / f"{s}_{k:03d}.jpg").is_file():
                one(s, k, out, o.width)
        return 0
    if not o.join:
        ps = [subprocess.Popen([sys.executable, __file__, "--out", str(out), "--width", str(o.width), "--every", str(o.every), "--only", o.only, "--part", f"{i}/{o.jobs}"], stdout=subprocess.DEVNULL) for i in range(o.jobs)]
        if any([p.wait() for p in ps]):
            return 1
        if o.every > 1 or o.only:
            return 0
    clip, parts = out / "clip.mp4", []
    for s, (_sec, _t, said, *_r) in SHOTS.items():
        q = out / f"{s}.mp4"
        said = said.replace(":", r"\:").replace(",", r"\,")
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(out / f"{s}_%03d.jpg"), "-vf",
                               f"scale=trunc(iw/2)*2:trunc(ih/2)*2,drawtext=text='{said}':x=16:y=16:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8", "-pix_fmt", "yuv420p", "-crf", "24", str(q)])
        parts.append(q)
    (out / "list.txt").write_text("".join(f"file '{q}'\n" for q in parts))
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(out / "list.txt"), "-c", "copy", "-movflags", "+faststart", str(clip)])
    print(clip, clip.stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
