"""Task 0839a: a vessel along a line (``core/vessel_track.py``): her place, heading and speeds at any moment."""
import math

import numpy as np
import pytest

import steady as yard
from fresing_render.core.drive_curve import PathError
from fresing_render.core.vessel_track import KNOT, Point, Ship, from_places, sail

SHIP = Ship(length=85.0, turn_radius=149.0, top_speed=14 * KNOT)
SOFT = [Point(0, 0, 5.0), Point(600, 100), Point(1200, 600)]


def film(trip, around=5.0, fps=25):
    return trip.track(np.arange(trip.t0 - around, trip.t0 + trip.seconds + around, 1 / fps))


def agrees(tr, tol=0.02):
    """The speeds are the places' own: over the ground = through the water + the current."""
    c, s = np.cos(tr.psi), np.sin(tr.psi)
    vx, vy = np.gradient(tr.x, tr.t), np.gradient(tr.y, tr.t)
    # (a frame in which she starts or stops has two speeds: left out by the 99.5 % share)
    e = np.hypot(tr.ug * c - tr.vg * s - vx, tr.ug * s + tr.vg * c - vy)[2:-2]
    assert np.quantile(e, 0.995) < tol
    assert np.quantile(np.abs(np.gradient(tr.psi, tr.t) - tr.r)[2:-2], 0.995) < math.radians(0.02)


def use(trip, tr):
    """How much of the fastest turn she can make she uses, while she sails."""
    w = np.hypot(*tr.through_water(trip.ship.ahead))
    return (np.abs(tr.r) / np.maximum(trip.ship.yaw_max(w), 1e-9))[w > 0.05].max()


# ---- the line -------------------------------------------------------------------------------------------------------

def test_from_standstill_to_standstill_along_the_points():
    trip = sail(SOFT, SHIP)
    tr = film(trip)
    agrees(tr)
    assert not trip.notes and not trip.tight and not tr.off.any()
    assert (tr.px[0], tr.py[0]) == pytest.approx((0, 0)) and (tr.px[-1], tr.py[-1]) == pytest.approx((1200, 600))
    assert tr.ug[0] == tr.ug[-1] == 0.0
    assert tr.ug.max() == pytest.approx(5.0, abs=1e-6)
    a = np.gradient(tr.ug, tr.t)
    assert np.abs(a).max() < 1.05 * SHIP.accel
    t0, _t = trip.time_at(1.0)
    q = trip.track(t0)
    assert (q.px[0], q.py[0]) == pytest.approx((600, 100), abs=1e-3)
    assert q.at[0] == pytest.approx(1.0, abs=1e-6)


def test_she_turns_about_her_pivot_and_drifts_a_little():
    trip = sail([Point(0, 0, 5.0), Point(600, 0), Point(1000, 400), Point(1000, 1000)], SHIP, begins="sailing",
                ends="sailing")
    tr = film(trip, 0)
    ahead = SHIP.ahead
    assert ahead == pytest.approx(85.0 / 8)                       # 3/8 from the bow = 1/8 before her middle
    assert np.abs(tr.through_water(ahead)[1]).max() < 1e-9        # the pivot does not slip
    assert tr.place(ahead)[0] == pytest.approx(tr.px)
    i = int(np.argmax(tr.r))
    drift = math.degrees(math.atan2(tr.v[i], tr.u[i]))
    assert drift == pytest.approx(-math.degrees(math.atan(ahead * tr.r[i] / tr.u[i])))
    assert 1.0 < abs(drift) < 6.0
    # turning to port, her stern swings out to starboard: farther from the turn's middle than her pivot's line
    x, y = tr.place(-SHIP.length / 2)
    h = tr.psi[i]
    assert -(x[i] - tr.px[i]) * math.sin(h) + (y[i] - tr.py[i]) * math.cos(h) == pytest.approx(0.0, abs=1e-9)
    j = i - int(5 / 5.0 * 25)
    assert abs(tr.psi[j] - tr.psi[i]) > 0


