"""The drive tool's core (task 0846a): first the faults the study's checker found in the prototype (``tasks/0598/check/repro.py``
A … N, DRIVE-API 17), then the rest. Every distance is worked out here, raw row to segment – never the core's own report."""

from __future__ import annotations

import math
import tracemalloc
from dataclasses import replace

import numpy as np
import pytest

import drive_test_models as M
import steady
from fresing_render.core import drive as D, drive_fit as F, drive_models, drive_plan as P, units
from fresing_render.core.drive_controls import Axis, Binding, Channel, Controls, ControlsMap, pad_binding, wheel_binding

deg = np.degrees


def off_line(pts, line):
    """Every point against every segment."""
    a, ab = line[:-1], np.diff(line, axis=0)
    n2 = np.maximum((ab ** 2).sum(1), 1e-18)
    out = np.empty(len(pts))
    for i, p in enumerate(pts):
        ap = p - a
        f = np.clip((ap * ab).sum(1) / n2, 0.0, 1.0)[:, None]
        out[i] = np.sqrt(((ap - f * ab) ** 2).sum(1).min())
    return out


def as_form(drive):
    return replace(drive, pieces=[replace(p, samples=None) for p in drive.pieces])


def apart(trk, a):
    """How far the track is from the recording at the same moment: metres, degrees."""
    t = a[:, 0]
    return (np.hypot(np.interp(t, trk.t, trk.x) - a[:, 1], np.interp(t, trk.t, trk.y) - a[:, 2]),
            deg(np.abs(D.wrap(np.interp(t, trk.t, trk.heading) - a[:, 3]))))


def stick(model, script, seconds, start=None, surface=None):
    rec = D.Recorder(model, start, surface)
    for _ in range(int(round(seconds * 60))):
        rec.tick(script(rec.state, rec.state.t), 1 / 60)
    return rec.array()


def xy(trk):
    return np.column_stack([trk.x, trk.y])


def one_row_per_frame(trk, seconds):
    n = len(trk)
    assert np.allclose(trk.t, np.arange(n) / trk.fps, atol=1e-9)
    assert seconds - 1e-6 <= trk.t[-1] < seconds + 1.0 / trk.fps + 1e-6


def no_jumps(trk, top):
    step = np.hypot(np.diff(trk.x), np.diff(trk.y))
    assert step.max() <= 1.05 * top / trk.fps + 1e-3
    assert np.isfinite(np.column_stack([getattr(trk, c) for c in P.ROW])).all()


# =====================================================================================================================
# the checker's faults
# =====================================================================================================================

def test_a_creeping_machine_is_driving_and_a_turn_on_the_spot_is_kept():
    m = M.Crawler()
    a = D.play(m, M.tap("UP", 1.0), 120.0)                                  # one notch: 0.04 … 0.05 m/s
    d, _ = F.fit(a, m)
    assert [p.kind for p in d.pieces] == ["drive"]
    trk = P.plan(as_form(d), m, 25.0)
    e, h = apart(trk, a)
    assert e.max() < 0.02 and h.max() < 0.5
    a = D.play(m, M.hold("A", 1.0, 31.0), 35.0)
    d, _ = F.fit(a, m)
    assert [p.kind for p in d.pieces] == ["spin", "wait"]
    trk = P.plan(as_form(d), m, 25.0)
    assert deg(trk.heading[-1]) == pytest.approx(deg(a[-1, 3]), abs=0.6) and deg(a[-1, 3]) > 150
    assert apart(trk, a)[1].max() < 1.5
    empty = P.plan(D.Drive("tracked"), m)                                   # nothing driven at all: no crash
    assert len(empty) == 0 and empty.notes
    assert F.fit(np.zeros((0, 12)), m)[0].pieces == []


def test_b_every_frame_has_its_row_waits_and_turns_included():
    m = M.Crawler()
    ev = (M.tap("UP", *[1 + 0.5 * k for k in range(10)]) + M.hold("SPACE", 30, 36) + M.hold("A", 38, 53)
          + M.tap("UP", *[56 + 0.5 * k for k in range(5)]) + M.hold("SPACE", 80, 86))
    a = D.play(m, ev, 90.0)
    d, _ = F.fit(a, m)
    assert [p.kind for p in d.pieces] == ["drive", "spin", "drive", "wait"]
    for fps in (24.0, 25.0, 30.0, 59.94):
        for drive in (d, as_form(d)):
            trk = P.plan(drive, m, fps)
            one_row_per_frame(trk, trk.seconds)
            assert trk.seconds == pytest.approx(90.0, abs=0.2)
            e, h = apart(trk, a)
            assert h.max() < 5.0 and e.max() < 0.1                          # the prototype: 25.6 degrees
    e, h = apart(P.plan(d, m, 30.0), a)
    assert e.max() < 1e-4 and h.max() < 1e-3


def test_c_crab_steering_stays_on_the_driven_line_after_an_edit():
    m = M.crane()
    a = D.play(m, M.hold("UP", 0.3, 6.0) + M.hold("Q", 3, 8) + M.hold("DOWN", 9, 14), 15.0)
    d, _ = F.fit(a, m)
    trk = P.plan(as_form(d), m, 25.0)
    assert off_line(a[:, 1:3], xy(trk)).max() < 0.10 and not trk.notes      # the prototype: 0.49 m
    assert apart(trk, a)[1].max() < 3.0
    # crabbed all the way: it starts and stops at its angle, no swing
    a = D.play(m, M.hold("Q", 0.2, 30.0) + M.hold("UP", 1.0, 6.0) + M.hold("DOWN", 8.0, 12.0), 13.0)
    assert np.abs(a[:, 3]).max() < 1e-9
    d, _ = F.fit(a, m)
    trk = P.plan(as_form(d), m, 25.0)
    assert np.abs(deg(trk.heading)).max() < 1.6                             # the prototype: 20 degrees
    k = 200
    assert np.interp(a[k, 0], trk.t, trk.v) == pytest.approx(a[k, 5], abs=0.1) and a[k, 5] > 1.0
    assert np.interp(a[k, 0], trk.t, trk.u) == pytest.approx(a[k, 4], abs=0.2)


def test_d_a_start_at_full_lock_stays_on_its_circle():
    m = M.truck()
    a = D.play(m, M.hold("DOWN", 0.2, 30.0) + M.hold("RIGHT", 0.2, 30.0), 31.0)
    d, _ = F.fit(a, m)
    trk = P.plan(as_form(d), m, 25.0)
    e, h = apart(trk, a)
    assert np.abs(trk.off).max() < 0.02 and e.max() < 0.25 and h.max() < 3.0 and not trk.notes     # 0.46 m, 10.3 degrees
    m = M.car()
    a = stick(m, lambda s, t: Controls(go=0.3 if s.u < 1.0 else 0.0, steer=1.0, analog=True), 40.0)
    d, _ = F.fit(a, m)
    trk = P.plan(as_form(d), m, 25.0)
    assert not trk.notes and off_line(a[:, 1:3], xy(trk)).max() < 0.05


