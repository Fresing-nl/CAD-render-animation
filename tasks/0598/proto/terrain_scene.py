"""Study 0598 – the prototype scene in Blender (bpy as a module): the Test car and the Test truck on 0571's site.

    ~/venv/bin/python tasks/0598/proto/terrain_scene.py --out DIR --take road|track|yard [--stills NAME:FRAME,...]
        [--size 2560x1440] [--samples 48] [--clip A:B] [--clip-size 640x360] [--clip-samples 12] [--no-lines]

Needs ``measure_terrain.py`` to have run (out/ride_*.npz) and the two STEP files (``make_vehicles.py``).

What is prototype shortcut and what is the design:
  * the site = 0571's ``scene.build`` with its terrain replaced by ``terrain_site.make_site`` (same strokes + the
    yard and the off-road track);
  * the fine ground (potholes, ruts, roughness) = the 0.5 m cells under the drive corridors swapped for 5 cm cells –
    what "fine tiles under the corridor" would be in 0571's terrain tiles (O1);
  * the long hump is in the road's own surface (a stroke), the short hump is a prop lying on the road;
  * the vehicles are imported by the app and posed part by part from the ride result (``pose.py``).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time

import bpy
import addon_utils
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
P0571 = os.path.join(ROOT, "tasks", "0571", "outdoor_proto")
for p in (ROOT, HERE, P0571):
    if p not in sys.path:
        sys.path.insert(0, p)

import scene as SC                               # noqa: E402  (0571's)
import terrain as TR                             # noqa: E402
import terrain_site as TS                        # noqa: E402
from spec import CAR, TRUCK                      # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--take", default="road")
ap.add_argument("--stills", default="")
ap.add_argument("--size", default="2560x1440")
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--clip", default="")
ap.add_argument("--clip-size", default="640x360")
ap.add_argument("--clip-samples", type=int, default=12)
ap.add_argument("--no-lines", action="store_true")
ap.add_argument("--no-scatter", action="store_true")
ap.add_argument("--steps", default=os.path.join(os.path.dirname(HERE), "out"))
ap.add_argument("--rides", default=os.path.join(os.path.dirname(HERE), "out"))
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(a.out, exist_ok=True)
TM = {}
FINE = 10                                        # 5 cm cells inside a 0.5 m cell
LIFT = 0.01                                      # the road's surface over the ground the wheels feel

ride = {k: np.load(os.path.join(a.rides, f"ride_{k}.npz")) for k in ("car_road", "truck_road", "car_track", "car_yard")}

# ---------------------------------------------------------------------------------------------------------------------
# the site
# ---------------------------------------------------------------------------------------------------------------------
t0 = time.time()
T, road, track = TS.make_site(scenery=True)
stamps = TS.site_stamps(T, road, track)
S = TS.Surface(T, stamps)
n = T.n
cx = 0.5 * (T.xs[:-1] + T.xs[1:])
CX, CY = np.meshgrid(cx, cx)                     # cell centres [iy, ix]


def near(line, dist):
    out = np.zeros(CX.shape, bool)
    line = np.asarray(line, float)[:, :2]
    x0, y0 = line.min(0) - dist - 1
    x1, y1 = line.max(0) + dist + 1
    box = (CX > x0) & (CX < x1) & (CY > y0) & (CY < y1)
    d, _ = TS._dist_to_line(CX[box], CY[box], line)
    out[box] = d < dist
    return out


rem_road = near(road[::2], 3.0)
x0, x1, y0, y1 = TS.YARD
rem_fine = near(ride["car_track"]["path_xy"][::5], 3.4) | near(ride["car_yard"]["path_xy"][::5], 3.4) \
    | ((CX > x0 - 1) & (CX < x1 + 1) & (CY > y0 - 1) & (CY < y1 + 1))
rem_fine &= ~rem_road
removed = rem_road | rem_fine
keep_faces = ~removed.ravel()
_faces = T.grid_faces
T.grid_faces = lambda: _faces()[keep_faces]      # 0571's build makes its terrain mesh without these cells
SC.make_terrain = lambda stage, seed=3: (T, None)    # no ribbon / kerbs of 0571: the road is made below
tm = {}
sc, _T, terrain = SC.build(len(SC.STAGES) - 1, timings=tm)
TM["site_s"] = round(time.time() - t0, 2)
ground_mat = terrain.data.materials[0]

# the fine ground under the corridors
t1 = time.time()
iy, ix = np.nonzero(rem_fine)
k = np.arange(FINE + 1)
FY = (iy[:, None, None] * FINE + k[None, :, None]) + 0 * k[None, None, :]
FX = (ix[:, None, None] * FINE + k[None, None, :]) + 0 * k[None, :, None]
NF = (n - 1) * FINE + 1
key = (FY * NF + FX).ravel()
uniq, inv = np.unique(key, return_inverse=True)
inv = inv.reshape(len(iy), FINE + 1, FINE + 1)
fy, fx = uniq // NF, uniq % NF
X = -T.half + fx * (T.step / FINE)
Y = -T.half + fy * (T.step / FINE)
inner = rem_fine.copy()                          # cells whose 8 neighbours are fine too: full detail there
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        inner &= np.roll(np.roll(rem_fine, dy, 0), dx, 1)
nodes_ok = np.zeros((n, n), bool)
nodes_ok[1:-1, 1:-1] = inner[:-1, :-1] & inner[1:, :-1] & inner[:-1, 1:] & inner[1:, 1:]


def bil(A, x, y):
    gx = np.clip((x + T.half) / T.step, 0, n - 1.000001)
    gy = np.clip((y + T.half) / T.step, 0, n - 1.000001)
    i, j = np.floor(gy).astype(int), np.floor(gx).astype(int)
    u, v = gx - j, gy - i
    return (A[i, j] * (1 - u) + A[i, j + 1] * u) * (1 - v) + (A[i + 1, j] * (1 - u) + A[i + 1, j + 1] * u) * v


mask = bil(nodes_ok.astype(float), X, Y)
mask = mask * mask * (3 - 2 * mask)
zc = S.coarse(X, Y)
Z = zc + (S.height(X, Y) - zc) * mask
V = np.column_stack([X, Y, Z])
F = np.stack([inv[:, :-1, :-1], inv[:, :-1, 1:], inv[:, 1:, 1:], inv[:, 1:, :-1]], -1).reshape(-1, 4)
attrs = {SC.LAYER_ATTR + nm: bil(arr, X, Y) for nm, arr in T.layers.items() if arr.max() > 0.01}
bare = np.clip(bil(T.layers["mud"] + T.layers["gravel"], X, Y) / 0.5, 0.0, 1.0)      # no grass in the mud and gravel
attrs[SC.SCATTER_ATTR + "grass"] = bil(T.density("grass"), X, Y) * (1.0 - bare) ** 2
fme = SC.grid_mesh("FR ground detail", V, F, attrs, V[:, :2])
fme.materials.append(ground_mat)
detail = SC.new_ob("FR ground detail", fme)
TM["fine_ground"] = dict(cells=int(rem_fine.sum()), points=len(V), seconds=round(time.time() - t1, 2))

# the road: its own surface, lying on the ground the wheels feel (the long hump is in it)
t1 = time.time()
al = np.r_[0.0, np.cumsum(np.hypot(*np.diff(road[:, :2], axis=0).T))]
sa = np.arange(0.0, al[-1], 0.1)
rx, ry = np.interp(sa, al, road[:, 0]), np.interp(sa, al, road[:, 1])
dxy = np.gradient(np.column_stack([rx, ry]), axis=0)
dxy /= np.linalg.norm(dxy, axis=1)[:, None]
nrm = np.column_stack([-dxy[:, 1], dxy[:, 0]])
cols = np.linspace(-0.5, 0.5, 29)
PX = rx[:, None] + nrm[:, :1] * cols[None, :] * TS.ROAD_W
PY = ry[:, None] + nrm[:, 1:] * cols[None, :] * TS.ROAD_W
long_only = [s for s in stamps if s["kind"] == "hump_long"]
PZ = S.height(PX, PY) - TS.stamps_height([s for s in stamps if s["kind"] == "hump_short"], PX, PY) + LIFT
m = len(cols)
RV = np.column_stack([PX.ravel(), PY.ravel(), PZ.ravel()])
RUV = np.column_stack([np.tile(cols + 0.5, len(sa)), np.repeat(sa, m)])
ii = (np.arange(len(sa) - 1)[:, None] * m + np.arange(m - 1)[None, :]).ravel()
RF = np.column_stack([ii, ii + 1, ii + m + 1, ii + m])
rme = SC.grid_mesh("FR road", RV, RF, {}, RUV)
rme.materials.append(SC.road_material())
SC.new_ob("FR road", rme)


def flat_mat(name, colour, rough=0.6, emit=0.0):
    m_ = bpy.data.materials.new(name)
    m_.use_nodes = True
    b = m_.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*colour, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m_


def patch(name, centre, direction, along, across, lift, mat, height=None, step=0.05):
    """A small grid lying on the ground: ``along`` (a0, a1) and ``across`` (b0, b1) in metres from ``centre``."""
    c, s_ = math.cos(direction), math.sin(direction)
    u = np.arange(along[0], along[1] + 1e-6, step)
    w = np.arange(across[0], across[1] + 1e-6, step)
    U, W = np.meshgrid(u, w, indexing="ij")
    x = centre[0] + U * c - W * s_
    y = centre[1] + U * s_ + W * c
    z = (height(x, y) if height else S.height(x, y)) + lift
    Vp = np.column_stack([x.ravel(), y.ravel(), z.ravel()])
    q = (np.arange(len(u) - 1)[:, None] * len(w) + np.arange(len(w) - 1)[None, :]).ravel()
    Fp = np.column_stack([q, q + len(w), q + len(w) + 1, q + 1])
    me = SC.grid_mesh(name, Vp, Fp, {})
    me.materials.append(mat)
    return SC.new_ob(name, me)


white = flat_mat("FR hump paint", (0.86, 0.86, 0.82), 0.55)
yellow = flat_mat("FR hump yellow", (0.92, 0.66, 0.05), 0.5)
black = flat_mat("FR hump rubber", (0.03, 0.03, 0.03), 0.7)
for st in stamps:
    if st["kind"] == "hump_long":                 # painted teeth on both ramps
        for sgn in (-1, 1):
            for w0 in np.arange(-3.0, 3.0, 1.0):
                patch("FR hump mark", (st["x"], st["y"]), st["dir"], (sgn * 1.7 - 0.45, sgn * 1.7 + 0.45),
                      (w0 + 0.25, w0 + 0.75), LIFT + 0.004, white)
    if st["kind"] == "hump_short":                # a prop: a rubber hump in yellow and black blocks
        for q, w0 in enumerate(np.arange(-3.25, 3.25, 0.5)):
            patch("FR hump prop", (st["x"], st["y"]), st["dir"], (-0.45, 0.45), (w0, w0 + 0.5), 0.004,
                  yellow if q % 2 else black)
TM["road_s"] = round(time.time() - t1, 2)

# ---------------------------------------------------------------------------------------------------------------------
# the vehicles: imported by the app, posed from the ride
# ---------------------------------------------------------------------------------------------------------------------
import fresing_render                            # noqa: E402
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc.fresing.out_folder = a.out
import pose as PO                                # noqa: E402

site_objects = set(o.name for o in bpy.data.objects)


def bring(which):
    before = set(o.name for o in bpy.data.objects)
    t_ = time.time()
    assert bpy.ops.fresing.import_step(filepath=os.path.join(a.steps, f"test_{which}.step"), quality="normal") == {"FINISHED"}
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o.name not in before]
    parts = [o for o in new if o.type == "MESH" and "Floor" not in o.name]
    for o in new:
        if "Floor" in o.name:
            o.hide_render = o.hide_viewport = True
    TM[f"import_{which}_s"] = round(time.time() - t_, 2)
    return parts


take = a.take
posers = {}
car_parts = bring("car")
posers["car"] = PO.Poser(CAR, car_parts, ride[{"road": "car_road", "track": "car_track", "yard": "car_yard"}[take]])
if take == "road":
    posers["truck"] = PO.Poser(TRUCK, bring("truck"), ride["truck_road"])
for o in bpy.data.objects:                       # the app's own floor / lights are not this scene's
    if o.name not in site_objects and (o.type == "LIGHT" or "Floor" in o.name):
        o.hide_render = True

# the lines: the path's points, the path, the line really driven
if not a.no_lines:
    orange = flat_mat("FR drive line", (1.0, 0.30, 0.02), 0.4, emit=0.55)
    blue = flat_mat("FR driven line", (0.02, 0.25, 1.0), 0.4, emit=0.6)
    dot = flat_mat("FR path point", (1.0, 1.0, 1.0), 0.4, emit=0.5)

    def strip(name, xy, width, lift, mat):
        xy = np.asarray(xy, float)
        d = np.gradient(xy, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        nv = np.column_stack([-d[:, 1], d[:, 0]]) * width / 2
        Lp, Rp = xy + nv, xy - nv
        z = np.maximum(S.height(Lp[:, 0], Lp[:, 1]), S.height(Rp[:, 0], Rp[:, 1])) + lift
        Vs = np.vstack([np.column_stack([Lp, z]), np.column_stack([Rp, z])])
        q = np.arange(len(xy) - 1)
        Fs = np.column_stack([q, q + 1, q + 1 + len(xy), q + len(xy)])
        me = SC.grid_mesh(name, Vs, Fs, {})
        me.materials.append(mat)
        return SC.new_ob(name, me)

    def discs(name, pts, r, lift, mat):
        Vd, Fd = [], []
        ang = np.linspace(0, 2 * math.pi, 17)[:-1]
        for px, py in pts:
            z = float(S.height(np.array([px]), np.array([py]))[0]) + lift
            b = len(Vd)
            Vd += [(px + r * math.cos(t_), py + r * math.sin(t_), z) for t_ in ang]
            Fd += [(b, b + q, b + q + 1) for q in range(1, 15)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(Vd, [], Fd)
        me.materials.append(mat)
        return SC.new_ob(name, me)

    r_ = posers["car"].res
    wide = 2.0 if take == "yard" else 1.0             # the yard is seen from far up
    strip("FR path", r_["path_xy"], 0.10 * wide, 0.035, orange)
    discs("FR path points", r_["path_points"], 0.16 * wide, 0.045, dot)
    if "driven_xy" in r_.files:
        strip("FR driven", r_["driven_xy"], 0.04 * wide, 0.05, blue)

SC.setup_render(sc, 1280, 720, a.samples)
cam = SC.camera("FR shot", (0, -30, 10), (0, 0, 0), 35.0)
if not a.no_scatter:
    t1 = time.time()
    src = SC.make_sources()
    SC.add_scatter(terrain, src, cam)
    SC.add_scatter(detail, src, cam, kinds=["grass"])
    TM["scatter_s"] = round(time.time() - t1, 2)


# ---------------------------------------------------------------------------------------------------------------------
# shots
# ---------------------------------------------------------------------------------------------------------------------
def frame_at(res, xy, ahead=0.0):
    """The frame where the vehicle's reference point + ``ahead`` m is nearest a world point."""
    b = res["body"]
    p = b[:, :3, 3] + b[:, :3, 0] * ahead
    return int(np.argmin(np.hypot(p[:, 0] - xy[0], p[:, 1] - xy[1])))


