"""Study 0598 – the shortest reproduction of each fault the independent tester found in ``proto/drivecore.py``.

    ~/venv/bin/python tasks/0598/check/repro.py [letter ...]        (all: about 40 s)

Each function prints the numbers that show the fault. Nothing here changes drivecore.py.
"""

from __future__ import annotations

import math
import resource
import sys
import time
from dataclasses import replace

import numpy as np

import common as C
from common import DC, hold, tap
from spec import CAR, TRUCK

car = DC.WheeledModel(CAR, kind="car")
truck = DC.WheeledModel(TRUCK, kind="truck")
crane = DC.WheeledModel(TRUCK, kind="crane", crab_max=math.radians(20.0), name="Test crane carrier")
crawler = DC.TrackedModel()
deg = math.degrees


def form_of(drive):
    return DC.Drive(drive.kind, drive.preset, [replace(p, samples=None) for p in drive.pieces], made="driven")


def stick(model, script, secs, start=None):
    rec = DC.Recorder(model, start=start)
    for _ in range(int(secs * 60)):
        rec.tick(script(rec.s, rec.s.t), 1 / 60)
    return rec.array()


def line_err(trk, smp):
    return C.dist_to_polyline(smp[:, 1:3], np.column_stack([trk.x, trk.y]))[0]


def A():
    """A drive with no piece crashes plan; a creeping machine (below 0.05 m/s) gives a drive with no piece."""
    smp = DC.play(crawler, tap("UP", 1.0), 120.0)                       # lever one notch = 0.04 m/s
    drive, rep = DC.fit(smp, crawler)
    print(f"A  tracked, lever 1 notch, 120 s: moved {C.moved(smp):.2f} m at {smp[:, 4].max():.3f} m/s -> pieces: {len(drive.pieces)}")
    try:
        DC.plan(drive, crawler, 25.0)
    except Exception as e:                                              # noqa: BLE001
        print(f"A  plan of that drive: {type(e).__name__}: {e}")
    smp = DC.play(crawler, hold("A", 1.0, 31.0), 35.0)                  # spin on the spot only
    drive, _ = DC.fit(smp, crawler)
    print(f"A  tracked, spin on the spot 30 s: turned {deg(smp[-1, 3] - smp[0, 3]):.0f} deg -> pieces: {len(drive.pieces)} (the turn is stored nowhere)")


def B():
    """The track has no rows while the thing waits, its frames are off the frame grid, and a turn on the spot between
    two pieces is not in it."""
    ev = ([e for k in range(10) for e in tap("UP", 1 + 0.5 * k)] + hold("SPACE", 30, 36) + hold("A", 38, 53)
          + [e for k in range(5) for e in tap("UP", 56 + 0.5 * k)] + hold("SPACE", 80, 86))
    smp = DC.play(crawler, ev, 90.0)
    drive, _ = DC.fit(smp, crawler)
    for lab, d in (("recording", drive), ("form", form_of(drive))):
        trk = DC.plan(d, crawler, 25.0)
        fr = trk.t * 25.0
        e = np.degrees(np.abs(C.wrap(np.interp(smp[:, 0], trk.t, trk.heading) - smp[:, 3])))
        ok = smp[:, 0] <= trk.t[-1]
        print(f"B  {lab}: {len(trk)} rows for {trk.t[-1]:.2f} s (25 fps = {int(trk.t[-1] * 25) + 1} frames); first row at t "
              f"{trk.t[0]:.2f}; largest step between rows {np.diff(trk.t).max():.2f} s; off the frame grid by up to "
              f"{np.abs(fr - np.round(fr)).max():.2f} frame; heading while it turns on the spot wrong by up to {e[ok].max():.1f} deg")


