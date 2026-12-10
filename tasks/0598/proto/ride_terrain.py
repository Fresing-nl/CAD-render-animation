"""Study 0598 – the ride on a terrain: 0306's ride solve (``ride.Ride``, unchanged) on top of a **carrying plane**.

0306's ride is linear about the vehicle standing on flat ground at z = 0: fed with a terrain's heights it starts metres
off, and on a slope its small-angle pose leaves the wheels in the air or in the ground (measured: decimetres on 0571's
road, unstable on its 25 % track). So here, per moment:

  1. the **carrying plane** = the plane through the ground under the wheels (least squares), smoothed over 0.15 s:
     the vehicle's place on the terrain as an exact rigid pose (any slope);
  2. the **ride** = 0306's solve on what is left (the ground under each wheel minus the plane: bumps, potholes, twist),
     with gravity's pull along the slope added to the speeding-up / cornering loads;
  3. the body's pose = plane pose x ride pose. The wheels are placed in the tilted frame (two passes: a slope shortens
     the wheelbase on the map).

``ride_on`` returns per frame the body's 4x4 (vehicle frame -> world), wheel travel / steer / spin; ``planted`` checks
the result against the ground the way a viewer would: is every tyre on the ground?
"""

from __future__ import annotations

import math
import os
import sys
import time
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import ground as G                               # noqa: E402
import ride as R                                 # noqa: E402

GRAV = 9.81


def _gauss(a: np.ndarray, sigma: float) -> np.ndarray:
    """Smooth along the last axis (reflecting ends)."""
    if sigma < 0.5:
        return a
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    pad = np.concatenate([np.repeat(a[..., :1], r, -1), a, np.repeat(a[..., -1:], r, -1)], -1)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode="valid"), -1, pad)


