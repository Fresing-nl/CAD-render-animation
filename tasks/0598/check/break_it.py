"""Study 0598 – trying to break the drive prototype (fit / plan / redrive). Independent tester's script.

    ~/venv/bin/python tasks/0598/check/break_it.py [case name ...]      (writes break_it.json beside this file)

Every case: record (``DC.play`` or the Recorder directly) -> ``fit`` -> ``plan`` of the recording -> ``plan`` of the
edited form (samples dropped). Each stage is timed and stopped after 20 s; a crash is caught and named.
"""

from __future__ import annotations

import json
import math
import os
import signal
import sys
import time
import traceback
from dataclasses import replace

import numpy as np

import common as C
from common import DC, hold, tap
from spec import CAR, TRUCK

LIMIT = 20.0
R = lambda v, n=3: round(float(v), n)          # noqa: E731


class TooLong(Exception):
    pass


def _alarm(*_a):
    raise TooLong()


signal.signal(signal.SIGALRM, _alarm)


def timed(fn, *a, **k):
    """(result, seconds, error text or None)."""
    t0 = time.perf_counter()
    signal.setitimer(signal.ITIMER_REAL, LIMIT)
    try:
        out = fn(*a, **k)
        err = None
    except TooLong:
        out, err = None, f"HANG: stopped after {LIMIT:.0f} s"
    except Exception as e:                                  # noqa: BLE001
        tb = traceback.extract_tb(e.__traceback__)[-1]
        out, err = None, f"CRASH {type(e).__name__}: {e} (drivecore.py line {tb.lineno}, in {tb.name})" \
            if "drivecore" in tb.filename else f"CRASH {type(e).__name__}: {e} ({os.path.basename(tb.filename)}:{tb.lineno} {tb.name})"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return out, time.perf_counter() - t0, err


def my_stretches(smp, vessel=False, eps=0.01, twitch=0.3):
    sp = np.hypot(smp[:, 4], smp[:, 5])
    sg = np.where(sp > eps, np.where(smp[:, 4] < -eps, -1, 1), 0)
    out, i, n = [], 0, len(sg)
    while i < n:
        if sg[i] == 0:
            i += 1
            continue
        j = i
        while j + 1 < n and sg[j + 1] == sg[i]:
            j += 1
        d = float(np.hypot(np.diff(smp[i:j + 1, 1]), np.diff(smp[i:j + 1, 2])).sum())
        if d >= twitch:
            out.append((R(smp[i, 0], 2), R(smp[j, 0], 2), int(sg[i]), R(d, 2)))
        i = j + 1
    return out


