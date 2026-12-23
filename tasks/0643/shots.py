"""Task 0643: one background round one test model, as a user gets it – picture, build and render time.

Blender 5.2.3 as a Python module (the web machine: 4 cores, no graphics card, Cycles on the processor).

    ~/venv/bin/python tasks/0643/shots.py --model mill --kind SHOWROOM --set env_stand_style=DARK --view LOW --out /tmp/a.png

``--kit nordwerk``: an invented company (its kit is made here, with a logo drawn by ImageMagick). Prints ``RESULT {json}``.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--model", default="mill", help="mill | crane | box:<x>,<y>,<z> (m)")
ap.add_argument("--kind", default="SHOWROOM")
ap.add_argument("--kit", default="", help="'' = the shipped one | nordwerk")
ap.add_argument("--detail", default="DETAILED")
ap.add_argument("--view", default="LOW", help="one of the app's views | az,el,lens,k (degrees; k = distance x the fitted one)")
ap.add_argument("--size", default="1280x720")
ap.add_argument("--quality", default="preview")
ap.add_argument("--set", action="append", default=[])
ap.add_argument("--save", default="")
ap.add_argument("--out", default="")
A = ap.parse_args()
sys.path.insert(0, REPO)
KITS = tempfile.mkdtemp()
os.environ["FRESING_BRAND_KITS_DIR"] = KITS

import bpy  # noqa: E402
import addon_utils  # noqa: E402  (after bpy)
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

DATA = os.path.join(REPO, "fresing_render", "data")


def nordwerk(folder):
    """The invented company's kit: a mark and a name on nothing, teal and amber."""
    from fresing_render.core import brand
    png = os.path.join(folder, "mark.png")
    subprocess.run(["convert", "-size", "1720x320", "xc:none", "-fill", "#F2A03D", "-draw",
                    "polygon 20,300 160,20 300,300 230,300 160,160 90,300", "-fill", "white", "-font", "DejaVu-Sans-Bold",
                    "-pointsize", "210", "-annotate", "+360+245", "NORDWERK", png], check=True)
    brand.save_kit(folder, brand.BrandKit("Nordwerk", color1="#0B5D66", color2="#F2A03D",
                                          contact="nordwerk.example  ·  Hall 4, stand B12"), png)


bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
s = sc.fresing
if A.model.startswith("box:"):
    from fresing_render.blender import build
    x, y, z = (float(v) for v in A.model[4:].split(","))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step")) == {"FINISHED"}
    root = build.model_roots(sc)[0]
    bpy.context.view_layer.update()
    a, b = build.world_bounds(list(build.iter_parts(sc)))
    root.scale = [root.scale[i] * t / (b[i] - a[i]) for i, t in enumerate((x, y, z))]
else:
    f = {"crane": "test_crane_a.step", "mill": "test_mill.step"}[A.model]
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, f), quality="normal") == {"FINISHED"}
bpy.context.view_layer.update()
from fresing_render.blender import cameras  # noqa: E402
from fresing_render.blender import surroundings as SB  # noqa: E402

w, h = (int(v) for v in A.size.split("x"))
s.use_gpu = False
s.out_format = "custom"
s.out_custom_w, s.out_custom_h = w, h
sc.render.resolution_x, sc.render.resolution_y = w, h
s.env_detail = A.detail
if A.kit:
    nordwerk(KITS)
    s.env_stand_kit = "Nordwerk"
for kv in A.set:
    k, v = kv.split("=")
    old = getattr(s, k)
    setattr(s, k, v == "1" if isinstance(old, bool) else type(old)(v))
t = time.time()
s.background = A.kind
first = time.time() - t
if "," in A.view:
    az, el, lens, k = (float(v) for v in A.view.split(","))
    d = Vector((np.cos(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(az)) * np.cos(np.radians(el)),
                np.sin(np.radians(el))))
    cam = cameras.add_camera(sc, "ISO", lens)
    cameras.fit(cam, sc, tuple(d), margin=k)
else:
    cam = cameras.add_camera(sc, A.view)
t = time.time()
SB.ensure(sc, s, replace=True)
info = {"model": A.model, "kind": A.kind, "view": A.view, "set": A.set, "kit": A.kit, "first_s": round(first, 2),
        "again_s": round(time.time() - t, 3)}
tris = 0
for ob in SB._objects(sc):
    if ob.type == "MESH":
        ob.data.calc_loop_triangles()
        tris += len(ob.data.loop_triangles)
info["tris"] = tris
root = SB.root_object()
info["seen"] = round(float(root.get("fr_seen", 0)), 2) if root is not None else 0
if A.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
    info["mb"] = round(os.path.getsize(A.save) / 1e6, 2)
if A.out:
    from fresing_render.blender import render
    os.makedirs(os.path.dirname(os.path.abspath(A.out)), exist_ok=True)
    r = render.render_still(sc, s, A.quality, filepath=os.path.abspath(A.out))
    info["render_s"] = round(r["seconds"], 1)
print("RESULT " + json.dumps(info), flush=True)