def Cc():
    """Crab steering: where the crab angle changes at low speed the path bends tighter than the turning circle; the
    edited form then goes to the clamped follower and leaves the driven line. And the heading jumps where a crabbed
    machine starts or stops."""
    ev = hold("UP", 0.3, 6.0) + hold("Q", 3, 8) + hold("DOWN", 9, 14)
    smp = DC.play(crane, ev, 15.0)
    drive, _ = DC.fit(smp, crane)
    trk = DC.plan(form_of(drive), crane, 25.0)
    d = line_err(trk, smp)
    print(f"C  crane, Q pressed at {smp[np.argmin(np.abs(smp[:, 0] - 3)), 4]:.1f} m/s: the form's track is up to {d.max() * 1000:.0f} mm "
          f"from the driven line (tolerance 100); notes: {trk.notes}")
    # stopping and starting while crabbed
    ev = hold("Q", 0.2, 30.0) + hold("UP", 1.0, 6.0) + hold("DOWN", 8.0, 12.0)
    smp = DC.play(crane, ev, 13.0)
    drive, _ = DC.fit(smp, crane)
    trk = DC.plan(form_of(drive), crane, 25.0)
    m = trk.piece == 0
    print(f"C  crane crabbed 20 deg all the way (recorded heading stays {deg(smp[:, 3].min()):.1f} … {deg(smp[:, 3].max()):.1f} deg): "
          f"the form's heading on its first 5 frames {np.round(np.degrees(trk.heading[m][:5]), 1)} and last 5 "
          f"{np.round(np.degrees(trk.heading[m][-5:]), 1)}; heading keys (at, deg): "
          f"{[(round(a, 2), round(deg(v), 1)) for a, v in drive.pieces[0].heading_keys]}")
    print(f"C  recorded u, v while crabbing: {smp[200, 4]:.2f}, {smp[200, 5]:.2f} (v is always 0 in the samples); the form's "
          f"track at the same moment: u {np.interp(smp[200, 0], trk.t, trk.u):.2f}, v {np.interp(smp[200, 0], trk.t, trk.v):.2f}")


def D():
    """Started at full lock (wheels turned while standing): the fitted path is a little tighter than the turning
    circle at its start, the form's plan goes to the clamped follower, which starts with straight wheels."""
    smp = DC.play(truck, hold("DOWN", 0.2, 30.0) + hold("RIGHT", 0.2, 30.0), 31.0)
    drive, _ = DC.fit(smp, truck)
    p = drive.pieces[0]
    cv = p.curve()
    trk = DC.plan(form_of(drive), truck, 25.0)
    i = int(np.argmax(trk.off))
    t = smp[:, 0]
    e = np.degrees(np.abs(C.wrap(np.interp(t, trk.t, trk.heading) - smp[:, 3])))
    dd = np.hypot(np.interp(t, trk.t, trk.x) - smp[:, 1], np.interp(t, trk.t, trk.y) - smp[:, 2])
    print(f"D  truck reversing at full lock from a standstill, keys let go 1 s before the end: tightest radius of the "
          f"fitted path {1 / np.abs(cv.kappa).max():.2f} m over {cv.too_tight(truck.limits().r_min * 0.98)[0][1] - cv.too_tight(truck.limits().r_min * 0.98)[0][0]:.2f} m "
          f"(the truck's {truck.limits().r_min:.2f} m); the form's track is up to {trk.off.max():.2f} m off the path, at "
          f"{trk.s[i]:.1f} m of {cv.length:.1f} m (where the steering key was let go); apart from the recording at the same "
          f"moment up to {dd.max():.2f} m, heading up to {e.max():.1f} deg; notes: {trk.notes}")
    smp = stick(car, lambda s, t: DC.Controls(go=0.3 if s.u < 1.0 else 0.0, steer=1.0, analog=True), 40.0)
    drive, _ = DC.fit(smp, car)
    trk = DC.plan(form_of(drive), car, 25.0)
    print(f"D  car, stick at full lock, 1 m/s: {len(drive.pieces[0].points)} points for {drive.pieces[0].curve().length:.0f} m; "
          f"notes: {trk.notes}")