def test_never_tighter_than_she_can_and_it_says_where():
    trip = sail([Point(0, 0, 5.0), Point(600, 0), Point(600, 500)], SHIP)
    tr = film(trip)
    agrees(tr)
    assert use(trip, tr) < 1.0
    assert len(trip.tight) == 1
    q = trip.tight[0]
    assert q.at0 < 1.0 < q.at1 and q.radius < 149.0 < q.needs < 151.0
    assert q.off == pytest.approx(tr.off.max(), abs=0.05) and 0.5 < q.off < 5.0
    assert trip.notes == [f"At point 2 the line turns tighter (radius {q.radius:.1f} m) than she can "
                          f"({q.needs:.1f} m): she sails up to {q.off:.1f} m beside the line there."]
    assert tr.off[tr.at > 1.9].max() < 0.1                         # back on the line
    # a smaller boat makes it
    assert not sail([Point(0, 0, 5.0), Point(600, 0), Point(600, 500)], Ship(20.0)).tight


@pytest.mark.parametrize("points", [
    [Point(0, 0, 5.0), Point(600, 0, stop=20.0), Point(700, 60, 3.0), Point(600, 120), Point(0, 120, 5.0)],
    [Point(0, 0, 5.0), Point(100, 0), Point(0, 0)],
    [Point(0, 0, 4.0), Point(200, 0), Point(200, 50), Point(100, 50), Point(100, -300), Point(900, -300, 6.0)]])
def test_lines_she_cannot_follow_stay_sailable(points):
    trip = sail(points, SHIP, ends="sailing")
    tr = film(trip)
    agrees(tr)
    assert use(trip, tr) < 1.0 and trip.notes
    assert trip.length < 3 * sum(math.hypot(b.x - a.x, b.y - a.y) for a, b in zip(points, points[1:])) + 6 * 149
    assert np.abs(np.diff(tr.psi)).max() < math.radians(0.2)


def test_random_lines():
    """Whatever is clicked: finite, sailable without a current, in a time that belongs to the way."""
    rng = np.random.default_rng(5)
    for n in range(25):
        k = int(rng.integers(2, 7))
        P = np.cumsum(rng.normal(size=(k, 2)) * rng.choice([30, 150, 600]), 0)
        cur = (0, 0) if n % 3 else tuple(rng.normal(size=2) * 0.4)
        pts = [Point(*p, speed=rng.uniform(2, 7) if i == 0 or rng.random() < 0.4 else None,
                     stop=5.0 if rng.random() < 0.3 else None, astern=rng.random() < 0.3) for i, p in enumerate(P)]
        trip = sail(pts, SHIP, current=cur)
        t = np.arange(0, trip.seconds, 0.2)
        assert len(t) < 5 * (trip.length / 1.0 + 100 * k + 60)
        tr = trip.track(t)
        assert all(np.isfinite(getattr(tr, q)).all() for q in ("x", "y", "psi", "u", "v", "r", "ug", "vg"))
        assert np.abs(np.hypot(np.diff(tr.x), np.diff(tr.y))).max() < 0.2 * 9.0, n
        if cur == (0, 0):
            assert use(trip, tr) < 1.001, n


# ---- speeds and stops -------------------------------------------------------------------------------------------------

def test_the_speed_at_the_points():
    trip = sail([Point(0, 0, 4.0), Point(1000, 0), Point(2000, 0, 6.0), Point(3000, 0, 3.0)], SHIP, begins="sailing",
                ends="sailing")
    for at, v in ((0, 4.0), (1, math.sqrt((16 + 36) / 2)), (2, 6.0), (3, 3.0)):
        assert trip.track(trip.time_at(at)[0]).ug[0] == pytest.approx(v, abs=1e-6)
    tr = film(trip, 20.0)                                            # she comes from and goes on straight ahead
    assert tr.ug[0] == 4.0 and tr.x[0] == pytest.approx(-SHIP.ahead - 80.0)
    assert tr.ug[-1] == pytest.approx(3.0) and tr.px[-1] == pytest.approx(3000 + 3 * (tr.t[-1] - trip.seconds), abs=0.01)


