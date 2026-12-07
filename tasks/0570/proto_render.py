"""Task 0570: render a prototype background (``proto_layouts.py``) round a model, as the app would build it.

The app's own build is used: ``surroundings.ensure`` with ``core.surroundings.build`` patched for this run to return
the prototype layout (the stored Background stays one of today's: ASSEMBLY for the workshop – hall light, the
cut-away –, QUAY for the outdoor ones – sky light). New materials come from ``protomats.py``. The workshop's crane is
a real model: ``proto_crane.py`` writes its STEP, the app imports it, it is marked scenery and gets its joints with
``joints.create`` / ``set_follows`` (bridge, trolley, hoist, rope pieces). ``--clip`` keys the three joints and
renders frames (bridge → trolley → hoist down and up).

    ~/venv/bin/python tasks/0570/proto_render.py --proto workshop --model crane --out out/proto/workshop.png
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
sys.path.insert(0, HERE)
import render_bg as RB  # noqa: E402  (sets up sys.path, imports bpy and the app)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

BASE = {"workshop": "ASSEMBLY", "drydock": "QUAY", "site": "QUAY", "yard": "QUAY"}


def layout_fn(proto: str, variant: str):
    import proto_layouts as PL
    if proto == "workshop":
        return lambda kind, size, detail="SIMPLE", water_level=0.0: PL.workshop(size, detail)
    if proto == "drydock":
        return lambda kind, size, detail="SIMPLE", water_level=0.0: PL.drydock(size, variant or "deck", detail)
    if proto == "site":
        return lambda kind, size, detail="SIMPLE", water_level=0.0: PL.building_site(size, detail)
    if proto == "yard":
        return lambda kind, size, detail="SIMPLE", water_level=0.0: PL.yard(size, detail)
    raise SystemExit(proto)


def add_crane(scene, fit: dict, out_dir: str) -> tuple:
    """Write, import, mark as scenery and rig the workshop's crane. Returns (root, timings)."""
    import proto_crane as PC
    from fresing_render.blender import build, logic, surroundings
    t0 = time.time()
    step = os.path.join(out_dir, f"crane_{fit['span']:.1f}.step")
    sheet = PC.write(step, fit["span"], fit["rail_z"], fit["lift"])
    t_write = time.time() - t0
    before = set(build.model_roots(scene))
    cam = scene.camera
    t1 = time.time()
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    t_import = time.time() - t1
    scene.camera = cam
    root = next(r for r in build.model_roots(scene) if r not in before)
    for ob in [root] + list(logic.descendants(root)):
        ob[build.PROP_SCENERY] = True
    env = surroundings.root_object()
    root.location = env.location + Vector((fit["runway"] * 0.45, 0.0, 0.0))
    bpy.context.view_layer.update()
    t2 = time.time()
    print("0570: crane imported", round(time.time() - t0, 1), flush=True)
    import faulthandler; faulthandler.dump_traceback_later(40, exit=True)
    PC.rig(scene, sheet, fit["runway"] * 0.95)
    faulthandler.cancel_dump_traceback_later()
    print("0570: crane rigged", round(time.time() - t0, 1), flush=True)
    t_rig = time.time() - t2
    return root, {"crane_write_s": round(t_write, 1), "crane_import_s": round(t_import, 1),
                  "crane_rig_s": round(t_rig, 2), "crane_sheet": sheet}


def key_clip(scene, fit, frames: int) -> list:
    """Bridge travels, then the trolley, then the hook goes down and up: keys on the joints' values."""
    from fresing_render.blender import joints
    j = {n: joints.find(scene, n) for n in ("Bridge", "Trolley", "Hoist")}
    run = fit["runway"] * 0.45
    plan = [  # (frame share, bridge, trolley, hoist)
        (0.00, 0.0, 0.0, 0.0), (0.30, -run * 1.6, 0.0, 0.0), (0.55, -run * 1.6, -fit["span"] * 0.3, 0.0),
        (0.80, -run * 1.6, -fit["span"] * 0.3, fit["lift"] * 0.85), (1.00, -run * 1.6, -fit["span"] * 0.3, 0.6)]
    return [(round(p[0] * (frames - 1)) + 1, p[1], p[2], p[3]) for p in plan], j


