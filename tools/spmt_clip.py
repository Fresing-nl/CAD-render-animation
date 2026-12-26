"""The clip for the owner's OK (task 0889c): a made-up ship section on stands, a modular transporter drives under it, lifts it, takes it round a corner.

    ~/venv/bin/python tools/spmt_clip.py --out /tmp/clip --shot under --width 960 --samples 8          # the frames of one shot
    ~/venv/bin/python tools/spmt_clip.py --out /tmp/clip --join                                        # all frames -> clip.mp4

The film is the app's own: ``transporter_ways.under`` + ``corner`` and one Build. A shot shows a stretch of it, faster than it really goes (its speed is
written in the picture); beams, stools and stands are plain shapes for this clip (0889d makes them real choices).
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmt_proof as P                                                                        # noqa: E402
import spmt_sheet as S                                                                        # noqa: E402

FPS, LIFTED = 20, 1.42                                                                        # the beams' underside on the stands
P.HEIGHT, P.KEEL = LIFTED, LIFTED + 1.25
# a shot: seconds, how it is told, the camera at its start and end ((place, aim, lens), "with" = goes along with the load)
SHOTS = ("under", "lift", "turn", "corner", "away")


def yard(scene):
    """The section on its stands, the transporter behind it, its steps. -> (item, load, the animation)"""
    import bpy
    from fresing_render.blender import animation, transporter as T, transporter_example as X, transporter_ways as W
    from fresing_render.core.vehicles import spmt_frame as F
    it = T.add(scene, at=(-46.0, 0, 0), lines=20, trains="two", beside="apart", gap=P.GAP, height=1.35, packs=1, pack_at="rear", marks=["numbers"], wear="used", dirt=.22)
    lay = F.FRAME.layout(T.V.spec(it.top))
    before = set(scene.objects)
    y = P.Yard(scene)
    m = P.material
    y.mats = {"blue": m("blue steel", (.018, .085, .33), .42, 0, .22), "timber": m("timber", (.36, .23, .12), .8, 0, .4), "hull red": m("hull red", (.30, .052, .034), .55, 0, .28, (6.0, 2.2)),
              "hull grey": m("hull grey", (.33, .36, .37), .5, 0, .20, (6.0, 2.2)), "inside": m("inside", (.33, .11, .055), .7, 0, .3), "galv": m("galv", (.5, .51, .52), .4, .8),
              "plank": m("plank", (.42, .30, .17), .85, 0, .3), "steel": m("bare steel", (.35, .35, .35), .35, 1), "tensioner": m("tensioner", (.55, .03, .02), .4), "sign": m("sign", (.8, .8, .78), .4)}
    P.hull(y), P.supports(y, lay, 1.6)
    d = P.KEEL + P.DEEP
    P.scaffold(y, P.AFT + .8, P.AFT + 10.4, -4.6, 4.6, d, 2)
    y.done()
    load = bpy.data.objects.new("Ship section", None)
    scene.collection.objects.link(load)
    for o in set(scene.objects) - before - {load}:
        o.parent = load
    xs = [x - lay.t.spacing / 2 for x, _i, _n in lay.xs]
    z = P.Yard(scene)
    z.mats = {"yellow": m("stand yellow", (.62, .40, .03), .5, 0, .2), "timber": y.mats["timber"]}
    for k in (3, 6, 9, 12, 15, 18):
        for s in (1, -1):
            x, w = xs[k], s * (lay.wide / 2 + 1.15)
            z.box("yellow", (.9, .7, .03), (x, w, .015)), z.box("yellow", (.6, .6, .03), (x, w, LIFTED - .075)), z.box("timber", (.5, .5, .06), (x, w, LIFTED - .03))
            for a in (-.24, .24):
                for b in (-.24, .24):
                    z.box("yellow", (.10, .10, LIFTED - .1), (x + a, w + b, (LIFTED - .1) / 2))
                z.rod("yellow", (x + a, w - .24, .15), (x + a, w + .24, LIFTED - .2), .025)
    z.done()
    P.behind(scene)
    W.add_loads(scene, it, [load])
    bpy.context.view_layer.update()
    W.under(scene, it, 14.0)
    W.corner(scene, it, 90.0, 26.0, 4.0, 14.0)
    P.people(scene, [(12.0, -7.6, 150, "PANEL", 0, True), (-8.0, -8.4, 190, "POINTING", 1, False), (-28.0, 7.6, 20, "STANDING", 2, False)])
    a = animation.active(scene)
    got = animation.bake(scene, a)
    print("built", got["frames"], got["warnings"], T.STATS, flush=True)
    steps = {}
    for b in sorted(a.blocks, key=lambda b: b.start):
        steps.setdefault(b.kind, []).append((animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)))
    print(steps, flush=True)
    for o in it.top.children_recursive:                              # the clip shows it in full detail
        if T.V.GROUP in o.modifiers:
            T.V._slot(o.modifiers[T.V.GROUP], "Level").value = 1
    return it, load, steps


def plan(steps, shot):
    """-> (first and last frame of the film, seconds in the clip, camera at the start, camera at the end); a camera = (place, aim, lens, goes along)."""
    (under, away, turn), take = steps["DRIVE"], steps["BED"][-1]
    share = lambda st, u: st[0] + u * (st[1] - st[0])                 # noqa: E731
    return {"under": (share(under, .30), under[1], 6.0, ((6.0, -21.0, 2.6), (-18.0, 0, 3.6), 24, 0), ((3.0, -19.5, 2.2), (-15.0, 0, 4.0), 24, 0)),
            "lift": (share(take, 0.0), take[1], 4.0, ((-1.6, -8.3, 1.05), (-7.0, -4.0, 1.25), 36, 0), ((-1.9, -8.0, 1.05), (-7.0, -4.0, 1.30), 38, 0)),
            "turn": (share(turn, .10), share(turn, .34), 6.0, ((5.5, 8.5, 2.3), (-6.0, 2.0, .9), 26, 1), ((4.5, 9.0, 2.5), (-9.0, 2.0, .9), 26, 1)),
            "corner": (share(turn, .16), share(turn, .80), 8.0, ((56.0, -30.0, 17.0), (12.0, 0.0, 5.0), 33, 0), ((66.0, -16.0, 16.0), (32.0, 18.0, 5.0), 33, 0)),
            "away": (share(turn, .76), share(turn, .99), 5.0, ((29.0, 62.0, 1.7), (37.0, 30.0, 6.0), 27, 0), ((27.0, 63.0, 1.9), (38.0, 33.0, 6.5), 27, 0))}[shot]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--shot", action="append", choices=SHOTS)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--only", type=int, default=0, help="so many frames of each shot, spread over it (a look before the whole render)")
    p.add_argument("--join", action="store_true")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.join:
        return join(a.out)
    import numpy as np
    scene, cam, sun = S.ready(a.samples)
    it, load, steps = yard(scene)
    import bpy
    from mathutils import Euler, Matrix, Vector
    r = scene.render
    r.resolution_x, r.resolution_y, r.use_persistent_data, scene.cycles.max_bounces = a.width, a.width * 9 // 16, True, 5
    sun.rotation_euler = Euler((math.radians(52), 0, math.radians(-38)))
    for shot in a.shot or SHOTS:
        f0, f1, seconds, one, two = plan(steps, shot)
        n = round(seconds * FPS)
        speed = (f1 - f0) / scene.render.fps / seconds
        with open(os.path.join(a.out, f"{shot}.txt"), "w") as fh:
            fh.write(f"{speed:.1f}")
        for i in (range(n) if not a.only else np.linspace(0, n - 1, a.only).round().astype(int).tolist()):
            path = os.path.join(a.out, f"{shot}_{i:04d}.jpg")
            if os.path.isfile(path):
                continue
            u = i / (n - 1)
            f = f0 + u * (f1 - f0)
            scene.frame_set(int(f), subframe=f - int(f))
            e = u * u * (3 - 2 * u)
            at, aim = Vector(one[0]).lerp(Vector(two[0]), e), Vector(one[1]).lerp(Vector(two[1]), e)
            if one[3]:                                               # goes along with the load
                M = load.matrix_world @ Matrix.Translation((0, 0, -load.matrix_world.translation.z))
                at, aim = M @ at, M @ aim
            cam.location, cam.rotation_euler, cam.data.lens = at, (aim - at).to_track_quat("-Z", "Y").to_euler(), one[2] + e * (two[2] - one[2])
            r.filepath = path
            bpy.ops.render.render(write_still=True)
        print(shot, n, f"{speed:.1f} x", flush=True)


def join(out):
    """The shots one after another, each with how much faster it is shown."""
    parts = []
    for shot in SHOTS:
        speed = open(os.path.join(out, f"{shot}.txt")).read()
        text = f"drawtext=text='shown {float(speed):.0f} x as fast':x=24:y=h-44:fontsize=20:fontcolor=white@.85:box=1:boxcolor=black@.35:boxborderw=8"
        part = os.path.join(out, f"{shot}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, f"{shot}_%04d.jpg"), "-vf", text, "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", part], check=True)
        parts.append(part)
    lst = os.path.join(out, "list.txt")
    with open(lst, "w") as fh:
        fh.write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", os.path.join(out, "clip.mp4")], check=True)
    print(os.path.join(out, "clip.mp4"))


if __name__ == "__main__":
    main()