def test_a_stop_with_a_waiting_time():
    trip = sail([Point(0, 0, 5.0), Point(600, 0, stop=30.0), Point(1200, 0)], SHIP, begins="sailing")
    come, go = trip.time_at(1.0)
    assert go - come == pytest.approx(30.0)
    q = trip.track([come - 60, come - 5, come, come + 15, go, go + 5])
    assert q.ug[2:5] == pytest.approx([0, 0, 0], abs=1e-9) and q.px[2:5] == pytest.approx([600] * 3, abs=1e-3)
    assert 0 < q.ug[1] < q.ug[0] <= 5.0 and q.ug[5] > 0
    agrees(film(trip))


def test_speed_she_cannot_reach_is_said():
    trip = sail([Point(0, 0, 3.0), Point(100, 0, 7.0), Point(200, 0)], SHIP)
    assert any("At point 2 she does" in n and "more room" in n for n in trip.notes)
    trip = sail([Point(0, 0, 3.0), Point(4000, 0, 9.0), Point(8000, 0)], SHIP)
    assert any("At point 2 she does" in n and "all she can" in n for n in trip.notes)
    assert film(trip, 0, 5).ug.max() <= 14 * KNOT + 1e-9


def test_astern():
    pts = [Point(0, 0, 4.0), Point(600, 0, astern=True), Point(300, 80, 2.0, astern=False), Point(700, 400, 4.0)]
    trip = sail(pts, SHIP)
    tr = film(trip)
    agrees(tr)
    back = (tr.at > 1.05) & (tr.at < 1.95)
    assert (tr.ug[back] < 0).all() and (tr.ug[(tr.at > 0.1) & (tr.at < 0.9)] > 0).all()
    assert np.abs(np.diff(tr.psi)).max() < math.radians(0.2)         # she never swings round between them
    assert use(trip, tr) < 1.0


# ---- a current -----------------------------------------------------------------------------------------------------------

def test_a_current_from_the_side():
    trip = sail([Point(0, 0, 4.0), Point(3000, 0)], SHIP, current=(0.0, 1.0), begins="sailing", ends="sailing")
    tr = film(trip, 0)
    assert np.abs(tr.py).max() < 1e-6                                 # on her line
    assert tr.psi == pytest.approx(-math.asin(1 / math.hypot(4, 1)), abs=1e-6)
    assert np.hypot(tr.ug, tr.vg) == pytest.approx(4.0)               # as asked, over the ground
    assert tr.u == pytest.approx(math.hypot(4, 1)) and np.abs(tr.v).max() < 1e-9
    agrees(tr)


def test_a_current_ahead_and_astern():
    for flow, water in (((-1.0, 0.0), 5.0), ((1.0, 0.0), 3.0)):
        tr = film(sail([Point(0, 0, 4.0), Point(2000, 0)], SHIP, current=flow, begins="sailing"), 0)
        assert tr.ug[100] == pytest.approx(4.0) and tr.u[100] == pytest.approx(water)
    with pytest.raises(PathError, match="stronger than she sails"):
        sail([Point(0, 0, 4.0), Point(2000, 0)], SHIP, current=(0.0, 9.0))


def test_a_turn_in_a_current_stays_on_the_line_without_a_slip():
    trip = sail([Point(0, 0, 5.0), Point(900, 0), Point(1500, 600), Point(1500, 1500)], SHIP, current=(0.5, -0.4),
                begins="sailing", ends="sailing")
    tr = film(trip, 0)
    agrees(tr)
    assert not trip.tight and np.abs(tr.through_water(SHIP.ahead)[1]).max() < 1e-6
    assert use(trip, tr) < 1.02


