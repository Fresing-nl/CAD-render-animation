"""Study 0598 – wheels on 0571's terrain: the numbers. No Blender.

    ~/venv/bin/python tasks/0598/proto/measure_terrain.py [out_dir]

Scenes (all on 0571's site, ``terrain_site.make_site``):
  road    the road as a ready path (its right lane), a long and a short speed hump – Test car and Test truck
  track   the off-road track (mud, ruts, potholes, up to 25 % grade) – Test car on a drawn path
  yard    the potholed gravel yard – Test car DRIVEN with simulated keys (forward, reverse, forward), fitted, replayed
  km      a 1 km round over road, meadow and track – what a long drive costs
Writes out/terrain.json and out/ride_<scene>.npz (the Blender scene keys the vehicles from these).
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import drivecore as DC                           # noqa: E402
import ground as G                               # noqa: E402
import ride as R                                 # noqa: E402
import ride_terrain as RT                        # noqa: E402
import terrain_site as TS                        # noqa: E402
from spec import CAR, TRUCK                      # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "out")
os.makedirs(OUT, exist_ok=True)
FPS = 25.0
M = {}


class CurveRoute:
    """A drivecore.Curve as the ride's route (``ride.kinematics`` asks ``at(s)``)."""

    def __init__(self, cv: DC.Curve):
        self.cv, self.ss, self.length = cv, cv.ss, cv.length

    def at(self, s):
        p = self.cv.point(s)
        return p[:, 0], p[:, 1], self.cv.head(s), self.cv.curv(s)


def ride_on(veh, cv, v, ground, share, reverse=False, split=True):
    return RT.ride_on(veh, cv, v, ground, share, reverse=reverse, fps=FPS, split=split)


planted = RT.planted


def summary(res, veh=None):
    return RT.summary(res)


def save(name, res, extra=None):
    RT.save(os.path.join(OUT, f"ride_{name}.npz"), res, **(extra or {}))


# ---------------------------------------------------------------------------------------------------------------------
t0 = time.perf_counter()
T, road, track = TS.make_site()
stamps = TS.site_stamps(T, road, track)
S = TS.Surface(T, stamps)
M["site"] = dict(build_s=round(time.perf_counter() - t0, 2), grid_points=int(T.h.size), step_m=T.step,
                 road_m=round(float(np.hypot(*np.diff(road[:, :2], axis=0).T).sum()), 1),
                 track_m=round(float(np.hypot(*np.diff(track, axis=0).T).sum()), 1),
                 stamps={k: sum(1 for s in stamps if s["kind"] == k) for k in sorted({s["kind"] for s in stamps})})
print("site", M["site"])

# ---- 1. the 0.5 m grid cannot hold a hump: what a wheel would feel from the terrain alone -------------------------
hump = next(s for s in stamps if s["kind"] == "hump_long")
short = next(s for s in stamps if s["kind"] == "hump_short")
res = {}
for nm, st in (("long hump 75 mm x 3.7 m", hump), ("short hump 70 mm x 0.9 m", short)):
    u = np.linspace(-3, 3, 1201)
    x, y = st["x"] + u * math.cos(st["dir"]), st["y"] + u * math.sin(st["dir"])
    true = TS.stamps_height([st], x, y)
    best = 0.0
    for shift in np.linspace(0, 0.5, 11):                       # sampled on a 0.5 m grid (any phase), bilinear
        xs = np.arange(-3 + shift, 3.01, 0.5)
        grid = TS.stamps_height([st], st["x"] + xs * math.cos(st["dir"]), st["y"] + xs * math.sin(st["dir"]))
        best = max(best, float(np.abs(np.interp(u, xs, grid) - true).max()))
    res[nm] = dict(height_mm=round(float(true.max() * 1000), 1), worst_error_on_half_metre_grid_mm=round(best * 1000, 1))
M["half_metre_grid"] = res
print(res)

