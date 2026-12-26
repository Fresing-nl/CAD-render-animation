"""Task 0645: render a model standing on a 360° photo ("Stand on its ground"), as a user gets it, or with a prototype.

Blender 5.2.3 as a Python module (the web machine's venv), Cycles on the processor (4 cores, no graphics card).
Nothing here changes ``fresing_render/``: improvements are prototyped in ``protos.py`` (``--proto name[:arg]``) and
applied to the BUILT scene after the app made it (as study 0570 did).

    ~/venv/bin/python tasks/0645/render_photo.py --model crane --photo factory_yard --res 2k \
        --cam eye --size 1280x720 --samples 128 --out out.png [--proto relief] [--turn 40]

Camera: ``--cam eye`` (at the photo's height, distance fitted), ``high`` (looking down ~30°), or ``D,H[,AZ]`` =
horizontal distance D m from the photo's point (the model's centre), height H m, azimuth AZ degrees (default -55);
the lens is fitted round the model (``--lens`` fixes it). Prints one RESULT JSON line: times, peak memory, camera.
"""
from __future__ import annotations

import argparse
import json
import math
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
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402

DATA = os.path.join(REPO, "fresing_render", "data")
PHOTOS = os.environ.get("FR0645_PHOTOS", "/tmp/claude-0/s/716724851852/scratchpad/photos")


def setup(model: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    scene = bpy.context.scene
    if model in ("crane", "mill"):
        f = {"crane": "test_crane_a.step", "mill": "test_mill.step"}[model]
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, f), quality="normal") == {"FINISHED"}
    elif model == "at100":
        from fresing_render.blender import lifting
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-100", "AT-100.json"), (0.0, 0.0, 0.0), 0.0)
        lifting.apply_pose(scene, c, "Working")
    else:
        raise SystemExit(f"unknown model {model}")
    bpy.context.view_layer.update()
    return scene


def bounds(scene):
    from fresing_render.blender import build
    parts = list(build.iter_parts(scene))
    mn, mx = build.world_bounds(parts)
    return np.array(mn, float), np.array(mx, float)