def test_e_slow_work_keeps_its_timing():
    m = M.car()
    a = stick(m, lambda s, t: Controls(go=(0.3 if s.u < 0.25 else 0.0) if t < 20 else (1.0 if s.u < 12 else 0.02), analog=True), 32.0)
    d, _ = F.fit(a, m)
    trk = P.plan(as_form(d), m, 100.0)
    s_rec = np.r_[0, np.cumsum(np.hypot(np.diff(a[:, 1]), np.diff(a[:, 2])))]
    s_trk = np.r_[0, np.cumsum(np.hypot(np.diff(trk.x), np.diff(trk.y)))]
    for q in (0.1, 1.0, 2.5, 5.0, 20.0, 100.0):
        assert np.interp(q, s_trk, trk.t) == pytest.approx(np.interp(q, s_rec, a[:, 0]), abs=0.12)     # 4.5 s at 1 m
    # 1 km/h for a minute
    a = stick(m, lambda s, t: Controls(go=0.1 if s.u < 1 / 3.6 else 0.0, steer=0.3, analog=True), 60.0)
    trk = P.plan(as_form(F.fit(a, m)[0]), m, 25.0)
    assert apart(trk, a)[0].max() < 0.05 and trk.seconds == pytest.approx(60.0, abs=0.1)


@pytest.mark.parametrize("name", ["car", "truck", "forklift", "crane (crab)", "tracked"])
def test_f_every_raw_row_is_within_the_tolerance_on_every_piece(name):
    """The study's drives (DRIVE-API 11). The prototype's car: 61.7 mm on its reverse piece, 50 allowed."""
    _n, m, secs, ev = next(q for q in M.study_drives() if q[0] == name)
    a = D.play(m, ev, secs, ticks=M.ticks(secs))
    d, rep = F.fit(a, m)
    r_min = m.limits().r_min
    for p, r in zip(d.pieces, rep):
        if p.kind != "drive":
            continue
        cv = D.Curve(p.points, p.start_dir, p.end_dir, step=0.02)
        e = off_line(p.samples[p.samples[:, 0] >= p.wait - 1e-6, 1:3], cv.xy)
        assert e.max() <= m.tol
        assert r["max_dev_mm"] == pytest.approx(e.max() * 1000, abs=1.0) and r["within_tolerance"]
        if r_min and "side" not in m.axes:
            assert np.abs(cv.kappa).max() <= D.TIGHT / r_min
    # nobody edited it: 0.0 m off at every moment, and stored it is the same
    for drive in (d, D.from_data(D.to_data(d))):
        assert drive.as_driven
        e, h = apart(P.plan(drive, m, 30.0), a)
        assert e.max() < 1e-4 and h.max() < 1e-3
    trk = P.plan(as_form(d), m, 25.0)
    e, h = apart(trk, a)
    most = {"car": 0.6, "truck": 0.6, "forklift": 0.35, "crane (crab)": 0.5, "tracked": 0.1}[name]    # the prototype's 2.2 … 0.15
    assert e.max() < most and trk.seconds == pytest.approx(secs, abs=0.15)
    one_row_per_frame(trk, trk.seconds)
    no_jumps(trk, m.limits().u_max)


def test_g_pieces_are_not_cut_to_whole_frames():
    m = M.car()
    a = D.play(m, M.hold("UP", 0.3, 6.0), 6.0)                              # the take ends at speed
    d, _ = F.fit(a, m)
    for drive in (d, as_form(d)):
        trk = P.plan(drive, m, 25.0)
        assert math.hypot(trk.x[-1] - a[-1, 1], trk.y[-1] - a[-1, 2]) < 0.05        # 0.40 m
    ev = [e for k in range(30) for e in M.hold("UP" if k % 2 == 0 else "DOWN", 0.2 + 2.2 * k, 1.8 + 2.2 * k)]
    a = D.play(m, ev, 68.0)
    d, _ = F.fit(a, m)
    trk = P.plan(as_form(d), m, 25.0)
    assert sum(p.kind == "drive" for p in d.pieces) >= 28
    assert trk.seconds == pytest.approx(68.0, abs=0.3) and apart(trk, a)[0].max() < 0.25
    assert [p.reverse for p in d.pieces if p.kind == "drive"][:4] == [False, True, False, True]


def test_h_short_and_wrong_clicks():
    m = M.car()
    for pts in ([(3, 4)], [(0, 0), (0, 0)], [], [(0, 0), (0.0004, 0)]):
        with pytest.raises(ValueError, match="two different points"):
            D.drawn("car", pts)
    with pytest.raises(ValueError, match="Path point 2 is not a number"):
        D.drawn("car", [(0, 0), (math.nan, 1), (3, 3)])
    for x in (0.02, 0.3, 0.5, 0.9, 1.1):
        trk = P.plan(D.drawn("car", [(0, 0), (x, 0)]), m, 25.0)
        assert trk.x[-1] == pytest.approx(x, abs=1e-6) and trk.y[-1] == 0.0
        no_jumps(trk, 25.0)
    a, b = D.Curve([(0, 0), (10, 0), (10, 0), (20, 5)]), D.Curve([(0, 0), (10, 0), (20, 5)])
    assert a.length == b.length and a.at_to_s(1) == a.at_to_s(2) == b.at_to_s(1)


LINE = np.array([(0, 0), (40, 0), (80, 4), (120, 0), (160, -6), (200, 0), (240, 0)], float)


def line_drive():
    return D.drawn("car", LINE, speed_keys=np.array([(0, 0.0), (0.5, 8.0), (3.0, 5.0), (5.5, 8.0), (6, 0.0)]))


def follow(s, cv, off):
    sn, _e = cv.locate((s.x, s.y))
    q = min(sn + 6.0, cv.length)
    p, h = cv.point(q), float(cv.heading(q))
    to = p + off * np.array([-math.sin(h), math.cos(h)])
    e = D.wrap(math.atan2(to[1] - s.y, to[0] - s.x) - s.heading)
    return Controls(go=0.5 if s.u < 8.0 else 0.0, steer=max(-1.0, min(1.0, 2.4 * e)), analog=True)


def lines_of(drive, m):
    return np.vstack([D.curve_of(p, m).xy for p in drive.pieces if p.kind == "drive"])


@pytest.mark.parametrize("beside", [lambda s, t: 0.0, lambda s, t: 0.8 if 2 < t < 6 else 0.0,
                                    lambda s, t: 3.0 * math.exp(-((s.x - 100) / 14) ** 2)])
def test_i_a_take_that_ends_on_the_old_path_goes_on_along_it(beside):
    m, d0 = M.car(), line_drive()
    cv = D.curve_of(d0.pieces[0], m)
    st, _c = F.state_at(d0, m, 0, 1.5)
    a = stick(m, lambda s, t: follow(s, cv, beside(s, t)), 12.0, st)
    d1, info = F.redrive(d0, m, 0, 1.5, a)
    assert info["changed"] and info["rejoined"] and info["dropped"] == 0
    trk = P.plan(d1, m, 25.0)
    assert trk.x[-1] == pytest.approx(240.0, abs=0.01) and trk.y[-1] == pytest.approx(0.0, abs=0.01)
    no_jumps(trk, 9.0)
    assert np.abs(np.diff(trk.heading)).max() < 0.03 and not trk.notes
    assert d1.pieces[info["first"]].samples is not None
    # what was driven is played as driven, moved in time only
    k = int(np.argmax(trk.piece == info["first"]))
    t = trk.t[k:k + 200] - trk.starts[info["first"]]
    assert np.hypot(trk.x[k:k + 200] - np.interp(t, a[:, 0], a[:, 1]), trk.y[k:k + 200] - np.interp(t, a[:, 0], a[:, 2])).max() < 0.005


