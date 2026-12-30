"""Task 0850a's pictures: ``pictures.py <view> <WxH> <samples> <out> [key=value …]`` with ~/venv/bin/python.

Views: ``fall`` ``foot`` ``weir`` (the study's own site, light and cameras: ``tasks/0631e/round2``), ``high`` (a fall of
6 m, 8 m wide), ``rapid`` (0.5 m), ``gate`` (a wide weir with a gate), ``wide`` (10 m high, 30 m wide),
``slope`` (3 m down over 12 m). Keys: ``detail=full|simple``, ``without=1`` (the
rocks stay, the falling water is left out: what the times are compared with), ``engine=CYCLES|BLENDER_EEVEE``,
``frame=40``, ``frames=1-100`` (a clip, PNGs in the folder <out>), ``grass=0``, ``blur=0``,
``cam=up|side|top|down`` (round 3: from upstream over the edge, along the water, above, downstream; ``flight``: 150 frames along with the river), ``part=x0,y0,x1,y1`` (a piece of it at full size). Prints one RESULT line."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "tasks", "0631e", "round2")]
import lib2 as L                                    # noqa: E402
import bpy                                          # noqa: E402
import numpy as np                                  # noqa: E402

P1 = L.P1
from fresing_render.blender import maker_falls as MF        # noqa: E402
from fresing_render.blender import maker_terrain as MT      # noqa: E402
from fresing_render.blender import maker_water as MW        # noqa: E402
from fresing_render.core import water as W                  # noqa: E402

view, size, spp, out = sys.argv[1:5]
opt = dict(a.split("=", 1) for a in sys.argv[5:])
size = tuple(int(v) for v in size.split("x"))
SITES = {"high": dict(drop=6.0, width=8.0, depth=0.9), "rapid": dict(drop=0.5, width=5.0, depth=0.6),
         "gate": dict(drop=1.8, width=14.0, depth=1.2), "wide": dict(drop=10.0, width=30.0, depth=1.5),
         "slope": dict(drop=3.0, width=5.0, depth=0.7, run=12.0)}


def own_site(drop, width, depth, run=0.0):
    """The study's valley with one drop of another height at the same place."""
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT.forget()
    MW.forget()
    t = MT.make(sc, 80.0, 56.0, 0.5, centre=(0.0, 0.0))
    X, Y = t.grid(t._all())
    at, foot, bank = P1.FALL_AT, 0.0, 0.9
    z = np.where(X < at, foot + drop + bank - 0.01 * (X - at), foot + bank - 0.01 * (X - at))
    if run:
        z = foot + bank - 0.01 * (X - at) + drop * (1 - np.clip((X - at) / run, 0, 1))
    z = z + 0.10 * np.maximum(np.abs(Y) - width / 2, 0) + 0.004 * np.maximum(np.abs(Y) - width / 2, 0) ** 2
    t.base += (z + 0.08 * np.random.default_rng(3).standard_normal(z.shape)).astype(np.float32)
    t._changed(t._all())
    for k in range(9):
        t.paint_dab(5, at + 0.6, -(4 + width) + (1 + width / 4) * k, 3.0, amount=1.0)
    MT.update(sc)
    MW.add(sc, W.River(id="river 1", points=((-38.0, 0.0), (at, 0.0), (at + run, 0.0), (38.0, 0.0)),
                       levels=(foot + drop + 0.35, foot + drop, foot, foot - 0.4), width=width, depth=depth))
    L.X0, L.TOP, L.FOOT, L.WX, P1.WEIR_DOWN = at + 0.75, foot + drop, foot, 999.0, -99.0
    return sc, t


a = time.time()
own = view in SITES
if own:
    sc, t = own_site(**SITES[view])
else:
    sc, t, _w = P1.site()
for fn, li in ((MF.cuts, MW.CUTS), (MF.draw, MW.AFTER_REFRESH), (MF.drifts, MW.DRIFTS), (MF.look.shore, MW.LOOKS)):
    if fn not in li:
        li.append(fn)
t1 = time.time()
falls = MW.water(sc).falls
kinds = {"high": ("waterfall",), "rapid": ("rapid",), "gate": ("weir",), "wide": ("waterfall",), "slope": ("rapid",)}.get(view, ("waterfall", "weir"))
for f, kind in zip(falls, kinds):
    set_up = dict(detail=opt.get("detail", "full"))
    if view == "gate":
        set_up["gate"] = float(opt.get("gate", 0.7))
    MF.add(sc, f, kind, **set_up)
t2 = time.time()
rocks = [ob for (_c, p), ob in MF.objects(sc).items() if p in MF.SOLID]
for m in {s.material for o in sc.objects if o.name.startswith("FR terrain") for s in o.material_slots if s.material}:
    if m.get(MW.MAT_TAG) is None and m.get(MF.look.RIVER_KEY) is None:
        L.earth(m)