hump = next(s for s in stamps if s["kind"] == "hump_long")
short = next(s for s in stamps if s["kind"] == "hump_short")
if take == "road":
    f_car = frame_at(ride["car_road"], (hump["x"], hump["y"]))            # the front axle on the long hump
    f_truck = frame_at(ride["truck_road"], (short["x"], short["y"]))
    TRUCK_OFF = f_truck - f_car                                            # the truck is on the short hump just then


def set_frame(f):
    posers["car"].apply(int(np.clip(f, 0, len(posers["car"].res["t"]) - 1)))
    if "truck" in posers:
        posers["truck"].apply(int(np.clip(f + TRUCK_OFF, 0, len(posers["truck"].res["t"]) - 1)))
    bpy.context.view_layer.update()


def look(f, back, left, up, lens, aim=(0.0, 0.0, 0.6), who="car", aim_ahead=None):
    res = posers[who].res
    ff = int(np.clip(f + (TRUCK_OFF if who == "truck" else 0), 0, len(res["t"]) - 1))
    B = Matrix(res["body"][ff].tolist())
    veh = posers[who].veh
    mid = B @ Vector((veh.rear_x / 2 + aim[0], aim[1], aim[2]))
    fw = (B.to_3x3() @ Vector((1, 0, 0)))
    fw.z = 0
    fw.normalize()
    lf = Vector((-fw.y, fw.x, 0))
    pos = mid - fw * back + lf * left + Vector((0, 0, up))
    g = float(S.height(np.array([pos.x]), np.array([pos.y]))[0])
    pos.z = max(pos.z, g + 0.35)
    SC.camera("FR shot", tuple(pos), tuple(mid), lens)