def E():
    """The speed keys are within 2 % of the TOP speed (0.5 m/s for the car): slow work loses its timing."""
    smp = stick(car, lambda s, t: DC.Controls(go=(0.3 if s.u < 0.25 else 0.0) if t < 20 else (1.0 if s.u < 12 else 0.02),
                                              analog=True), 32.0)
    drive, _ = DC.fit(smp, car)
    trk = DC.plan(form_of(drive), car, 25.0)
    t = smp[:, 0]
    dd = np.hypot(np.interp(t, trk.t, trk.x) - smp[:, 1], np.interp(t, trk.t, trk.y) - smp[:, 2])
    s_rec = np.r_[0, np.cumsum(np.hypot(np.diff(smp[:, 1]), np.diff(smp[:, 2])))]
    s_trk = np.r_[0, np.cumsum(np.hypot(np.diff(trk.x), np.diff(trk.y)))]
    for q in (1.0, 2.5, 5.0, 20.0):
        print(f"E  the {q:4.1f} m mark: driven at t {np.interp(q, s_rec, t):5.2f} s, replayed (form) at t {np.interp(q, s_trk, trk.t):5.2f} s")
    print(f"E  creep 0.25 m/s for 20 s then away: apart at the same moment mean {dd.mean():.2f} m, max {dd.max():.2f} m; "
          f"speed keys (at, m/s): {[(round(a, 2), round(v, 2)) for a, v in drive.pieces[0].speed_keys]}")


def F():
    """The fit's own deviation is measured against the SMOOTHED line: in a tight bend the raw driven line is further
    away than the report says (and than the tolerance)."""
    for name, model, tol, smp in C.author_recordings()[:1]:
        drive, rep = DC.fit(smp, model)
        for pi, p in enumerate(drive.pieces):
            cv, s, xy = C.dense_curve(p)
            d = C.dist_to_polyline(p.samples[:, 1:3], xy)[0]
            print(f"F  the author's car drive, piece {pi + 1}: report says max {rep[pi]['max_dev_mm']} mm; raw samples to the "
                  f"curve max {d.max() * 1000:.1f} mm (tolerance {tol * 1000:.0f}); {100 * (d > tol).mean():.0f} % of the samples over")
    ev = hold("LEFT", 0.1, 60.0) + hold("UP", 0.5, 2.5)
    for k in range(18):
        ev += hold("UP", 4.0 + 3 * k, 4.5 + 3 * k)
    smp = DC.play(car, ev, 60.0)
    drive, rep = DC.fit(smp, car)
    p = drive.pieces[0]
    d = C.dist_to_polyline(p.samples[:, 1:3], C.dense_curve(p)[2])[0]
    print(f"F  car, LEFT held (full lock for its speed), 60 s: report max {rep[0]['max_dev_mm']} mm, raw {d.max() * 1000:.1f} mm")


def G():
    """Each piece of a replay is cut to whole frames: the end of a piece is not reached, and time is lost per piece."""
    smp = DC.play(car, hold("UP", 0.3, 6.0), 6.0)                      # ends at speed
    drive, _ = DC.fit(smp, car)
    for lab, d in (("recording", drive), ("form", form_of(drive))):
        trk = DC.plan(d, car, 25.0)
        print(f"G  take ends at {smp[-1, 4]:.1f} m/s: the {lab}'s track ends {np.hypot(trk.x[-1] - smp[-1, 1], trk.y[-1] - smp[-1, 2]):.2f} m "
              f"before the last recorded place ({trk.t[-1]:.2f} s of {smp[-1, 0]:.2f} s)")
    ev = []
    for k in range(30):
        ev += hold("UP" if k % 2 == 0 else "DOWN", 0.2 + 2.2 * k, 0.2 + 2.2 * k + 1.6)
    smp = DC.play(car, ev, 68.0)
    drive, _ = DC.fit(smp, car)
    last = np.nonzero(np.abs(smp[:, 4]) > 0.01)[0][-1]
    for lab, d in (("recording", drive), ("form", form_of(drive))):
        trk = DC.plan(d, car, 25.0)
        print(f"G  30 shunts: last movement recorded at {smp[last, 0]:.2f} s; the {lab}'s track ends at {trk.t[-1]:.2f} s "
              f"({smp[last, 0] - trk.t[-1]:.2f} s early, {len(drive.pieces)} pieces)")


