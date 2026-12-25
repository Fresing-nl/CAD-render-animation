"""Task 0864a: the water's edge before and after, on the invented scenes of study 0646 (quay, hull, pile).

    ~/venv/bin/python tasks/0864a/render.py --scene quay --bft 5 --edge 1 --out x.jpg [--view main] [--frames 1-150]
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "0646"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="quay")
    ap.add_argument("--bft", type=float, default=5.0)
    ap.add_argument("--edge", type=int, default=1)
    ap.add_argument("--view", default="main")
    ap.add_argument("--cam", default="", help="x,y,z,ax,ay,az,lens")
    ap.add_argument("--size", default="640x360")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--frame", type=int, default=36)
    ap.add_argument("--frames", default="")
    ap.add_argument("--fps", type=int, default=25)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    import bpy
    import scenes
    from fresing_render.blender import water_edge, world
    from fresing_render.core import sea as C
    w, h = (int(v) for v in a.size.split("x"))
    scene, extra = scenes.build(a.scene, "NORTH_SEA", w, h, a.samples, view="main")
    s = scene.fresing
    s.live_update = False
    hs, tp, _g = C.wind_sea(a.bft)
    s.sea.hs, s.sea.tp = hs, tp
    s.water_edge = bool(a.edge)
    s.live_update = True
    for ob in extra:
        ob["fr_weather_target"] = 1
    if a.view != "main":
        scenes.set_view(scene, a.scene, a.view)
    if a.cam:
        v = [float(q) for q in a.cam.split(",")]
        scenes._camera(scene, v[:3], v[3:6], v[6])
    scene.render.fps = a.fps
    t = time.time()
    world.apply(scene, s)
    took = time.time() - t
    f0, f1 = (int(q) for q in a.frames.split("-")) if a.frames else (a.frame, a.frame)
    times = []
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        scene.render.filepath = os.path.abspath(a.out if f0 == f1 else os.path.join(a.out, f"{f:04d}.jpg"))
        for _ in range(a.repeat):
            t = time.time()
            bpy.ops.render.render(write_still=True)
            times.append(time.time() - t)
    on = sorted((o.name, [round(v, 2) for v in o[water_edge.ON]]) for o in scene.objects if o.get(water_edge.ON) is not None)
    print("RESULT", json.dumps({"scene": a.scene, "bft": a.bft, "edge": a.edge, "apply": round(took, 2),
                                "times": [round(v, 2) for v in times[:4]], "best": round(min(times), 2), "on": on[:12], "n": len(on)}))


main()