def judge(model, smp, tol, form_as_driven=True):
    """fit + plan twice, measured with brute force. Returns a dict of numbers and a list of faults."""
    res, faults = {}, []
    vessel = model.follows == "piloted"
    res["samples"] = len(smp)
    if len(smp) and not np.isfinite(smp).all():
        faults.append("the recording itself holds NaN / inf")
    res["recorded_m"] = R(C.moved(smp), 2) if len(smp) > 1 else 0.0
    res["recorded_s"] = R(smp[-1, 0] - smp[0, 0], 2) if len(smp) else 0.0
    st = my_stretches(smp, vessel) if len(smp) > 1 else []
    res["my_stretches"] = st
    out, sec, err = timed(DC.fit, smp, model)
    res["fit_s"] = R(sec, 2)
    if err:
        faults.append(f"fit: {err}")
        return res, faults
    drive, rep = out
    res["pieces"] = len(drive.pieces)
    res["points"] = [len(p.points) for p in drive.pieces]
    res["reverse"] = [bool(p.reverse) for p in drive.pieces]
    res["waits"] = [R(p.wait, 2) for p in drive.pieces]
    res["fitted_m"] = R(sum(p.curve().length for p in drive.pieces), 2) if drive.pieces else 0.0
    if len(drive.pieces) != len(st):
        faults.append(f"pieces: fit gives {len(drive.pieces)}, the recording has {len(st)} moving stretches "
                      f"(of at least 0.3 m, above 0.01 m/s)")
    if res["recorded_m"] > 0.3 and res["fitted_m"] < 0.9 * res["recorded_m"]:
        faults.append(f"lost way: {res['recorded_m']} m recorded, {res['fitted_m']} m in the pieces")
    for p in drive.pieces:
        for nm in ("points", "speed_keys", "heading_keys"):
            a = getattr(p, nm)
            if a is not None and not np.isfinite(a).all():
                faults.append(f"fit: NaN in a piece's {nm}")
    # the fitted line against the raw samples
    worst = []
    for p in drive.pieces:
        cv, s, xy = C.dense_curve(p)
        d, _, _ = C.dist_to_polyline(p.samples[:, 1:3], xy)
        worst.append(R(d.max() * 1000, 1))
    res["fit_max_mm"] = worst
    use_tol = tol if not vessel else max(0.5, 0.03 * model.m.length)
    if worst and max(worst) > use_tol * 1000 * 1.001:
        faults.append(f"fit: {max(worst)} mm from the driven line (tolerance {use_tol * 1000:.0f} mm)")
    if not drive.pieces:
        out, sec, err = timed(DC.plan, drive, model, C.FPS)
        if err:
            faults.append(f"plan of a drive with no pieces: {err}")
        return res, faults
    form = DC.Drive(drive.kind, drive.preset, [replace(p, samples=None) for p in drive.pieces], made="driven")
    t = smp[:, 0] - smp[0, 0]
    mv = np.hypot(smp[:, 4], smp[:, 5]) > 0.05
    h_rec = np.unwrap(smp[:, 3])
    for lab, d, kw in (("rec", drive, {}), ("form", form, {} if (form_as_driven and not vessel) else dict(as_driven=False))):
        out, sec, err = timed(DC.plan, d, model, C.FPS, **kw)
        res[f"plan_{lab}_s"] = R(sec, 2)
        if err:
            faults.append(f"plan ({lab}): {err}")
            continue
        trk = out
        if not C.finite_track(trk):
            faults.append(f"plan ({lab}): NaN / inf in the track")
            continue
        if (np.diff(trk.t) < -1e-9).any():
            faults.append(f"plan ({lab}): the track's time runs backwards")
        dd = np.hypot(*(C.track_at(trk, t) - smp[:, 1:3]).T)
        line = np.column_stack([trk.x, trk.y])
        dl, _, _ = C.dist_to_polyline(smp[::2, 1:3], line)
        hm = np.degrees(np.abs(C.wrap(np.interp(t, trk.t, trk.heading) - h_rec)))
        inside = t <= trk.t[-1]
        q = dict(frames=len(trk), seconds=R(trk.t[-1], 2), same_moment_m_mean=R(dd.mean(), 3), same_moment_m_max=R(dd.max(), 3),
                 same_moment_worst_t=R(t[int(np.argmax(dd))], 2), line_mm_max=R(dl.max() * 1000, 1), line_mm_mean=R(dl.mean() * 1000, 1),
                 heading_same_moment_deg_max=R(hm[inside].max(), 1) if inside.any() else None,
                 heading_same_moment_deg_max_moving=R(hm[inside & mv].max(), 1) if (inside & mv).any() else None,
                 off_path_max_m=R(trk.off.max(), 3), notes=trk.notes)
        # time at the same place: per piece, each moving sample against that piece's planned frames; the search
        # follows the place along the track (from 5 frames behind the last match to 75 ahead), so a path that
        # crosses or repeats itself is not mixed up
        et = []
        for pi, p in enumerate(drive.pieces):
            fr = np.nonzero(trk.piece == pi)[0]
            if len(fr) < 2:
                continue
            a_, b_ = p.samples[0, 0] - smp[0, 0], p.samples[-1, 0] - smp[0, 0]
            kp = 0
            for i in np.nonzero((t >= a_ - 1e-6) & (t <= b_ + 1e-6) & mv)[0]:
                lo, hi = max(kp - 5, 0), min(kp + 75, len(fr) - 1)
                w = fr[lo:hi + 1]
                if len(w) < 2:
                    continue
                _d, k_, f_ = C.dist_to_polyline(smp[i:i + 1, 1:3], line[w])
                k_, f_ = int(k_[0]), float(f_[0])
                kp = lo + k_
                et.append(trk.t[w][k_] + f_ * (trk.t[w][k_ + 1] - trk.t[w][k_]) - t[i])
        if et:
            q["time_at_same_place_s_mean_abs"] = R(np.abs(et).mean(), 2)
            q["time_at_same_place_s_max_abs"] = R(np.abs(et).max(), 2)
            q["time_at_same_place_s_last"] = R(et[-1], 2)
        res[lab] = q
    return res, faults