def test_i_a_take_keeps_all_its_pieces_and_one_that_stands_changes_nothing():
    m, d0 = M.car(), line_drive()
    st, _c = F.state_at(d0, m, 0, 1.5)
    a = stick(m, lambda s, t: Controls(go=-1.0, steer=0.2, analog=True), 12.0, st)
    d1, info = F.redrive(d0, m, 0, 1.5, a)
    assert [p.reverse for p in d1.pieces] == [False, False, True] and not info["rejoined"]
    trk = P.plan(d1, m, 25.0)
    assert math.hypot(trk.x[-1] - a[-1, 1], trk.y[-1] - a[-1, 2]) < 0.01
    no_jumps(trk, 9.0)
    a = stick(m, lambda s, t: Controls(stop=True), 0.5, m.start(st.x, st.y, st.heading, 0.0))
    d1, info = F.redrive(d0, m, 0, 1.5, a)
    assert d1 is d0 and not info["changed"] and info["why"]


@pytest.mark.parametrize("at", [0.7, 1.5, 2.0, 2.98, 3.0, 6.0])
def test_j_the_old_path_before_the_cut_stays_where_it_was(at):
    m, d0 = M.car(), line_drive()
    cv = D.curve_of(d0.pieces[0], m)
    st, _c = F.state_at(d0, m, 0, at)
    a = stick(m, lambda s, t: Controls(go=0.3, steer=0.4 if t < 1.5 else 0.0, analog=True), 6.0, st)
    d1, _info = F.redrive(d0, m, 0, at, a)
    old = cv.xy[cv.ss <= float(cv.at_to_s(at))]
    assert off_line(old[::3], lines_of(d1, m)).max() < 0.0055                # the prototype: up to 49 mm
    assert min(np.linalg.norm(np.diff(p.points, axis=0), axis=1).min() for p in d1.pieces if len(p.points) > 1) > 0.05


def test_j_the_old_path_after_the_rejoin_stays_too():
    m, d0 = M.car(), line_drive()
    cv = D.curve_of(d0.pieces[0], m)
    st, _c = F.state_at(d0, m, 0, 1.5)
    a = stick(m, lambda s, t: follow(s, cv, 3.0 * math.exp(-((s.x - 100) / 14) ** 2)), 12.0, st)
    d1, info = F.redrive(d0, m, 0, 1.5, a)
    assert off_line(cv.xy[cv.ss >= info["back_on_at_m"]][::3], lines_of(d1, m)).max() < 0.0055      # 94 mm


def test_k_the_state_at_a_place_knows_the_crab_angle():
    m = M.crane()
    a = D.play(m, M.hold("UP", 0.3, 5.0) + M.hold("Q", 6.0, 16.0) + M.hold("UP", 7.0, 14.0) + M.hold("DOWN", 17.0, 24.0), 25.0)
    d, _ = F.fit(a, m)
    at = 0.5 * d.pieces[0].last
    for drive in (d, as_form(d)):
        st, _c = F.state_at(drive, m, 0, at)
        j = int(np.argmin(np.hypot(a[:, 1] - st.x, a[:, 2] - st.y)))
        assert deg(abs(st.heading - a[j, 3])) < 2.0                          # the prototype: 20 degrees
        assert deg(st.own["crab"]) == pytest.approx(20.0 * a[j, 9], abs=2.5) and a[j, 9] > 0.9
        take = stick(m, lambda s, t: Controls(go=0.2, side=1.0), 3.0, st)
        assert np.abs(deg(np.diff(take[:, 3]))).max() < 0.5


def test_l_a_ship_slides_goes_astern_and_turns_as_she_was_driven():
    import drive_vessel_0597 as V
    tug = V.ship("TUG")
    a = D.play(tug, M.hold("Q", 1.0, 41.0), 60.0)
    d, _ = F.fit(a, tug)
    trk = P.plan(as_form(d), tug, 25.0)
    assert np.abs(deg(trk.heading)).max() < 5.0                              # the prototype turned her bow round
    assert math.hypot(trk.x[-1] - a[-1, 1], trk.y[-1] - a[-1, 2]) < 0.1 * tug.length
    a = D.play(tug, M.tap("DOWN", *[1 + 0.4 * k for k in range(6)]) + M.hold("SPACE", 60, 62), 100.0)
    d, _ = F.fit(a, tug)
    assert [p.reverse for p in d.pieces if p.kind == "drive"] == [True]
    trk = P.plan(as_form(d), tug, 25.0)
    assert np.abs(deg(trk.heading)).max() < 5.0 and np.median(trk.u) < -0.3
    assert math.hypot(trk.x[-1] - a[-1, 1], trk.y[-1] - a[-1, 2]) < 0.1 * tug.length
    a = D.play(tug, M.hold("A", 1.0, 31.0), 45.0)
    d, _ = F.fit(a, tug)
    assert [p.kind for p in d.pieces][-1] == "spin" and not any(p.kind == "drive" for p in d.pieces)
    trk = P.plan(as_form(d), tug, 25.0)
    assert deg(trk.heading[-1]) == pytest.approx(deg(a[-1, 3]), abs=8.0) and deg(a[-1, 3]) > 300
    e, h = apart(P.plan(d, tug, 30.0), a)
    assert e.max() < 1e-4 and h.max() < 1e-3


def test_m_a_long_take_is_quick_and_small():
    """3.4 km in 150 s: under 1 s and 200 MB (the prototype 5 … 7 s, 1.5 GB)."""
    m = M.car()
    a = stick(m, lambda s, t: Controls(go=1.0 if s.u < 24 else 0.1, steer=0.15 * math.sin(t / 7.0), analog=True), 150.0)
    tracemalloc.start()
    try:
        d, rep = F.fit(a, m)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 60e6
    p = d.pieces[0]
    assert rep[0]["driven_m"] > 3300 and len(p.points) < 100
    assert off_line(p.samples[::7, 1:3], D.Curve(p.points, p.start_dir, p.end_dir).xy).max() < 0.05
    assert steady.scaled(*steady.best(lambda: F.fit(a, m), tries=3)) < 1.0


def test_n_no_more_points_than_needed():
    _n, m, secs, ev = M.study_drives()[0]
    d, _ = F.fit(D.play(m, ev, secs, ticks=M.ticks(secs)), m)
    assert sum(len(p.points) for p in d.pieces) <= 36                        # the prototype kept 43
    a = stick(m, lambda s, t: Controls(go=0.4, analog=True), 20.0)           # dead straight
    assert len(F.fit(a, m)[0].pieces[0].points) == 2


# =====================================================================================================================
# recording
# =====================================================================================================================