def H():
    """Drawn paths that crash plan."""
    for label, pts in (("one click", [(3, 4)]), ("a double click (two clicks on one place)", [(0, 0), (0, 0)]),
                       ("two clicks 0.5 m apart", [(0, 0), (0.5, 0)]), ("two clicks 0.9 m apart", [(0, 0), (0.9, 0)]),
                       ("two clicks 1.1 m apart", [(0, 0), (1.1, 0)])):
        try:
            trk = DC.plan(DC.Drive("car", "Test car", [DC.Piece(points=np.array(pts, float))]), car, 25.0)
            print(f"H  drawn, {label}: ok, {len(trk)} frames")
        except Exception as e:                                          # noqa: BLE001
            print(f"H  drawn, {label}: {type(e).__name__}: {e}")
    try:
        DC.plan(DC.Drive("car", "Test car", []), car, 25.0)
    except Exception as e:                                              # noqa: BLE001
        print(f"H  a drive with no pieces: {type(e).__name__}: {e}")


def _line_drive():
    line = np.array([(0, 0), (40, 0), (80, 4), (120, 0), (160, -6), (200, 0), (240, 0)], float)
    return DC.Drive("car", CAR.name, [DC.Piece(points=line, speed_keys=np.array([(0, 8.0), (3.0, 5.0), (6.0, 8.0)]))], made="drawn")


def _follow(s, cv, off):
    sn, _e = cv.locate((s.x, s.y))
    sa = min(sn + 6.0, cv.length)
    p = cv.point([sa])[0]
    h = float(cv.head([sa])[0])
    tgt = p + off * np.array([-math.sin(h), math.cos(h)])
    err = (math.atan2(tgt[1] - s.y, tgt[0] - s.x) - s.heading + math.pi) % (2 * math.pi) - math.pi
    return DC.Controls(go=0.5 if s.u < 8.0 else 0.0, steer=float(np.clip(err / 0.5 * 1.2, -1, 1)), analog=True)


def I():
    """redrive: a take that stays within 1 m of the old path never 'rejoins' (the rest of the old path is thrown
    away); a take with a second piece loses it; a take that does not move crashes."""
    d0 = _line_drive()
    cv = d0.pieces[0].curve()
    st, s0 = DC.state_at(d0, car, 0, 1.5)
    for label, off in (("exactly along the old path for 10 s", lambda t: 0.0), ("0.8 m beside it for 4 s, then back on it", lambda t: 0.8 if 2 < t < 6 else 0.0)):
        tk = stick(car, lambda s, t: _follow(s, cv, off(t)), 12.0, start=st)
        d1, info = DC.redrive(d0, car, 0, 1.5, tk)
        e_end = cv.locate(tk[-1, 1:3])[1]
        print(f"I  take {label}: ends {e_end * 1000:.0f} mm from the old path; rejoined: {info['rejoined']}; path length "
              f"{cv.length:.1f} m -> {d1.pieces[0].curve().length:.1f} m")
    tk = stick(car, lambda s, t: DC.Controls(go=-1.0, steer=0.2, analog=True), 12.0, start=st)
    two, _ = DC.fit(tk, car)
    d1, info = DC.redrive(d0, car, 0, 1.5, tk)
    print(f"I  take that brakes, then reverses: its fit has {len(two.pieces)} pieces ({[round(p.curve().length, 1) for p in two.pieces]} m); "
          f"after redrive the drive has {len(d1.pieces)} piece, {d1.pieces[0].curve().length:.1f} m, reverse pieces: {sum(p.reverse for p in d1.pieces)}")
    try:
        DC.redrive(d0, car, 0, 1.5, stick(car, lambda s, t: DC.Controls(stop=True), 0.5, start=car.start(st.x, st.y, st.heading, 0.0)))
    except Exception as e:                                              # noqa: BLE001
        print(f"I  take that never moves: {type(e).__name__}: {e}")