# ---- the recordings -----------------------------------------------------------------------------------------------------

car = DC.WheeledModel(CAR, kind="car")
truck = DC.WheeledModel(TRUCK, kind="truck")
crane = DC.WheeledModel(TRUCK, kind="crane", crab_max=math.radians(20.0), name="Test crane carrier")
crawler = DC.TrackedModel()
rng = np.random.default_rng(598)


def hitch_ticks(Tm, p=0.03, lo=0.3, hi=1.0):
    t, out = 0.0, []
    while t < Tm:
        dt = rng.uniform(lo, hi) if rng.random() < p else max(1 / 60 + rng.normal(0, 0.003), 0.004)
        t += dt
        out.append(dt)
    return out


def stick(model, script, secs, start=None, dt=1 / 60.0):
    """A driver with a controller: script(state, t) -> Controls(analog)."""
    rec = DC.Recorder(model, start=start)
    for _ in range(int(secs / dt)):
        rec.tick(script(rec.s, rec.s.t), dt)
    return rec.array()


CASES = {}


def case(name, tol=0.05):
    def deco(fn):
        CASES[name] = (fn, tol)
        return fn
    return deco


CAR_EV = hold("UP", 0.3, 6.0) + hold("LEFT", 3.0, 5.2) + hold("UP", 7.0, 12.0) + hold("RIGHT", 8.0, 10.5) \
    + hold("DOWN", 13.0, 17.0)


@case("baseline: even 60 Hz ticks, car")
def _():
    return car, DC.play(car, CAR_EV, 20.0)


@case("hitches 0.3-1 s (3 % of ticks), car")
def _():
    return car, DC.play(car, CAR_EV, 20.0, hz_ticks=hitch_ticks(20.0))


@case("every tick 0.5 s (2 fps view), car")
def _():
    return car, DC.play(car, CAR_EV, 20.0, hz_ticks=[0.5] * 40)


@case("ticks of 0 s and negative mixed in, car")
def _():
    tk = []
    for k in range(1200):
        tk += [1 / 60.0] + ([0.0] if k % 7 == 0 else []) + ([-0.01] if k % 11 == 0 else [])
    return car, DC.play(car, CAR_EV, 20.0, hz_ticks=tk)


@case("creep: tracked machine, lever 1 notch (0.04 m/s) for 120 s", 0.10)
def _():
    return crawler, DC.play(crawler, tap("UP", 1.0) + hold("LEFT", 30, 60), 120.0)


@case("creep: tracked machine, lever 2 notches (0.08 m/s) for 120 s", 0.10)
def _():
    return crawler, DC.play(crawler, tap("UP", 1.0) + tap("UP", 1.5) + hold("LEFT", 30, 60), 120.0)