def test_the_timer_does_not_change_the_drive():
    m = M.car()
    ev = M.hold("UP", 0.5, 5.0) + M.hold("LEFT", 2.0, 4.0)
    a, b = D.play(m, ev, 8.0), D.play(m, ev, 8.0, ticks=[0.013, 0.05, 0.021, 0.004])
    assert len(a) == len(b) == 241 and np.allclose(np.diff(a[:, 0]), 1 / 30, atol=1e-6)
    assert np.hypot(a[-1, 1] - b[-1, 1], a[-1, 2] - b[-1, 2]) < 0.6
    assert np.array_equal(D.play(m, ev, 8.0), a)
    r = D.Recorder(m)
    for dt in (0.0, -1.0, math.nan, math.inf):
        assert r.tick(Controls(go=1.0), dt).t == 0.0
    r.tick(Controls(go=1.0), 30.0)                                           # the computer slept: half a second, not thirty
    assert r.state.t == pytest.approx(D.HITCH)


def test_go_back_five_seconds():
    m = M.Crawler()
    cm, r = ControlsMap(m.axes), D.Recorder(m)
    for k in range(600):
        r.tick(cm.tick({"UP"} if k % 60 < 2 else set(), dt=1 / 60), 1 / 60)
    was = r.array()
    st, c = r.back(5.0)
    assert r.seconds == pytest.approx(5.0, abs=0.04) and len(r.array()) == 151
    assert np.array_equal(r.array(), was[:151]) and (st.x, st.y) == pytest.approx(tuple(was[150, 1:3]), abs=1e-6)
    cm.set(c)
    assert cm.value["go"] == pytest.approx(was[150, 7])
    r.tick(cm.tick(set(), dt=1 / 60), 1 / 60)
    assert r.state.t > 5.0
    r.back(1e9)
    assert r.seconds == 0.0 and len(r.array()) == 1


def test_far_from_the_origin_nothing_is_lost():
    m = M.car()
    ev = M.hold("UP", 0.5, 5.0) + M.hold("LEFT", 2.0, 4.0)
    a, b = D.play(m, ev, 8.0), D.play(m, ev, 8.0, m.start(250000.0, -80000.0, 0.0))
    assert np.abs(b[:, 1:3] - (250000.0, -80000.0) - a[:, 1:3]).max() < 1e-4
    d = D.from_data(D.to_data(F.fit(b, m)[0]))
    assert apart(P.plan(d, m, 30.0), b)[0].max() < 1e-4


# =====================================================================================================================
# the keys, a controller, a steering wheel
# =====================================================================================================================

class Pad:
    name, kind = "A controller", "pad"

    def __init__(self, **raw):
        self.raw = raw

    def read(self):
        return self.raw


def test_lever_pedal_return_hold():
    cm = ControlsMap({"go": Axis("lever"), "steer": Axis("return"), "side": Axis("hold")})
    c = cm.tick(set(), ["UP", "UP"], None, 0.1)                              # two quick taps in one slow tick
    assert c.go == pytest.approx(0.2) and cm.tick(set(), [], None, 5.0).go == pytest.approx(0.2)
    for _ in range(30):
        c = cm.tick({"LEFT", "Q"}, None, None, 1 / 60)
    assert c.steer == pytest.approx(1.0) and c.side == 1.0
    c = cm.tick(set(), None, None, 0.5)
    assert c.steer == pytest.approx(0.5) and c.side == 0.0
    assert cm.tick({"SPACE"}, None, None, 0.1).stop and not cm.tick({"SPACE"}, None, None, 0.1).stop       # a press
    assert cm.value["go"] == 0.0
    car = ControlsMap({"go": Axis("pedal"), "steer": Axis("return")})
    assert car.tick({"SPACE"}, None, None, 0.1).stop and car.tick({"SPACE"}, None, None, 0.1).stop          # held
    assert car.tick({"UP", "SHIFT"}, None, None, 5.0).go == pytest.approx(0.5)
    assert car.tick({"UP", "DOWN"}, None, None, 5.0).go == 0.0
    with pytest.raises(ValueError):
        Axis("pedals")


def test_a_stick_is_a_wish_and_a_steering_wheel_a_position():
    cm = ControlsMap({"go": Axis("pedal"), "steer": Axis("return")})
    c = cm.tick(set(), None, Pad(left_x=-1.0, right_trigger=1.0, left_trigger=0.0), 1 / 60)
    assert c.steer == 1.0 and c.go == 1.0 and c.analog and c.wheel is None
    wheel = Pad(wheel=-0.5, throttle=0.8, brake=0.3)
    wheel.kind = "wheel"
    c = cm.tick(set(), None, wheel, 1 / 60)
    assert c.wheel == pytest.approx(math.radians(225.0)) and not c.analog and 0.45 < c.go < 0.55
    # a pedal that runs backwards and never reaches its end
    b = Binding(axes={"go": (Channel("throttle", rest=1.0, end=-0.8, dead=0.1), None)})
    assert b.value("go", {"throttle": 1.0}) == 0.0 and b.value("go", {"throttle": -0.8}) == 1.0
    assert b.value("go", {"throttle": math.nan}) == pytest.approx(b.value("go", {"throttle": 0.0}))
    for b in (pad_binding(), wheel_binding()):
        assert Binding.from_dict(b.to_dict()) == b
    assert Binding.from_dict({"axes": {"nose": [None, None], "go": "x"}, "turn": "far"}) == Binding()


def test_a_device_that_is_pulled_out():
    cm = ControlsMap({"go": Axis("pedal"), "steer": Axis("return")})
    pad = Pad(right_trigger=1.0)
    assert cm.tick(set(), None, pad, 0.1).go == 1.0
    pad.raw = None
    c = cm.tick({"LEFT"}, None, pad, 1.0)
    assert c.go == 0.0 and c.steer == 1.0 and cm.lost


# =====================================================================================================================
# planning a drawn path
# =====================================================================================================================

BENDS = np.array([(0, 0), (30, 0), (48, 10), (52, 30), (40, 46), (18, 50), (6, 64), (10, 84)], float)


def test_a_drawn_path_is_driven_within_the_limits():
    m = M.car()
    trk = P.plan(D.drawn("car", BENDS), m, 50.0, cruise=12.0)
    assert (trk.x[-1], trk.y[-1]) == pytest.approx((10, 84), abs=1e-6) and np.abs(trk.off).max() < 1e-9
    u = np.hypot(np.diff(trk.x), np.diff(trk.y)) * 50
    acc = np.diff(u) * 50
    assert acc[2:-2].max() < 2.3 and acc[2:-2].min() > -4.0
    assert (trk.u * np.abs(trk.r)).max() < 3.2 and trk.u.max() > 8.0
    assert u[0] < 0.1 and u[-1] < 0.1
    assert any("bends slow it down" in n for n in trk.notes)
    a = P.plan(D.drawn("car", BENDS), m, 25.0, cruise=12.0)                  # the frame rate changes nothing
    assert np.allclose(a.x[:-1], trk.x[::2][:len(a) - 1], atol=1e-9)


