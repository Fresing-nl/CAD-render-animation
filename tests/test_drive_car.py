"""How each kind drives (task 0846b, ``core/drive_car.py``): the axles as a list, every wheel's angle and rolling, the published
turning circles, driving and editing with the app's own kinds. What a wheel does is worked out here from the track alone."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from dataclasses import replace

import numpy as np
import pytest

import drive_test_models as M
from fresing_render.core import drive as D, drive_car as C, drive_fit as F, drive_models, drive_plan as P, units
from fresing_render.core.drive_controls import Controls, ControlsMap

deg = math.degrees
ALL = [(k, p) for k in C.PRESETS for p in drive_models.presets(k)]
ON_WHEELS = [q for q in ALL if q[0] != "tracked"]


def circle(model, bend, crab=0.0, seconds=8.0, u=1.5, fps=50.0):
    """A track round a circle at a crab angle, exactly (no model in it)."""
    t = np.arange(int(seconds * fps) + 1) / fps
    h = 0.3 + bend * u * t
    way = 0.3 + crab
    if abs(bend) > 1e-9:
        x, y = (np.sin(way + bend * u * t) - math.sin(way)) / bend, (math.cos(way) - np.cos(way + bend * u * t)) / bend
    else:
        x, y = u * t * math.cos(way), u * t * math.sin(way)
    z = np.zeros(len(t))
    return P.Track(t, x, y, h, z + u * math.cos(crab), z + u * math.sin(crab), z + bend * u, *([z] * 13), fps=fps)


def slides(model, track, w, i):
    """(the most a wheel's middle moves across itself, m per m of its way; its real way against what it rolled, m)"""
    x, y = w.at[i]
    line = model.chassis.line
    c, s = np.cos(track.heading), np.sin(track.heading)
    X, Y = track.x + c * (x - line) - s * y, track.y + s * (x - line) + c * y
    dx, dy = np.diff(X), np.diff(Y)
    a = track.heading + w.steer[:, i]
    a = 0.5 * (a[1:] + a[:-1])
    across, along = -dx * np.sin(a) + dy * np.cos(a), dx * np.cos(a) + dy * np.sin(a)
    d = np.hypot(dx, dy)
    go = d > 1e-4
    return float((np.abs(across[go]) / d[go]).max(initial=0.0)), float(np.abs(np.cumsum(along) - (w.way[1:, i])).max(initial=0.0))


# =====================================================================================================================
# axles, circles
# =====================================================================================================================

def test_every_kind_is_in_the_list_and_none_names_a_make():
    assert {"car", "truck", "forklift", "crane", "tracked"} <= set(drive_models.kinds())
    makes = ("volvo", "mazda", "bmw", "liebherr", "kobelco", "scania", "man ", "toyota", "tadano", "cat ")
    for k, p in ALL:
        m = drive_models.make(k, p)
        assert m.kind == k and m.name == p and m.follows == "exact" and m.tol <= 0.1
        assert not any(q in (p + drive_models.title(k)).lower() + " " for q in makes)
        lim = m.limits(0.0)
        assert lim.u_max > 0 and lim.u_reverse > 0 and lim.acc > 0 and lim.dec > 0 and (lim.can_spin or lim.steer_rate > 0)
        w = max(q[1] for q in m.outline()) - min(q[1] for q in m.outline())
        assert w == pytest.approx(m.width) and max(q[0] for q in m.outline()) - min(q[0] for q in m.outline()) == pytest.approx(m.length)


def test_the_module_alone_brings_its_kinds_whatever_is_read_first():
    for first in ("drive_car", "drive_models", "drive_plan", "drive_trailer"):
        code = f"import fresing_render.core.{first}; from fresing_render.core import drive_models as m; print(m.make('truck').name)"
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
        assert out.stdout.strip() == "Truck, two axles", out.stderr[-500:]


@pytest.mark.parametrize("kind,preset,across", [("car", "Car", 11.7), ("truck", "Truck, two axles", 15.9), ("truck", "Truck, three axles", 19.1)])
def test_the_turning_circle_is_the_data_sheets(kind, preset, across):
    m = drive_models.make(kind, preset)
    assert m.chassis.kerb_circle() == pytest.approx(across, abs=0.02)
    # and it really drives it: full lock, round and round, the outer front wheel's circle measured
    s = m.start(0.0, 0.0, 0.0, 1.0)
    pts = []
    for i in range(6000):
        s = m.step(s, Controls(go=0.2 if s.u < 1.0 else 0.0, steer=1.0), 0.01)
        if i > 600:
            a = m.chassis.axles[0]
            c, q = math.cos(s.heading), math.sin(s.heading)
            pts.append((s.x + c * (a.x - m.line) + q * a.track / 2, s.y + q * (a.x - m.line) - c * a.track / 2))
    pts = np.array(pts)
    assert np.ptp(pts[:, 0]) == pytest.approx(across, abs=0.05) and np.ptp(pts[:, 1]) == pytest.approx(across, abs=0.05)


def test_the_forklift_turns_as_tightly_as_published():
    m = drive_models.make("forklift")
    r = 1.0 / m.kmax
    tail = math.hypot(m.ends[1], r)                               # its counterweight is round: the middle of its rear end
    assert 2.10 < tail < 2.30                                     # data sheets of 2.5 t: 2.18 ... 2.24 m


def test_the_inner_wheel_turns_more_and_stays_within_its_end():
    for k, p in ON_WHEELS:
        m = drive_models.make(k, p)
        for sign in (1.0, -1.0):
            for share in (0.3, 1.0):
                w = C.wheels(m, circle(m, sign * share * m.kmax))
                for i, a in enumerate(m.chassis.axles):
                    L, R = (abs(w.of(f"{i + 1}{q}")[0][5]) for q in "LR")
                    if a.steer == 0.0:
                        assert L == R == 0.0
                        continue
                    inner, outer = (L, R) if sign > 0 else (R, L)
                    assert inner > outer or abs(a.x - m.line) < 1e-9
                    assert inner <= a.steer + 1e-9
                assert not w.notes, (p, w.notes)


def test_an_eight_axle_machine_is_only_a_list():
    xs = [0.0, -1.5, -3.0, -4.5, -9.0, -10.5, -12.0, -13.5]
    ch = C.Chassis(tuple(C.Axle(x, 2.4, math.radians(30.0), i > 3, 0.7) for i, x in enumerate(xs)))
    assert ch.all_steer and ch.line == pytest.approx(-6.75) and len(ch.stations()) == 16
    m = C.Wheeled(C.Spec("Eight", ch, 1.0, 1.0, 3.0, 5.0, 2.0, 0.5, 2.0, 1.2, 4.0, crab=math.radians(15.0)), "crane")
    w = C.wheels(m, circle(m, m.kmax))
    front, rear = w.of("1L")[0][3], w.of("8L")[0][3]
    assert front == pytest.approx(-rear) == pytest.approx(math.radians(30.0), abs=1e-6)          # they turn against each other
    angles = [w.of(f"{i}L")[0][3] for i in range(1, 9)]
    assert all(a > b for a, b in zip(angles, angles[1:]))
    # three axles, only the first steers: it turns about the middle of the two behind
    t = C.Chassis((C.Axle(0.0, 2.05, 0.7), C.Axle(-4.9, 1.83), C.Axle(-6.27, 1.83)))
    assert t.line == pytest.approx(-5.585) and not t.all_steer


# =====================================================================================================================
# every wheel
# =====================================================================================================================

@pytest.mark.parametrize("bend,crab", [(0.0, 0.0), (0.6, 0.0), (-1.0, 0.0), (0.0, 20.0), (0.0, -20.0), (0.35, 12.0), (-0.35, 12.0)])
@pytest.mark.parametrize("u", [1.5, -1.5])
def test_no_steered_wheel_slides(bend, crab, u):
    for k, p in ON_WHEELS:
        m = drive_models.make(k, p)
        if crab and not m.crab_max:
            continue
        b = bend * m.kmax
        t = circle(m, b, math.radians(crab), u=u)
        w = C.wheels(m, t)
        for i, (name, a, _y) in enumerate(m.chassis.stations()):
            if a.steer == 0.0 and len([q for q in m.chassis.axles if q.steer == 0.0]) > 1:
                continue                                          # two fixed axles: they are dragged a little, as in reality
            across, off = slides(m, t, w, i)
            assert across < 1e-3 and off < 5e-3, (p, name, across, off)
            assert (w.way[-1, i] > 0) == (u > 0)
            assert np.allclose(w.roll[:, i] * w.r[i], w.way[:, i])


def test_inner_wheels_roll_less_and_crabbing_all_roll_alike():
    m = drive_models.make("car")
    n = round(2 * math.pi / m.kmax / 1.5 * 50)                    # once round
    t = circle(m, m.kmax, seconds=n / 50)
    w = C.wheels(m, t)
    turn = t.heading[-1] - t.heading[0]
    R = 1 / m.kmax
    for name, (x, y) in zip(w.names, w.at):
        real = turn * math.hypot(x - m.line, R - y)
        assert w.way[-1, w.names.index(name)] == pytest.approx(real, rel=1e-4)
    m = drive_models.make("crane", "Crane, five axles")
    w = C.wheels(m, circle(m, 0.0, math.radians(20.0)))
    assert np.allclose(w.steer, math.radians(20.0)) and np.allclose(w.roll, w.roll[:, :1])


def test_wheels_along_a_real_drive_with_reversing_and_standing():
    """Fitted, edited, planned at 25 pictures a second: forward, a stop, backwards with the wheels over the other way."""
    for kind, preset in (("car", "Car"), ("truck", "Truck, two axles"), ("forklift", "Forklift"), ("crane", "Crane, five axles")):
        m = drive_models.make(kind, preset)
        L = 6.0 / m.kmax if kind != "forklift" else 6.0
        a = np.linspace(0.0, 1.0, 9)
        there = np.column_stack([a * L, 0.12 * L * a ** 2])
        d = D.Drive(kind, preset, [D.Piece(points=there), D.Piece(kind="wait", seconds=6.0),
                                   D.Piece(points=np.column_stack([a[::-1] * L, 0.12 * L * (2 * a[::-1] - a[::-1] ** 2) - 0.0]), reverse=True)])
        t = P.plan(d, m, 25.0, cruise=0.2 * m.limits(0).u_max)
        w = C.wheels(m, t)
        assert np.abs(np.diff(w.steer, axis=0)).max() < math.radians(6.0), kind          # turned over steadily, no jump
        back = np.nonzero(t.u < -0.05)[0]
        assert len(back) and (np.diff(w.way[back], axis=0) < 0).all()                    # every wheel turns backwards
        still = np.nonzero(t.piece == 1)[0]
        assert np.abs(np.diff(w.way[still], axis=0)).max() < 2e-3
        for i, (name, axle, _y) in enumerate(m.chassis.stations()):
            x, y = w.at[i]
            c, s = np.cos(t.heading), np.sin(t.heading)
            X, Y = t.x + c * (x - m.line) - s * y, t.y + s * (x - m.line) + c * y
            assert np.abs(np.diff(w.way[:, i])).sum() == pytest.approx(np.hypot(np.diff(X), np.diff(Y)).sum(), rel=2e-3), name


def test_a_stop_too_short_to_turn_the_wheels_is_said_and_a_wait_cures_it():
    m = drive_models.make("truck")
    R = 1.05 / m.kmax
    a = np.linspace(0.0, 0.6, 9)
    there = np.column_stack([R * np.sin(a), R * (1 - np.cos(a))])
    end, h = there[-1], 0.6
    # backwards with the wheels at the right end: round a circle on its right
    c = end + R * np.array([math.sin(h), -math.cos(h)])
    back = np.column_stack([c[0] - R * np.sin(h + a), c[1] + R * np.cos(h + a)])
    d = D.Drive("truck", "", [D.Piece(points=there), D.Piece(points=back, reverse=True)])
    w = C.wheels(m, P.plan(d, m))
    assert any("turned over" in q for q in w.notes), w.notes
    d2 = replace(d, pieces=[d.pieces[0], replace(d.pieces[1], wait=6.0)])
    assert not any("turned over" in q for q in C.wheels(m, P.plan(d2, m)).notes)


def test_a_path_too_tight_for_the_wheels_is_said():
    m = drive_models.make("crane", "Crane, five axles")
    t = circle(m, 1.4 * m.kmax)
    w = C.wheels(m, t)
    assert len(w.notes) == 1 and "its end is at 38°" in w.notes[0]


def test_tracks_run_their_own_way():
    m = drive_models.make("tracked")
    t = circle(m, 0.25, u=0.4)
    left, right = C.track_ways(m, t)
    s = 0.4 * t.t[-1]
    assert left[-1] == pytest.approx(s * (1 - 0.25 * m.gauge / 2), rel=1e-4) and right[-1] == pytest.approx(s * (1 + 0.25 * m.gauge / 2), rel=1e-4)
    d = D.Drive("tracked", "", [D.Piece(kind="spin", heading_keys=np.array([(0.0, 0.0), (30.0, math.pi / 2)]))])
    left, right = C.track_ways(m, P.plan(d, m))
    assert left[-1] == pytest.approx(-right[-1]) and right[-1] == pytest.approx(math.pi / 2 * m.gauge / 2, rel=2e-3)


def test_nothing_to_drive_and_one_frame():
    m = drive_models.make("car")
    t = circle(m, 0.05)
    cut = lambda n: replace(t, **{c: getattr(t, c)[:n] for c in (*P.ROW, "piece") if hasattr(t, c)})      # noqa: E731
    assert C.wheels(m, cut(0)).steer.shape == (0, 4)
    one = C.wheels(m, cut(1))
    assert one.roll.shape == (1, 4) and not one.roll.any()


# =====================================================================================================================
# driving
# =====================================================================================================================

def test_the_throttle_the_brake_and_reversing():
    m = drive_models.make("car")
    s, speeds = m.start(0, 0, 0), []
    for _ in range(740):                                          # 7.4 s of full throttle: calm, not a race
        s = m.step(s, Controls(go=1.0), 0.01)
        speeds.append(s.u)
    assert 8.0 < s.u < 100 / 3.6
    v, x = s.u, s.x
    while s.u > 0:
        s = m.step(s, Controls(go=-1.0), 0.01)
    assert v * v / (2 * (m.spec.dec + 1.0)) < s.x - x <= v * v / (2 * m.spec.dec) + 0.1
    stood = 0.0
    while s.u == 0.0:                                             # the brake held on: it stands a moment, then goes backwards
        s = m.step(s, Controls(go=-1.0), 0.01)
        stood += 0.01
    assert 0.3 < stood < 0.45 and s.u < 0
    for _ in range(1000):
        s = m.step(s, Controls(go=-1.0), 0.01)
    assert s.u == pytest.approx(-m.spec.back)
    s2 = s
    for _ in range(200):                                          # the throttle brakes it now
        s2 = m.step(s2, Controls(go=1.0), 0.01)
        assert s2.u <= 0.0 or s2.own["reverse"] is False
    for _ in range(400):
        s = m.step(s, Controls(stop=True), 0.01)
    assert s.u == 0.0 and s.own["reverse"]                        # the stop key never sends it the other way


def test_steering_takes_its_time_and_a_bend_its_speed():
    for k, p in ON_WHEELS:
        m = drive_models.make(k, p)
        s, n = m.start(0, 0, 0), 0
        while s.own["bend"] < m.kmax * (1 - 1e-9):
            s, n = m.step(s, Controls(steer=1.0), 0.01), n + 1
        assert n * 0.01 == pytest.approx(m.spec.lock_time, abs=0.03), p
    m = drive_models.make("car")
    s = m.start(0, 0, 0, 20.0)
    for _ in range(300):
        s = m.step(s, Controls(go=0.5, steer=1.0), 0.01)
        assert s.u * s.r <= m.spec.a_lat * 1.01 + 0.2


def test_left_is_left_whichever_axle_steers_and_whichever_way_it_goes():
    for k, p in ALL:
        m = drive_models.make(k, p)
        s = m.start(0, 0, 0)
        for _ in range(500):
            s = m.step(s, Controls(go=0.3, steer=1.0), 0.02)
        assert s.heading > 0.01, p
        # backwards with the wheel to the left the tail goes to the left
        s = m.start(0, 0, 0, -0.5 if k != "tracked" else 0.0)
        for _ in range(125 if k != "tracked" else 400):
            s = m.step(s, Controls(go=-0.3, steer=1.0), 0.02)
        assert s.x < 0 and s.heading < -0.01 and s.y > 0, (p, s)


def test_a_steering_wheel_is_a_position_but_the_tyres_hold_only_so_much():
    m = drive_models.make("car")
    s = m.start(0, 0, 0, 2.0)
    for _ in range(300):
        s = m.step(s, Controls(go=0.1, wheel=math.radians(160.0)), 0.01)
    assert deg(float(m.steer_angle(s.own["bend"]))) == pytest.approx(10.0, abs=0.01)         # 160° / 16
    s = m.start(0, 0, 0, 30.0)
    for _ in range(200):
        s = m.step(s, Controls(go=0.3, wheel=math.radians(400.0)), 0.01)
    assert s.u * s.r <= C.GRIP * C.GRAVITY * 1.02


def test_crabbing_goes_sideways_without_turning_and_only_when_every_axle_steers():
    m = drive_models.make("crane", "Crane, five axles")
    s = m.start(0, 0, 0)
    for _ in range(1500):
        s = m.step(s, Controls(go=0.5, side=1.0), 0.01)
    assert s.heading == 0.0 and s.y > 1.0 and math.atan2(s.v, s.u) == pytest.approx(m.crab_max)
    assert "side" in m.axes and "side" not in drive_models.make("crane", "Crane, five axles (road)").axes
    assert all("side" not in drive_models.make(k, p).axes for k, p in ALL if k != "crane")
    # crabbing AND steering: no wheel past its end
    for _ in range(1500):
        s = m.step(s, Controls(go=0.5, side=1.0, steer=1.0), 0.01)
        for _n, a, y in m.chassis.stations():
            assert abs(m.chassis.angle(a.x, y, s.own["bend"], s.own["crab"])) <= a.steer + 1e-9
    assert s.own["bend"] > 0.01


def test_a_tracked_machine_turns_about_its_inner_track_and_on_the_spot():
    m = drive_models.make("tracked")
    s = m.start(0, 0, 0)
    for _ in range(1500):
        s = m.step(s, Controls(go=1.0, steer=1.0), 0.02)
        assert max(abs(v) for v in (s.own["left"], s.own["right"])) <= m.spec.top + 1e-9
    assert s.u / s.r == pytest.approx(m.gauge / 2, rel=1e-6) and s.own["left"] == pytest.approx(0.0)
    s = m.start(3.0, 4.0, 0.5)
    for _ in range(1500):
        s = m.step(s, Controls(spin=-1.0), 0.02)
    assert (s.x, s.y) == pytest.approx((3.0, 4.0)) and s.r == pytest.approx(-m.spin)
    for _ in range(800):                                          # everything at once: slower, never past the top speed
        s = m.step(s, Controls(go=1.0, steer=0.5, spin=1.0), 0.02)
        assert max(abs(v) for v in (s.own["left"], s.own["right"])) <= m.spec.top + 1e-9


def tour(kind, m):
    """Keys for a drive with everything the kind can do."""
    H = M.hold
    if kind == "tracked":
        n = [e for k in range(6) for e in M.tap("UP", 1.0 + 0.5 * k)]
        return 70.0, n + H("LEFT", 10.0, 20.0) + H("SPACE", 30.0, 34.0) + H("A", 36.0, 48.0) + \
            [e for k in range(5) for e in M.tap("UP", 50.0 + 0.5 * k)] + H("RIGHT", 55.0, 60.0) + H("SPACE", 64.0, 69.0)
    k = H("UP", 0.3, 5.0) + H("LEFT", 3.0, 6.0) + H("UP", 8.0, 12.0) + H("RIGHT", 9.0, 13.0) + H("DOWN", 14.0, 30.0) + \
        H("LEFT", 23.0, 27.0) + H("UP", 31.0, 37.0) + H("RIGHT", 34.0, 38.0) + H("DOWN", 39.0, 45.0)
    return 46.0, k + (H("Q", 10.5, 13.5) + H("E", 33.0, 36.5) if m.crab_max else [])


@pytest.mark.parametrize("kind,preset", ALL)
def test_a_take_is_kept_and_its_smooth_path_stays_on_it(kind, preset):
    m = drive_models.make(kind, preset)
    seconds, keys = tour(kind, m)
    rows = D.play(m, keys, seconds, ticks=M.ticks(seconds))
    drive_, report = F.fit(rows, m)
    t = P.plan(drive_, m, 25.0)
    x, y = np.interp(t.t, rows[:, 0], rows[:, 1]), np.interp(t.t, rows[:, 0], rows[:, 2])
    assert np.hypot(t.x - x, t.y - y).max() < 0.02                # untouched: as driven
    form = replace(drive_, pieces=[replace(p, samples=None) for p in drive_.pieces])
    e = P.plan(form, m, 25.0)
    line = rows[:, 1:3][np.r_[True, np.hypot(*np.diff(rows[:, 1:3], axis=0).T) > 1e-6]]
    a, ab = line[:-1], np.diff(line, axis=0)
    n2 = np.maximum((ab ** 2).sum(1), 1e-18)
    far = 0.0
    for q in np.column_stack([e.x, e.y]):
        f = np.clip(((q - a) * ab).sum(1) / n2, 0.0, 1.0)[:, None]
        far = max(far, math.sqrt(((q - a - f * ab) ** 2).sum(1).min()))
    assert far <= m.tol, far                                      # car 5 cm, truck, crane, tracked 10 cm
    if kind == "tracked":
        both = [np.abs(np.gradient(w, e.t)).max() for w in C.track_ways(m, e)]
        assert max(both) <= m.spec.top * 1.03
    else:
        for trk in (t, e):
            w = C.wheels(m, trk)
            for i, (_n, axle, _y) in enumerate(m.chassis.stations()):
                assert np.abs(w.steer[:, i]).max() <= axle.steer + math.radians(3.0)


def test_the_timer_changes_nothing():
    for kind in C.PRESETS:
        m = drive_models.make(kind)
        seconds, keys = tour(kind, m)
        a = D.play(m, keys, seconds, ticks=M.ticks(seconds, 3))
        b = D.play(m, keys, seconds, ticks=M.ticks(seconds, 4, 90.0))
        assert np.hypot(a[-1, 1] - b[-1, 1], a[-1, 2] - b[-1, 2]) < 1.0, kind         # a key lands on another tick: 0.2 m at 40 km/h each


def test_a_drawn_path_is_driven_by_every_kind_and_levers_stand_where_they_must():
    for k, p in ALL:
        m = drive_models.make(k, p)
        r = max(1.6 / m.kmax if k != "tracked" else 6.0, 3.0)
        a = np.linspace(0.0, math.pi / 2, 7)
        pts = np.vstack([[(-3 * r, 0.0), (-1.5 * r, 0.0)], np.column_stack([r * np.sin(a), r - r * np.cos(a)]), [(r, 2.5 * r), (r, 4 * r)]])
        d = D.Drive(k, p, [D.Piece(points=pts)])
        t = P.plan(d, m, 25.0)
        assert t.u.max() <= 30.0 / 3.6 + 1e-6                     # no speed key: as on a yard
        assert math.hypot(t.x[-1] - r, t.y[-1] - 4 * r) < 0.02 and np.abs(t.off).max() < 0.05, (p, np.abs(t.off).max(), t.notes)
        if k == "tracked":
            mid = len(t) // 4
            s = m.start(0, 0, 0)
            for _ in range(2000):
                s = m.step(s, Controls(go=float(t.go[mid]), steer=float(t.steer[mid]), spin=float(t.spin[mid])), 0.02)
            assert s.u == pytest.approx(t.u[mid], rel=0.02) and s.r == pytest.approx(t.r[mid], abs=0.002)


def test_a_stretch_driven_again_starts_as_it_was():
    for k in ("truck", "crane", "tracked"):
        m = drive_models.make(k)
        d = D.Drive(k, m.name, [D.Piece(points=np.array([(0, 0), (15, 0), (30, 4), (45, 12), (60, 25)], float))])
        t = P.plan(d, m, 25.0)
        state, controls = F.state_at(d, m, 0, 2.5, t)
        keys = ControlsMap(m.axes)
        keys.set(controls)
        i = int(np.argmin(np.hypot(t.x - state.x, t.y - state.y)))
        s = state
        for _ in range(20):
            s = m.step(s, controls, 0.01)
        assert s.u == pytest.approx(t.u[i], abs=0.1 * max(t.u[i], 0.3)) and s.r == pytest.approx(t.r[i], abs=0.02)


def test_a_vehicle_on_its_wheels_drives_as_its_joints_stand():
    """The text of 0847a -> a model; the sums of its joints (RIG-API: line, base, a wheel's direction) give the same angles."""
    def side(x, y, r=0.33):
        return {"wheel": {"parts": ["w"], "at": [x, y, r], "r": r, "w": 0.2}}
    rig = {"format": 1, "name": "Crew van", "max_steer": 0.61, "axles": [
        {"steered": True, "sides": {"L": side(0.0, 0.78), "R": side(0.0, -0.78)}},
        {"steered": False, "sides": {"L": side(-3.2, 0.76), "R": side(-3.2, -0.76)}}]}
    m = C.from_rig(json.loads(json.dumps(rig)), drive_models.make("car", "Van"))
    assert m.name == "Crew van" and m.line == -3.2 and m.chassis.base == pytest.approx(3.2)
    w = C.wheels(m, circle(m, 0.1))
    assert w.names == ["1L", "1R", "2L", "2R"]
    assert w.of("1L")[0][0] == pytest.approx(math.atan2(0.1 * 3.2, 1 - 0.1 * 0.78))
    assert float(m.steer_angle(0.1)) == pytest.approx(math.atan(0.1 * 3.2))
    three = {"axles": [{"steered": True, "sides": {"M": side(0.0, 0.0)}}, {"sides": {"L": side(-1.5, 0.5), "R": side(-1.5, -0.5)}}]}
    m = C.from_rig(three, drive_models.make("forklift"))
    assert m.chassis.stations()[0][0] == "1M" and m.kmax == pytest.approx(math.tan(math.radians(35.0)) / 1.5)
    every = {"axles": [{"steered": True, "sides": {"L": side(x, 1.2), "R": side(x, -1.2)}} for x in (0.0, -1.6, -7.0)]}
    m = C.from_rig(every, drive_models.make("crane"))
    assert m.line == pytest.approx(-8.6 / 3) and m.crab_max > 0
    with pytest.raises(ValueError, match="steers"):
        C.from_rig({"axles": [rig["axles"][1]]}, drive_models.make("car"))
    with pytest.raises(ValueError, match="wheel"):
        C.from_rig({"axles": [{"sides": {}}]}, drive_models.make("car"))


def _side(x, y, r=0.33):
    return {"wheel": {"parts": ["w"], "at": [x, y, r], "r": r, "w": 0.2}}


def test_a_vehicle_with_one_wheel_missing_drives_on_the_wheels_it_has():
    """0865a finding 11: the wheel was named "2M", put in the middle, and w.of("2L") failed."""
    rig = {"axles": [{"steered": True, "sides": {"L": _side(0.0, 0.6), "R": _side(0.0, -0.6)}},
                     {"sides": {"L": _side(-2.5, 0.6)}}]}
    for side, y in (("L", 0.6), ("R", -0.6)):
        rig["axles"][1]["sides"] = {side: _side(-2.5, y)}
        m = C.from_rig(rig, drive_models.make("car"))
        assert [(n, q) for n, _a, q in m.chassis.stations()][2] == (f"2{side}", y)
        w = C.wheels(m, circle(m, 0.1))
        assert w.names == ["1L", "1R", f"2{side}"]
        roll = w.of(f"2{side}")[1][-1] * 0.33                               # metres: inside the bend less than outside
        mid = circle(m, 0.1)
        assert roll == pytest.approx(float(np.sum(mid.u[1:] * np.diff(mid.t))) * (1 - 0.1 * y), rel=0.01)


def test_the_fifth_wheel_of_a_vehicle_from_a_rig_fits_its_wheelbase():
    """0865a, suspicion: the preset's place from the front axle was kept for any wheelbase."""
    like = drive_models.make("truck", "Tractor unit")
    for base in (3.0, 3.7, 5.0):
        rig = {"axles": [{"steered": True, "sides": {"L": _side(0.0, 1.0), "R": _side(0.0, -1.0)}},
                         {"sides": {"L": _side(-base, 0.9), "R": _side(-base, -0.9)}}]}
        assert C.from_rig(rig, like).hitch(True)[0] == pytest.approx(0.6)       # ahead of the rear axle, as the preset's
        rig["coupling"] = {"kind": "FIFTH_WHEEL", "at": [-2.2, 0.0, 1.1]}
        assert C.from_rig(rig, like).spec.fifth == pytest.approx(-2.2)
    assert C.from_rig(rig | {"coupling": {"kind": "TOW_BALL", "at": [-9.0, 0.0, 0.5]}},
                      drive_models.make("car")).spec.fifth is None


def test_wrong_axles_are_refused_in_a_sentence():
    for bad in (lambda: C.Chassis(()), lambda: C.Chassis((C.Axle(0.0, -1.0),)), lambda: C.Chassis((C.Axle(math.nan, 1.0),)),
                lambda: C.Chassis((C.Axle(0.0, 1.5, 1.6),)), lambda: C.Chassis((C.Axle(0.0, 1.5, 0.5, r=0.0),))):
        with pytest.raises(ValueError, match=r"[A-Z].*\."):
            bad()


def test_each_says_what_it_can_in_the_users_units():
    for choice, way, speed in ((units.METRIC_CHOICE, "11.7 m", "km/h"), (units.IMPERIAL_CHOICE, "38′", "mph")):
        with units.using(choice):
            q = dict(C.facts(drive_models.make("car")))
            assert way in q["Turning circle"] and speed in q["Top speed"] and speed in q["Backwards"], q
            assert q["Steering"].startswith("1.3 s") and speed in q["Braking"]
            assert "20°" in dict(C.facts(drive_models.make("crane")))["Crab steering"]
            assert "on the spot, once round in 60 s" == dict(C.facts(drive_models.make("tracked")))["Turning circle"]
    for k, p in ALL:
        assert len(C.facts(drive_models.make(k, p))) >= 3


# =====================================================================================================================
# any drive at all
# =====================================================================================================================

def any_drive(kind, preset, seed):
    """Keys pressed at random, among them standing, creeping, turning on the spot and steering while it stands."""
    m, rng = drive_models.make(kind, preset), np.random.default_rng(seed)
    seconds, keys = float(rng.uniform(10.0, 30.0)), []
    for key in ("UP", "DOWN", "LEFT", "RIGHT", "Q", "E", "A", "D", "SPACE"):
        for _ in range(rng.integers(0, 4)):
            a = rng.uniform(0.0, seconds)
            keys += M.hold(key, a, min(a + rng.exponential(3.0), seconds))
    return m, D.play(m, keys, seconds, ticks=M.ticks(seconds, seed))


# seeds that broke 0846b's first version beside a few others: wheels turned over 20° … 80° from one picture to the next, a crawler that
# ran its tracks at twelve times their speed where it crept
@pytest.mark.parametrize("kind,preset,seeds", [
    ("forklift", "Forklift", (13, 96, 249, 315)), ("car", "Car", (159, 249, 1)), ("crane", "Crane, five axles", (1, 2, 3, 4)),
    ("truck", "Truck, four axles", (1, 2, 3, 4)), ("tracked", "Crawler crane", (77, 442, 628)), ("tracked", "Excavator", (119, 834))])
def test_the_smoothed_form_of_any_drive_can_be_shown(kind, preset, seeds):
    for seed in seeds:
        m, rows = any_drive(kind, preset, seed)
        d, _report = F.fit(rows, m)
        e = P.plan(replace(d, pieces=[replace(p, samples=None) for p in d.pieces]), m, 25.0)
        if kind == "tracked":
            assert max(np.abs(np.diff(w)).max(initial=0.0) for w in C.track_ways(m, e)) * 25.0 < 1.4 * m.spec.top, seed
            continue
        w = C.wheels(m, e)
        assert np.isfinite(w.roll).all() and np.abs(np.diff(w.steer, axis=0)).max(initial=0.0) < math.radians(12.0), seed
        for i, (_n, a, _y) in enumerate(m.chassis.stations()):
            assert np.abs(w.steer[:, i]).max() <= a.steer + 1e-9


def test_a_curve_that_takes_two_points_as_one_does_not_stop_the_smoothing():
    xy = np.column_stack([np.linspace(0.0, 4.0, 60), 0.2 * np.linspace(0.0, 4.0, 60) ** 2])
    K, along = F.path_points(xy, tol=0.02)
    for step in (0.05, 0.011):                                    # laid out otherwise than the smoothing did
        cv = D.Curve(xy[K], step=step)
        s = along(cv, 0.05)
        assert len(s) == 60 and s[0] == 0.0 and abs(s[-1] - cv.length) < 1e-6 and (np.diff(s) >= 0.0).all()


def test_wheels_that_would_jump_are_turned_over_steadily_and_nothing_else_changes():
    t = np.arange(200) / 25.0
    calm = 0.1 * np.sin(t)
    assert C._steadied(calm, t, 0.2) is calm
    jump = np.where(t < 4.0, 0.0, 1.0)
    out = C._steadied(jump, t, 0.5)
    assert np.abs(np.diff(out)).max() <= 0.5 / 25.0 + 1e-12 and out[0] == 0.0 and out[-1] == pytest.approx(1.0)
    assert out[np.argmin(np.abs(t - 4.0))] == pytest.approx(0.5, abs=0.03) and np.abs(out[t < 1.9]).max() < 1e-12


@pytest.mark.parametrize("kind,preset,seed", [("crane", "Crane, three axles (road)", 10507), ("crane", "Crane, eight axles (road)", 11133),
                                              ("crane", "Crane, five axles", 30393)])
def test_a_few_centimetres_to_and_fro_make_no_path_that_turns_straight_back(kind, preset, seed):
    """Too little for a piece of its own: the smoothed path was refused ("turns straight back") or ended pointing the other way."""
    m, rows = any_drive(kind, preset, seed)
    d, _report = F.fit(rows, m)
    e = P.plan(replace(d, pieces=[replace(p, samples=None) for p in d.pieces]), m, 25.0)
    near = min(np.hypot(e.x[-1] - rows[-1, 1], e.y[-1] - rows[-1, 2]), 9.0)
    assert near < 0.15 and abs(e.t[-1] - rows[-1, 0]) < 6.0       # 9 mm in 16 s may go a little quicker