# ---- 2. the road as a ready path ----------------------------------------------------------------------------------
lane = TS.lane_line(road, ROAD_OFF := 1.75)
t0 = time.perf_counter()
pts, dev = DC.reduce_path(lane, 0.02, r_min=0.0, gap=2.0, first=40.0)
t_fit = time.perf_counter() - t0
cv_road = DC.Curve(pts)
# 0571's own road line is a uniform Catmull-Rom: what the front wheels would do following its lane exactly
s_l = np.r_[0.0, np.cumsum(np.hypot(*np.diff(lane, axis=0).T))]
dense_s = np.arange(0, s_l[-1], 0.05)
lx, ly = np.interp(dense_s, s_l, lane[:, 0]), np.interp(dense_s, s_l, lane[:, 1])
hd = np.unwrap(np.arctan2(np.gradient(ly, dense_s), np.gradient(lx, dense_s)))
st_raw = np.degrees(np.arctan(CAR.wheelbase * np.gradient(hd, dense_s)))
st_fit = np.degrees(np.arctan(CAR.wheelbase * cv_road.kappa))
M["road_as_path"] = dict(lane_m=round(float(s_l[-1]), 1), points=len(pts), max_off_mm=round(float(dev.max() * 1000), 1),
                         fit_ms=round(t_fit * 1000), offset_m=ROAD_OFF,
                         steer_jump_10cm_deg_road_line_as_drawn=round(float(np.abs(st_raw[2:] - st_raw[:-2]).max()), 2),
                         steer_jump_10cm_deg_fitted_path=round(float(np.abs(st_fit[2:] - st_fit[:-2]).max()), 2))
print("road as path", M["road_as_path"])

# ---- 3. fine tiles under the corridor ------------------------------------------------------------------------------
tiles = TS.FineTiles(T.half, coarse=S.coarse)
t0 = time.perf_counter()
keys = tiles.tiles_for(cv_road.xy[::20], 2.2)
n_new = tiles.fill(keys, S.height)
t_tiles = time.perf_counter() - t0
M["tiles_road"] = dict(tiles=n_new, tile_m=tiles.size, step_m=tiles.step, points=int(tiles.z.size),
                       megabytes=round(tiles.megabytes, 1), fill_s=round(t_tiles, 2),
                       us_per_point=round(t_tiles / tiles.z.size * 1e6, 2))
rng = np.random.default_rng(5)
k = rng.integers(0, len(cv_road.xy), 20000)
qx, qy = cv_road.xy[k, 0] + rng.uniform(-1.5, 1.5, 20000), cv_road.xy[k, 1] + rng.uniform(-1.5, 1.5, 20000)
t0 = time.perf_counter(); a = tiles.height(qx, qy); t_a = time.perf_counter() - t0
t0 = time.perf_counter(); b = S.height(qx, qy); t_b = time.perf_counter() - t0
M["tiles_road"].update(lookup_us=round(t_a / 20000 * 1e6, 3), direct_us=round(t_b / 20000 * 1e6, 3),
                       tile_vs_direct_max_mm=round(float(np.abs(a - b).max() * 1000), 2))
print("tiles", M["tiles_road"])

# ---- 4. any mesh -> fine tiles without rays --------------------------------------------------------------------------
V = T.verts()
Fq = T.grid_faces()
F3 = np.vstack([Fq[:, [0, 1, 2]], Fq[:, [0, 2, 3]]])
t0 = time.perf_counter()
Zm = TS.raster_mesh(V, F3, tiles, keys[:40])
t_r = time.perf_counter() - t0
err = []
for q, (i, j) in enumerate(keys[:40]):
    X, Y = tiles.grid_of(i, j)
    err.append(np.nanmax(np.abs(Zm[q] - S.coarse(X, Y))))
# a fine mesh (the first 12 tiles as a 10 cm mesh with the humps in it: what an imported detailed ground looks like)
fine_err, n_tri, t_f = [], 0, 0.0
for q, (i, j) in enumerate(keys[:12]):
    X, Y = tiles.grid_of(i, j)
    Xc, Yc = X[::2, ::2], Y[::2, ::2]
    Zc = S.height(Xc, Yc)
    nn = Xc.shape[0]
    Vf = np.column_stack([Xc.ravel(), Yc.ravel(), Zc.ravel()])
    ii = (np.arange(nn - 1)[:, None] * nn + np.arange(nn - 1)[None, :]).ravel()
    Ff = np.vstack([np.column_stack([ii, ii + 1, ii + nn + 1]), np.column_stack([ii, ii + nn + 1, ii + nn])])
    n_tri += len(Ff)
    t1 = time.perf_counter()
    Zf = TS.raster_mesh(Vf, Ff, tiles, [(i, j)])
    t_f += time.perf_counter() - t1
    fine_err.append(np.nanmax(np.abs(Zf[0][::2, ::2] - Zc)))
