"""Task 0646: what a frame change costs with and without the prototypes (Geometry Nodes on the sea are worked out at
every frame while playing and before every render frame). No render; the evaluated sea's point count too.

    ~/venv/bin/python tasks/0646/playback.py --scene quay --proto wet,foam,reflect
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--sea", default="NORTH_SEA")
    ap.add_argument("--proto", default="")
    ap.add_argument("--frames", type=int, default=24)
    a = ap.parse_args(argv)
    import scenes
    scene, extra = scenes.build(a.scene, a.sea, 640, 360, 4)
    protos = [p for p in a.proto.split(",") if p]
    if protos:
        import proto
        proto.apply(scene, a.scene, protos, extra)
    scene.frame_set(1)
    scene.frame_set(2)
    times = []
    for f in range(3, 3 + a.frames):
        t = time.perf_counter()
        scene.frame_set(f)
        times.append(time.perf_counter() - t)
    sea = next(o for o in scene.objects if o.get("fr_env") == "sea")
    dg = __import__("bpy").context.evaluated_depsgraph_get()
    n = len(sea.evaluated_get(dg).data.vertices)
    info = {"scene": a.scene, "sea": a.sea, "proto": protos, "frame_ms_median": round(statistics.median(times) * 1000, 1),
            "frame_ms_max": round(max(times) * 1000, 1), "sea_points": n}
    print("PLAYBACK " + json.dumps(info), flush=True)
    with open(os.path.join(HERE, "playback.jsonl"), "a") as fh:
        fh.write(json.dumps(info) + "\n")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