def place_camera(scene, spec: str, photo_h: float, lens: float, aspect: float, margin: float = 1.12,
                 level: bool = False):
    mn, mx = bounds(scene)
    centre = (mn + mx) / 2
    size = mx - mn
    corners = np.array([[x, y, z] for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])])
    az = math.radians(-55.0)
    if spec == "eye":
        d, h = None, photo_h
    elif spec == "high":
        d, h = None, None
    else:
        vals = [float(v) for v in spec.split(",")]
        d, h = vals[0], vals[1]
        if len(vals) > 2:
            az = math.radians(vals[2])
    target = Vector((centre[0], centre[1], mn[2] + size[2] * 0.42))
    if level and d is not None:          # a level camera (a backplate taken level): aim at the camera's own height
        target = Vector((centre[0], centre[1], h))
    cam_data = bpy.data.cameras.new("0645 cam")
    cam = bpy.data.objects.new("0645 cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0
    cam_data.clip_end = 5000.0

    def aim(loc):
        cam.location = loc
        cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()

    def needed_fov(loc):        # half-angles needed (x, y) for every corner, in the camera's frame
        aim(loc)
        inv = cam.matrix_world.inverted()
        hx = hy = 0.0
        for c in corners:
            p = inv @ Vector(c)
            if p.z > -0.05:
                return 9.0, 9.0
            hx = max(hx, abs(p.x / -p.z))
            hy = max(hy, abs(p.y / -p.z))
        return hx, hy

    tx = 36.0 / (2 * lens)          # tan of the half-angle of the lens, horizontally
    ty = tx / aspect
    if d is None:                   # fit: move out along the direction until the model fits the lens
        elev = math.radians(28.0)
        lo, hi = 0.3, 2000.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if h is None:
                loc = Vector((centre[0] + mid * math.cos(elev) * math.cos(az),
                              centre[1] + mid * math.cos(elev) * math.sin(az), target.z + mid * math.sin(elev)))
            else:
                loc = Vector((centre[0] + mid * math.cos(az), centre[1] + mid * math.sin(az), h))
            hx, hy = needed_fov(loc)
            if hx * margin < tx and hy * margin < ty:
                hi = mid
            else:
                lo = mid
        loc = Vector((centre[0] + hi * math.cos(az), centre[1] + hi * math.sin(az),
                      h if h is not None else target.z + hi * math.sin(math.radians(28.0))))
        if h is None:
            loc = Vector((centre[0] + hi * math.cos(elev) * math.cos(az),
                          centre[1] + hi * math.cos(elev) * math.sin(az), target.z + hi * math.sin(elev)))
        aim(loc)
        cam_data.lens = lens
    else:                           # fixed place: fit the lens round the model (or keep --lens with level)
        loc = Vector((centre[0] + d * math.cos(az), centre[1] + d * math.sin(az), h))
        hx, hy = needed_fov(loc)
        t = max(hx, hy * aspect) * margin
        cam_data.lens = lens if level else max(8.0, min(300.0, 36.0 / (2 * t)))
    return cam


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="crane")
    ap.add_argument("--photo", default="factory_yard")
    ap.add_argument("--res", default="2k")
    ap.add_argument("--photo-file", default="")
    ap.add_argument("--turn", type=float, default=0.0)
    ap.add_argument("--height", type=float, default=1.7, help="Photo taken at (m)")
    ap.add_argument("--cam", default="eye")
    ap.add_argument("--lens", type=float, default=0.0, help="0 = 35 mm (20 mm for the AT-100)")
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--shift-y", type=float, default=0.0, help="camera lens shift (a backplate's horizon off centre)")
    ap.add_argument("--level", action="store_true", help="with --cam D,H: a level camera with the --lens given")
    ap.add_argument("--samples", type=int, default=128)
    ap.add_argument("--proto", action="append", default=[])
    ap.add_argument("--no-ground", action="store_true", help="Stand on its ground off")
    ap.add_argument("--blend", default="", help="save the built scene here too")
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
    lens = a.lens or (20.0 if a.model == "at100" else 35.0)
    cam = place_camera(scene, a.cam, a.height, lens, w / h, level=a.level)
    cam.data.shift_y = a.shift_y
    t1 = time.time()
    path = a.photo_file or os.path.join(PHOTOS, f"{a.photo}_{a.res}.exr")
    assert os.path.isfile(path), path
    s.hdri_path = path
    s.light_rotation = a.turn
    s.photo_height = a.height
    s.photo_ground = not a.no_ground
    s.background = "HDRI"
    from fresing_render.blender import surroundings, world
    surroundings.ensure(scene, s)
    world.apply(scene, s) if hasattr(world, "apply") else None
    t_build = time.time() - t1
    t2 = time.time()
    import protos
    for p in a.proto:
        name, _, arg = p.partition(":")
        getattr(protos, name)(scene, arg) if arg else getattr(protos, name)(scene)
    if a.proto:     # render_still runs world.apply -> surroundings.ensure -> _photo_update again: keep the patches
        world.apply = lambda *_a, **_k: None
    t_proto = time.time() - t2
    mn, mx = bounds(scene)
    info = {"out": os.path.basename(a.out), "model": a.model, "photo": a.photo, "res": a.res, "proto": a.proto, "cam": a.cam, "size": a.size,
            "height": a.height, "turn": a.turn, "import_s": round(t_import, 1), "build_s": round(t_build, 2),
            "proto_s": round(t_proto, 2), "model_size": [round(float(v), 2) for v in (mx - mn)],
            "camera": [round(v, 2) for v in cam.location], "lens": round(cam.data.lens, 1)}
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if not a.no_render:
        from fresing_render.blender import render
        orig = render.QUALITY["final"]
        render.QUALITY["final"] = (a.samples, orig[1], orig[2])
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        r = render.render_still(scene, s, "final", filepath=os.path.abspath(a.out))
        info["render_s"] = r["seconds"]
        info["samples"] = scene.cycles.samples
    info["peak_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    print("RESULT " + json.dumps(info), flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
