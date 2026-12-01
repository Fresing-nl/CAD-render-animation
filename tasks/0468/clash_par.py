"""Study 0468 prototype: the clash check of the ship split over helper processes (windows of frames).

    ~/venv/bin/python tasks/0468/clash_par.py <ship.blend> <ship.joints.json> <work dir> [workers ...]

Blender as a Python module (the repository's app). Opens the ship project from ``prep.py``, makes 0465's 12 joints and
its 10 s Stress animation (``run_stress.py``'s moves), builds it and saves it built; then the app's clash check
(``blender/clash.py``) once in this process, and the same check as windows of frames in N worker processes at once
(``tests/clash_windows_child.py`` – task 0108's proven way: every worker judges each moment exactly as the whole check
does; the whole animation is read once, here, and handed over). Same rows? Time and memory per worker.
"""
import json
import math
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tests"))

import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

BLEND, SHEET, WORK = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
WORKERS = [int(x) for x in sys.argv[4:]] or [4]
os.makedirs(WORK, exist_ok=True)
R: dict = {}


def say(*a):
    print("[clash_par]", *a, flush=True)


def animation_of(scene, seconds=10.0):
    a = scene.fresing.animations.get("Stress") or scene.fresing.animations.add()
    a.name, a.fps, a.tail, a.quality, a.video = "Stress", "25", 0.0, "preview", "MP4"
    while len(a.blocks):
        a.blocks.remove(0)
    want = [(": Slew", 0.0, 0.6, {"to_angle": math.radians(120)}),
            (": Boom luff", 0.2, 0.3, {"to_angle": math.radians(20)}),
            (": Hoist", 0.4, 0.2, {"to_dist": 4.0}),
            (": Carousel turn", 0.0, 1.0, {"to_angle": math.radians(90)}),
            (": A-frame tilt", 0.3, 0.5, {"to_angle": math.radians(-40)}),
            (": Wheel turn", 0.0, 1.0, {"to_angle": math.radians(60)}),
            (": Squeeze", 0.1, 0.3, {"to_dist": -0.05}),
            (": Swing", 0.1, 0.3, {"to_angle": math.radians(90)})]
    for end, start, dur, extra in want:
        for j in scene.fresing.joints:
            if not j.name.endswith(end):
                continue
            b = a.blocks.add()
            b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", j.name, seconds * start, seconds * dur, "LINEAR", False
            for k, v in extra.items():
                setattr(b, k, v)
    return a


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import animation, clash
    from fresing_render.pccheck import stress
    import clash_windows_child as child
    built = os.path.join(WORK, "built.blend")
    if not os.path.isfile(built):
        bpy.ops.wm.open_mainfile(filepath=BLEND)
        sc = bpy.context.scene
        with open(SHEET, encoding="utf-8") as fh:
            n = stress.make_joints(sc, json.load(fh))
        a = animation_of(sc)
        t0 = time.perf_counter()
        frames = animation.bake(sc, a)["frames"]
        say("joints", n, "frames", frames, "build", round(time.perf_counter() - t0, 1))
        bpy.ops.wm.save_as_mainfile(filepath=built)
    bpy.ops.wm.open_mainfile(filepath=built)
    sc = bpy.context.scene
    R["parts"] = sum(1 for o in sc.objects if o.get("fr_kind") == "part")
    t0 = time.perf_counter()
    full = clash.check(sc, store=False)
    R["whole check, one process s"] = round(time.perf_counter() - t0, 1)
    R["whole check rows"] = len(full.rows)
    R["whole check peak MB (this process)"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    say(R)
    whole_rows = sorted({frozenset((r.a, r.b)) for r in full.rows if r.kind == "CLASH"}, key=sorted)
    for w in WORKERS:
        folder = os.path.join(WORK, f"w{w}")
        if os.path.isdir(folder):
            import shutil
            shutil.rmtree(folder)
        os.makedirs(folder)
        t0 = time.perf_counter()
        done = child.check_in_windows(sc, built, folder, n=max(8, 2 * w), workers=w)
        secs = time.perf_counter() - t0
        rows = sum(1 for x in done for k in x["kinds"] if k == "CLASH")
        R[f"{w} workers s"] = round(secs, 1)
        R[f"{w} workers: windows s (each)"] = [round(x["seconds"], 1) for x in done]
        R[f"{w} workers: clash rows (windows, before joining)"] = rows
        say(w, "workers", round(secs, 1), "s")
    R["whole check: clashing pairs"] = len(whole_rows)
    with open(os.path.join(WORK, "clash_par.json"), "w") as fh:
        json.dump(R, fh, indent=1)
    say("DONE", json.dumps(R))


main()