def test_a_bend_that_is_too_tight_is_run_wide_and_said():
    m = M.truck()
    d = D.drawn("truck", [(0, 0), (20, 0), (24, 3), (24, 23)])
    trk = P.plan(d, m, 50.0)
    assert any("tighter" in n and "wide" in n for n in trk.notes)
    assert 0.1 < np.abs(trk.off).max() < 5.0
    k = trk.r / np.maximum(trk.u, 1e-6)
    assert np.abs(k[trk.u > 0.2]).max() <= 1.04 / m.limits().r_min
    assert math.hypot(trk.x[-1] - 24, trk.y[-1] - 23) < 0.5
    no_jumps(trk, 22.0)
    assert np.abs(np.diff(trk.heading)).max() < 0.1


def test_a_kind_that_turns_on_the_spot_turns_first():
    m = M.Crawler()
    d = D.Drive("tracked", pieces=[D.Piece(points=np.array([(0, 0), (5.0, 0)])), D.Piece(points=np.array([(5.0, 0), (5.0, 5.0)]))])
    trk = P.plan(d, m, 25.0)
    assert any("on the spot" in n for n in trk.notes) and deg(trk.heading[-1]) == pytest.approx(90.0, abs=0.01)
    assert np.abs(trk.r).max() <= m.spin * 1.05
    no_jumps(trk, 0.4)


def test_running_on_into_the_next_piece_without_a_stop():
    m = M.car()
    a = D.Piece(points=np.array([(0, 0), (30.0, 0)]), speed_keys=np.array([(0, 0.0), (0.5, 5.0), (1, 5.0)]))
    b = D.Piece(points=np.array([(30.0, 0), (60.0, 0)]), speed_keys=np.array([(0, 5.0), (0.5, 5.0), (1, 0.0)]))
    trk = P.plan(D.Drive("car", pieces=[a, b]), m, 25.0)
    assert trk.u[(trk.x > 20) & (trk.x < 40)].min() > 4.9
    b2 = replace(b, wait=2.0)
    trk = P.plan(D.Drive("car", pieces=[a, b2]), m, 25.0)
    assert (np.abs(trk.x - 30.0) < 1e-6).sum() >= 50


def test_grip_and_slope():
    class Hill(D.Surface):
        def __init__(self, slope=0.0, mu=1.0):
            self.slope, self.mu, self.asked = slope, mu, 0

        def prepare(self, xy, margin):
            self.asked += len(xy)

        def height(self, x, y):
            return self.slope * np.asarray(x)

        def grip(self, x, y):
            return np.full(np.shape(x), self.mu)

    m = M.car()
    dry, ice = P.plan(D.drawn("car", BENDS), m, 25.0, Hill(), 12.0), P.plan(D.drawn("car", BENDS), m, 25.0, Hill(mu=0.25), 12.0)
    flat = P.plan(D.drawn("car", BENDS), m, 25.0, None, 12.0)
    assert np.array_equal(dry.x, flat.x)
    assert ice.seconds > 1.2 * flat.seconds
    s = Hill(0.15)
    up = P.plan(D.drawn("car", [(0, 0), (300, 0)]), m, 25.0, s, 10.0)
    down = P.plan(D.drawn("car", [(300, 0), (0, 0)]), m, 25.0, s, 10.0)
    assert up.seconds > down.seconds and s.asked > 0 and up.x[-1] == pytest.approx(300.0, abs=1e-6)
    assert up.u.max() == pytest.approx(10.0 / math.hypot(1, 0.15), rel=0.01)        # the speed is along the ground


def test_a_loop_and_a_reverse_piece():
    m = M.car()
    loop = D.drawn("car", [(0, 0), (20, 0), (20, 20), (0, 20)], closed=True)
    trk = P.plan(loop, m, 25.0)
    assert (trk.x[-1], trk.y[-1]) == pytest.approx((0, 0), abs=1e-6)
    assert abs(deg(trk.heading[-1] - trk.heading[0])) == pytest.approx(360.0, abs=0.5)
    back = P.plan(D.drawn("car", [(0, 0), (-10, 0), (-18, 6)], reverse=True), m, 25.0)
    assert back.u.min() < -1.0 and back.u.max() <= 1e-9 and abs(deg(back.heading[0])) < 10.0
    assert np.abs(back.u).max() <= 2.5 + 1e-9


def test_words_for_what_cannot_be_driven():
    m = M.car()
    cases = [
        (D.drawn("car", [(0, 0), (9, 0)], heading_keys=[(0, 0.1)]), "at an angle"),
        (D.Drive("car", pieces=[D.Piece(kind="spin", heading_keys=np.array([(0, 0), (3, 1.0)]), seconds=3)]), "on the spot"),
        (D.Drive("car", pieces=[D.Piece(kind="hover")]), "newer version"),
    ]
    for d, words in cases:
        with pytest.raises(ValueError, match=words):
            P.plan(d, m)
    for keys, words in (([(0, -3.0)], "below 0"), ([(7, 3.0)], "beside the path"), ([(0, math.nan)], "not a number"),
                        ([(0, 1.0), (0.5, 0.0), (1, 1.0)], "split the path")):
        with pytest.raises(ValueError, match=words):
            D.drawn("car", [(0, 0), (9, 0)], speed_keys=keys)
    with pytest.raises(ValueError, match="frame rate"):
        P.plan(line_drive(), m, 0.0)


def test_the_notes_speak_the_users_units():
    d = D.drawn("car", BENDS)
    for choice, speed, way in ((units.METRIC_CHOICE, "km/h", " m."), (units.IMPERIAL_CHOICE, "mph", "″")):
        with units.using(choice):
            text = " ".join(P.plan(d, M.car(), cruise=12.0).notes)
        assert speed in text and way in text


def test_a_plan_can_be_stopped_and_the_steps_do_not_change_it():
    import drive_vessel_0597 as V
    tug = V.ship("TUG")
    d = D.drawn("vessel", BENDS * 6.0)
    whole = P.plan(d, tug, 25.0)
    job, n, shares = P.Planner(d, tug, 25.0), 0, []
    while not job.step(0.0):
        n += 1
        shares.append(job.share)
    assert n > 30 and np.array_equal(job.track.x, whole.x) and np.array_equal(job.track.heading, whole.heading)
    assert all(b >= a - 1e-9 for a, b in zip(shares, shares[1:])) and job.share == 1.0
    # no single step is long: what one call does is a piece of about a second of sailing
    job = P.Planner(d, tug, 25.0)
    longest = max(steady_step(job) for _ in range(n))
    assert steady.scaled(longest, steady.yard()) < 0.25


def steady_step(job):
    import time
    t = time.process_time()
    job.step(0.0)
    return time.process_time() - t


def test_a_current_carries_a_ship_and_is_said():
    import drive_vessel_0597 as V
    tug = V.ship("TUG")
    d = D.drawn("vessel", [(0, 0), (600, 0)])
    trk = P.plan(d, tug, 25.0, V.Flow((0.0, 0.8)), 4.0)
    mid = (trk.x > 200) & (trk.x < 400)
    assert np.abs(trk.y[mid]).max() < 1.0 and deg(trk.heading[mid]).mean() == pytest.approx(-deg(math.atan2(0.8, 4.0)), abs=1.5)
    assert (trk.flow_y == 0.8).all()
    vx = trk.u * np.cos(trk.heading) - trk.v * np.sin(trk.heading) + trk.flow_x
    assert np.allclose(np.gradient(trk.x, trk.t)[mid], vx[mid], atol=0.05)