def ride_on(veh, cv, v: np.ndarray, ground, share: float, reverse: bool = False, fps: float = 25.0, dt: float = 1e-3,
            plane_s: float = 0.15, split: bool = True):
    """The ride along one piece. ``cv`` (a drivecore.Curve) runs the way the vehicle FACES (a reverse piece is driven
    from its far end); ``v`` = speed (m/s, > 0) at ``cv.ss`` in the order driven; ``ground.height(x, y)``."""
    tm = {}
    t0 = time.perf_counter()
    s = cv.ss
    vm = np.maximum(0.5 * (v[1:] + v[:-1]), 1e-3)
    t = np.r_[0.0, np.cumsum(np.diff(s) / vm)]
    tt = np.arange(0.0, float(t[-1]) + dt, dt)
    st = np.interp(tt, t, s)
    vt = np.interp(st, s, v)
    at = np.gradient(vt, dt)
    if reverse:
        st, vt, at = cv.length - st, -vt, -at
    p = cv.point(st)
    h = cv.head(st)
    kap = cv.curv(st)
    tm["path + speed"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    whs = R.wheels_of(veh)
    rx = veh.rear_x
    ride = R.Ride(veh, share)
    xc = ride.xc
    n, nw = len(st), len(whs)
    fwd = np.stack([np.cos(h), np.sin(h)], -1)
    left = np.stack([-np.sin(h), np.cos(h)], -1)
    steer = np.zeros((nw, n))
    for i, w in enumerate(whs):
        if w.steered:
            steer[i] = np.arctan((w.x - rx) * kap / (1.0 - w.y * kap))
    A = np.array([[1.0, w.x - xc, w.y] for w in whs])                 # plane: z = c0 + c1 * along + c2 * left
    pinv = np.linalg.pinv(A)
    c = np.zeros((3, n))
    lift = cx = cy = None
    for _pass in range(2 if split else 1):
        fx = 1.0 / np.sqrt(1.0 + c[1] ** 2)                           # a slope shortens the vehicle on the map
        fy = 1.0 / np.sqrt(1.0 + c[2] ** 2)
        cx = np.stack([p[:, 0] + fwd[:, 0] * (w.x - rx) * fx + left[:, 0] * w.y * fy for w in whs])
        cy = np.stack([p[:, 1] + fwd[:, 1] * (w.x - rx) * fx + left[:, 1] * w.y * fy for w in whs])
        lift = np.stack([G.wheel_centre_z(ground, cx[i], cy[i], h + steer[i], w.r, w.w)[0] - w.r
                         for i, w in enumerate(whs)])
        if split:
            c = _gauss(pinv @ lift, plane_s / dt)
            c[1] /= fx                                                # per metre on the map
            c[2] /= fy
    fx = 1.0 / np.sqrt(1.0 + c[1] ** 2)
    fy = 1.0 / np.sqrt(1.0 + c[2] ** 2)
    plane_at = np.stack([c[0] + c[1] * (w.x - xc) * fx + c[2] * w.y * fy for w in whs])
    resid = lift - plane_at if split else lift
    tm["wheels on the ground"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    a_long = at + (GRAV * c[1] * fx if split else 0.0)                # uphill pulls back like speeding up
    a_lat = vt ** 2 * kap + (GRAV * c[2] * fy if split else 0.0)      # left side higher pulls right like a left turn
    q, tf = ride.run(resid, a_long, a_lat, dt)
    tm["ride (1 ms steps)"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    step = int(round(1.0 / (fps * dt)))
    idx = np.arange(0, len(tt), step)
    F = len(idx)
    body = np.zeros((F, 4, 4))
    for k, f in enumerate(idx):
        ex = np.array([fwd[f, 0], fwd[f, 1], c[1, f]])
        ex /= np.linalg.norm(ex)
        ey0 = np.array([left[f, 0], left[f, 1], c[2, f]])
        ez = np.cross(ex, ey0)
        ez /= np.linalg.norm(ez)
        ey = np.cross(ez, ex)
        Rp = np.column_stack([ex, ey, ez])
        pc = np.array([p[f, 0] + ex[0] * (xc - rx), p[f, 1] + ex[1] * (xc - rx), c[0, f]])   # the plane under the CoG
        th, ph = q[f, 1], q[f, 2]
        Ry = np.array([[math.cos(th), 0, -math.sin(th)], [0, 1, 0], [math.sin(th), 0, math.cos(th)]])   # nose up
        Rx = np.array([[1, 0, 0], [0, math.cos(ph), -math.sin(ph)], [0, math.sin(ph), math.cos(ph)]])   # left side up
        Rb = Rp @ Ry @ Rx
        piv = np.array([xc, 0.0, 0.0])
        body[k, :3, :3] = Rb
        body[k, :3, 3] = pc + Rp @ np.array([0.0, 0.0, q[f, 0]]) - Rb @ piv
        body[k, 3, 3] = 1.0
    rolled = np.concatenate([np.zeros((nw, 1)), np.cumsum(np.hypot(np.diff(cx, axis=1), np.diff(cy, axis=1)), axis=1)],
                            axis=1) * (-1.0 if reverse else 1.0)
    tm["frames"] = time.perf_counter() - t0
    return SimpleNamespace(
        t=tt[idx], body=body, origin=np.stack([body[:, 0, 3], body[:, 1, 3]], -1), heading=h[idx],
        travel=ride.wheel_travel(q)[idx].T, steer=steer[:, idx],
        spin=np.array([rolled[i, idx] / w.r for i, w in enumerate(whs)]), tyre_force=tf[idx].T, speed=vt[idx], xc=xc,
        pitch=q[idx, 1], roll=q[idx, 2], heave=q[idx, 0], plane=c[:, idx], timings=tm, airborne=tf[idx].T < 1.0,
        ref=p[idx])


def planted(veh, res, ground):
    """How well the keyed wheels stand on the ground: every frame, every wheel – the wheel centre where the keys put
    it (body pose x the wheel's place + its travel) against the height a rigid wheel of that radius rests at THERE.
    + = floats above, - = sunk in; a wheel in the air (no tyre force) is left out. The tyre's own squash is in it."""
    whs = R.wheels_of(veh)
    gaps = []
    for i, w in enumerate(whs):
        loc = np.column_stack([np.full(len(res.t), w.x), np.full(len(res.t), w.y), w.r + res.travel[i]])
        pw = np.einsum("fij,fj->fi", res.body[:, :3, :3], loc) + res.body[:, :3, 3]
        zc, _ = G.wheel_centre_z(ground, pw[:, 0], pw[:, 1], res.heading + res.steer[i], w.r, w.w)
        g = pw[:, 2] - zc
        gaps.append(g[~res.airborne[i]])
    g = np.concatenate(gaps) * 1000
    return dict(mean_mm=round(float(g.mean()), 1), p05_mm=round(float(np.percentile(g, 5)), 1),
                p95_mm=round(float(np.percentile(g, 95)), 1), worst_sunk_mm=round(float(g.min()), 1),
                worst_float_mm=round(float(g.max()), 1))


def summary(res):
    n = len(res.t)
    slope = np.degrees(np.arctan(np.hypot(res.plane[1], res.plane[2])))
    return dict(frames=n, seconds=round(float(res.t[-1]), 1),
                metres=round(float(np.hypot(*np.diff(res.ref, axis=0).T).sum()), 1),
                ground_slope_deg_max=round(float(slope.max()), 1),
                pitch_deg=[round(float(np.degrees(res.pitch.min())), 2), round(float(np.degrees(res.pitch.max())), 2)],
                roll_deg=[round(float(np.degrees(res.roll.min())), 2), round(float(np.degrees(res.roll.max())), 2)],
                travel_mm=[round(float(res.travel.min() * 1000)), round(float(res.travel.max() * 1000))],
                airborne_frames=int(res.airborne.any(0).sum()),
                solve_s={k: round(v, 3) for k, v in res.timings.items()},
                solve_ms_per_frame=round(sum(res.timings.values()) / n * 1000, 2))


def save(path, res, **extra):
    np.savez(path, t=res.t, body=res.body, origin=res.origin, heading=res.heading, travel=res.travel, steer=res.steer,
             spin=res.spin, speed=res.speed, xc=res.xc, pitch=res.pitch, roll=res.roll, plane=res.plane, **extra)
