"""Task 0629e: pictures of the built interchanges made with the app's own functions – the maker's terrain, the interchange put
down as the Interchange button does, trees painted as the Plants brush does, the app's Sky and its Render image.
Run: ~/venv/bin/python tasks/0629/motorway/app_pictures.py <diamond|trumpet|cloverleaf|bridge> <out folder> [draft|final] [views]"""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import bpy                                                            # noqa: E402
import numpy as np                                                    # noqa: E402
from mathutils import Vector                                          # noqa: E402

import fresing_render                                                 # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_roads as MR, maker_scatter as MS, maker_terrain as MT  # noqa: E402
from fresing_render.blender import ops_maker_roads as OR, render, world                          # noqa: E402

form, out, quality = sys.argv[1], Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "draft"
sc = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
MT.make(sc, 1100.0, 1100.0, 1.0)
MT.hills(sc, 5.0, 260.0, keep_flat=0.0)
OR.set_country(sc, "NL")
t0 = time.time()
if form == "bridge":
    OR.draw(sc, "motorway", [(-540, -40), (0, 0), (540, 40)])
    OR.draw(sc, "road", [(-60, -260), (0, 0), (40, 270)])
    P = lambda u, v, h: (u, v, float(MT.current(sc).height(0.0, -60.0)) + h)     # noqa: E731
    clear = lambda x, y: min(abs(y - 0.074 * x), abs(x - 0.2 * y))                # noqa: E731
else:
    iid, _ = OR.place_interchange(sc, form, (0.0, 0.0), 0.0, 80)
    iv = OR.interchange(sc, iid)
    lay = iv.layout()
    P = lambda u, v, h: (*(float(c) for c in lay.world(u, v)), iv.z + h)          # noqa: E731
    clear = lambda x, y: float(lay.field(np.array([x]), np.array([y]), 60.0)[0][0])     # noqa: E731
print("roads", round(time.time() - t0, 1), "s", flush=True)
VIEWS = {
    "diamond": {"air": (P(-250, -330, 230), P(30, -5, 0), 30), "near": (P(-150, -112, 34), P(20, -6, 3), 30),
                "driver": (P(-120, -6.2, 2.4), P(20, -3, 4), 32)},
    "trumpet": {"air": (P(-330, -330, 270), P(-40, 20, 0), 28), "near": (P(-190, -120, 48), P(0, 15, 0), 30),
                "driver": (P(-250, -6.2, 2.4), P(0, -8, 4), 40)},
    "cloverleaf": {"air": (P(-330, -400, 320), P(20, -5, 0), 30), "near": (P(-200, -170, 62), P(0, 0, 0), 30),
                   "driver": (P(-150, -6.2, 2.4), P(20, -3, 4), 36)},
    "bridge": {"near": (P(-95, -70, 17), P(5, 2, 2), 32)}}[form]
trees, bushes = MS.add_layer(sc, "broadleaf").id, MS.add_layer(sc, "bush").id
rng = np.random.default_rng(5)
eyes = [np.array(e[:2]) for e, _t, _l in VIEWS.values()]
n = 0
for x, y in rng.uniform(-520, 520, (2500, 2)):
    r = float(rng.uniform(9, 26))
    if clear(x, y) < r + 9.0 or min(np.hypot(*(e - (x, y))) for e in eyes) < r + 45.0:
        continue
    MS.paint(sc, trees, x, y, r)
    MS.paint(sc, bushes, x, y, r + 3.0, 0.5)
    n += 1
    if n >= 90:
        break
s = sc.fresing
s.background = "SKY"
world.apply(sc, s) if hasattr(world, "apply") else None
cam = bpy.data.objects.new("Picture", bpy.data.cameras.new("Picture"))
sc.collection.objects.link(cam)
cam.data.clip_end = 20000.0
sc.camera = cam
s.use_gpu = False
s.out_format, s.out_custom_w, s.out_custom_h, s.lighting = "custom", 2560, 1440, "SKY"
for name in (sys.argv[4].split(",") if len(sys.argv) > 4 else VIEWS):
    eye, to, lens = VIEWS[name]
    g = float(MT.current(sc).height(eye[0], eye[1]))
    eye = (eye[0], eye[1], max(eye[2], g + 2.2))
    cam.matrix_world = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.location = eye
    cam.data.lens = lens
    info = render.render_still(sc, s, quality, filepath=str(out / f"{form}_{name}.png"))
    print(form, name, info["seconds"], "s", sc.render.resolution_x, sc.render.resolution_y, flush=True)