def J():
    """redrive: how far the old path moves – before the cut when the cut is ON a path point, and after the rejoin."""
    d0 = _line_drive()
    cv = d0.pieces[0].curve()
    s_o = np.linspace(0, cv.length, int(cv.length / 0.02) + 1)
    xy_o = cv.point(s_o)
    for at in (1.5, 2.0, 3.0, 2.98):
        st, s0 = DC.state_at(d0, car, 0, at)
        tk = stick(car, lambda s, t: DC.Controls(go=0.3, steer=0.4 if t < 1.5 else 0.0, analog=True), 6.0, start=st)
        t0 = time.perf_counter()
        d1, info = DC.redrive(d0, car, 0, at, tk)
        ms = (time.perf_counter() - t0) * 1000
        c1 = d1.pieces[0].curve()
        xy_n = c1.point(np.linspace(0, c1.length, int(c1.length / 0.02) + 1))
        d = C.dist_to_polyline(xy_o[s_o < s0], xy_n)[0]
        print(f"J  cut at {at} ({s0:.1f} m): the old path before the cut moved up to {d.max() * 1000:.1f} mm "
              f"(worst {s0 - s_o[int(np.argmax(d))]:.1f} m before the cut); more than 10 mm on {(d > 0.01).sum() * 0.02:.1f} m; redrive {ms:.0f} ms")
    # the last point: time
    st, s0 = DC.state_at(d0, car, 0, 6.0)
    tk = stick(car, lambda s, t: DC.Controls(go=0.5 if s.u < 8 else 0.0, analog=True), 5.0, start=st)
    t0 = time.perf_counter()
    d1, info = DC.redrive(d0, car, 0, 6.0, tk)
    t1 = time.perf_counter()
    trk = DC.plan(d1, car, 25.0)
    print(f"J  cut at the last point: redrive {t1 - t0:.2f} s, plan {time.perf_counter() - t1:.2f} s, {len(d1.pieces[0].points)} points, "
          f"smallest gap between points {np.linalg.norm(np.diff(d1.pieces[0].points, axis=0), axis=1).min():.2f} m")


def K():
    """redrive of a crabbing crane: the state the re-drive starts from ignores the heading keys."""
    smp = DC.play(crane, hold("UP", 0.3, 5.0) + hold("Q", 6.0, 16.0) + hold("UP", 7.0, 14.0) + hold("DOWN", 17.0, 24.0), 25.0)
    drive, _ = DC.fit(smp, crane)
    p = drive.pieces[0]
    at = 0.4 * (len(p.points) - 1)
    st, s0 = DC.state_at(drive, crane, 0, at)
    j = int(np.argmin(np.hypot(p.samples[:, 1] - st.x, p.samples[:, 2] - st.y)))
    print(f"K  crane, at {at:.1f}: driven heading there {deg(p.samples[j, 3]):.1f} deg (crab {p.samples[j, 9]:+.0f}); "
          f"state_at gives heading {deg(st.heading):.1f} deg, crab in its own state {st.own.get('crab')}")


