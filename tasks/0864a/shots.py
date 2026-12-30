"""Task 0864a: a row of pictures of the water's edge from one start of Blender.

    ~/venv/bin/python tasks/0864a/shots.py <folder> <scene>/<view> <bft,bft> <edge,edge> [--size 640x360] [--samples 12]
        [--frame 36] [--repeat 1] [--clip 1-150[:step]] [--name x]
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "0646"))
CAMS = {"quay/wall": ((-104.0, 19.0, -2.2), (-86.0, 8.5, -2.6), 35.0), "quay/ship": ((25.0, 40.0, 3.0), (0.0, 8.0, -4.0), 35.0),
        "quay/near": ((-97.0, 13.0, -2.7), (-91.0, 8.5, -2.8), 35.0),
        "pile/pile": ((22.0, -8.0, 4.0), (30.0, 10.0, 1.0), 45.0), "pile/near": ((20.0, -4.0, 2.2), (29.0, 9.0, 0.2), 50.0),
        "quay/slope": ((-78.0, 17.0, -1.5), (-72.0, 9.0, -2.7), 35.0),
        "quay/kerb": ((-66.0, 14.0, -1.6), (-60.5, 8.5, -2.4), 35.0), "hull/side": ((-20.0, -24.0, 1.5), (-2.0, -9.6, -2.4), 35.0),
        "hull/main": None, "hull/close": None}


def main():
    ap = argparse.ArgumentParser()
    for n in ("out", "shot", "bfts", "edges"):
        ap.add_argument(n)
    ap.add_argument("--size", default="640x360")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--frame", type=int, default=36)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--clip", default="")
    ap.add_argument("--name", default="")
    ap.add_argument("--save", default="")
    ap.add_argument("--caustics", action="store_true")
    a = ap.parse_args()
    import bpy
    import scenes
    from fresing_render.blender import water_edge, world
    from fresing_render.core import sea as C
    kind, view = a.shot.split("/")
    w, h = (int(v) for v in a.size.split("x"))
    scene, extra = scenes.build(kind, "NORTH_SEA", w, h, a.samples)
    s = scene.fresing
    for ob in extra:
        ob["fr_weather_target"] = 1
    scenes._camera(scene, *CAMS[a.shot]) if CAMS[a.shot] else scenes.set_view(scene, kind, view)
    scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = a.caustics
    scene.render.fps = 25
    os.makedirs(a.out, exist_ok=True)
    for bft in (float(v) for v in a.bfts.split(",")):
        for edge in (int(v) for v in a.edges.split(",")):
            s.live_update = False
            s.sea.hs, s.sea.tp = C.wind_sea(bft)[:2]
            s.water_edge = bool(edge)
            s.live_update = True
            t = time.time()
            world.apply(scene, s)
            took = time.time() - t
            f0, f1 = (int(q) for q in a.clip.split(":")[0].split("-")) if a.clip else (a.frame, a.frame)
            for f in range(f0, f1 + 1, int((a.clip + ":1").split(":")[1])):
                scene.frame_set(f)
                name = a.name or f"{kind}_{view}_b{bft:g}_{'after' if edge else 'before'}"
                scene.render.filepath = os.path.abspath(os.path.join(a.out, f"{name}{f'_{f:04d}' if a.clip else ''}.jpg"))
                times = []
                for _ in range(a.repeat):
                    t = time.time()
                    bpy.ops.render.render(write_still=True)
                    times.append(time.time() - t)
            n = sum(1 for o in scene.objects if o.get(water_edge.ON) is not None)
            print(f"RESULT {a.shot} bft {bft:g} edge {edge}: apply {took:.2f} s, render {min(times):.2f} s of {[round(v, 2) for v in times]}, wet things {n}", flush=True)
            if a.save:
                bpy.ops.wm.save_as_mainfile(filepath=a.save)


main()