RAY_US = 21.0                                                     # scene.ray_cast per ray (0306, re-measured today)
M["mesh_to_tiles"] = dict(
    terrain_mesh=dict(tiles=40, triangles=int(len(F3)), seconds=round(t_r, 2), points=40 * 129 * 129,
                      us_per_point=round(t_r / (40 * 129 * 129) * 1e6, 2), max_error_mm=round(float(max(err)) * 1000, 2),
                      note="error = two flat triangles per 0.5 m cell against the bilinear cell"),
    fine_mesh_10cm=dict(tiles=12, triangles=int(n_tri), seconds=round(t_f, 2),
                        us_per_point=round(t_f / (12 * 129 * 129) * 1e6, 2), max_error_mm=round(float(max(fine_err)) * 1000, 3)),
    rays_us_per_point=RAY_US)
print("mesh -> tiles", M["mesh_to_tiles"])


# ---- 5. the rides ---------------------------------------------------------------------------------------------------
def keys_at_humps(cv, cruise, v_long, v_short):
    """Speed keys: cruise, slower over each hump (what a driver does; a hump prop could bring its own advice)."""
    ks = [(0.0, cruise)]
    for st, vv in ((hump, v_long), (short, v_short)):
        s_h, _ = cv.locate((st["x"], st["y"]))
        for ds, v in ((-22.0, cruise), (-4.0, vv), (3.0, vv), (16.0, cruise)):
            ks.append((float(cv.s_to_at(np.clip(s_h + ds, 0, cv.length))), v))
    ks.append((len(cv.points) - 1.0, cruise))
    return np.array(sorted(ks))


rides = {}
for veh, share, name, cruise, vl, vs in ((CAR, 0.55, "car_road", 45 / 3.6, 22 / 3.6, 12 / 3.6),
                                         (TRUCK, 0.35, "truck_road", 32 / 3.6, 14 / 3.6, 8 / 3.6)):
    model = DC.WheeledModel(veh, kind="car" if veh is CAR else "truck")
    piece = DC.Piece(points=pts, speed_keys=keys_at_humps(cv_road, cruise, vl, vs))
    drive = DC.Drive(model.kind, veh.name, [piece])
    t0 = time.perf_counter()
    trk = DC.plan(drive, model, FPS, surface=S)
    t_plan = time.perf_counter() - t0
    cv = piece.curve()
    slope = np.gradient(S.coarse(cv.xy[:, 0], cv.xy[:, 1]), cv.ss)
    v = DC.speed_profile(cv, model.limits(), DC._wanted_speed(piece, cv, cruise), 0.0, 0.0,
                         grip=S.grip(cv.xy[:, 0], cv.xy[:, 1]), slope=slope)
    res = ride_on(veh, cv, v, tiles, share)
    sm = summary(res, veh)
    sm.update(plan_ms=round(t_plan * 1000), plan_frames=len(trk), notes=trk.notes, planted=planted(veh, res, tiles))
    old = ride_on(veh, cv, v, tiles, share, split=False)             # round 1's way: the terrain's heights as "bumps"
    sm["round_1_way"] = dict(planted=planted(veh, old, tiles), airborne_frames=int(old.airborne.any(0).sum()),
                             pitch_deg=[round(float(np.degrees(old.pitch.min())), 2),
                                        round(float(np.degrees(old.pitch.max())), 2)])
    rides[name] = sm
    save(name, res, dict(path_points=pts, path_xy=cv.xy[::4]))
    print(name, {k: v for k, v in sm.items() if k != "notes"})

# the off-road track: a path drawn along it (the clicks = the track's own control points, joined to the road's lane)
model = DC.WheeledModel(CAR)
clicks = np.array([(52.0, -29.3), (64.0, -35.5)] + TS.TRACK, float)
piece = DC.Piece(points=clicks, start_dir=(0.89, -0.45))
cv = piece.curve()
keys = tiles.tiles_for(cv.xy[::20], 2.2)
t0 = time.perf_counter(); n_new = tiles.fill(keys, S.height); t_fill = time.perf_counter() - t0
slope = np.gradient(S.coarse(cv.xy[:, 0], cv.xy[:, 1]), cv.ss)
v = DC.speed_profile(cv, model.limits(), np.full(len(cv.ss), 14 / 3.6), 0.0, 0.0, grip=S.grip(cv.xy[:, 0], cv.xy[:, 1]),
                     slope=slope)