if opt.get("grass", "1") == "1":
    VV, FF, off = [], [], 0
    for ob in rocks:
        me = ob.data
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        me.calc_loop_triangles()
        f = np.zeros(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", f)
        VV.append(co.reshape(-1, 3))
        FF.append(f.reshape(-1, 3) + off)
        off += len(VV[-1])
    L.grass(t, (np.concatenate(VV), np.concatenate(FF)))
engine = opt.get("engine", "CYCLES")
L.light2(sc, engine, size, int(spp))
if own:
    w, d = SITES[view]["width"], SITES[view]["drop"]
    eye = {"high": ((L.X0 + 15.5, -5.2, 3.2), (L.X0 + 0.8, 0.1, 2.9), 30.0), "rapid": ((L.X0 + 6.2, -2.7, 1.55), (L.X0 + 0.6, 0.0, 0.1), 32.0),
           "gate": ((L.X0 + 13.5, -6.0, 3.6), (L.X0 + 0.5, -0.2, 0.6), 30.0),
           "slope": ((L.X0 + 21.0, -6.0, 3.4), (L.X0 + 6.0, 0.0, 1.2), 30.0),
           "wide": ((L.X0 + 34.0, -12.0, 6.5), (L.X0 + 1.0, 0.0, 4.2), 28.0)}[view]
    P1.camera(sc, *eye)
    sc.camera.data.clip_start = 0.05
else:
    L.look_at(sc, view)
CAMS = {"up": ((-6.5, -1.1, 1.75), (1.6, 0.35, -0.55), 26.0), "side": ((-0.6, -4.6, 3.3), (1.7, 0.9, -0.75), 20.0),
        "top": ((0.8, -0.6, 11.5), (1.4, 0.0, 0.0), 26.0), "down": ((11.5, -2.2, 1.35), (0.5, 0.1, 0.4), 28.0),
        "bank": ((-3.6, 0.6, 1.15), (-1.2, -2.7, 0.0), 24.0), "low": ((5.6, 0.3, 0.9), (2.4, -2.9, 0.9), 22.0)}


def around(name, x, top, drop, k):
    """The third round's places to stand: ``x`` the edge, ``k`` = 1 for a fall of 2 m and a river of 5 m, more for a larger one.
    ``up`` and ``side`` count from the water above, ``top`` too, ``down`` from the water below."""
    eye, at, lens = CAMS[name]
    z0 = top - drop if name in ("down", "low") else top
    return (tuple((x if i == 0 else 0.0 if i == 1 else z0) + k * v for i, v in enumerate(eye)),
            tuple((x if i == 0 else 0.0 if i == 1 else z0) + (drop / 2 if i == 2 and name in ("up", "side") else k) * v for i, v in enumerate(at)), lens)


if opt.get("cam") in CAMS:
    f0 = falls[1] if view == "weir" else falls[0]
    edge = f0.x + (0.75 if view != "weir" and view != "rapid" else 0.3)
    P1.camera(sc, *around(opt["cam"], edge, f0.top, f0.height, max(0.55 + 0.45 * f0.width / 5.0, 0.25 + 0.75 * f0.height / 2.0)))
    sc.camera.data.clip_start = 0.05
if opt.get("cam") == "flight":                                         # 150 frames: along with the river, over the edge and on
    f0 = falls[0]
    x0 = f0.x + 0.75
    P1.camera(sc, (x0 - 8, 0, f0.top + 1.3), (x0, 0, f0.top), 20.0)
    cam = sc.camera
    cam.data.clip_start = 0.05
    cam.rotation_mode = "XYZ"
    ss = lambda a, b, v: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(max((v - a) / (b - a), 0), 1))
    go = np.cumsum(1 - 0.5 * np.exp(-((np.arange(150) / 149 - 0.46) / 0.15) ** 2))        # slower over the edge
    for f in range(1, 151):
        u = (f - 1) / 149
        x = -8.0 + 20.0 * (go[f - 1] - go[0]) / (go[-1] - go[0])
        z = f0.top + 1.25 + 0.65 * ss(-6, -0.5, x) - (f0.height + 0.55) * ss(0.2, 8.0, x)
        down = 14 + 52 * ss(-5.0, 0.3, x) - 50 * ss(0.6, 8.0, x)
        cam.location = (x0 + x, 0.35 * np.sin(2.2 * u), z)
        cam.rotation_euler = (np.radians(90 - down), np.radians(1.2 * np.sin(5 * u)), np.radians(-90 + 5 * np.sin(3.1 * u)))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
if opt.get("without") == "1":
    MW.CUTS.remove(MF.cuts)                                            # the river whole again, as it lies under the fall
    MW.refresh(sc)
    for (_c, part), ob in MF.objects(sc).items():
        if part not in MF.SOLID:
            ob.hide_render = ob.hide_viewport = True
if opt.get("blur") == "0":
    sc.render.use_motion_blur = False
if engine != "CYCLES":
    sc.eevee.taa_render_samples = int(spp)
if "part" in opt:                                                      # a piece of the picture at full size (x0,y0,x1,y1)
    b = [float(v) for v in opt["part"].split(",")]
    sc.render.use_border = sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = b
sc.render.use_persistent_data = "frames" in opt
sc.render.image_settings.file_format = "PNG" if "frames" in opt or out.endswith("png") else "JPEG"
sc.render.image_settings.quality = 90
info = dict(view=view, size=size, spp=int(spp), engine=engine, **{k: v for k, v in opt.items() if k in ("detail", "without")},
            falls=[(round(f.height, 2), f.width) for f in falls], add_s=round(t2 - t1, 2), build_s=round(MF.TIMES.get("build", 0), 2))
if "frames" in opt:
    lo, hi = (int(v) for v in opt["frames"].split("-"))
    t3, c3 = time.time(), time.process_time()
    for f in range(lo, hi + 1):
        sc.render.filepath = os.path.join(out, f"{f:03d}.png")
        if not os.path.exists(sc.render.filepath):
            sc.frame_set(f)
            bpy.ops.render.render(write_still=True)
else:
    sc.frame_set(int(opt.get("frame", 40)))
    dg = bpy.context.evaluated_depsgraph_get()
    sc.render.filepath = out
    t3, c3 = time.time(), time.process_time()
    bpy.ops.render.render(write_still=True)
print("RESULT", json.dumps(dict(**info, render_s=round(time.time() - t3, 1), cpu_s=round(time.process_time() - c3, 1))))