@case("creep: car on a stick, 0.2 m/s for 40 s with a bend")
def _():
    return car, stick(car, lambda s, t: DC.Controls(go=0.2 if s.u < 0.2 else 0.0, steer=0.6 if 10 < t < 25 else 0.0,
                                                    analog=True), 40.0)


@case("creep 0.25 m/s for 20 s, then up to 12 m/s (one piece), car on a stick")
def _():
    return car, stick(car, lambda s, t: DC.Controls(go=(0.3 if s.u < 0.25 else 0.0) if t < 20 else (1.0 if s.u < 12 else 0.02),
                                                    steer=0.2 if 22 < t < 26 else 0.0, analog=True), 32.0)


@case("30 short shunts forward / reverse (1.6 s each), car")
def _():
    ev = []
    for k in range(30):
        ev += hold("UP" if k % 2 == 0 else "DOWN", 0.2 + 2.2 * k, 0.2 + 2.2 * k + 1.6)
        ev += hold("LEFT" if k % 4 < 2 else "RIGHT", 0.6 + 2.2 * k, 1.5 + 2.2 * k)
    return car, DC.play(car, ev, 68.0)


@case("standing still 10 s in the middle, car")
def _():
    return car, DC.play(car, hold("UP", 0.3, 5.0) + hold("LEFT", 2, 4) + hold("SPACE", 6.0, 9.0) + hold("UP", 19.0, 24.0)
                        + hold("SPACE", 25.0, 29.0), 30.0)


@case("full-lock circle three times round at 1 m/s, car on a stick")
def _():
    return car, stick(car, lambda s, t: DC.Controls(go=0.3 if s.u < 1.0 else 0.0, steer=1.0, analog=True), 95.0)


@case("full-lock circle three times round, keys (UP taps, LEFT held), car")
def _():
    ev = hold("LEFT", 0.1, 60.0) + hold("UP", 0.5, 2.5)
    for k in range(18):
        ev += hold("UP", 4.0 + 3 * k, 4.5 + 3 * k)
    return car, DC.play(car, ev, 60.0)


@case("a recording of 2 samples (moving), car")
def _():
    smp = DC.play(car, hold("UP", 0.0, 5.0), 5.0)
    return car, smp[100:102]


@case("a recording of 2 samples (standing), car")
def _():
    return car, DC.play(car, [], 1.0)[:2]


@case("a recording of 1 sample, car")
def _():
    return car, DC.play(car, [], 1.0)[:1]


@case("a recording of 0 samples, car")
def _():
    return car, DC.play(car, [], 1.0)[:0]


@case("12 samples (0.4 s) at 10 m/s, car")
def _():
    smp = DC.play(car, hold("UP", 0.0, 8.0), 8.0)
    return car, smp[200:212]


@case("the take ends while still moving (8 m/s), car")
def _():
    return car, DC.play(car, hold("UP", 0.3, 6.0) + hold("LEFT", 3.0, 5.2), 6.0)


@case("the take starts while already moving (a re-drive's start), car")
def _():
    return car, DC.play(car, hold("LEFT", 1.0, 3.0) + hold("DOWN", 4.0, 8.0), 8.0, start=car.start(5.0, 5.0, 1.0, 9.0))


@case("UP + DOWN held together, then LEFT + RIGHT too, car")
def _():
    return car, DC.play(car, hold("UP", 0.3, 4.0) + hold("UP", 5.0, 12.0) + hold("DOWN", 5.0, 12.0)
                        + hold("LEFT", 6.0, 10.0) + hold("RIGHT", 7.0, 9.0) + hold("DOWN", 13.0, 16.0), 16.0)


@case("full lock while reversing (DOWN + LEFT for 25 s), car")
def _():
    return car, DC.play(car, hold("DOWN", 0.2, 25.0) + hold("LEFT", 0.2, 25.0) + hold("UP", 25.5, 28.0), 30.0)