def test_a_stop_in_a_current_does_not_swing_her():
    trip = sail([Point(0, 0, 4.0), Point(900, 0, stop=40.0), Point(1800, 0)], SHIP, current=(0.0, 0.8))
    tr = film(trip)
    assert np.ptp(tr.psi) < math.radians(0.01)
    lying = (tr.t > trip.time_at(1.0)[0]) & (tr.t < trip.time_at(1.0)[1])
    assert np.hypot(tr.u, tr.v)[lying] == pytest.approx(0.8)          # the water still runs past her
    assert not np.hypot(tr.ug, tr.vg)[lying].any()


# ---- the rest -----------------------------------------------------------------------------------------------------------

def test_one_time_or_any_times():
    trip = sail(SOFT, SHIP, t0=12.0)
    all_ = trip.track(np.arange(12.0, 200.0, 0.04))
    assert trip.track(100.0).x[0] == pytest.approx(all_.x[2200], abs=1e-6)
    t = [150.0, 20.0, 20.0, 99.9]
    assert trip.track(t).x == pytest.approx([trip.track(q).x[0] for q in t])
    b = trip.before(100.0, 30.0)
    assert len(b) == 150 and b.t[-1] == pytest.approx(99.8) and b.t[0] == pytest.approx(70.0)
    with pytest.raises(PathError):
        trip.track([1.0, math.nan])


def test_a_doubled_point_is_one_point():
    a = sail(SOFT, SHIP)
    b = sail([SOFT[0], SOFT[1], Point(600, 100), SOFT[2]], SHIP)
    assert b.seconds == pytest.approx(a.seconds) and b.time_at(3.0)[0] == pytest.approx(a.time_at(2.0)[0])


@pytest.mark.parametrize("pts,words", [
    ([Point(0, 0), Point(1, 0)], "no speed"), ([Point(0, 0, 5.0)], "two different"),
    ([Point(0, 0, 5.0), Point(math.nan, 0)], "point 2 is not a number"), ([Point(0, 0, 0.0), Point(9, 0)], "point 1"),
    ([Point(0, 0, 5.0), Point(9, 0, math.nan)], "point 2"), ([Point(0, 0, 5.0), Point(9, 0, stop=-1.0)], "stop")])
def test_refused_in_words(pts, words):
    with pytest.raises(PathError, match=words):
        sail(pts, SHIP)


def test_a_recorded_drive():
    trip = sail(SOFT, SHIP, current=(0.3, 0.2))
    tr = film(trip, 0)
    r = from_places(tr.t, tr.x, tr.y, (tr.psi + math.pi) % (2 * math.pi) - math.pi, (0.3, 0.2))
    for k in ("u", "v", "ug", "vg"):
        assert np.abs(getattr(r, k) - getattr(tr, k)).max() < 0.02, k
    one = from_places([0.0], [1.0], [2.0], [0.5])
    assert one.ug[0] == 0.0
    with pytest.raises(PathError):
        from_places([0, 0], [1, 1], [2, 2], [0, 0])


def test_a_long_line_is_quick():
    pts = [Point(x * 200, 150 * math.sin(x), 6.0 if x == 0 else None) for x in range(40)]
    took, y = yard.best(lambda: sail(pts, SHIP).track(np.arange(0, 600, 0.04)))
    assert yard.scaled(took, y) < 2.0


# ---- what the independent tester found (22 Dec 2026) --------------------------------------------------------------------

@pytest.mark.parametrize("leg", [600.0, 1000.0, 1500.0])
def test_after_a_tight_corner_she_sails_on_to_the_last_point(leg):
    a = math.radians(120)
    end = leg * math.cos(a), leg * math.sin(a)
    trip = sail([Point(-1000, 0, 5.0), Point(0, 0), Point(*end)], SHIP)
    assert trip.tight and trip.line()[-1] == pytest.approx(end, abs=0.5)
    assert trip.length > 900 + leg - 60