# =====================================================================================================================
# editing, storing
# =====================================================================================================================

def driven():
    _n, m, secs, ev = M.study_drives()[0]
    a = D.play(m, ev, secs, ticks=M.ticks(secs))
    return m, a, F.fit(a, m)[0]


def test_editing_one_piece_leaves_the_others_as_driven():
    m, a, d = driven()
    d1 = D.move_point(d, 1, 1, d.pieces[1].points[1] + (0.3, 0.2))
    assert [p.samples is not None for p in d1.pieces] == [True, False, True, True] and d.as_driven
    trk = P.plan(d1, m, 30.0)
    no_jumps(trk, 25.0)
    k = trk.piece == 0
    assert np.hypot(np.interp(trk.t[k], a[:, 0], a[:, 1]) - trk.x[k], np.interp(trk.t[k], a[:, 0], a[:, 2]) - trk.y[k]).max() < 1e-4
    assert np.hypot(trk.x[-1] - a[-1, 1], trk.y[-1] - a[-1, 2]) < 0.05
    # the end two pieces share moves for both
    d2 = D.move_point(d, 0, len(d.pieces[0].points) - 1, d.pieces[0].points[-1] + (0.5, 0.0))
    assert np.array_equal(d2.pieces[0].points[-1], d2.pieces[1].points[0])
    assert [p.samples is not None for p in d2.pieces] == [False, False, True, True]
    # another waiting time: the way stays as driven
    d3 = D.edit(d, 1, wait=5.0)
    assert d3.as_driven
    trk = P.plan(d3, m, 30.0)
    assert trk.seconds == pytest.approx(a[-1, 0] + 5.0 - d.pieces[1].wait, abs=0.05)
    assert np.hypot(trk.x[-1] - a[-1, 1], trk.y[-1] - a[-1, 2]) < 1e-4


def test_adding_and_deleting_points_keeps_the_keys_on_the_ground():
    d = line_drive()
    m = M.car()
    cv = D.curve_of(d.pieces[0], m)
    where = cv.point(cv.at_to_s(3.0))
    d1 = D.add_point(d, 0, 1.4)
    c1 = D.curve_of(d1.pieces[0], m)
    assert len(d1.pieces[0].points) == 8 and d1.pieces[0].speed_keys[2, 0] == 4.0
    assert np.hypot(*(c1.point(c1.at_to_s(4.0)) - where)) < 1e-6
    assert off_line(cv.xy[::5], c1.xy).max() < 0.1
    d2 = D.delete_point(d1, 0, 2)
    assert np.allclose(d2.pieces[0].points, d.pieces[0].points)
    assert np.allclose(d2.pieces[0].speed_keys, d.pieces[0].speed_keys, atol=0.02)
    with pytest.raises(ValueError, match="already"):
        D.add_point(d, 0, 2.0)
    with pytest.raises(ValueError, match="two points"):
        D.delete_point(D.drawn("car", [(0, 0), (5, 0)]), 0, 0)


def test_what_a_project_stores():
    m, a, d = driven()
    import json
    data = json.loads(json.dumps(D.to_data(d)))
    b = D.from_data(data)
    assert np.array_equal(P.plan(b, m, 25.0).x, P.plan(d, m, 25.0).x)
    assert len(json.dumps(data)) < 60000                                      # 34 s of driving
    for q in data["pieces"]:
        q["samples"] = {"z": "broken"}
    b = D.from_data(data)                                                     # a broken recording: the smoothed path
    assert not b.as_driven and apart(P.plan(b, m, 25.0), a)[0].max() < 0.6
    data["format"] = 99
    with pytest.raises(ValueError, match="newer version"):
        D.from_data(data)


def test_a_piece_of_a_lanes_own():
    def push_on(piece, ctx):
        s = ctx.state
        rows = np.zeros((2, len(P.ROW)))
        rows[:, 1:4] = s.x, s.y, s.heading
        rows[:, P.R["go"]] = 0.4
        rows[1, 0] = piece.extra["minutes"] * 60
        return P.Rows(rows, s)
    D.register_piece("test push", push_on)
    try:
        d = line_drive()
        d.pieces.append(D.Piece(kind="test push", extra={"minutes": 0.5}))
        d = D.from_data(D.to_data(d))
        trk = P.plan(d, M.car(), 25.0)
        assert (trk.go[trk.piece == 1] == 0.4).all() and (trk.piece == 1).sum() == pytest.approx(750, abs=1)
    finally:
        del D.PIECES["test push"]
    with pytest.raises(ValueError):
        D.register_piece("wait", push_on)


# =====================================================================================================================
# followers, the registry, a redrive of a driven take
# =====================================================================================================================

def test_what_is_towed_follows_in_a_tractrix():
    m = M.car()
    trk = P.plan(D.drawn("car", [(0, 0), (60, 0)]), m, 25.0)
    t = P.towed(trk, (-1.0, 0.0), 5.0, math.radians(60.0))
    s = trk.x - trk.x[0]
    want = 2 * np.arctan(math.tan(math.radians(30.0)) * np.exp(-s / 5.0))
    assert np.allclose(t.heading, want, atol=1e-9)                            # the closed form
    assert np.allclose(np.hypot(trk.x - 1.0 - t.x, t.y), 5.0)
    assert np.allclose(P.towed(trk, (-1.0, 0.0), 5.0).heading, 0.0)
    circle = P.plan(D.drawn("car", [(20 * math.cos(a), 20 * math.sin(a)) for a in np.linspace(0, 6 * math.pi, 49)]), m, 25.0)
    a, b = P.towed(circle, (0, 0), 6.0), P.towed(P.plan(D.drawn("car", [(20 * math.cos(a), 20 * math.sin(a)) for a in
                                                                        np.linspace(0, 6 * math.pi, 49)]), m, 100.0), (0, 0), 6.0)
    assert np.hypot(a.x[-60], a.y[-60]) == pytest.approx(math.sqrt(400 - 36), abs=0.05)
    assert np.hypot(a.x[:-1] - b.x[::4][:len(a) - 1], a.y[:-1] - b.y[::4][:len(a) - 1]).max() < 0.01


def test_two_in_formation():
    m = M.car()
    lead = P.plan(D.drawn("car", BENDS * 2), m, 25.0)
    d = F.from_track(lead, m, side=4.0, delay=2.0)
    trk = P.plan(d, m, 25.0)
    t = trk.t[(trk.t > 5) & (trk.t < lead.seconds)]
    at = lambda tr, q, c: np.interp(q, tr.t, getattr(tr, c))                  # noqa: E731
    gap = np.hypot(at(trk, t, "x") - at(lead, t - 2.0, "x"), at(trk, t, "y") - at(lead, t - 2.0, "y"))
    assert np.abs(gap - 4.0).max() < 0.4 and not d.as_driven