res = ride_on(CAR, cv, v, tiles, 0.55)
sm = summary(res, CAR)
sm.update(new_tiles=n_new, tiles_fill_s=round(t_fill, 2), max_grade_pct=round(float(np.abs(slope).max() * 100), 1),
          planted=planted(CAR, res, tiles), too_tight=len(cv.too_tight(model.limits().r_min)))
rides["car_track"] = sm
save("car_track", res, dict(path_points=clicks, path_xy=cv.xy[::4]))
print("car_track", sm)

# the yard: DRIVEN with simulated keys (irregular ticks), fitted, then every piece ridden
rng = np.random.default_rng(7)


def ticks(Tm, hz=60.0):
    t, out = 0.0, []
    while t < Tm:
        dt = max(1.0 / hz + rng.normal(0, 0.003) + (rng.uniform(0.04, 0.12) if rng.random() < 0.01 else 0.0), 0.004)
        t += dt
        out.append(dt)
    return out


EV = [(0.3, "press", "UP"), (3.2, "release", "UP"), (2.6, "press", "LEFT"), (4.4, "release", "LEFT"),
      (4.5, "press", "UP"), (5.6, "release", "UP"), (5.2, "press", "RIGHT"), (7.4, "release", "RIGHT"),
      (7.6, "press", "DOWN"), (13.6, "release", "DOWN"),                       # brake, then (held) reverse
      (10.6, "press", "LEFT"), (12.6, "release", "LEFT"),
      (14.0, "press", "UP"), (17.5, "release", "UP"), (15.2, "press", "RIGHT"), (16.3, "release", "RIGHT"),
      (17.6, "press", "DOWN"), (20.5, "release", "DOWN")]
start = model.start(27.0, -6.5, math.radians(10.0))
smp = DC.play(model, EV, 21.0, start=start, hz_ticks=ticks(21.0))
t0 = time.perf_counter()
drive, rep = DC.fit(smp, model)
t_fit = time.perf_counter() - t0
yard = dict(samples=len(smp), seconds=round(float(smp[-1, 0]), 1), fit_ms=round(t_fit * 1000), pieces=rep,
            stored_bytes=dict(form=DC.stored_bytes(drive, False), with_recording=DC.stored_bytes(drive, True)))
parts = []
allxy = np.vstack([p.curve().xy for p in drive.pieces])
keys = tiles.tiles_for(allxy[::10], 2.5)
tiles.fill(keys, S.height)
for pi, p in enumerate(drive.pieces):
    # the curve the way the car FACES: a reverse piece's points backwards
    cvf = DC.Curve(p.points[::-1], None if p.end_dir is None else tuple(-np.array(p.end_dir)),
                   None if p.start_dir is None else tuple(-np.array(p.start_dir))) if p.reverse else p.curve()
    cvd = p.curve()
    v = np.maximum(DC._wanted_speed(p, cvd, 3.0), 0.15)
    v[0] = v[-1] = 0.15
    r = ride_on(CAR, cvf, v, tiles, 0.55, reverse=p.reverse)
    parts.append(r)
    yard[f"piece_{pi + 1}"] = dict(summary(r, CAR), planted=planted(CAR, r, tiles))
t_all = []
tt = 0.0
cat = {k: [] for k in ("body", "origin", "heading", "pitch", "roll", "travel", "steer", "speed", "plane")}
for p, r in zip(drive.pieces, parts):
    tt += p.wait
    t_all.append(r.t + tt)
    tt += r.t[-1]
    for k in cat:
        cat[k].append(getattr(r, k))
spin0 = 0.0
spins = []
for r in parts:                                               # wheel spin carries on over the pieces
    spins.append(r.spin + spin0)
    spin0 = spins[-1][:, -1:]
np.savez(os.path.join(OUT, "ride_car_yard.npz"), t=np.concatenate(t_all), body=np.concatenate(cat["body"]),
         origin=np.vstack(cat["origin"]), heading=np.concatenate(cat["heading"]),
         pitch=np.concatenate(cat["pitch"]), roll=np.concatenate(cat["roll"]), travel=np.hstack(cat["travel"]),
         steer=np.hstack(cat["steer"]), spin=np.hstack(spins), speed=np.concatenate(cat["speed"]), xc=parts[0].xc,
         plane=np.hstack(cat["plane"]),
         driven_xy=smp[:, 1:3], path_points=np.vstack([p.points for p in drive.pieces]),
         path_xy=np.vstack([p.curve().xy[::2] for p in drive.pieces]),
         piece_len=np.array([len(p.points) for p in drive.pieces]))