SHOTS = {
    "road": {"hump": lambda f: look(f, -7.5, 5.5, 1.3, 40), "hump_side": lambda f: look(f, -1.0, 9.0, 0.9, 50),
             "truck": lambda f: look(f, -11.0, -7.5, 2.2, 38, who="truck"),
             "high": lambda f: look(f, 22.0, 16.0, 16.0, 30, aim=(20.0, 0, 0))},
    "track": {"climb": lambda f: look(f, -7.0, 4.5, 0.6, 38), "side": lambda f: look(f, -0.5, 7.5, 0.9, 45),
              "rear": lambda f: look(f, 8.0, -3.5, 1.6, 40)},
    "yard": {"yard": lambda f: SC.camera("FR shot", (7.0, -22.0, 15.0), (6.5, 6.0, 0.0), 26.0),
             "close": lambda f: look(f, -6.5, 4.5, 1.2, 38)},
}

stills = []
for item in [s for s in a.stills.split(",") if s]:
    nm, fr = (item.split(":") + [""])[:2]
    res = posers["car"].res
    if fr == "":
        if take == "road":
            f = f_car
        elif take == "track":                      # where the suspension works hardest
            tr = res["travel"]
            f = int(np.argmax(np.abs(tr[0] - tr[1]) + np.abs(tr[2] - tr[3])))
        else:
            f = int(len(res["t"]) * 0.42)
    else:
        f = int(fr)
    stills.append((nm, f))

