"""Task 0638: one outdoor background round one invented model, as a user gets it – picture, build and render time.

Blender 5.2.3 as a Python module (the web machine: 4 cores, no graphics card, Cycles on the processor). ``--repo``
picks the code, so "before" (a worktree of ``main``) and "after" are timed by the same script from the same camera.

    ~/venv/bin/python tasks/0638/shots.py --model crane --kind SKY --view eye --out /tmp/a.png [--repo <worktree>]

Prints one line ``RESULT {json}``.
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
ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=os.path.abspath(os.path.join(HERE, "..", "..")))
ap.add_argument("--model", default="crane")
ap.add_argument("--kind", default="SKY")
ap.add_argument("--detail", default="DETAILED")
ap.add_argument("--view", default="eye", help="eye | crane | wide | x,y,z,tx,ty,tz,lens (from the machine's middle)")
ap.add_argument("--size", default="1280x720")
ap.add_argument("--quality", default="preview")
ap.add_argument("--set", action="append", default=[], help="a setting: env_look=PLAIN, sun_elevation=20 …")
ap.add_argument("--weather", default="", help="a Weather & time preset")
ap.add_argument("--add", action="append", default=[], help="terrain | workshop | cut | vessel: does it still work with it")
ap.add_argument("--save", default="")
ap.add_argument("--out", default="")
A = ap.parse_args()
sys.path.insert(0, A.repo)

import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

DATA = os.path.join(A.repo, "fresing_render", "data")


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    if A.model == "crane":
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step"),
                                           quality="normal") == {"FINISHED"}
    else:
        from fresing_render.blender import lifting
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-100", "AT-100.json"), (0.0, 0.0, 0.0), 0.0)
        lifting.apply_pose(sc, c, "Working")
    bpy.context.view_layer.update()
    return sc


def box(sc):
    from fresing_render.blender import build
    mn, mx = build.world_bounds(list(build.iter_parts(sc)))
    return np.array(mn, float), np.array(mx, float)


def camera(sc, view, mn, mx):
    """eye = standing on the ground; crane = looking down from a crane; wide = the whole place."""
    from fresing_render.blender import cameras
    ob = cameras.add_camera(sc, "ISO", 35.0, "0638 " + view[:12])
    mid = (mn + mx) / 2
    r = float(np.linalg.norm(mx - mn)) / 2
    if "," in view:
        v = [float(x) for x in view.split(",")]
        eye, to, ob.data.lens = Vector(v[:3]), Vector(v[3:6]), v[6]
        eye, to = eye + Vector((mid[0], mid[1], mn[2])), to + Vector((mid[0], mid[1], mn[2]))
    else:
        d, up, lens = {"eye": (3.3, None, 28.0), "crane": (4.2, 2.6, 30.0), "wide": (7.5, 2.2, 24.0)}[view]
        az = math.radians(-53.0)
        away = max(d * r, 7.0)
        z = mn[2] + 1.7 if up is None else mn[2] + max(up * r, 6.0)
        eye = Vector((mid[0] + away * math.cos(az), mid[1] + away * math.sin(az), z))
        to = Vector((mid[0], mid[1], mid[2] if up is None else mn[2] + 0.3 * r))
        ob.data.lens = lens
    ob.matrix_world = (eye - to).to_track_quat("Z", "Y").to_matrix().to_4x4()
    ob.matrix_world.translation = eye
    ob.data.clip_end = max(ob.data.clip_end, 3000.0)
    sc.camera = ob
    return ob


sc = setup()
s = sc.fresing
mn, mx = box(sc)
s.use_gpu = False
w, h = (int(v) for v in A.size.split("x"))
s.out_format = "custom"
s.out_custom_w, s.out_custom_h = w, h
sc.render.resolution_x, sc.render.resolution_y = w, h
cam = camera(sc, A.view, mn, mx)
s.env_detail = A.detail
for kv in A.set:
    k, v = kv.split("=")
    if hasattr(s, k):
        setattr(s, k, type(getattr(s, k))(v) if not isinstance(getattr(s, k), bool) else v == "1")
t = time.time()
s.background = A.kind
first = time.time() - t
if A.weather:
    from fresing_render.blender import weather
    s.weather.enabled = True
    weather.use_preset(sc, A.weather)
from fresing_render.blender import surroundings as SB
for what in A.add:
    if what == "terrain":
        from fresing_render.blender import maker_terrain
        maker_terrain.make(sc, 90.0, 70.0)
        ter = maker_terrain.current(sc)
        for _ in range(12):                                     # a hill in the corner, and one over the border
            ter.dab("raise", 28.0, 22.0, 13.0, 0.6)
            ter.dab("raise", -20.0, 35.0, 8.0, 0.25)
        maker_terrain.update(sc)
    elif what == "workshop":
        from fresing_render.blender import maker_workshop
        from fresing_render.core import workshop
        maker_workshop.new_from(sc, workshop.rectangle(18.0, 12.0))
    elif what == "cut":
        s.sea_cutaway = True
    elif what == "vessel":
        s.vessel.enabled = True
t = time.time()
SB.ensure(sc, s, replace=True)
info = {"model": A.model, "kind": A.kind, "view": A.view, "set": A.set, "first_s": round(first, 2),
        "again_s": round(time.time() - t, 3)}
tris = 0
for ob in SB._objects(sc):
    if ob.type == "MESH" and ob.get("fr_env") != "sea":
        ob.data.calc_loop_triangles()
        tris += len(ob.data.loop_triangles)
info["tris"] = tris
if A.save:
    bpy.ops.wm.save_as_mainfile(filepath=A.save)
if A.out:
    from fresing_render.blender import render
    os.makedirs(os.path.dirname(os.path.abspath(A.out)), exist_ok=True)
    r = render.render_still(sc, s, A.quality, filepath=os.path.abspath(A.out))
    info["render_s"] = round(r["seconds"], 1)
info["peak_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
print("RESULT " + json.dumps(info), flush=True)