@case("full lock while reversing, truck", 0.10)
def _():
    return truck, DC.play(truck, hold("DOWN", 0.2, 30.0) + hold("RIGHT", 0.2, 30.0) + hold("UP", 30.5, 34.0), 36.0)


@case("tracked: spin on the spot only (A for 30 s), no path at all", 0.10)
def _():
    return crawler, DC.play(crawler, hold("A", 1.0, 31.0), 35.0)


@case("tracked: lever forward then straight to reverse without a stop", 0.10)
def _():
    return crawler, DC.play(crawler, [e for k in range(10) for e in tap("UP", 1 + 0.3 * k)]
                            + [e for k in range(20) for e in tap("DOWN", 30 + 0.3 * k)] + hold("SPACE", 70, 74), 75.0)


@case("tracked: drive while spinning (lever + A held: a tight circle)", 0.10)
def _():
    return crawler, DC.play(crawler, [e for k in range(10) for e in tap("UP", 1 + 0.3 * k)] + hold("A", 10, 130)
                            + hold("SPACE", 135, 139), 140.0)


@case("crane: crab left, then right, while steering (side + steer together)", 0.10)
def _():
    return crane, DC.play(crane, hold("UP", 0.3, 6.0) + hold("Q", 3, 8) + hold("LEFT", 4, 7) + hold("UP", 8, 12)
                          + hold("E", 9, 14) + hold("RIGHT", 10, 13) + hold("DOWN", 15, 20), 21.0)


@case("crane: crab pressed only while standing, then reverse crabbed", 0.10)
def _():
    return crane, DC.play(crane, hold("Q", 0.2, 14.0) + hold("DOWN", 1.0, 9.0) + hold("UP", 10.0, 13.0), 15.0)


def tug_model():
    from vessels_0312 import presets as VP
    return DC.VesselModel(VP.BY_KEY["TUG"])


@case("tug: sliding sideways only (Q for 40 s)", 0.96)
def _():
    m = tug_model()
    return m, DC.play(m, hold("Q", 1.0, 41.0), 60.0)


@case("tug: sideways to port, then to starboard (Q, then E)", 0.96)
def _():
    m = tug_model()
    return m, DC.play(m, hold("Q", 1.0, 31.0) + hold("E", 45.0, 75.0), 100.0)


@case("tug: spin on the spot only (A for 30 s)", 0.96)
def _():
    m = tug_model()
    return m, DC.play(m, hold("A", 1.0, 31.0), 45.0)


@case("tug: ahead 60 s, stop, astern 60 s", 0.96)
def _():
    m = tug_model()
    return m, DC.play(m, [e for k in range(6) for e in tap("UP", 1 + 0.4 * k)] + hold("SPACE", 60, 62)
                      + [e for k in range(6) for e in tap("DOWN", 100 + 0.4 * k)] + hold("SPACE", 160, 162), 200.0)


@case("long drive: car 150 s at up to 25 m/s (about 3 km), gentle bends")
def _():
    return car, stick(car, lambda s, t: DC.Controls(go=1.0 if s.u < 24 else 0.1, steer=0.15 * math.sin(t / 7.0), analog=True), 150.0)


# ---- cases that are not a recording: drawn paths, the form's edges, redrive -----------------------------------------------

