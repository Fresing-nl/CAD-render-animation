"""Prep 0631: the sea's shore on the terrain today – the app's own Open sea background (0401–0405, unchanged) over a
terrain beach, with the static wet band from ``core/water.shore`` (Stockdon R2 for the sea's own Hs / Tp). Blender
5.2.3 as a module, the add-on registered. Run from the repository's root on ``prep/0631-water``:

    ~/venv/bin/python tasks/0631_prep/proto_shore.py      -> tasks/0631_prep/img/shore_*.jpg + data/shore.json
"""
import json
import os
import sys
import time

sys.path.insert(0, os.getcwd())
import bpy                                     # noqa: E402
import addon_utils                             # noqa: E402
import numpy as np                             # noqa: E402

import fresing_render                          # noqa: E402
from fresing_render.blender import maker_terrain as MT   # noqa: E402
from fresing_render.blender import surroundings as SU    # noqa: E402
from fresing_render.core import sea as S                 # noqa: E402
from fresing_render.core import water as W               # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1]
exec(open(os.path.join(HERE, "proto_blender.py")).read().split("\ndef main():")[0])   # its helpers (no main)


def shore_scene(band: bool):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new("Invented machine", None)
    sc.collection.objects.link(root)
    root["fr_root"] = True
    root["fr_kind"] = "assembly"
    me = bpy.data.meshes.new("box")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(4.0, 2.5, 3.0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 1.5), verts=bm.verts)
    bm.to_mesh(me)
    ob = bpy.data.objects.new("Box", me)
    sc.collection.objects.link(ob)
    ob.parent = root
    ob["fr_kind"] = "part"
    ob["fr_uid"] = "box"
    bpy.context.view_layer.update()
    s = sc.fresing
    s.background = "SEA"
    s.water_level = -2.0
    from fresing_render.blender import world
    world.apply(sc, s)
    bpy.context.view_layer.update()
    level = SU.waterline(sc)
    t = MT.make(sc, 192.0, 128.0, 0.5, centre=(-50.0, 0.0))
    X, Y = t.grid(t._all())
    beach = np.where(X > -20.0, 0.0, (X + 20.0) / 14.0)              # flat round the machine, a 1:14 beach to -x
    t.base[:] = (beach + 0.25 * np.sin(Y / 9.0) * (X < -20)).astype(np.float32)
    t.refresh_all()
    MT.update(sc)
    spec = SU.sea_spec(s) or S.Spec()
    sh = W.shore(t, level, spec)
    out = {"level": level, "hs": S.hs_total(spec), "tp": spec.tp, "slope_median": float(np.median(sh.slope)),
           "r2": sh.r2, "setup": sh.setup, "swash": sh.swash, "band_m2": float(sh.band.sum() * t.step ** 2),
           "warnings": sh.warnings}
    if band:
        a = time.perf_counter()
        add_wet_band(sc, t, band=sh.setup + sh.r2, sea_level=level)
        out["band_s"] = time.perf_counter() - a
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 30.0
    cam.location = (-28.0, -34.0, 4.0)       # on the flat, looking down the beach to the sea (-x)
    cam.rotation_euler = (1.40, 0.0, 0.85)
    rr = sc.render
    rr.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    rr.resolution_x, rr.resolution_y = 1280, 720
    sc.view_settings.view_transform = "AgX"
    return sc, out


fresing_render.register()
MT.register()
res = {}
for band in (False, True):
    sc, out = shore_scene(band)
    name = "shore_band" if band else "shore_today"
    out["render_s"] = render(sc, os.path.join(HERE, "img", name + ".jpg"))
    res[name] = out
    print(name, json.dumps(out), flush=True)
with open(os.path.join(HERE, "data", "shore.json"), "w") as f:
    json.dump(res, f, indent=1)
