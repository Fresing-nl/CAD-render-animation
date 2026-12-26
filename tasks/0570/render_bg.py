"""Task 0570: render one of the app's backgrounds round one invented model, as a user gets it.

Runs with Blender 5.2.3 as a Python module (the web machine's venv), Cycles on the processor (4 cores, no graphics
card). Nothing here changes ``fresing_render/``: fixes are prototyped in ``fixes.py`` (``--fix name``) and applied
to the BUILT scene after the app made it.

    ~/venv/bin/python tasks/0570/render_bg.py --model crane --kind ASSEMBLY --detail DETAILED \
        --size 1920x1080 --quality final --out tasks/0570/out/crane_ASSEMBLY.png [--fix hall_light]

Prints one JSON line: build / render seconds, Blender peak memory, the surroundings' triangle count.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

DATA = os.path.join(REPO, "fresing_render", "data")
VIEWS = {                       # camera direction (from the machine towards the camera), lens, margin
    "front": ((1.0, -1.35, 0.55), 35.0, 2.1),
    "wide": ((1.0, -1.1, 0.45), 24.0, 2.6),
    "close": ((1.0, -1.6, 0.35), 50.0, 1.35),
}


def setup(model: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    scene = bpy.context.scene
    scene.fresing.out_folder = os.path.join(HERE, "out", "renders")
    if model == "crane":
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step"),
                                           quality="normal") == {"FINISHED"}
    elif model == "at100":
        from fresing_render.blender import lifting
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-100", "AT-100.json"), (0.0, 0.0, 0.0), 0.0)
        lifting.apply_pose(scene, c, "Working")
    else:
        raise SystemExit(f"unknown model {model}")
    bpy.context.view_layer.update()
    return scene


def model_points(scene):
    from fresing_render.blender import build
    import numpy as np
    parts = [ob for ob in build.iter_parts(scene)]
    mn, mx = build.world_bounds(parts)
    return np.array([[x, y, z] for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])])


def camera(scene, view: str):
    from fresing_render.blender import cameras
    direction, lens, margin = VIEWS[view]
    pts = model_points(scene)
    ob = cameras.add_camera(scene, "ISO", lens, f"0570 {view}", points=pts, margin=margin)
    cameras.fit(ob, scene, Vector(direction).normalized(), margin=margin, points=pts)
    return ob


def tris(objs) -> int:
    n = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        if ob.type != "MESH":
            continue
        ev = ob.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            continue
        me.calc_loop_triangles()
        n += len(me.loop_triangles)
        ev.to_mesh_clear()
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="crane")
    ap.add_argument("--kind", default="ASSEMBLY")
    ap.add_argument("--detail", default="DETAILED")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--quality", default="final")
    ap.add_argument("--samples", type=int, default=0, help="cap the samples (0 = the quality's own)")
    ap.add_argument("--view", default="front")
    ap.add_argument("--fix", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args(argv)

    t0 = time.time()
    scene = setup(a.model)
    t_import = time.time() - t0
    s = scene.fresing
    s.use_gpu = False
    w, h = (int(v) for v in a.size.split("x"))
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = w, h
    scene.render.resolution_x, scene.render.resolution_y = w, h
    cam = camera(scene, a.view)
    t1 = time.time()
    s.env_detail = a.detail
    s.background = a.kind
    from fresing_render.blender import surroundings
    surroundings.ensure(scene, s)
    t_build = time.time() - t1
    t2 = time.time()
    import fixes
    for f in a.fix:
        getattr(fixes, f)(scene)
    t_fix = time.time() - t2
    env = [ob for ob in scene.objects if ob.get(surroundings.TAG)]
    info = {"model": a.model, "kind": a.kind, "detail": a.detail, "fix": a.fix, "size": a.size,
            "import_s": round(t_import, 1), "build_s": round(t_build, 2), "fix_s": round(t_fix, 2),
            "env_objects": len(env), "env_tris": tris(env)}
    if not a.no_render:
        from fresing_render.blender import render
        if a.samples:
            orig = render.QUALITY[a.quality]
            render.QUALITY[a.quality] = (a.samples, orig[1], orig[2])
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        r = render.render_still(scene, s, a.quality, filepath=os.path.abspath(a.out))
        info["render_s"] = r["seconds"]
        info["samples"] = scene.cycles.samples
    info["peak_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    info["camera"] = [round(v, 2) for v in cam.location]
    print("RESULT " + json.dumps(info), flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