def extra():
    out = {}

    def run(name, fn):
        res, sec, err = timed(fn)
        out[name] = dict(seconds=R(sec, 2), result=res if err is None else None, fault=err)
        print(f"[{'FAULT' if err else 'ok   '}] {name}: {err or res}  ({sec:.2f} s)")

    def drawn(pts, model=car, **kw):
        trk = DC.plan(DC.Drive(model.kind, model.name, [DC.Piece(points=np.array(pts, float), **kw)]), model, C.FPS)
        return dict(frames=len(trk), seconds=R(trk.t[-1], 1), finite=C.finite_track(trk), off_max_m=R(trk.off.max(), 2),
                    notes=trk.notes)
    run("drawn: two clicks on the same place (a double click)", lambda: drawn([(0, 0), (0, 0)]))
    run("drawn: one click only", lambda: drawn([(3, 4)]))
    run("drawn: three clicks, the middle one twice", lambda: drawn([(0, 0), (20, 0), (20, 0), (40, 5)]))
    run("drawn: a hairpin tighter than the car can turn", lambda: drawn([(0, 0), (20, 0), (22, 1.5), (20, 3), (0, 3)]))
    run("drawn: there and straight back (a cusp)", lambda: drawn([(0, 0), (30, 0), (0, 0.2)]))
    run("drawn: two points 5 cm apart", lambda: drawn([(0, 0), (0.05, 0)]))
    run("drawn: speed key 0 m/s in the middle", lambda: drawn([(0, 0), (30, 0), (60, 5)], speed_keys=np.array([(0, 5.0), (1, 0.0), (2, 5.0)])))
    run("drawn: all speed keys 0", lambda: drawn([(0, 0), (30, 0), (60, 5)], speed_keys=np.array([(0, 0.0), (2, 0.0)])))
    run("drawn: negative speed key", lambda: drawn([(0, 0), (30, 0), (60, 5)], speed_keys=np.array([(0, 5.0), (1, -3.0), (2, 5.0)])))
    run("drawn: speed keys not in order", lambda: drawn([(0, 0), (30, 0), (60, 5)], speed_keys=np.array([(2, 5.0), (0, 8.0), (1, 2.0)])))
    run("drawn: a circle track closed by repeating the first point", lambda: drawn(
        [(10 * math.cos(a), 10 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)]))
    run("drawn: tracked machine, a right-angle corner of three points", lambda: drawn([(0, 0), (10, 0), (10, 10)], model=crawler))
    run("drawn: empty drive (no pieces)", lambda: len(DC.plan(DC.Drive("car", "x", []), car, C.FPS)))

    # ---- redrive ----------------------------------------------------------------------------------------------------
    line = np.array([(0, 0), (40, 0), (80, 4), (120, 0), (160, -6), (200, 0), (240, 0)], float)
    d0 = DC.Drive("car", CAR.name, [DC.Piece(points=line, speed_keys=np.array([(0, 8.0), (3.0, 5.0), (6.0, 8.0)]))], made="drawn")
    cv = d0.pieces[0].curve()

    def take_from(at, script, secs):
        st, s0 = DC.state_at(d0, car, 0, at)
        return stick(car, script, secs, start=st), s0

    def moved_before(d1, s0, margin=1.0):
        c1 = d1.pieces[0].curve()
        s = np.linspace(0, c1.length, int(c1.length / 0.02) + 1)
        old = cv.xy[cv.ss < s0 - margin]
        if not len(old):
            return None
        return R(C.dist_to_polyline(old, c1.point(s))[0].max() * 1000, 1)

    def rd(at, script, secs, **kw):
        tk, s0 = take_from(at, script, secs)
        d1, info = DC.redrive(d0, car, 0, at, tk, **kw)
        trk = DC.plan(d1, car, C.FPS)
        p = d1.pieces[0]
        c1 = p.curve()
        ks = c1.at_to_s(p.speed_keys[:, 0]) if p.speed_keys is not None else np.zeros(0)
        return dict(info=info, before_cut_moved_mm=moved_before(d1, s0), finite=C.finite_track(trk), seconds=R(trk.t[-1], 1),
                    keys_in_order=bool((np.diff(ks) >= 0).all()), keys=[(R(a, 2), R(v, 2)) for a, v in (p.speed_keys if p.speed_keys is not None else [])],
                    take_m=R(C.moved(tk), 1), new_length_m=R(c1.length, 1), notes=trk.notes)
    straight = lambda s, t: DC.Controls(go=0.5 if s.u < 8 else 0.0, steer=0.0, analog=True)       # noqa: E731
    run("redrive from the very start (at 0)", lambda: rd(0.0, lambda s, t: DC.Controls(go=0.5, steer=0.3 if t < 2 else 0.0, analog=True), 6.0))
    run("redrive from the last point (at 6)", lambda: rd(6.0, straight, 5.0))
    run("redrive from exactly a path point (at 2.0)", lambda: rd(2.0, lambda s, t: DC.Controls(go=0.3, steer=0.4 if t < 1.5 else 0.0, analog=True), 6.0))
    run("redrive: the take never moves (Enter at once)", lambda: rd(1.5, lambda s, t: DC.Controls(stop=True), 0.0 + 1 / 30))
    run("redrive: the take brakes to a stop after 4 m and stays", lambda: rd(1.5, lambda s, t: DC.Controls(go=-1.0, analog=True) if s.u > 0 else DC.Controls(), 6.0))
    run("redrive: the take stops, then reverses 10 m (two pieces in the take)",
        lambda: rd(1.5, lambda s, t: DC.Controls(go=-1.0, steer=0.2, analog=True), 12.0))
    run("redrive: the take follows the old path exactly (never leaves it)", lambda: rd(1.5, lambda s, t: _follow(s, cv, 0.0), 10.0))
    run("redrive: leaves by 0.8 m and comes back", lambda: rd(1.5, lambda s, t: _follow(s, cv, 0.8 if 2 < t < 6 else 0.0), 14.0))
    run("redrive: crosses the old path at 60 deg and goes on", lambda: rd(1.5, lambda s, t: DC.Controls(go=0.2, steer=(0.5 if t < 2 else (-0.6 if t < 6 else 0.0)), analog=True), 12.0))

    # a fitted (driven) drive with a reverse piece: redrive in the reverse piece
    def rd_reverse():
        smp = DC.play(car, hold("UP", 0.3, 5.0) + hold("DOWN", 6.0, 16.0) + hold("LEFT", 9.0, 13.0), 17.0)
        drive, _ = DC.fit(smp, car)
        pi = [k for k, p in enumerate(drive.pieces) if p.reverse][0]
        p = drive.pieces[pi]
        at = 0.5 * (len(p.points) - 1)
        st, s0 = DC.state_at(drive, car, pi, at)
        # reverse gear: "throttle" for a reversing car is the DOWN side (go < 0)
        tk = stick(car, lambda s, t: DC.Controls(go=-0.5 if s.u > -2 else 0.0, steer=-0.5, analog=True), 5.0, start=st)
        d1, info = DC.redrive(drive, car, pi, at, tk)
        trk = DC.plan(d1, car, C.FPS)
        new = d1.pieces[pi]
        c_old, c_new = p.curve(), new.curve()
        # which way does the car face at the cut, old against new (deg)?
        m = trk.piece == pi
        i = int(np.argmin(np.hypot(trk.x[m] - c_old.point([s0])[0][0], trk.y[m] - c_old.point([s0])[0][1])))
        return dict(info=info, state_u=R(st.u, 2), take_u_min=R(tk[:, 4].min(), 2), take_u_max=R(tk[:, 4].max(), 2), take_m=R(C.moved(tk), 1),
                    new_reverse=bool(new.reverse), finite=C.finite_track(trk),
                    heading_at_cut_deg=R(math.degrees(C.wrap(trk.heading[m][i] - st.heading)), 1),
                    take_end_to_new_end_m=R(np.hypot(*(tk[-1, 1:3] - c_new.xy[-1])), 2))
    run("redrive inside a REVERSE piece of a fitted drive", rd_reverse)

    # a fitted drive with heading keys (crane): redrive with a crab take
    def rd_crab():
        smp = DC.play(crane, hold("UP", 0.3, 5.0) + hold("Q", 6.0, 16.0) + hold("UP", 7.0, 14.0) + hold("DOWN", 17.0, 24.0), 25.0)
        drive, _ = DC.fit(smp, crane)
        p = drive.pieces[0]
        at = 0.4 * (len(p.points) - 1)
        st, s0 = DC.state_at(drive, crane, 0, at)
        rec = DC.Recorder(crane, start=st)
        for k in range(8 * 60):
            rec.tick(DC.Controls(go=0.5 if rec.s.u < 5 else 0.0, side=-1.0 if k > 60 else 0.0), 1 / 60)
        tk = rec.array()
        d1, info = DC.redrive(drive, crane, 0, at, tk)
        trk = DC.plan(d1, crane, C.FPS)
        new = d1.pieces[0]
        cn = new.curve()
        hk = new.heading_keys
        ks = cn.at_to_s(hk[:, 0]) if hk is not None else np.zeros(0)
        # heading of the new track against the take, same place, in the take's stretch
        line_ = np.column_stack([trk.x, trk.y])
        d, k_, f_ = C.dist_to_polyline(tk[30:-5, 1:3], line_)
        hh = trk.heading[k_] + f_ * (trk.heading[np.minimum(k_ + 1, len(trk) - 1)] - trk.heading[k_])
        e = np.degrees(np.abs(C.wrap(hh - np.unwrap(tk[30:-5, 3]))))
        # the state the re-drive starts from against the old drive's own recording at that place
        j = int(np.argmin(np.hypot(p.samples[:, 1] - st.x, p.samples[:, 2] - st.y)))
        return dict(info=info, heading_keys_old=0 if p.heading_keys is None else len(p.heading_keys),
                    heading_keys_new=0 if hk is None else len(hk), keys_in_order=bool((np.diff(ks) >= 0).all()),
                    start_heading_err_deg=R(math.degrees(C.wrap(st.heading - p.samples[j, 3])), 1),
                    take_line_mm_max=R(d.max() * 1000, 1), heading_err_deg_max=R(e.max(), 1), heading_err_deg_mean=R(e.mean(), 1),
                    finite=C.finite_track(trk))
    run("redrive a crabbing crane's fitted drive with a crab take (heading keys)", rd_crab)
    return out