def test_too_little_room_after_a_corner_is_said():
    trip = sail([Point(-1000, 0, 5.0), Point(0, 0), Point(-75, 130)], SHIP)
    assert any(n.startswith("She ends ") and "beside point 3" in n for n in trip.notes)


@pytest.mark.parametrize("pts,kw", [
    ([Point(0, 0, 5.0), Point(1000, 0), Point(700, 0)], {}), ([Point(0, 0, 5.0), Point(700, 0)], dict(start_dir=(-1, 0))),
    ([Point(300, 0, 4.0, astern=True), Point(0, 0), Point(-600, 0)], {}),
    ([Point(0, 0, 4.0), Point(300, 0, astern=True), Point(800, 0)], {})])
def test_a_line_back_over_itself_does_not_spin_her(pts, kw):
    trip = sail(pts, SHIP, **kw)
    tr = film(trip)
    assert trip.tight and use(trip, tr) < 1.0
    assert np.abs(np.diff(tr.psi)).max() < math.radians(0.2)


@pytest.mark.parametrize("gap", [0.05, 1.0, 5.0])
def test_two_short_stops_side_by_side(gap):
    for stop in (0.0, 3.0):
        trip = sail([Point(0, 0, 4.0), Point(100, 0, stop=stop), Point(100 + gap, 0, stop=stop), Point(300, 0)],
                    Ship(12.0, 15.0, 8.0))
        assert 60 < trip.seconds < 200 + 2 * stop
        assert trip.time_at(2.0)[1] >= trip.time_at(1.0)[0] + 2 * stop - 1e-6


@pytest.mark.parametrize("flow", [(2.55, 2.55), (3.9, 0.0), (0.0, 3.9)])
def test_carried_along_by_a_strong_current_she_stays_near_the_line(flow):
    trip = sail([Point(0, 0, 4.0), Point(800, 0), Point(1400, 600), Point(1400, 1600)], Ship(85.0, 150.0, 7.0), flow)
    assert film(trip, 0, 5).off.max() < 15.0
    assert any("thrusters" in n for n in trip.notes)


def test_every_tight_stretch_says_how_far_off_she_is():
    d = 0.3 * 149.0 * math.sqrt(0.5)
    trip = sail([Point(i * d, (i % 2) * d, 5.0) for i in range(10)], SHIP)
    line = trip.line()
    assert len(trip.tight) > 4
    for q in trip.tight:
        assert q.off >= np.hypot(line[:, 0] - q.x, line[:, 1] - q.y).min() - 8.0
        assert q.off > 5.0
    assert sum("not " in n and " she does " in n for n in trip.notes) == 1       # one sentence, not ten


@pytest.mark.parametrize("pts,ship,flow", [
    ([Point(0, 0, 20.0), Point(3000, 0)], Ship(85.0, top_speed=7.0), (0, 0)),
    ([Point(0, 0, 4.0), Point(3000, 0)], Ship(85.0, top_speed=7.0), (-6.9, 0)),
    ([Point(0, 0, 10.0), Point(100, 0)], Ship(85.0), (0, 0))])
def test_a_speed_she_cannot_reach_at_the_ends_is_said(pts, ship, flow):
    for ends in ("standing", "sailing"):
        notes = sail(pts, ship, flow, begins=ends, ends=ends).notes
        assert ends == "sailing" and pts[1].x == 100 or any("At point 1 she does" in n for n in notes), ends


