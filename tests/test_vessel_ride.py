"""Task 0839a: the motion of a vessel that sails (``core/vessel_motion.ride``) – still = today's, straight = the closed
form at the encounter frequency, turns, films that begin anywhere, far away on the waves drawn there."""
import math

import numpy as np
import pytest

import steady as yard
from fresing_render.core import sea, sea_types, vessel_motion as vm
from fresing_render.core.vessel_track import KNOT, Point, Ship, Track, sail

L, B = 85.0, 18.0


@pytest.fixture(scope="module")
def rows():
    return list(sea.sines(sea_types.type_spec("NORTH_SEA")))


def straight(t, v, psi=0.4, x0=30.0, y0=-12.0, side=0.0):
    """A track straight on at ``v`` ahead (and ``side`` to port) over the ground."""
    t = np.atleast_1d(np.asarray(t, float))
    c, s = math.cos(psi), math.sin(psi)
    o, n = np.ones(len(t)), np.zeros(len(t))
    x, y = x0 + t * (v * c - side * s), y0 + t * (v * s + side * c)
    return Track(t, x, y, psi * o, v * o, side * o, n, v * o, side * o, x, y, v * t, n, n)


def vel(v, psi):
    return v * math.cos(psi), v * math.sin(psi)


def worst(a, b):
    return max(float(np.abs(getattr(a, k) - b[k]).max()) for k in ("heave", "roll", "pitch"))


# ---- lying still = today --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lam", [0.0, 0.6])
def test_lying_still_is_todays_motion(rows, lam):
    t = 10.0 + np.arange(0, 60, 0.04)
    r = vm.ride(rows, straight(t, 0.0, psi=math.pi, x0=5.0, y0=3.0), vm.response(L, B, lam=lam))
    today, z = vm.spec_motion(rows, L, B, (5.0, 3.0), lam=lam)
    assert worst(r, today.sample(t)) < 1e-9
    assert r.zeta[0] == pytest.approx(z, abs=1e-12)
    # and at any heading: today's motion on the sea turned the other way
    a = 0.7
    turned = [(q[0], q[1] * math.cos(a) + q[2] * math.sin(a), q[2] * math.cos(a) - q[1] * math.sin(a), *q[3:])
              for q in rows]
    r = vm.ride(rows, straight(t, 0.0, psi=math.pi + a, x0=0.0, y0=0.0), vm.response(L, B))
    assert worst(r, vm.spec_motion(turned, L, B)[0].sample(t)) < 1e-9


def test_lying_still_on_calm_and_rough_is_todays_motion():
    t = np.arange(0, 60, 0.04)
    for state in ("CALM", "ROUGH"):
        st = vm.Settings(state=state, length=124.0, beam=28.0, centre=(4.0, 1.0))
        own = vm.waves_from_tuples(sea.of_state(state))
        r = vm.ride(vm.custom_rows(st, own), straight(t, 0.0, psi=math.pi, x0=4.0, y0=1.0), vm.response_custom(st, own))
        assert worst(r, vm.motion(st, own).sample(t)) < 1e-9


def test_todays_motion_did_not_change(rows):
    """``spec_motion`` shares its fixed point with ``steady`` now: the numbers from before (worked out here again)."""
    z = vm.ROLL_DAMPING
    T_roll, T_pitch = vm.natural_periods(L, B)
    m = vm.raw_rows(rows, L, B, (0.0, 0.0), T_roll, z, T_pitch)
    for _ in range(30):
        new = vm.ROLL_DAMPING + vm.ROLL_GROWTH * vm.two_sigma(m.roll) * vm.SPEC_GAINS["roll"]
        if abs(new - z) < 1e-5:
            break
        z = 0.5 * (z + new)
        m = vm.raw_rows(rows, L, B, (0.0, 0.0), T_roll, z, T_pitch)
    got, zeta = vm.spec_motion(rows, L, B)
    assert zeta == z and got.roll.terms == m.roll.scaled(vm.SPEC_GAINS["roll"]).trimmed().terms


# ---- straight on: the closed form --------------------------------------------------------------------------------------

@pytest.mark.parametrize("size,v,psi", [((L, B), 5.0, 0.4), ((L, B), 7.0, 2.6), ((L, B), 6.0, -1.5),
                                        ((9.0, 2.6), 4.0, 1.0), ((180.0, 32.0), 9.0, 3.1)])