def set_pose(scene, j, b, t, h):
    from fresing_render.blender import joints
    joints.set_value(j["Bridge"], b)
    joints.set_value(j["Trolley"], t)
    joints.set_value(j["Hoist"], h)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proto", required=True)
    ap.add_argument("--variant", default="")
    ap.add_argument("--model", default="crane")
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--quality", default="preview")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--view", default="wide")
    ap.add_argument("--cam", default="", help="x,y,z of the camera relative to the machine's floor centre")
    ap.add_argument("--look", default="", help="x,y,z it looks at (same frame)")
    ap.add_argument("--lens", type=float, default=0.0)
    ap.add_argument("--pose", default="", help="workshop: bridge,trolley,hoist values")
    ap.add_argument("--clip", type=int, default=0, help="render this many frames of the crane clip")
    ap.add_argument("--fix", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()

    import protomats
    from fresing_render.core import surroundings as S
    t0 = time.time()
    scene = RB.setup(a.model)
    protomats.install()
    t_import = time.time() - t0
    s = scene.fresing
    s.use_gpu = False
    w, h = (int(v) for v in a.size.split("x"))
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = w, h
    scene.render.resolution_x, scene.render.resolution_y = w, h
    cam = RB.camera(scene, a.view)
    S.build = layout_fn(a.proto, a.variant)
    t1 = time.time()
    s.env_detail = "DETAILED"
    s.background = BASE[a.proto]
    from fresing_render.blender import surroundings
    surroundings.ensure(scene, s)
    t_build = time.time() - t1
    env = surroundings.root_object()
    info = {"proto": a.proto, "variant": a.variant, "model": a.model, "size": a.size, "import_s": round(t_import, 1),
            "build_s": round(t_build, 2)}
    if a.cam:
        o = env.matrix_world.translation
        cam.location = o + Vector([float(v) for v in a.cam.split(",")])
        look = o + Vector([float(v) for v in a.look.split(",")])
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = (look - cam.location).to_track_quat("-Z", "Y")
        if a.lens:
            cam.data.lens = a.lens
    import fixes
    for f in a.fix:
        getattr(fixes, f)(scene)
    j = None
    if a.proto == "workshop":
        import proto_layouts as PL
        mn, mx = surroundings._model_box(scene)
        fit = PL.crane_fit(tuple(float(v) for v in (mx - mn)))
        root, ct = add_crane(scene, fit, os.path.join(HERE, "out", "proto"))
        info.update(ct)
        info["fit"] = fit
        from fresing_render.blender import joints
        j = {n: joints.find(scene, n) for n in ("Bridge", "Trolley", "Hoist")}
        if a.pose:
            b, t, hh = (float(v) for v in a.pose.split(","))
            set_pose(scene, j, b, t, hh)
        # did the background stay as it was built (the crane is scenery: not the machine)?
        print("0570: posed", flush=True)
        surroundings.ensure(scene, s)
        info["env_kept"] = surroundings.root_object() is env and env.get("fr_kind") == "ASSEMBLY"
        crane_obs = [root] + [o for o in scene.objects if o.get("fr_scenery")]
        info["crane_tris"] = RB.tris([o for o in crane_obs if o.type == "MESH"])
    envobs = [ob for ob in scene.objects if ob.get(surroundings.TAG)]
    info["env_objects"] = len(envobs)
    info["env_tris"] = RB.tris(envobs)
    from fresing_render.blender import render
    if a.samples:
        q = render.QUALITY[a.quality]
        render.QUALITY[a.quality] = (a.samples, q[1], q[2])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.clip and j is not None:
        plan, _ = key_clip(scene, info["fit"], a.clip)
        times = []
        base = os.path.splitext(os.path.abspath(a.out))[0]
        for f in range(1, a.clip + 1):
            # interpolate the plan (smooth steps between its rows)
            for (f0, *v0), (f1, *v1) in zip(plan, plan[1:]):
                if f0 <= f <= f1:
                    u = (f - f0) / max(1, f1 - f0)
                    u = u * u * (3 - 2 * u)
                    vals = [x0 + (x1 - x0) * u for x0, x1 in zip(v0, v1)]
                    break
            set_pose(scene, j, *vals)
            r = render.render_still(scene, s, a.quality, filepath=f"{base}_{f:03d}.png")
            times.append(r["seconds"])
        info["clip_frames"] = a.clip
        info["clip_s_per_frame"] = round(sum(times) / len(times), 1)
    elif not a.no_render:
        r = render.render_still(scene, s, a.quality, filepath=os.path.abspath(a.out))
        info["render_s"] = r["seconds"]
    info["peak_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    print("RESULT " + json.dumps(info), flush=True)


if __name__ == "__main__":
    main()