@pytest.mark.parametrize("flow", [(0.0, 0.0), (0.6, -0.5)])
def test_a_line_that_ends_in_a_turn_runs_out_smoothly(flow):
    trip = sail([Point(0, 0, 5.0), Point(600, 0), Point(600, 150)], SHIP, flow, end_dir=(-1, 1), ends="sailing")
    t = np.arange(trip.seconds - 20, trip.seconds + 80, 0.04)
    tr = trip.track(t)
    agrees(tr, 0.005)
    assert abs(trip.track(trip.seconds).r[0]) > math.radians(0.3)
    assert np.abs(np.diff(tr.r)).max() < math.radians(0.02)
    assert tr.r[-1] == 0.0 and tr.ug[-1] == pytest.approx(5.0, abs=0.7)
    trip = sail([Point(0, 0, 5.0), Point(600, 0)], SHIP, flow, start_dir=(2, 1), begins="sailing")
    tr = trip.track(np.arange(-80, 20, 0.04))
    agrees(tr, 0.005)
    assert np.abs(np.diff(tr.r)).max() < math.radians(0.02)


def test_a_changing_speed_in_a_current_does_not_shake_her():
    """Beside the line the speed asked was read from a place that went on in jerks: her heading shook with it."""
    rng = np.random.default_rng(4)
    ship = Ship(12.0)
    for _ in range(12):
        P = np.cumsum(rng.normal(size=(4, 2)) * 4 * 12, 0)
        trip = sail([Point(*p, rng.uniform(3, 6)) for p in P], ship, tuple(rng.normal(size=2) * 0.8))
        tr = film(trip, 0)
        d = np.diff(tr.r) / ship.yaw_max(3.0)
        back = (d[1:] * d[:-1] < 0) & (np.minimum(np.abs(d[1:]), np.abs(d[:-1])) > 0.02)
        assert back.sum() < 6


def test_the_second_of_two_points_in_one_place():
    trip = sail([Point(0, 0, 5.0), Point(500, 0, stop=20.0), Point(500, 0, astern=True), Point(100, 0)], SHIP)
    assert trip.time_at(2.0) == trip.time_at(1.0)
    assert trip.time_at(2.0)[1] - trip.time_at(2.0)[0] == pytest.approx(20.0)


@pytest.mark.parametrize("call", [
    lambda: sail(None, SHIP), lambda: sail([5], SHIP), lambda: sail([(1,), (2,)], SHIP, cruise=5),
    lambda: sail(SOFT, None), lambda: sail(SOFT, SHIP, current=None), lambda: sail(SOFT, SHIP, current=5.0),
    lambda: sail(SOFT, SHIP, t0=None), lambda: sail(SOFT, SHIP, start_dir=3), lambda: sail(SOFT, SHIP, begins="x"),
    lambda: sail([Point(0, 0, []), Point(9, 0)], SHIP), lambda: sail([Point(0, 0, "a"), Point(9, 0)], SHIP),
    lambda: sail([Point(0, 0, 1e200), Point(9, 0)], SHIP), lambda: sail([Point(0, 0, 5.0), Point(1e12, 0)], SHIP),
    lambda: sail([Point(0, 0, 5.0), Point(9, 0, stop=[])], SHIP), lambda: Ship(None), lambda: Ship(1e8), lambda: Ship("a"),
    lambda: sail(SOFT, SHIP).time_at(math.nan), lambda: sail(SOFT, SHIP).track(["a"]),
    lambda: from_places([0.0, 1.0], [0, 1], [0, 1], [0, 0], (math.nan, 0))])
def test_nonsense_is_refused_with_a_sentence(call):
    with pytest.raises(ValueError) as e:
        call()
    assert str(e.value).endswith(".") and "convert" not in str(e.value)


def test_a_wild_line_of_a_small_boat_is_quick():
    rng = np.random.default_rng(1)
    pts = [Point(i * 5000 / 300, 60 * math.sin(i / 20) + rng.uniform(-2, 2), 5.0) for i in range(300)]
    took, y = yard.best(lambda: sail(pts, Ship(4.0), (1.0, 0.5)), 2)                 # 0.7 s on the web machine (it was 18)
    assert yard.scaled(took, y) < 3.0