def L():
    """A vessel (piloted): the form's replay ignores the heading keys and 'reverse' – a sideways slide and a run
    astern are replayed bow first."""
    from vessels_0312 import presets as VP
    tug = DC.VesselModel(VP.BY_KEY["TUG"])
    smp = DC.play(tug, hold("Q", 1.0, 41.0), 60.0)
    drive, _ = DC.fit(smp, tug)
    hk = drive.pieces[0].heading_keys
    trk = DC.plan(drive, tug, 25.0, as_driven=False)
    print(f"L  tug slides sideways 40 s ({C.moved(smp):.0f} m, heading stays {deg(smp[:, 3].max()):.1f} deg): heading keys "
          f"{None if hk is None else [(round(a, 2), round(deg(v))) for a, v in hk]}; the form's track: heading "
          f"{deg(np.median(trk.heading)):.0f} deg, {trk.t[-1]:.0f} s (driven: moving for {np.ptp(smp[np.hypot(smp[:, 4], smp[:, 5]) > 0.05, 0]):.0f} s)")
    smp = DC.play(tug, [e for k in range(6) for e in tap("DOWN", 1 + 0.4 * k)] + hold("SPACE", 60, 62), 100.0)
    drive, _ = DC.fit(smp, tug)
    trk = DC.plan(drive, tug, 25.0, as_driven=False)
    print(f"L  tug astern 60 s (heading stays {deg(smp[:, 3].max()):.1f} deg, u min {smp[:, 4].min():.1f} m/s): pieces reverse = "
          f"{[p.reverse for p in drive.pieces]}; the form's track: heading {deg(np.median(trk.heading)):.0f} deg, u median "
          f"{np.median(trk.u):.1f} m/s, {trk.t[-1]:.0f} s")
    smp = DC.play(tug, hold("A", 1.0, 31.0), 45.0)
    drive, _ = DC.fit(smp, tug)
    trk = DC.plan(drive, tug, 25.0, as_driven=False)
    print(f"L  tug spins on the spot 30 s (turned {deg(smp[-1, 3]):.0f} deg; its reference point wanders {C.moved(smp):.0f} m): "
          f"{len(drive.pieces)} piece of {len(drive.pieces[0].points)} points; the form's track turns "
          f"{deg(trk.heading[-1] - trk.heading[0]):.0f} deg in {trk.t[-1]:.0f} s")


def M():
    """A long drive: time and memory of fit."""
    for secs in (60.0, 150.0):
        smp = stick(car, lambda s, t: DC.Controls(go=1.0 if s.u < 24 else 0.1, steer=0.15 * math.sin(t / 7.0), analog=True), secs)
        r0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        t0 = time.perf_counter()
        drive, rep = DC.fit(smp, car)
        dt = time.perf_counter() - t0
        r1 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(f"M  car, {C.moved(smp) / 1000:.2f} km in {secs:.0f} s: fit {dt:.1f} s, {len(drive.pieces[0].points)} points "
              f"(report max {rep[0]['max_dev_mm']} mm, tolerance 50), peak memory {r0 / 1024:.0f} -> {r1 / 1024:.0f} MB")


def N():
    """How many of the fitted points are needed? Drop points one at a time (my own distance to the raw samples)
    while the curve stays within the tolerance."""
    for name, model, tol, smp in C.author_recordings()[:1]:           # the car (the crane: 37 -> 23, about a minute)
        drive, rep = DC.fit(smp, model)
        p = drive.pieces[0]
        pts = p.points.copy()

        def worst(q):
            c = DC.Curve(q, p.start_dir, p.end_dir)
            xy = c.point(np.linspace(0, c.length, int(c.length / 0.10) + 1))
            return C.dist_to_polyline(p.samples[::3, 1:3], xy)[0].max(), 1 / max(np.abs(c.kappa).max(), 1e-9)
        n0 = len(pts)
        r_min = model.limits().r_min
        changed = True
        while changed:
            changed = False
            for i in range(1, len(pts) - 1):
                q = np.delete(pts, i, 0)
                w, r = worst(q)
                if w <= tol and r >= r_min:
                    pts, changed = q, True
                    break
        print(f"N  {name}, piece 1 ({p.curve().length:.0f} m): fit keeps {n0} points; {len(pts)} are enough for {tol * 1000:.0f} mm "
              f"(my greedy drop, turning circle kept)")


ALL = dict(A=A, B=B, C=Cc, D=D, E=E, F=F, G=G, H=H, I=I, J=J, K=K, L=L, M=M, N=N)
if __name__ == "__main__":
    for k in (sys.argv[1:] or list(ALL)):
        t0 = time.perf_counter()
        ALL[k]()
        print(f"   ({k}: {time.perf_counter() - t0:.1f} s)")