def test_the_registry_and_the_plainest_kind():
    g = drive_models.make("glide")
    assert "glide" in drive_models.kinds() and drive_models.title("glide")
    with pytest.raises(ValueError, match="newer version"):
        drive_models.make("submarine")
    a = D.play(g, M.hold("UP", 0.2, 4.0) + M.hold("LEFT", 1.0, 3.0) + M.hold("DOWN", 5.0, 12.0) + M.hold("RIGHT", 9.0, 10.0), 13.0)
    d, _ = F.fit(a, g)
    assert [p.reverse for p in d.pieces if p.kind == "drive"] == [False, True]
    e, h = apart(P.plan(as_form(d), g, 25.0), a)
    assert e.max() < 0.2 and h.max() < 6.0
    assert apart(P.plan(d, g, 30.0), a)[0].max() < 1e-4


def test_driving_a_stretch_of_a_take_again_keeps_the_rest_of_the_take():
    m, a, d = driven()
    st, c = F.state_at(d, m, 0, 5.0)
    j = int(np.argmin(np.hypot(a[:, 1] - st.x, a[:, 2] - st.y)))
    assert st.u == pytest.approx(a[j, 4], abs=1e-3) and c.go == pytest.approx(a[j, 7], abs=1e-3)
    cv = D.curve_of(d.pieces[0], m)
    take = stick(m, lambda s, t: replace(follow(s, cv, 1.0 if t < 1.5 else 0.0), go=0.3), 5.0, st)
    d1, info = F.redrive(d, m, 0, 5.0, take)
    assert info["rejoined"] and [p.samples is not None for p in d1.pieces].count(False) == 1          # only the join is new
    trk = P.plan(d1, m, 30.0)
    no_jumps(trk, 25.0)
    assert np.hypot(trk.x[-1] - a[-1, 1], trk.y[-1] - a[-1, 2]) < 1e-3 and len(d1.pieces) == len(d.pieces) + 3
    k = trk.piece == 0
    assert np.hypot(np.interp(trk.t[k], a[:, 0], a[:, 1]) - trk.x[k], np.interp(trk.t[k], a[:, 0], a[:, 2]) - trk.y[k]).max() < 1e-4


# ---------------------------------------------------------------------------------------------------------------------
# what the independent tester found (task 0846a, its report's numbers)
# ---------------------------------------------------------------------------------------------------------------------

def turned_most(trk):
    """The most the heading changes from one frame to the next, degrees a second."""
    return math.degrees(np.abs(np.diff(trk.heading)).max()) * trk.fps


def test_t1_a_small_offset_at_the_start_costs_no_time():
    a = D.Piece(points=np.array([(0.0, 0.0), (20.0, 0.0)]))
    b = D.Piece(points=np.array([(20.0, 0.002), (40.0, 0.002)]), speed_keys=[(0, 0.0), (0.5, 5.0), (1, 0.0)])
    trk = P.plan(D.Drive("car", "", [a, b]), M.car(), 25)
    assert trk.seconds < 16.0 and abs(trk.x[-1] - 40.0) < 0.01 and not trk.notes
    a = D.Piece(points=np.array([(0.0, 0.0), (20.0, 0.0)]))
    for deg in (0.15, 0.4, 1.5):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        b = D.Piece(points=np.array([(20.0, 0.0), (20.0 + 20.0 * c, 20.0 * s)]))
        trk = P.plan(D.Drive("car", "", [a, b]), M.car(), 25)
        assert trk.seconds < 16.0 and turned_most(trk) < 10.0
        assert math.hypot(trk.x[-1] - 20.0 - 20.0 * c, trk.y[-1] - 20.0 * s) < 0.01


def test_t2_crab_steering_with_both_axes_is_not_hard_steering():
    m = M.crane()
    for seed in range(8):                                         # calm drives: steer and crab held together, an edit, the same line
        rng, script = np.random.default_rng(seed), []
        for t in (0.5, 6.0, 12.0):
            script += stick_holds(rng, t)
        a = D.play(m, sorted(script), 20.0)
        d, _ = F.fit(a, m)
        trk = P.plan(as_form(d), m, 50)
        assert off_line(a[:, 1:3], xy(trk)).max() < 1.2 * D.tolerance(m), seed
        assert abs(trk.seconds - a[-1, 0]) < 0.6 and trk.off.max() < 0.02, seed


def stick_holds(rng, t):
    out = [(t, "press", "UP"), (t + 4.0, "release", "UP")]
    for key in ("LEFT" if rng.random() < 0.5 else "RIGHT", "Q" if rng.random() < 0.5 else "E"):
        t0 = t + rng.uniform(0.0, 2.0)
        out += [(t0, "press", key), (t0 + rng.uniform(0.5, 2.0), "release", key)]
    return out


def test_t3_rejoined_means_it_really_goes_on_along_the_old_path():
    m = M.car()
    drive, _ = F.fit(D.play(m, M.hold("UP", 0.3, 8), 14), m)
    old = P.plan(drive, m, 50)
    state, controls = F.state_at(drive, m, 0, 0.5, old)
    take = D.play(m, M.hold("UP", 0.0, 7.5), 8, state)            # past the old end, at speed
    new, info = F.redrive(drive, m, 0, 0.5, take)
    trk = P.plan(new, m, 50)
    assert info["changed"]
    if info["rejoined"]:
        assert math.hypot(trk.x[-1] - old.x[-1], trk.y[-1] - old.y[-1]) < D.tolerance(m)
    else:
        assert "ends there" in info["why"] and math.hypot(trk.x[-1] - take[-1, 1], trk.y[-1] - take[-1, 2]) < D.tolerance(m)
    no_jumps(trk, m.limits(0.0).u_max)


def test_t3_a_drive_that_starts_with_a_wait_stands_the_way_it_will_leave():
    m = M.car()
    d = D.Drive("car", "", [D.Piece(points=np.array([(3.0, 4.0)]), kind="wait", seconds=1.0),
                            D.Piece(points=np.array([(3.0, 4.0), (3.0, 34.0)]))])
    trk = P.plan(d, m, 25)
    assert abs(trk.heading[0] - math.pi / 2) < 1e-6 and trk.seconds < 20.0 and not trk.notes


def test_t4_a_ship_that_stops_short_in_a_current_says_so():
    import drive_vessel_0597 as V
    ship = V.ship("PSV")
    d = D.drawn(ship.kind, [(0, 0), (300, 0), (500, 150)])
    trk = P.plan(d, ship, 5, V.Flow((-2.0, 0.0)))
    short = math.hypot(trk.x[-1] - 500.0, trk.y[-1] - 150.0)
    assert short < 15.0 or any("before the end" in n for n in trk.notes)


@pytest.mark.parametrize("pts", [[(0, 0), (20, 0), (5, 0.5)], [(0, 0), (10, 0), (0, 2), (10, 4)], [(0, 0), (6, 0), (6, 2), (0, 2)]])
def test_t5_a_folded_path_never_flips_the_heading(pts):
    m = M.car()
    trk = P.plan(D.drawn("car", pts), m, 25)
    assert turned_most(trk) < 60.0 and any("wide" in n for n in trk.notes)
    no_jumps(trk, m.limits(0.0).u_max)
    with pytest.raises(ValueError, match="straight back"):
        P.plan(D.drawn("car", [(0, 0), (20, 0), (0, 0)]), m, 25)


