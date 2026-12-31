"""Task 0629f: every shape of interchange from above and from a driver's eye, made with the app's own functions (the maker's terrain, the
interchange put down as the button does, the app's Sky, its Render image).
Run: ~/venv/bin/python tasks/0629/motorway/shape_pictures.py <shape> <out folder> [draft|final] [air,driver] [key=value …]"""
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

form, out = sys.argv[1], Path(sys.argv[2])
quality = sys.argv[3] if len(sys.argv) > 3 else "draft"
views = (sys.argv[4] if len(sys.argv) > 4 else "air,driver").split(",")
more = {k: (float(v) if v.replace(".", "").isdigit() else v) for k, v in (a.split("=") for a in sys.argv[5:])}
sc = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
box = OR.I.Interchange(form=form, speed=80, country="NL", **more).layout().box
w, d = (2 * max(abs(box[0]), abs(box[2])) + 60.0, 2 * max(abs(box[1]), abs(box[3]), 200.0) + 60.0)
MT.make(sc, w, d, 1.0 if w * d < 2.4e6 else 2.0)
MT.hills(sc, 3.0, 300.0, keep_flat=0.0)
OR.set_country(sc, "NL")
t0 = time.time()
iid, _ = OR.place_interchange(sc, form, (0.0, 0.0), 0.0, 80)
if more:
    OR.change_interchange(sc, iid, **more)
iv = OR.interchange(sc, iid)
lay = iv.layout()
print(form, "roads", round(time.time() - t0, 1), "s", OR.problems(sc, iv), flush=True)
P = lambda u, v, h: (u, v, iv.z + h)                                    # noqa: E731

# the driver: on the longest slip road, a little before it goes over or under the most
near = {"diamond": 75.0, "lights": 70.0, "one_side": 75.0, "half_across": 75.0, "half_beside": 75.0, "round": 75.0}   # m before its end
if form in near:                                                        # (off the motorway, on the way to the junction)
    s = lay.slips[0]
    at = float(s.span[1]) - near[form]
elif form == "cloverleaf":                                               # (round a loop, towards the bridge)
    s, at = lay.slips[0], 300.0
else:
    s = max((s for s in lay.slips), key=lambda s: s.line.length) if form != "service" else lay.slips[0]
    i = int(np.argmin(np.hypot(*s.xy.T) + 1e3 * (s.s < 120.0)))
    at = max(float(s.s[i]) - 130.0, 60.0)
q = np.array([at, at + (45.0 if form in near or form == "cloverleaf" else 70.0)])
o = np.maximum(0.0, 2.4 - s.of("right", q))
D0, D1 = s.place(q, o)
z0, z1 = (float(iv.plane(*p)) + float(s.of("h", a)) for p, a in zip((D0, D1), q))
span = 0.36 * max(box[2] - box[0], 1.25 * (box[3] - box[1])) if form != "service" else 230.0
VIEWS = {"air": ((-0.42 * span, -1.05 * span, 0.95 * span + 40.0), (0.0, -0.06 * span, 0.0), 27.0),
         "driver": ((*D0, z0 + 2.3), (*D1, z1 + 2.0), 27.0)}
trees, bushes = MS.add_layer(sc, "broadleaf").id, MS.add_layer(sc, "bush").id
rng = np.random.default_rng(5)
n = 0
rx, ry = 0.5 * w - 30.0, 0.5 * d - 30.0
for x, y in rng.uniform((-rx, -ry), (rx, ry), (2500, 2)):
    r = float(rng.uniform(9, 24))
    if float(lay.field(np.array([x]), np.array([y]), 60.0)[0][0]) < r + 12.0 or math.hypot(x - D0[0], y - D0[1]) < r + 30.0:
        continue
    MS.paint(sc, trees, x, y, r)
    MS.paint(sc, bushes, x, y, r + 3.0, 0.5)
    n += 1
    if n >= 40:
        break
print("trees", round(time.time() - t0, 1), "s", flush=True)
s_ = sc.fresing
s_.background = "SKY"
if hasattr(world, "apply"):
    world.apply(sc, s_)
s_.use_gpu = False
s_.out_format, s_.out_custom_w, s_.out_custom_h, s_.lighting = "custom", 3200, 1800, "SKY"      # (a draft is half of it)
cam = bpy.data.objects.new("Picture", bpy.data.cameras.new("Picture"))
sc.collection.objects.link(cam)
cam.data.clip_end = 20000.0
sc.camera = cam
for name in views:
    eye, to, lens = VIEWS[name]
    if name == "air":
        eye, to = (eye[0], eye[1], iv.z + eye[2]), P(*to)
    cam.matrix_world = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.location = eye
    cam.data.lens = lens
    info = render.render_still(sc, s_, quality, filepath=str(out / f"{form}_{name}.png"))
    print(form, name, info["seconds"], "s", info["size"], flush=True)
