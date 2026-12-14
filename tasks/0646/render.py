"""Task 0646: render one edge, today's app or with prototypes, and print one RESULT json line.

    ~/venv/bin/python tasks/0646/render.py --scene quay --sea NORTH_SEA --view main --size 1280x720 --samples 24 \
        --frame 36 --proto wet,foam --out tasks/0646/out/quay_after.jpg
    (--frames 1-48 --fps 12: a clip as numbered JPEGs into the folder of --out)

Protos (proto.py): wet (wet band), foam (edge foam from occlusion below the water), nohullfoam (the app's hull foam
strip hidden), reflect (mirrored rows at the quay wall), shore (depth from the beach: taper, see-through, surf foam,
swash on the sand), light_cycles / light_mnee / light_spec / light_off (the three ways of shallow-water light; off =
shadow rays pass plain), clear (see-through water everywhere the bottom is within reach).
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--sea", default="NORTH_SEA")
    ap.add_argument("--view", default="main")
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--frame", type=int, default=36)
    ap.add_argument("--frames", default="")
    ap.add_argument("--fps", type=int, default=0)
    ap.add_argument("--proto", default="")
    ap.add_argument("--clarity", type=float, default=0.0, help="0 = the ocean type's own")
    ap.add_argument("--depth", type=float, default=0.0)
    ap.add_argument("--motion", action="store_true", help="the app's animation-frame settings (caustics off)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    import bpy
    import scenes
    w, h = (int(v) for v in a.size.split("x"))
    t0 = time.time()
    scene, extra = scenes.build(a.scene, a.sea, w, h, a.samples, view=a.view, clarity=a.clarity, depth=a.depth)
    t_build = time.time() - t0
    t1 = time.time()
    protos = [p for p in a.proto.split(",") if p]
    notes = {}
    if protos:
        import proto
        notes = proto.apply(scene, a.scene, protos, extra) or {}
    t_proto = time.time() - t1
    if a.motion:
        from fresing_render.blender import render
        for k, v in render.MOTION.items():
            if hasattr(scene.cycles, k):
                setattr(scene.cycles, k, v)
    if a.fps:
        scene.render.fps = a.fps
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    frames = [a.frame]
    if a.frames:
        f0, f1 = (int(v) for v in a.frames.split("-"))
        frames = list(range(f0, f1 + 1))
    times = []
    for f in frames:
        scene.frame_set(f)
        out = a.out if len(frames) == 1 else os.path.join(os.path.dirname(a.out), f"{f:04d}.jpg")
        scene.render.filepath = os.path.abspath(out)
        t = time.time()
        bpy.ops.render.render(write_still=True)
        times.append(time.time() - t)
    info = {"scene": a.scene, "sea": a.sea, "view": a.view, "proto": protos, "size": a.size, "samples": a.samples,
            "frame": a.frame if len(frames) == 1 else a.frames, "build_s": round(t_build, 1),
            "proto_s": round(t_proto, 2), "render_s": round(sum(times) / len(times), 1),
            "peak_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), "motion": a.motion,
            "out": os.path.relpath(a.out, os.path.join(HERE, "..", "..")), **notes}
    print("RESULT " + json.dumps(info), flush=True)
    with open(os.path.join(HERE, "results.jsonl"), "a") as fh:
        fh.write(json.dumps(info) + "\n")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
