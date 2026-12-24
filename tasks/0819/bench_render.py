"""Task 0819: one picture of wooded land in Cycles – time and memory of the whole program (its peak), a process per case.

    ~/venv/bin/python tasks/0819/bench_render.py <out folder> <side m> [high] [per layer: none] [w=960] [spp=16]

Trees, conifers and bushes painted everywhere at full density (as many as the app's kinds give: ~140,000 per km²),
a clearing of 75 m in the middle. ``none``: the same picture without plants."""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402

OUT, SIDE, FLAGS = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
VAL = dict(f.split("=") for f in FLAGS if "=" in f)


def ram(key):
    return round(next(int(x.split()[1]) for x in open("/proc/self/status") if x.startswith(key)) / 1024)


def site(scene, side, clear=75.0, kinds=("broadleaf", "conifer", "bush"), region="", step=0.0, share=1.0):
    from fresing_render.blender import maker_scatter as MS, maker_terrain as MT
    from fresing_render.core import scatter as S
    from fresing_render.core import terrain as T
    if step and step not in T.STEPS:                    # 0636's 25 km2 stood on a ground with a point every 5 m
        T.STEPS = T.STEPS + (step,)
    step = step if step else 0.5 if side <= 500 else 1.0 if side <= 1000 else 2.0
    t = MT.make(scene, side, side, step)
    x0, y0, x1, y1 = t.rect
    c = ((x0 + x1) / 2, (y0 + y1) / 2)
    big = side > 500
    t.hills(amp=45.0 if big else 7.0, scale=450.0 if big else 70.0, keep_flat=70.0 if big else 30.0, centre=c)
    MT.update(scene)
    ids = [MS.add_layer(scene, k).id for k in kinds]
    if region:
        MS.set_region(scene, region)
    X, Y = t.grid(t._all())
    for lid in ids:
        t.channels[S.PREFIX + lid][:] = (np.hypot(X - c[0], Y - c[1]) > clear).astype(np.float32) * share
    t.touch()
    MT.update(scene)
    return t, c, sum(MS.count(scene, i) for i in ids)


def eyes(t, c, side):
    gz = float(t.height(np.array([c[0]]), np.array([c[1] - 60.0]))[0])
    y = c[1] - 0.42 * side
    return {"stand": ((c[0], c[1] - 65.0, gz + 8.0), 0.0, 0.0),
            "high": ((c[0], y, float(t.height(np.array([c[0]]), np.array([y]))[0]) + min(260.0, side * 0.25)), 0.0, -14.0)}


def camera(scene, eye, yaw, pitch):
    cam = scene.camera
    if cam is None:
        cam = scene.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        scene.collection.objects.link(cam)
    cam.location, cam.rotation_euler = eye, (math.radians(90 + pitch), 0, math.radians(yaw))
    cam.data.lens, cam.data.clip_end = 35.0, 30000.0
    return cam


def light(scene):
    w = scene.world or bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.72, 1.0, 1.0), 0.8
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.angle, s.rotation_euler = 4.0, 0.01, (math.radians(50), 0, math.radians(35))
    scene.collection.objects.link(s)


def main():
    """(the peak is the program's own: ``VmHWM``)"""
    os.makedirs(OUT, exist_ok=True)
    fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    res = {"side_m": SIDE, "flags": FLAGS, "start_mb": ram("VmRSS")}
    t0 = time.perf_counter()
    t, c, n = site(scene, SIDE, kinds=() if "none" in FLAGS else ("broadleaf", "conifer", "bush"), region=VAL.get("region", ""), step=float(VAL.get("step", 0)), share=float(VAL.get("share", 1)))
    res.update(plants=n, made_s=round(time.perf_counter() - t0, 1), made_mb=ram("VmRSS"))
    if "all" in FLAGS:                                  # today's way without its end at 2 km: every plant to the edge
        from fresing_render.blender import maker_scatter as MS
        for ob in MS.layer_objects(scene).values():
            MS.set_input(ob.modifiers[MS.MOD], "Far", 1e6)
    light(scene)
    camera(scene, *eyes(t, c, SIDE)["high" if "high" in FLAGS else "stand"])
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", int(VAL.get("spp", 16)), False
    scene.cycles.device, scene.view_settings.view_transform = "CPU", "AgX"
    r.resolution_x, r.resolution_y, r.resolution_percentage = int(VAL.get("w", 960)), int(VAL.get("w", 960)) * 9 // 16, 100
    peak = {"m": 0.0, "peak": 0.0}

    def st(s, *_):
        for q in str(s).split("|"):
            q = q.strip()
            if q.startswith("Mem:"):
                v = q[4:].split(",")[0].strip()
                peak["m"] = max(peak["m"], float(v[:-1]) * (1024 if v[-1] == "G" else 1))
    bpy.app.handlers.render_stats.append(st)
    name = f"{SIDE:g}_" + ("_".join(FLAGS) or "stand")
    r.filepath = os.path.join(OUT, name + ".png")
    bpy.context.view_layer.update()
    res["before_mb"] = ram("VmRSS")
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    res.update(render_s=round(time.perf_counter() - t0, 1), cycles_mb=round(peak["m"]), peak_mb=ram("VmHWM"))
    print("RESULT", json.dumps(res), flush=True)
    open(os.path.join(OUT, name + ".json"), "w").write(json.dumps(res))
    os._exit(0)


if __name__ == "__main__":
    main()