w, h = (int(v) for v in a.size.split("x"))
for nm, f in stills:
    set_frame(f)
    SHOTS[take][nm](f)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.cycles.samples = a.samples
    bpy.context.view_layer.update()
    path = os.path.join(a.out, f"{take}_{nm}.jpg")
    dt = SC.render(path, TM, f"render_{take}_{nm}")
    TM[f"frame_{take}_{nm}"] = f
    print("rendered", path, round(dt, 1), "s", flush=True)

if a.clip:
    if a.clip == "auto":
        res = posers["car"].res
        if take == "road":
            mid = f_car
        elif take == "track":
            tr = res["travel"]
            mid = int(np.argmax(np.abs(tr[0] - tr[1]) + np.abs(tr[2] - tr[3])))
        else:
            mid = len(res["t"]) // 2
        f0, f1 = max(mid - 70, 0), min(mid + 55, len(res["t"]))
    else:
        f0, f1 = (int(v) for v in a.clip.split(":"))
    w, h = (int(v) for v in a.clip_size.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.cycles.samples = a.clip_samples
    fdir = os.path.join(a.out, f"clip_{take}")
    os.makedirs(fdir, exist_ok=True)
    res = posers["car"].res
    B = res["body"]
    # a follow camera: behind and above the car, its place smoothed over a second (what 0580's follow camera would do)
    pos = B[:, :3, 3] - B[:, :3, 0] * 8.5 + B[:, :3, 1] * 2.6 + np.array([0, 0, 2.6])
    kk = np.ones(25) / 25
    sm = np.column_stack([np.convolve(np.pad(pos[:, q], 12, mode="edge"), kk, mode="valid") for q in range(3)])
    t_clip = time.time()
    for q, f in enumerate(range(f0, f1)):
        set_frame(f)
        aim = Vector(B[f, :3, 3]) + Vector(B[f, :3, 0]) * 2.0 + Vector((0, 0, 0.8))
        SC.camera("FR shot", tuple(sm[f]), tuple(aim), 32.0)
        bpy.context.view_layer.update()
        SC.render(os.path.join(fdir, f"f{q:04d}.jpg"))
        if q % 10 == 0:
            print("clip frame", q, round(time.time() - t_clip, 1), "s", flush=True)
    TM[f"clip_{take}"] = dict(frames=f1 - f0, size=a.clip_size, samples=a.clip_samples,
                              seconds=round(time.time() - t_clip, 1),
                              s_per_frame=round((time.time() - t_clip) / max(f1 - f0, 1), 2))
    mp4 = os.path.join(a.out, f"clip_{take}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "25", "-i", os.path.join(fdir, "f%04d.jpg"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-movflags", "+faststart", mp4], check=True)
    print("clip", mp4, os.path.getsize(mp4))

TM["peak_mb"] = round(SC.peak_mb())
with open(os.path.join(a.out, f"scene_{take}.json"), "w") as fh:
    json.dump(TM, fh, indent=1, default=str)
print(json.dumps(TM, default=str))