rides["car_yard"] = yard
print("yard", json.dumps(yard)[:900])

# ---- 6. a 1 km round ------------------------------------------------------------------------------------------------
round_clicks = np.array([(-118, -52.5), (-80, -43.8), (-40, -27.8), (-14, -19.8), (14, -17.8), (40, -25.8), (64, -36),
                         (82, -22), (92, 2), (90, 26), (76, 46), (54, 54), (30, 44), (22, 24), (30, 4), (26, -8),
                         (8, -12), (-12, -11), (-30, -16), (-52, -30), (-78, -20), (-96, 4), (-104, 34), (-90, 52),
                         (-70, 44), (-56, 70), (-20, 84), (20, 78), (40, 92), (10, 108), (-40, 104), (-84, 84), (-110, 70),
                         (-112, 44), (-92, 24), (-72, 14), (-80, -8), (-104, -30), (-116, -44)], float)
tiles2 = TS.FineTiles(T.half, coarse=S.coarse)
t0 = time.perf_counter()
cvk = DC.Curve(round_clicks)
t_curve = time.perf_counter() - t0
t0 = time.perf_counter()
kk = tiles2.tiles_for(cvk.xy[::20], 2.2)
tiles2.fill(kk, S.height)
t_tiles = time.perf_counter() - t0
t0 = time.perf_counter()
slope = np.gradient(S.coarse(cvk.xy[:, 0], cvk.xy[:, 1]), cvk.ss)
v = DC.speed_profile(cvk, model.limits(), np.full(len(cvk.ss), 40 / 3.6), 0.0, 0.0,
                     grip=S.grip(cvk.xy[:, 0], cvk.xy[:, 1]), slope=slope)
t_speed = time.perf_counter() - t0
res = ride_on(CAR, cvk, v, tiles2, 0.55)
sm = summary(res, CAR)
t0 = time.perf_counter()
res_direct_lift = R.kinematics(CurveRoute(cvk), CAR, np.linspace(0, cvk.length, 4000), S)["lift"]
t_direct = (time.perf_counter() - t0) / 4000 * len(res.t) * 40          # the same wheel points at 1 ms, asked directly
sm.update(length_m=round(cvk.length, 1), curve_ms=round(t_curve * 1000), tiles=len(kk),
          tiles_megabytes=round(tiles2.megabytes, 1), tiles_fill_s=round(t_tiles, 2), speed_plan_ms=round(t_speed * 1000),
          slowest_kmh=round(float(v[20:-20].min() * 3.6), 1), mean_kmh=round(float(cvk.length / res.t[-1] * 3.6), 1),
          wheels_without_tiles_s_estimate=round(t_direct, 1),
          tiles_by_rays_s_estimate=round(tiles2.z.size * RAY_US / 1e6, 1),
          too_tight=len(cvk.too_tight(model.limits().r_min)), planted=planted(CAR, res, tiles2))
sm["total_build_s"] = round(t_curve + t_tiles + t_speed + sum(res.timings.values()), 2)
rides["car_km"] = sm
save("car_km", res, dict(path_points=round_clicks, path_xy=cvk.xy[::4]))
print("km", sm)

# ---- 7. a trailer behind the truck's track (the lane's own follower) -----------------------------------------------
model_t = DC.WheeledModel(TRUCK, kind="truck")
trk = DC.plan(DC.Drive("truck", "Test truck", [DC.Piece(points=round_clicks[:13])]), model_t, FPS, surface=S,
              cruise=25 / 3.6)
t0 = time.perf_counter()
th = DC.trailer(trk, hitch_back=-0.6, length=7.6)
M["trailer"] = dict(frames=len(trk), ms=round((time.perf_counter() - t0) * 1000, 1),
                    largest_angle_to_tractor_deg=round(float(np.degrees(np.abs(th - trk.heading)).max()), 1),
                    notes=trk.notes)
print("trailer", M["trailer"])

M["rides"] = rides
np.savez(os.path.join(OUT, "site.npz"), road=road, track=track, lane=lane, round_clicks=round_clicks)
with open(os.path.join(OUT, "terrain.json"), "w") as fh:
    json.dump(M, fh, indent=1, default=float)
print("written", os.path.join(OUT, "terrain.json"))