def test_straight_on_is_the_closed_form(rows, size, v, psi):
    t = 50.0 + np.arange(0, 120, 0.04)
    resp = vm.response(*size)
    tr = straight(t, v, psi)
    r = vm.ride(rows, tr, resp, before=straight(np.arange(-100, 50, 0.2), v, psi))
    m, z = vm.steady(rows, resp, tr.x[0], tr.y[0], psi, vel(v, psi), t[0], whole=True)
    want = m.sample(t)
    for k, tol in (("heave", 1e-9), ("roll", 5e-3), ("pitch", 5e-3)):
        assert np.abs(getattr(r, k) - want[k]).max() < tol * np.abs(want[k]).max(), k
    assert r.zeta == pytest.approx(z, abs=2e-4)


@pytest.mark.parametrize("v,psi", [(5.0, math.pi), (7.0, 2.4), (3.0, 0.3), (12.0, 0.0), (9.0, -1.0)])
def test_she_meets_a_wave_at_its_encounter_period(v, psi):
    """One wave from +x to … : the period counted from the ride's own zero crossings, within 0.1 %."""
    k = 2 * math.pi / 60.0
    w = math.sqrt(vm.G * k)
    row = [(1.0, 1.0, 0.0, k, 0.3, w)]
    period = 2 * math.pi / abs(w - k * v * math.cos(psi))
    t = np.arange(0.0, 60 * period, 0.05)
    r = vm.ride(row, straight(t, v, psi), vm.response(L, B))
    for ch in (r.heave, r.pitch):
        ch = ch - (ch.max() + ch.min()) / 2
        up = np.flatnonzero((ch[:-1] < 0) & (ch[1:] >= 0))
        at = t[up] - ch[up] * 0.05 / (ch[up + 1] - ch[up])
        assert np.diff(at).mean() == pytest.approx(period, rel=1e-3)


def test_running_along_with_a_wave_stands_still_on_it():
    k = 2 * math.pi / 40.0
    w = math.sqrt(vm.G * k)
    t = np.arange(0, 100, 0.04)
    r = vm.ride([(0.5, 1.0, 0.0, k, 1.0, w)], straight(t, w / k, 0.0), vm.response(L, B))
    assert all(np.ptp(q) < 1e-6 for q in (r.heave, r.roll, r.pitch))
    m, _z = vm.steady([(0.5, 1.0, 0.0, k, 1.0, w)], vm.response(L, B), 30.0, -12.0, 0.0, (w / k, 0.0), 0.0)
    assert m.heave.value(t) == pytest.approx(r.heave, abs=1e-5)


def test_the_current_is_not_counted_twice():
    """A vessel that drifts with the water meets the waves as one lying on water that stands still."""
    spec = sea.Spec(hs=2.0, tp=7.0, current=(0.8, 30.0))
    flow = sea.current_vector(spec)
    assert math.hypot(*flow) == pytest.approx(0.8)
    moving = sea.sines(spec)
    lying = [(*r[:5], r[5] - r[3] * (r[1] * flow[0] + r[2] * flow[1])) for r in moving]
    t = np.arange(0, 60, 0.04)
    x, y = flow[0] * t, flow[1] * t
    o, n = np.ones(len(t)), np.zeros(len(t))
    tr = Track(t, x, y, n, n, n, n, flow[0] * o, flow[1] * o, x, y, n, n, n)
    a = vm.ride(moving, tr, vm.response(L, B))
    want = vm.steady(lying, vm.response(L, B), 0.0, 0.0, 0.0, whole=True)[0].sample(t)
    assert np.abs(a.roll - want["roll"]).max() < 0.02 * np.abs(want["roll"]).max()


# ---- turns, and films that begin anywhere -------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def trip():
    ship = Ship(L, 149.0, 14 * KNOT)
    return sail([Point(0, 0, 6.0), Point(900, 0), Point(1300, 500), Point(900, 1000, 4.0), Point(0, 1000, stop=60.0),
                 Point(-900, 700, 6.0)], ship)


