"""Study 0598 – the shared drive / path core measured on every kind. No Blender.

    ~/venv/bin/python tasks/0598/proto/measure_drive.py [out_dir]

  1. one recorder, one fit, one plan for: car, truck, rear-steer forklift, crane on wheels (crab), tracked machine,
     a harbour tug and a supply vessel (0312's model behind the same interface) – driven with scripted keys
  2. the replay against what was driven (place and time)
  3. where a speed key lives: path points ("at") against metres and share of the length, after an edit
  4. re-drive a stretch
  5. what a recording weighs
Writes out/drive.json and out/drive_tracks.npz (for the pictures).
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import drivecore as DC                           # noqa: E402
from spec import CAR, TRUCK                      # noqa: E402
from vessels_0312 import presets as VP           # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "out")
os.makedirs(OUT, exist_ok=True)
FPS = 25.0
M, TR = {}, {}
rng = np.random.default_rng(11)


def ticks(Tm, hz=60.0):
    """Irregular timer ticks as Blender gives them: jitter, and now and then a hitch of 40–120 ms."""
    t, out = 0.0, []
    while t < Tm:
        dt = max(1.0 / hz + rng.normal(0, 0.003) + (rng.uniform(0.04, 0.12) if rng.random() < 0.01 else 0.0), 0.004)
        t += dt
        out.append(dt)
    return out


def hold(key, a, b):
    return [(a, "press", key), (b, "release", key)]


def tap(key, t):
    return [(t, "press", key), (t + 0.05, "release", key)]


def replay_error(trk, smp):
    """The planned track against the recording: how far apart at the same moment (place), and on the path."""
    t0 = smp[0, 0]
    keep = np.hypot(smp[:, 4], smp[:, 5]) > 0.05
    px = np.interp(smp[:, 0] - t0, trk.t, trk.x)
    py = np.interp(smp[:, 0] - t0, trk.t, trk.y)
    d = np.hypot(px - smp[:, 1], py - smp[:, 2])
    # nearest point of the planned line, whatever the moment
    sl = np.r_[0.0, np.cumsum(np.hypot(np.diff(trk.x), np.diff(trk.y)))]
    sd = np.arange(0.0, sl[-1], 0.02)
    lx, ly = np.interp(sd, sl, trk.x), np.interp(sd, sl, trk.y)
    near = np.array([np.hypot(lx - x, ly - y).min() for x, y in smp[keep][::3, 1:3]])
    return dict(same_moment_m_mean=round(float(d[keep].mean()), 2), same_moment_m_max=round(float(d[keep].max()), 2),
                line_mm_mean=round(float(near.mean() * 1000), 1), line_mm_max=round(float(near.max() * 1000), 1),
                seconds_driven=round(float(smp[-1, 0] - t0), 1), seconds_replayed=round(float(trk.t[-1]), 1))


# ---- 1 + 2. every kind through the same recorder, fit and plan -----------------------------------------------------
KINDS = []
car = DC.WheeledModel(CAR, kind="car")
KINDS.append(("car", car, 34.0, hold("UP", 0.3, 6.0) + hold("LEFT", 3.0, 5.2) + hold("UP", 7.0, 12.0)
              + hold("RIGHT", 8.0, 10.5) + hold("LEFT", 12.5, 14.0) + hold("DOWN", 14.5, 22.0)
              + hold("RIGHT", 18.5, 21.0) + hold("UP", 22.5, 29.0) + hold("LEFT", 24.0, 26.5) + hold("DOWN", 30.0, 33.0)))
truck = DC.WheeledModel(TRUCK, kind="truck")
KINDS.append(("truck", truck, 46.0, hold("UP", 0.3, 9.0) + hold("RIGHT", 4.0, 8.0) + hold("UP", 11.0, 18.0)
              + hold("LEFT", 12.0, 16.5) + hold("DOWN", 19.0, 30.0) + hold("LEFT", 25.0, 29.0)
              + hold("UP", 31.0, 40.0) + hold("RIGHT", 33.0, 37.0) + hold("DOWN", 41.0, 45.0)))
fork = DC.WheeledModel(CAR, kind="forklift", rear_steer=True, name="Rear-steer test machine (Test car's size)")
KINDS.append(("forklift", fork, 30.0, hold("UP", 0.3, 3.0) + hold("LEFT", 1.5, 4.0) + hold("DOWN", 4.5, 11.0)
              + hold("RIGHT", 7.5, 10.0) + hold("UP", 11.5, 15.0) + hold("RIGHT", 12.0, 14.5) + hold("DOWN", 15.5, 22.0)
              + hold("LEFT", 18.0, 21.0) + hold("UP", 22.5, 25.0) + hold("DOWN", 26.0, 29.0)))
crane = DC.WheeledModel(TRUCK, kind="crane", crab_max=math.radians(20.0), name="Test crane carrier (Test truck's size)")
KINDS.append(("crane (crab)", crane, 44.0, hold("UP", 0.3, 5.0) + hold("Q", 6.0, 16.0) + hold("UP", 7.0, 14.0)
              + hold("UP", 18.0, 24.0) + hold("LEFT", 19.0, 23.0) + hold("E", 26.0, 36.0) + hold("UP", 27.0, 33.0)
              + hold("DOWN", 37.0, 43.0)))
crawler = DC.TrackedModel()
KINDS.append(("tracked", crawler, 150.0, tap("UP", 1.0) + tap("UP", 1.5) + tap("UP", 2.0) + tap("UP", 2.5) + tap("UP", 3.0)
              + tap("UP", 3.5) + tap("UP", 4.0) + tap("UP", 4.5) + tap("UP", 5.0) + tap("UP", 5.5)
              + hold("LEFT", 30.0, 50.0) + hold("SPACE", 70.0, 76.0) + hold("A", 78.0, 93.0)
              + tap("UP", 96.0) + tap("UP", 96.5) + tap("UP", 97.0) + tap("UP", 97.5) + tap("UP", 98.0)
              + hold("RIGHT", 110.0, 125.0) + hold("SPACE", 140.0, 149.0)))
tug = DC.VesselModel(VP.BY_KEY["TUG"])
KINDS.append(("harbour tug", tug, 240.0, [e for k in range(8) for e in tap("UP", 1.0 + 0.4 * k)]
              + hold("LEFT", 40.0, 70.0) + hold("RIGHT", 95.0, 120.0) + hold("SPACE", 150.0, 152.0)
              + hold("Q", 175.0, 195.0) + hold("A", 200.0, 215.0)))
psv = DC.VesselModel(VP.BY_KEY["PSV"])
KINDS.append(("supply vessel", psv, 420.0, [e for k in range(7) for e in tap("UP", 1.0 + 0.4 * k)]
              + hold("LEFT", 90.0, 150.0) + hold("RIGHT", 200.0, 250.0) + hold("SPACE", 300.0, 302.0)
              + hold("E", 350.0, 390.0)))

kinds = {}
for name, model, secs, ev in KINDS:
    tk = ticks(secs)
    t0 = time.perf_counter()
    smp = DC.play(model, ev, secs, hz_ticks=tk)
    t_play = time.perf_counter() - t0
    t0 = time.perf_counter()
    drive, rep = DC.fit(smp, model)
    t_fit = time.perf_counter() - t0
    t0 = time.perf_counter()
    trk = DC.plan(drive, model, FPS, as_driven=False) if model.follows == "piloted" else DC.plan(
        DC.Drive(drive.kind, drive.preset, [DC.replace(p, samples=None) for p in drive.pieces], made="driven"), model, FPS)
    t_plan = time.perf_counter() - t0
    rec_trk = DC.plan(drive, model, FPS)               # unedited: plays the recording itself
    raw = smp.astype(np.float32).tobytes()
    lim = model.limits(0.0)
    kinds[name] = dict(
        model=model.name, follows=model.follows, axes={a: ax.behaviour for a, ax in model.axes.items()},
        r_min_m=round(lim.r_min, 1), samples=len(smp), ticks=len(tk),
        step_us=round(t_play / max(sum(max(1, math.ceil(d / DC.SUB)) for d in tk), 1) * 1e6, 1),
        driven_m=round(float(sum(r["driven_m"] for r in rep)), 1), pieces=len(rep),
        points=int(sum(r["points"] for r in rep)), speed_keys=int(sum(r["speed_keys"] for r in rep)),
        heading_keys=int(sum(r["heading_keys"] for r in rep)),
        max_dev_mm=max(r["max_dev_mm"] for r in rep), mean_dev_mm=round(float(np.mean([r["mean_dev_mm"] for r in rep])), 1),
        fit_ms=round(t_fit * 1000), plan_ms=round(t_plan * 1000), plan_frames=len(trk),
        replay_of_the_form=replay_error(trk, smp), replay_of_the_recording=replay_error(rec_trk, smp),
        notes=trk.notes,
        bytes=dict(form=DC.stored_bytes(drive, False), recording=len(raw), recording_zlib=len(zlib.compress(raw, 6))),
        per_piece=rep)
    TR[f"{name}_driven"] = smp[:, 1:4]
    TR[f"{name}_plan"] = np.column_stack([trk.x, trk.y, trk.heading])
    TR[f"{name}_points"] = np.vstack([p.points for p in drive.pieces])
    print(name, {k: v for k, v in kinds[name].items() if k not in ("per_piece", "axes")})
M["kinds"] = kinds

# ---- 2b. a DRAWN path, every kind: the real line and what the tool says ---------------------------------------------
clicks = np.array([(0, 0), (30, 0), (48, 10), (52, 30), (40, 46), (18, 50), (6, 64), (10, 84)], float)
drawn = {}
for name, model, scale in (("car", car, 1.0), ("truck", truck, 1.0), ("forklift", fork, 1.0), ("crane (crab)", crane, 1.0),
                           ("tracked", crawler, 1.0), ("harbour tug", tug, 8.0), ("supply vessel", psv, 8.0)):
    d = DC.Drive(model.kind, model.name, [DC.Piece(points=clicks * scale)])
    t0 = time.perf_counter()
    trk = DC.plan(d, model, FPS)
    ms = (time.perf_counter() - t0) * 1000
    cv = d.pieces[0].curve()
    drawn[name] = dict(path_m=round(cv.length, 1), frames=len(trk), seconds=round(float(trk.t[-1]), 1), plan_ms=round(ms),
                       off_path_m_mean=round(float(trk.off.mean()), 2), off_path_m_max=round(float(trk.off.max()), 2),
                       notes=trk.notes)
    TR[f"drawn_{name}"] = np.column_stack([trk.x, trk.y, trk.heading])
    TR[f"drawn_{name}_path"] = cv.xy[::4]
    print("drawn", name, drawn[name])
M["drawn"] = drawn

# ---- 3. where a key lives: path points against metres / share of the length ------------------------------------------
base = np.array([(0, 0), (25, 0), (50, 6), (75, 2), (100, 10), (125, 6), (150, 0), (175, 4), (200, 0)], float)
cv0 = DC.Curve(base)
key_world = np.array([162.0, 2.2])                                  # "slow down HERE" (a gate beside the path)
s_key, _ = cv0.locate(key_world)
at_key = float(cv0.s_to_at(s_key))
share = s_key / cv0.length
edits = {
    "move point 3 (far before the key) 8 m sideways": np.array([p if i != 2 else p + (0, 8.0) for i, p in enumerate(base)]),
    "move point 7 (the point before the key) 3 m sideways": np.array([p if i != 6 else p + (0, 3.0) for i, p in enumerate(base)]),
    "add a detour of two points before the key": np.vstack([base[:3], [(60, 22), (72, 20)], base[3:]]),
    "delete point 4": np.vstack([base[:3], base[4:]]),
}
res = {}
for label, pts in edits.items():
    cv1 = DC.Curve(pts)
    shift = len(pts) - len(base)                                     # the tool renumbers keys behind an added point
    a1 = at_key + shift
    out = {}
    for scheme, s1 in (("path points (at)", float(cv1.at_to_s(a1))), ("metres from the start", s_key),
                       ("share of the length", share * cv1.length)):
        p1 = cv1.point([min(s1, cv1.length)])[0]
        out[scheme] = round(float(np.hypot(*(p1 - cv0.point([s_key])[0]))), 2)
    res[label] = dict(length_before_m=round(cv0.length, 1), length_after_m=round(cv1.length, 1), key_moved_m=out)
M["where_a_key_lives"] = res
print(json.dumps(res, indent=1))

# ---- 4. re-drive a stretch --------------------------------------------------------------------------------------------
line = np.array([(0, 0), (40, 0), (80, 4), (120, 0), (160, -6), (200, 0), (240, 0)], float)
d0 = DC.Drive("car", CAR.name, [DC.Piece(points=line, speed_keys=np.array([(0, 8.0), (3.0, 5.0), (6.0, 8.0)]))],
              made="drawn")
cv = d0.pieces[0].curve()
st, s0 = DC.state_at(d0, car, 0, 1.5)


def drive_offset(model, st, cv, s_from, offs, secs):
    """A scripted driver with a stick: aims at a point ahead on the old path pushed sideways by offs(s)."""
    rec = DC.Recorder(model, start=st)
    s_near = s_from
    for _ in range(int(secs * 60)):
        s_near, _e = cv.locate((rec.s.x, rec.s.y), near=s_near)
        sa = min(s_near + 6.0, cv.length)
        p = cv.point([sa])[0]
        h = float(cv.head([sa])[0])
        tgt = p + offs(sa) * np.array([-math.sin(h), math.cos(h)])
        err = (math.atan2(tgt[1] - rec.s.y, tgt[0] - rec.s.x) - rec.s.heading + math.pi) % (2 * math.pi) - math.pi
        go = 0.5 if rec.s.u < 8.0 else 0.0
        rec.tick(DC.Controls(go=go, steer=float(np.clip(err / model.steer_mid * 1.2, -1, 1)), analog=True), 1 / 60.0)
        if s_near > cv.length - 1.0:
            break
    return rec.array()


red = {}
for label, offs, secs in (("round a parked thing and back", lambda s: 3.0 * math.exp(-((s - (s0 + 40)) / 14.0) ** 2), 14.0),
                          ("off to another end", lambda s: min(0.25 * max(s - s0 - 5, 0), 30.0), 12.0)):
    smp = drive_offset(car, st, cv, s0, offs, secs)
    t0 = time.perf_counter()
    d1, info = DC.redrive(d0, car, 0, 1.5, smp)
    ms = (time.perf_counter() - t0) * 1000
    cv1 = d1.pieces[0].curve()
    def far(points, curve):
        return float(max(np.hypot(curve.xy[:, 0] - x, curve.xy[:, 1] - y).min() for x, y in points[::5]))
    before = cv.xy[cv.ss < s0 - 3.0]
    dev_head = far(before, cv1)
    info.update(redrive_ms=round(ms), driven_m=round(float(np.hypot(*np.diff(smp[:, 1:3], axis=0).T).sum()), 1),
                old_part_before_the_cut_moved_mm=round(dev_head * 1000, 1),
                new_line_off_the_driven_mm=round(far(smp[:int(len(smp) * (0.55 if "back" in label else 1.0)), 1:3], cv1) * 1000, 1),
                speed_keys=[len(d0.pieces[0].speed_keys), len(d1.pieces[0].speed_keys)])
    if info["rejoined"]:
        after = cv.xy[cv.ss > info["rejoin_at_old_m"] + 12.0]
        info["old_part_after_the_rejoin_moved_mm"] = round(far(after, cv1) * 1000, 1)
    d2, _ = DC.redrive(d0, car, 0, 1.5, smp, pins=False)           # without the pins that hold the old path
    cv2 = d2.pieces[0].curve()
    info["without_pins"] = dict(points_after=len(d2.pieces[0].points), before_the_cut_moved_mm=round(far(before, cv2) * 1000, 1))
    if info["rejoined"]:
        info["without_pins"]["after_the_rejoin_moved_mm"] = round(far(after, cv2) * 1000, 1)
    red[label] = info
    TR[f"redrive_{len(red)}_old"] = cv.xy[::4]
    TR[f"redrive_{len(red)}_new"] = cv1.xy[::4]
    TR[f"redrive_{len(red)}_driven"] = smp[:, 1:3]
    print(label, info)
M["redrive"] = red

# ---- 5. the curve kinds on a fitted drive (the curve study has the full tables) --------------------------------------
smp = DC.play(car, KINDS[0][3], 34.0, hz_ticks=ticks(34.0))
cmp_ = {}
for kind in ("c2", "catmull"):
    d, rep = DC.fit(smp, car, kind=kind)
    cv = d.pieces[0].curve(kind)
    st_deg = np.degrees(np.arctan(car.L * cv.kappa))
    cmp_[kind] = dict(points=[r["points"] for r in rep], max_dev_mm=[r["max_dev_mm"] for r in rep],
                      steer_jump_10cm_deg=round(float(np.abs(st_deg[2:] - st_deg[:-2]).max()), 2))
M["fit_by_curve_kind"] = cmp_
print(cmp_)

np.savez(os.path.join(OUT, "drive_tracks.npz"), **{k.replace(" ", "_").replace("(", "").replace(")", ""): v
                                                   for k, v in TR.items()})
with open(os.path.join(OUT, "drive.json"), "w") as fh:
    json.dump(M, fh, indent=1, default=float)
print("written", os.path.join(OUT, "drive.json"))