def test_t7_no_speed_jumps_where_pieces_meet():
    m = M.car()
    a = D.Piece(points=np.array([(0.0, 0.0), (40.0, 0.0)]), speed_keys=[(0, 0.0), (1, 10.0)])
    b = D.Piece(points=np.array([(40.0, 0.0), (80.0, 0.0)]), speed_keys=[(0, 3.0), (1, 0.0)])
    back = D.Piece(points=np.array([(40.0, 0.0), (20.0, 0.0)]), reverse=True)
    top = 1.1 * max(m.limits(0.0).acc, m.limits(0.0).dec)
    for pieces in ([a, b], [a, replace(b, wait=2.0)], [a, back]):
        trk = P.plan(D.Drive("car", "", pieces), m, 50)
        v = np.hypot(np.diff(trk.x), np.diff(trk.y))[:-1] * 50.0
        assert np.abs(np.diff(v)).max() * 50.0 < top


def test_t7_a_recording_is_not_played_when_it_comes_in_at_another_speed():
    m = M.car()
    d, _ = F.fit(D.play(m, M.hold("UP", 0.3, 8), 12), m)
    first = D.Piece(points=np.array([d.pieces[0].points[0] - (4.0, 0.0), d.pieces[0].points[0]]), speed_keys=[(0, 0.0), (1, 3.0)])
    trk = P.plan(D.Drive("car", "", [first, replace(d.pieces[0], wait=0.0)]), m, 50)
    v = np.hypot(np.diff(trk.x), np.diff(trk.y))[:-1] * 50.0
    assert np.abs(np.diff(v)).max() * 50.0 < 1.2 * max(m.limits(0.0).acc, m.limits(0.0).dec)


def test_t8_a_crawler_turns_no_faster_than_it_can():
    m = M.Crawler()
    top = math.degrees(m.limits(0.0).yaw_max)
    for k in (1.0, 4.0):
        trk = P.plan(D.drawn("tracked", np.array([(0, 0), (1, 0), (1, 1), (0, 1)]) * k), m, 25)
        assert turned_most(trk) < 1.15 * top


WRONG = [("no such piece", lambda d, m: D.edit(d, -1, wait=1)), ("no such piece", lambda d, m: D.edit(d, 9, wait=1)),
         ("no such point", lambda d, m: D.move_point(d, 0, -1, (1, 1))), ("no such point", lambda d, m: D.delete_point(d, 0, 99)),
         ("not a point", lambda d, m: D.move_point(d, 0, 0, (1,))), ("not a point", lambda d, m: D.move_point(d, 0, 0, (math.nan, 1))),
         ("a point here", lambda d, m: D.add_point(d, 0, 0.5, d.pieces[0].points[0])),
         ("not on the path", lambda d, m: D.add_point(d, 0, math.nan)), ("not on the path", lambda d, m: D.add_point(d, 0, None)),
         ("waiting time", lambda d, m: D.edit(d, 0, wait="x")), ("waiting time", lambda d, m: D.edit(d, 0, wait=-1)),
         ("not a direction", lambda d, m: P.plan(D.edit(d, 0, start_dir=(1,)), m, 25)),
         ("frame rate", lambda d, m: P.plan(d, m, None)), ("frame rate", lambda d, m: P.plan(d, m, 0)),
         ("above 0", lambda d, m: P.plan(d, m, 25, None, -5)), ("above 0", lambda d, m: P.plan(d, m, 25, None, math.nan)),
         ("not on the path", lambda d, m: F.state_at(d, m, 0, None)), ("not on the path", lambda d, m: F.redrive(d, m, 0, -1, np.zeros((9, 12)))),
         ("tolerance", lambda d, m: F.fit(np.zeros((9, 12)), m, -1)), ("above 0", lambda d, m: D.Recorder(m, hz=0)),
         ("hitched", lambda d, m: P.towed(P.plan(d, m, 25), (math.nan, 0), 5)),
         ("angle", lambda d, m: P.towed(P.plan(d, m, 25), (0, 0), 5, math.nan))]


@pytest.mark.parametrize("n", range(len(WRONG)))
def test_t10_wrong_input_is_refused_in_a_sentence(n):
    words, call = WRONG[n]
    m = M.car()
    with pytest.raises(ValueError, match=words):
        call(D.drawn("car", [(0, 0), (10, 0), (20, 5), (30, 5)]), m)


def test_t10_a_speed_key_that_is_no_list_and_ground_that_is_not_there():
    m = M.car()
    d = D.drawn("car", [(0, 0), (10, 0), (20, 5)])
    with pytest.raises(ValueError):
        P.plan(D.edit(d, 0, speed_keys=5), m, 25)

    class Hole(D.Surface):
        def height(self, x, y):
            return np.where(np.asarray(x) > 5.0, math.nan, 0.0)
    with pytest.raises(ValueError, match="no ground"):
        P.plan(d, m, 25, Hole())
    rec = D.Recorder(m)
    rec.tick(Controls(go=math.nan), 0.1)
    assert math.isfinite(rec.state.x) and math.isfinite(rec.state.u)


def test_t11_damaged_data_is_refused_in_a_sentence_or_read():
    m = M.car()
    d, _ = F.fit(D.play(m, M.hold("UP", 0.3, 4) + M.hold("LEFT", 2, 3), 6), m)
    import copy
    import json
    good = json.loads(json.dumps(D.to_data(d)))
    keys = [("format",), ("kind",), ("pieces",), ("heading",), ("extra",)]
    keys += [("pieces", 0, k) for k in good["pieces"][0]] + [("pieces", 0, "samples", k) for k in good["pieces"][0]["samples"]]
    for key in keys:
        for bad in (None, "x", -1, [1], [[1]], {}, math.nan, 10 ** 400, "AAAA"):
            data = copy.deepcopy(good)
            at = data
            for k in key[:-1]:
                at = at[k]
            at[key[-1]] = bad
            try:
                P.plan(D.from_data(data), m, 5)
            except ValueError as exc:                             # any other error fails the test
                assert not any(w in str(exc) for w in ("could not", "reshape", "literal", "inhomogeneous", "sequence", "convert")), exc
    data = copy.deepcopy(good)
    data["pieces"][0]["samples"]["z"] = data["pieces"][0]["samples"]["z"][:40]
    assert D.from_data(data).pieces[0].samples is None            # the recording is gone, the path is there


def test_t11_a_device_that_breaks_in_any_way_is_gone():
    m = M.car()

    class Broken:
        kind = "pad"

        def __init__(self, what):
            self.what = what

        def read(self):
            if isinstance(self.what, Exception):
                raise self.what
            return self.what
    for what in (RuntimeError("x"), KeyError("x"), [1, 2], "x"):
        keys = ControlsMap(m.axes)
        c = keys.tick({"UP"}, None, Broken(what), 0.1)
        assert keys.lost and c.go > 0.0
    for data in ({"axes": [1]}, {"axes": {"go": [{"name": "a", "rest": None, "dead": "z"}, None]}}, {"turn": "x"}):
        c = ControlsMap(m.axes, Binding.from_dict(data)).tick(set(), [], Broken({"a": 0.7}), 0.1)
        assert all(math.isfinite(v) for v in c.axes())