def _follow(s, cv, off):
    sn, _e = cv.locate((s.x, s.y))
    sa = min(sn + 6.0, cv.length)
    p = cv.point([sa])[0]
    h = float(cv.head([sa])[0])
    tgt = p + off * np.array([-math.sin(h), math.cos(h)])
    err = (math.atan2(tgt[1] - s.y, tgt[0] - s.x) - s.heading + math.pi) % (2 * math.pi) - math.pi
    return DC.Controls(go=0.5 if s.u < 8.0 else 0.0, steer=float(np.clip(err / 0.5 * 1.2, -1, 1)), analog=True)


if __name__ == "__main__":
    want = sys.argv[1:]
    path = os.path.join(C.HERE, "break_it.json")
    OUT = json.load(open(path)) if (want and os.path.exists(path)) else {}
    for name, (fn, tol) in CASES.items():
        if want and not any(w in name for w in want):
            continue
        made, sec, err = timed(fn)
        if err:
            OUT[name] = dict(faults=[f"recording: {err}"])
            print(f"[FAULT] {name}: recording: {err}")
            continue
        model, smp = made
        res, faults = judge(model, smp, tol)
        res["faults"] = faults
        OUT[name] = res
        print(f"[{'FAULT' if faults else 'ok   '}] {name}")
        print("        " + json.dumps({k: v for k, v in res.items() if k not in ("faults", "my_stretches")}, default=float))
        if len(res.get("my_stretches", [])) <= 8:
            print("        stretches (t0, t1, dir, m):", res.get("my_stretches"))
        for f in faults:
            print("        FAULT:", f)
    if not want or any(w in "extra" for w in want):
        OUT["extra"] = extra()
    with open(path, "w") as fh:
        json.dump(OUT, fh, indent=1, default=float)
    print("written", path)