def test_a_film_may_begin_in_the_middle_of_a_turn(rows, trip):
    resp = vm.response(L, B)
    whole = np.arange(0.0, trip.seconds, 0.04)
    _tr, all_ = vm.ride_trip(rows, trip, whole, resp)
    turning = np.flatnonzero(np.abs(trip.track(whole).r) > math.radians(0.3))
    i = int(turning[len(turning) // 2])
    part = slice(i, i + 1500)
    tr, r = vm.ride_trip(rows, trip, whole[part], resp)
    assert abs(tr.r[0]) > math.radians(0.3)
    assert np.degrees(np.abs(r.roll - all_.roll[part]).max()) < 0.01
    assert np.degrees(np.abs(r.pitch - all_.pitch[part]).max()) < 0.001
    assert np.abs(r.heave - all_.heave[part]).max() < 1e-9
    # without her way before it the first minute is off: that is what ``before`` is for
    alone = vm.ride(rows, tr, resp)
    assert np.degrees(np.abs(alone.roll - r.roll).max()) > 0.05


def test_one_frame_and_uneven_times(rows, trip):
    resp = vm.response(L, B)
    t = np.arange(200.0, 260.0, 0.04)
    _tr, film = vm.ride_trip(rows, trip, t, resp)
    _tr, one = vm.ride_trip(rows, trip, [t[700]], resp)
    assert len(one.roll) == 1
    assert one.roll[0] == pytest.approx(film.roll[700], abs=2e-4)
    some = np.sort(np.random.default_rng(1).choice(len(t), 90, replace=False))
    _tr, r = vm.ride_trip(rows, trip, t[some], resp)
    assert np.abs(r.roll - film.roll[some]).max() < math.radians(0.02)
    assert np.abs(r.pitch - film.pitch[some]).max() < math.radians(0.01)
    assert np.abs(r.heave - film.heave[some]).max() < 1e-9
    assert len(vm.ride_trip(rows, trip, [], resp)[1].roll) == 0


def test_no_waves_no_motion(trip):
    for q in ([], [(0.0, 1.0, 0.0, 0.1, 0.0, 1.0)]):
        r = vm.ride_trip(q, trip, np.arange(0, 5, 0.04), vm.response(L, B))[1]
        assert not r.heave.any() and not r.roll.any() and not r.pitch.any()
    assert not vm.ride_trip([(1.0, 1.0, 0.0, 0.1, 0.0, 1.0)], trip, [3.0], vm.response(L, B, strength=0.0))[1].roll.any()


def test_strength_is_a_factor_and_the_frame_rate_does_not_matter(rows, trip):
    t = np.arange(300.0, 340.0, 0.04)
    a = vm.ride_trip(rows, trip, t, vm.response(L, B))[1]
    b = vm.ride_trip(rows, trip, t, vm.response(L, B, strength=0.5))[1]
    assert b.roll == pytest.approx(0.5 * a.roll, abs=1e-12)
    c = vm.ride_trip(rows, trip, np.arange(300.0, 340.0, 1 / 60), vm.response(L, B))[1]
    u = np.interp(t, np.arange(300.0, 340.0, 1 / 60), c.roll)
    assert np.degrees(np.abs(u - a.roll)[:-2].max()) < 0.02


def test_the_sums_agree_with_a_much_finer_one(rows, trip, monkeypatch):
    for size in ((L, B), (9.0, 2.6)):
        t = np.arange(240.0, 300.0, 0.04)
        a = vm.ride_trip(rows, trip, t, vm.response(*size))[1]
        with monkeypatch.context() as m:
            m.setattr(vm, "_GRID", (0.0025,))
            b = vm.ride_trip(rows, trip, t, vm.response(*size))[1]
        for k in ("roll", "pitch"):
            assert np.abs(getattr(a, k) - getattr(b, k)).max() < 3e-3 * np.abs(getattr(b, k)).max(), (size, k)


def test_the_roll_damping_follows_the_heading(rows, trip):
    """The damping is that of the roll on each stretch; it moves over slowly, never in a jump."""
    t = np.arange(0.0, trip.seconds, 0.04)
    r = vm.ride_trip(rows, trip, t, vm.response(L, B))[1]
    assert np.ptp(r.zeta) > 0.003
    assert np.abs(np.diff(r.zeta)).max() < 5e-4
    assert r.zeta.min() >= vm.ROLL_DAMPING


def test_after_a_stop_she_lies_as_a_vessel_that_never_sailed(rows):
    ship = Ship(L, 149.0, 14 * KNOT)
    T = sail([Point(0, 0, 5.0), Point(800, 0)], ship)
    t = T.seconds + 500.0 + np.arange(0, 60, 0.04)
    tr = T.track(t)
    r = vm.ride(rows, tr, vm.response(L, B), before=T.track(np.arange(0.0, t[0], 0.2)))
    m, _z = vm.steady(rows, vm.response(L, B), tr.x[0], tr.y[0], tr.psi[0], whole=True)
    assert np.abs(r.roll - m.roll.value(t)).max() < 0.02 * np.abs(r.roll).max()


# ---- far away -------------------------------------------------------------------------------------------------------------

def test_the_drawn_waves_fade_as_the_sea_does():
    near = 200.0
    rows = [(1.0, 1.0, 0.0, 2 * math.pi / lam, 0.0, 1.0) for lam in (0.8, 10.0, 60.0, 100.0)]
    s = vm.drawn_share(rows, [0.0, 65.0, 80.0, 200.0, 260.0, 320.0, 5000.0], near)
    assert not s[:, 0].any()                                         # drawn by the shader only
    assert s[:, 1] == pytest.approx([1, 0.5, 0, 0, 0, 0, 0])
    assert s[:, 2] == pytest.approx([1, 1, 1, 1, 0.5, 0, 0])
    assert s[:, 3] == pytest.approx([1, 1, 1, 1, 0.5, 0, 0])


def test_far_away_she_rides_only_the_waves_drawn_there(rows):
    t = np.arange(0, 60, 0.04)
    resp = vm.response(L, B)
    tr = straight(t, 5.0)
    here = vm.ride(rows, tr, resp)
    close = vm.ride(rows, tr, resp, eye=np.column_stack([tr.x, tr.y]), near=1e6)
    long_ = [r for r in rows if 2 * math.pi / r[3] >= sea.DRAWN_FROM]
    assert close.roll == pytest.approx(vm.ride(long_, tr, resp).roll, abs=1e-9)
    assert np.abs(close.roll - here.roll).max() < 0.02 * np.abs(here.roll).max()
    far = vm.ride(rows, tr, resp, eye=(-5000.0, 0.0), near=200.0)
    assert np.abs(far.roll).max() < 1e-12 and np.abs(far.heave).max() < 1e-12
    mid = vm.ride(rows, tr, resp, eye=(-150.0, 0.0), near=200.0)
    assert 0.0 < np.abs(mid.heave).max() < np.abs(here.heave).max() * 1.05
    # lying still in the distance too
    assert not vm.ride(rows, straight(t, 0.0), resp, eye=(-5000.0, 0.0), near=200.0).heave.any()


# ---- the rest ----------------------------------------------------------------------------------------------------------------

def test_what_is_not_a_number_is_refused(rows):
    tr = straight([0.0, 1.0], 5.0)
    tr.x[1] = math.nan
    with pytest.raises(ValueError, match="not a number"):
        vm.ride(rows, tr, vm.response(L, B))
    with pytest.raises(ValueError, match="go on in time"):
        vm.ride(rows, straight([1.0, 1.0], 5.0), vm.response(L, B))
    with pytest.raises(ValueError, match="both"):
        vm.ride(rows, straight([0.0], 5.0), vm.response(L, B), near=200.0)


def test_planing():
    assert vm.planing(15.0, 9.0) and not vm.planing(7.0, 85.0)
    assert vm.froude(5.0, 85.0) == pytest.approx(5.0 / math.sqrt(9.81 * 85.0))


def test_a_minute_of_film_is_quick(rows, trip):
    """The 7 minutes before it and 1500 frames on the sea's 64 waves (0.25 s on the web machine)."""
    t = np.arange(240.0, 300.0, 0.04)
    resp = vm.response(L, B)
    took, y = yard.best(lambda: vm.ride_trip(rows, trip, t, resp), 3)
    assert yard.scaled(took, y) < 2.5


# ---- what the independent tester found (22 Dec 2026) --------------------------------------------------------------------

def test_pictures_far_apart_are_those_of_the_film(rows, trip):
    t = np.arange(100.0, 400.0, 0.04)
    resp = vm.response(L, B)
    film = vm.ride_trip(rows, trip, t, resp)[1]
    for step in (25, 250, 1500):
        tr, r = vm.ride_trip(rows, trip, t[::step], resp)
        assert len(tr) == len(r.roll) == len(t[::step])
        assert np.degrees(np.abs(r.roll - film.roll[::step]).max()) < 0.01
    eye = np.column_stack([np.linspace(0, 300, 7), np.zeros(7)])
    assert len(vm.ride_trip(rows, trip, np.linspace(100, 160, 7), resp, eye, 200.0)[1].roll) == 7


def test_far_too_long_or_not_a_number_is_refused(rows, trip):
    with pytest.raises(ValueError, match="6 hours"):
        vm.ride_trip(rows, trip, [0.0, 1e9], vm.response(L, B))
    for kw in (dict(roll_period=0.0), dict(roll_period=1000.0), dict(strength=math.nan), dict(lam=math.inf)):
        with pytest.raises(ValueError):
            vm.response(L, B, **kw)
    with pytest.raises(ValueError):
        vm.response(math.nan, B)
