"""Trailers that steer (task 0884b, ``core/drive_trailer.py``) and the room a train needs (``core/drive_swept.py``)."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

import drive_trailer_0846b as OLD
import steady
from fresing_render.core import drive as D, drive_car as C, drive_models, drive_plan as P, drive_swept as W, drive_trailer as T
from fresing_render.core.drive_controls import Controls
from test_drive_car import circle

rad = math.radians
STEERS = [n for n, q in T.TRAILERS.items() if q.steers != "stiff"]


def puller(q):
    return drive_models.make("truck", "Tractor unit" if q.kind == "semi" else "Truck, three axles")


def driven(m, seed, seconds=30.0, lo=0.1, lock=0.5, fps=50.0):
    """A track of somebody turning the wheel at random."""
    rng = np.random.default_rng(seed)
    s, rows, c = m.start(3.0, 4.0, 0.5), [], None
    for i in range(int(seconds * 50)):
        rows.append(s)
        if i % 80 == 0:
            c = Controls(go=rng.uniform(lo, 1.0), steer=rng.uniform(-lock, lock))
        s = m.step(s, c, 0.02)
    return track_of(rows[::int(50 / fps)], fps)


def track_of(rows, fps):
    z = np.zeros(len(rows))
    return P.Track(np.arange(len(rows)) / fps, *(np.array([getattr(r, c) for r in rows]) for c in ("x", "y", "heading", "u", "v", "r")),
                   *([z] * 13), fps=fps)


def bend(m, R, turn, u=2.0, fps=20.0, before=30.0, after=40.0, ease=4.0):
    """Straight, round a bend of ``R`` metres, straight; its bend comes and goes over ``ease`` metres."""
    ds = u / fps
    k = np.r_[np.zeros(int(before / ds)), np.linspace(0, 1 / R, int(ease / ds)), np.full(int((turn * R - ease) / ds), 1 / R),
              np.linspace(1 / R, 0, int(ease / ds)), np.zeros(int(after / ds))]
    h = np.r_[0.0, np.cumsum(k * ds)]
    a = 0.5 * (h[1:] + h[:-1])
    n, z = len(h), np.zeros(len(h))
    return P.Track(np.arange(n) / fps, np.r_[0.0, np.cumsum(ds * np.cos(a))], np.r_[0.0, np.cumsum(ds * np.sin(a))], h, z + u, z,
                   np.r_[k, 0.0] * u, *([z] * 13), fps=fps)


def slip(unit, track, w):
    """How far every wheel stands from the way its own middle goes, degrees (frames x wheels), from the places alone."""
    c, s, out = np.cos(track.heading), np.sin(track.heading), []
    for i, (x, y) in enumerate(w.at):
        X, Y = track.x + c * (x - unit.line) - s * y, track.y + s * (x - unit.line) + c * y
        a = np.arctan2(np.gradient(Y), np.gradient(X)) - track.heading - w.steer[:, i]
        out.append(np.abs((a + np.pi / 2) % np.pi - np.pi / 2))
    return np.degrees(np.array(out).T.reshape(len(track), -1))[2:-2]


# =====================================================================================================================
# older drives
# =====================================================================================================================

@pytest.mark.parametrize("preset,names", [("Tractor unit", ("Semi-trailer",)), ("Truck, two axles", ("Trailer on a drawbar",)),
                                          ("Tractor unit", ("Short semi-trailer with a fifth wheel", "Semi-trailer")),
                                          ("Truck, three axles", ("Trailer, axles in the middle",))])
def test_a_trailer_without_steering_goes_as_before_to_the_bit(preset, names):
    m = drive_models.make("truck", preset)
    for seed in range(3):
        t = driven(m, seed, lo=-1.0, lock=1.0)
        a, b = T.behind(m, t, [T.TRAILERS[n] for n in names]), OLD.behind(m, t, [OLD.TRAILERS[n] for n in names])
        assert (a.angles == b.angles).all() and a.folds == b.folds
        for p, q in zip(a.tracks, b.tracks):
            assert all((getattr(p, c) == getattr(q, c)).all() for c in ("x", "y", "heading", "u", "v", "r"))
        for u, p, v, q in zip(a.units, a.tracks, b.units, b.tracks):
            e, f = C.wheels(u, p), C.wheels(v, q)
            assert (e.steer == f.steer).all() and (e.roll == f.roll).all()


# =====================================================================================================================
# steady bends
# =====================================================================================================================

@pytest.mark.parametrize("name", STEERS)
@pytest.mark.parametrize("share", (0.5, 0.9, -0.9))
def test_round_and_round_it_settles_and_every_led_wheel_rolls(name, share):
    """Within 0.5 deg for "led" and "every line"; what settles is what the sum on a circle says."""
    q = T.TRAILERS[name]
    m = puller(q)
    k = share / max(T.tightest(m, q), m.limits(0).r_min)
    b = T.behind(m, circle(m, k, seconds=300.0, u=2.0, fps=10.0), q)
    want = T.standing(m, q, k)
    assert np.allclose(b.angles[-1], want, atol=2e-3) and not b.folds
    assert (np.array(want) * share < 0).all()
    unit, trk = next((u, t) for u, t in zip(b.units, b.tracks) if u.chassis is not None)
    w = C.wheels(unit, trk)
    worst = slip(unit, trk, w)[-50:].max()
    if q.steers in ("led", "lines"):
        assert worst < 0.5
        assert np.abs(w.steer[-1]).max() > rad(8)
    cx, cy = -math.sin(0.3) / k, math.cos(0.3) / k                # all round one middle
    for t in b.tracks:
        assert np.ptp(np.hypot(t.x[-100:] - cx, t.y[-100:] - cy)) < 0.01


def test_steering_takes_a_trailer_round_tighter_and_nearer_its_truck():
    m, stiff = drive_models.make("truck", "Tractor unit"), T.TRAILERS["Semi-trailer"]
    t = circle(m, 1 / 10.0, seconds=60.0, u=2.0)
    inner = []
    for q in (stiff, T.steered(stiff, "self"), T.steered(stiff, "led", share=0.3), T.steered(stiff, "led", share=0.8)):
        b = T.behind(m, t, q)
        x = b.tracks[0].x[-1] + math.sin(0.3) * 10.0, b.tracks[0].y[-1] - math.cos(0.3) * 10.0
        h = b.tracks[0].heading[-1]
        back = -7.70 - b.units[0].line                            # its middle axle
        inner.append(math.hypot(x[0] + back * math.cos(h), x[1] + back * math.sin(h)))
    assert inner == sorted(inner) and inner[-1] - inner[0] > 1.0


def test_the_ratios_are_what_the_axles_do():
    m, q = drive_models.make("truck", "Tractor unit"), T.TRAILERS["Semi-trailer, axles led"]
    f = T.Follower(m, q, 0.0, 0.0, 0.0, [-0.01])
    r = T.ratios(q)
    assert [i for i, _ in r] == [1, 2, 3] and r[-1][1] == pytest.approx(0.5)
    # the fifth wheel ahead of the truck's rear axle: a little more than the bare ratio
    e, L = m.hitch(True)[0], -f.units[0].line
    assert f.stands[0] == [pytest.approx(-s * 0.01 * L / (L - e), rel=1e-3) for _i, s in r]
    assert T.ratios(T.TRAILERS["Semi-trailer"]) == T.ratios(T.TRAILERS["Semi-trailer, last axle follows"]) == []


def test_an_axle_that_follows_is_free_ahead_and_locked_in_reverse_and_fast():
    m, q = drive_models.make("truck", "Tractor unit"), T.TRAILERS["Semi-trailer, last axle follows"]
    bend_ = 1 / 14.0
    ahead = T.behind(m, circle(m, bend_, seconds=60.0), q)
    w = C.wheels(ahead.units[0], ahead.tracks[0])
    assert w.steer[-1, 4] < rad(-8) and slip(ahead.units[0], ahead.tracks[0], w)[-1, 4] < 0.5 and not w.steer[:, :4].any()
    fast = T.behind(m, circle(m, 1 / 60.0, seconds=60.0, u=q.steering.lock_speed + 1.0), q)
    slow = T.behind(m, circle(m, 1 / 60.0, seconds=60.0, u=q.steering.lock_speed - 1.0), q)
    assert not fast.units[0].stands.any() and slow.units[0].stands[-1, 2] < rad(-1)
    # straight, then back: it does not steer; out of a bend it swings back to straight within a metre or two, and that is said
    a = circle(m, bend_, seconds=20.0)
    one = T.behind(m, a, q)
    f = T.Follower(m, q, a.x[-1], a.y[-1], a.heading[-1], one.angles[-1])
    f.restore((a.x[-1], a.y[-1], a.heading[-1], (one.tracks[0].heading[-1],), (False,), ((0.0, 0.0),), (False,),
               (tuple(one.units[0].stands[-1]),)))
    assert f.stands[0][2] < rad(-8)
    for i in range(1, 41):
        f.step(*(getattr(a, c)[-1 - i * 2] for c in ("x", "y", "heading")))
    assert f.stands[0] == [0.0, 0.0, 0.0]
    both = replace(a, **{c: np.r_[getattr(a, c), getattr(a, c)[::-1]] for c in ("x", "y", "heading", "r", "v")},
                   u=np.r_[a.u, -a.u], t=np.arange(2 * len(a)) / a.fps)
    assert any("follows by itself" in n and "straight ahead" in n for n in T.behind(m, both, q).notes)


def test_at_the_end_of_their_steering_the_axles_slide_and_it_is_said():
    m, q = drive_models.make("truck", "Tractor unit"), T.steered(T.TRAILERS["Semi-trailer"], "led", rad(15.0))
    b = T.behind(m, circle(m, 1 / 9.0, seconds=80.0), q)
    w = C.wheels(b.units[0], b.tracks[0])
    assert np.abs(w.steer).max() == pytest.approx(rad(15.0), abs=1e-3) and slip(b.units[0], b.tracks[0], w)[-1].max() > 1.0
    assert len(b.notes) == 1 and "at their end (15°)" in b.notes[0]
    assert np.allclose(b.angles[-1], T.standing(m, q, 1 / 9.0), atol=2e-3)


def test_what_would_help_when_a_bend_is_too_tight():
    m, q = drive_models.make("truck", "Truck, three axles"), T.TRAILERS["Trailer, axles in the middle"]
    b = T.behind(m, circle(m, m.kmax, seconds=40.0, u=2.0), q)
    assert len(b.notes) == 1 and "make it wider (it follows round" in b.notes[0] and "led by the king pin" in b.notes[0]


# =====================================================================================================================
# bogie, modules, by hand, dollies
# =====================================================================================================================

def test_a_turning_bogie_hangs_under_its_load_and_rolls_its_own_way():
    m, q = drive_models.make("truck", "Tractor unit"), T.TRAILERS["Long load on a turning bogie"]
    b = T.behind(m, driven(m, 4, lock=0.4), q)
    load, bogie = b.units
    assert load.chassis is None and bogie.on == "bogie" and C.wheels(load, b.tracks[0]).names == []
    at = -25.965 - load.line
    c, s = np.cos(b.tracks[0].heading), np.sin(b.tracks[0].heading)
    assert np.abs(b.tracks[0].x + c * at - b.tracks[1].x).max() < 1e-9 and np.abs(b.tracks[0].y + s * at - b.tracks[1].y).max() < 1e-9
    assert np.allclose(b.tracks[1].heading - b.tracks[0].heading, b.units[0].stands[:, 0], atol=1e-12)
    assert np.abs(b.tracks[1].v[2:-2]).max() < 0.02               # its middle does not slide
    assert np.abs(b.angles[:, 1]).max() > rad(4) and len(C.wheels(bogie, b.tracks[1]).names) == 8


def test_heavy_modules_on_a_bar_keep_the_bars_length_and_roll():
    m, q = drive_models.make("truck", "Truck, three axles"), T.TRAILERS["Heavy modules on a bar"]
    t = driven(m, 2, lock=0.4)
    b = T.behind(m, t, q)
    assert not b.folds
    hook = t.x + np.cos(t.heading) * m.hitch()[0], t.y + np.sin(t.heading) * m.hitch()[0]
    body = b.tracks[1]
    front = -b.units[1].line
    hinge = body.x + front * np.cos(body.heading), body.y + front * np.sin(body.heading)
    assert np.abs(np.hypot(hook[0] - hinge[0], hook[1] - hinge[1]) - q.bar).max() < 1e-6
    w = C.wheels(b.units[1], body)
    going = np.hypot(body.u, body.v)[2:-2] > 0.3
    assert len(w.names) == 20 and slip(b.units[1], body, w)[going].max() < 0.5


def test_crab_steering_takes_the_trailer_beside_its_truck_still_parallel_to_the_way():
    m, q = drive_models.make("truck", "Truck, three axles"), T.TRAILERS["Heavy modules on a bar"]
    t = circle(m, 0.0, seconds=60.0, u=1.5)
    b = T.behind(m, t, q, hand=T.Hand((0.0, 5.0, 30.0, 35.0), crab=(0.0, rad(10.0), rad(10.0), 0.0)))
    body = b.tracks[1]
    off = -(body.x - t.x) * np.sin(t.heading) + (body.y - t.y) * np.cos(t.heading)
    i = int(20.0 / 1.5 * 50)
    assert off[i] > 0.5 and abs(D.wrap(body.heading[i] - t.heading[i])) < rad(25.0)
    st = b.units[1].stands[i]
    assert np.ptp(st) < rad(25.0) and st.mean() > rad(5.0)
    with pytest.raises(ValueError, match="crabs up to 20"):
        T.behind(m, t, q, hand=T.Hand((0.0,), crab=(rad(30.0),)))


def test_by_hand_the_rear_goes_where_it_is_steered():
    """Straight on, the last axle's wheels to the left: going ahead the rear comes out to the left, the same by way and by time."""
    m, q = drive_models.make("truck", "Tractor unit"), T.TRAILERS["Semi-trailer, axles led"]
    t = circle(m, 0.0, seconds=40.0, u=1.5)
    b = T.behind(m, t, q, hand=[T.Hand((0.0, 3.0, 60.0), (0.0, rad(15.0), rad(15.0)))])
    u, trk = b.units[0], b.tracks[0]
    rear = -(trk.x - u.ends[1] * np.cos(trk.heading) - t.x) * math.sin(0.3) + (trk.y - u.ends[1] * np.sin(trk.heading) - t.y) * math.cos(0.3)
    assert rear[-1] > 1.0 and (np.diff(rear) > -1e-4).all()
    c = T.behind(m, t, q, hand=[T.Hand((0.0, 2.0, 40.0), (0.0, rad(15.0), rad(15.0)), by="time")])
    assert np.abs(b.tracks[0].x - c.tracks[0].x).max() < 0.01
    f = T.Follower(m, q, t.x[0], t.y[0], t.heading[0])            # live, the same
    for i in range(1, len(t)):
        f.step(t.x[i], t.y[i], t.heading[i], 1.5, [min(1.5 * t.t[i] / 3.0, 1.0) * rad(15.0)])
    assert f.places[0] == pytest.approx((trk.x[-1], trk.y[-1], trk.heading[-1]), abs=1e-3)
    for bad in ("Semi-trailer", "Semi-trailer, last axle follows"):
        with pytest.raises(ValueError, match="cannot be steered by hand"):
            T.behind(m, t, T.TRAILERS[bad], hand=[T.Hand((0.0,), (0.1,))])


def test_a_drawbar_trailers_rear_axle_steers_too():
    m = drive_models.make("truck", "Truck, two axles")
    stiff = replace(T.TRAILERS["Trailer on a drawbar"], axles=(C.Axle(-6.0, 1.85, r=0.45),))
    led = T.steered(stiff, "led", rad(30.0))
    k = 1 / 11.0
    a, b = (T.behind(m, circle(m, k, seconds=60.0), q) for q in (stiff, led))
    assert len(b.units) == 2 and "front axle" in b.units[0].name and not C.wheels(b.units[0], b.tracks[0]).steer.any()
    w = C.wheels(b.units[1], b.tracks[1])
    assert w.steer[-1].max() < rad(-5) and slip(b.units[1], b.tracks[1], w)[-1].max() < 0.5
    assert abs(b.angles[-1, 1]) < abs(a.angles[-1, 1])


def test_dollies_between():
    m = drive_models.make("truck", "Tractor unit")
    jeep, semi = T.TRAILERS["Jeep dolly"], T.TRAILERS["Semi-trailer, axles led"]
    long = [T.TRAILERS["Semi-trailer"], T.TRAILERS["Dolly on a stiff bar"], T.TRAILERS["Semi-trailer"]]
    t = circle(m, 1 / 13.0, seconds=80.0)
    for train, n in (([jeep, semi], 2), (long, 3)):
        b = T.behind(m, t, train)
        assert len(b.units) == n and not b.folds and np.allclose(b.angles[-1], T.standing(m, train, 1 / 13.0), atol=3e-3)
    b = T.behind(m, circle(m, 0.0, seconds=40.0, u=-1.0), [jeep, semi], [0.1, 0.0])
    assert b.folds and any("the dolly folds" in n for n in b.notes) and any("the trailer folds" in n for n in b.notes)
    for bad in ([jeep], [semi, jeep], [jeep, T.TRAILERS["Car trailer"]], [jeep, jeep, semi], [semi] * 3):
        with pytest.raises(ValueError, match=r"^[A-Z].*\.$"):
            T.behind(m, t, bad)


# =====================================================================================================================
# live, back, far
# =====================================================================================================================

@pytest.mark.parametrize("name", STEERS)
def test_step_by_step_any_tick_the_same_and_back_again(name):
    q = T.TRAILERS[name]
    m = puller(q)
    t = driven(m, 7, lock=0.35)
    b = T.behind(m, t, q)
    assert not b.folds
    f = T.Follower(m, q, t.x[0], t.y[0], t.heading[0])
    for i in range(5, len(t), 5):
        f.step(t.x[i], t.y[i], t.heading[i], math.hypot(t.x[i] - t.x[i - 5], t.y[i] - t.y[i - 5]) * 10.0)
        if i == 700:
            kept, then = f.state(), (f.places, f.angles, f.stands)
    i = len(t) - 1 - (len(t) - 1) % 5
    for (x, y, h), trk in zip(f.places, b.tracks):
        assert math.hypot(x - trk.x[i], y - trk.y[i]) < 0.01 and abs(h - trk.heading[i]) < 1e-3
    f.restore(kept)
    assert f.places == [pytest.approx(p) for p in then[0]] and f.angles == pytest.approx(then[1])
    # mirrored, and far away
    mirror = replace(t, y=-t.y, heading=-t.heading, r=-t.r, v=-t.v)
    c = T.behind(m, mirror, q)
    assert np.allclose(c.angles, -b.angles, atol=1e-9)
    far = T.behind(m, replace(t, x=t.x + 5e5, y=t.y - 5e6), q)
    assert np.abs(far.angles - b.angles).max() < 1e-5


def test_a_stretch_in_reverse_worked_out_from_its_end():
    """Pushed 45 m, a thousandth of a millimetre decides where a short trailer goes; from its end it goes where it went."""
    m, q = drive_models.make("car", "Car"), T.TRAILERS["Car trailer"]
    there = circle(m, 1 / 9.0, seconds=30.0, u=1.5, fps=25.0)     # ahead out of the dock is the same way as back into it
    out = T.behind(m, there, q, [-0.2])
    back = replace(there, **{c: getattr(there, c)[::-1].copy() for c in ("x", "y", "heading")}, u=-there.u[::-1], r=-there.r[::-1])
    noisy = replace(back, x=np.round(back.x, 5), heading=np.round(back.heading, 5))
    start, end = out.angles[-1].tolist(), out.angles[0].tolist()
    free = T.behind(m, noisy, q, start)
    held = T.behind(m, noisy, q, start, lands=[(30.0, end)])
    assert abs(free.angles[-1, 0] - end[0]) > 0.1
    assert np.abs(held.angles - out.angles[::-1]).max() < 1e-3 and not held.notes
    wrong = T.behind(m, noisy, q, [0.3], lands=[(30.0, end)])     # it does not stand there: said, and worked out as it is
    assert any("does not come to where" in n for n in wrong.notes)


def test_refused_in_a_sentence():
    semi, g = T.TRAILERS["Semi-trailer"], T.TRAILERS["Semi-trailer, axles led"]
    m = drive_models.make("truck", "Tractor unit")
    t = circle(m, 0.05, seconds=2.0)
    b = T.behind(m, t, g)
    bad = [lambda: T.Steering("castor"), lambda: T.Steering("led", share=0.0), lambda: T.Steering("led", crab=0.1),
           lambda: T.Steering("led", share=math.nan), lambda: T.Steering("self", lock_speed=0.0), lambda: T.Steering("bogie", turn=2.0),
           lambda: replace(semi, steering=T.Steering("led")), lambda: replace(semi, steering=T.Steering("self")),
           lambda: replace(g, steering=T.Steering("self")), lambda: replace(semi, steering=T.Steering("bogie", pivot=-3.0)),
           lambda: replace(g, steering=T.Steering("led", line=1.0)), lambda: replace(semi, kind="bar", bar=3.0),
           lambda: replace(semi, dolly=True), lambda: T.behind(m, t, g, hand=[None, None]), lambda: T.behind(m, t, g, hand=[0.1]),
           lambda: T.Hand((0.0, 1.0), (0.1,)), lambda: T.Hand((1.0, 0.0), (0.1, 0.1)), lambda: T.Hand((0.0,), (0.1,), by="mood"),
           lambda: T.behind(m, t, g, lands=[(1.0, [0.0, 0.0])]), lambda: C.wheels(b.units[0], circle(m, 0.05, seconds=1.0)),
           lambda: W.swept(m, circle(m, 0.05, seconds=1.0), b)]
    for i, f in enumerate(bad):
        with pytest.raises(ValueError, match=r"^[A-Z].*\.$"):
            f()
            pytest.fail(f"number {i} was taken")


# =====================================================================================================================
# the room it needs
# =====================================================================================================================

def ring(m, t, b, R):
    """(outermost, innermost) of truck and trailer at the last frame before it leaves a circle round (cx, cy)."""
    far, near = 0.0, 99.0
    cx, cy = -math.sin(0.3) * R, math.cos(0.3) * R
    for thing, trk in ((m, t), *zip(b.units, b.tracks)):
        x, y, h = trk.x[-1], trk.y[-1], trk.heading[-1]
        for a in np.linspace(-thing.ends[1], thing.ends[0], 300):
            for w in (thing.width / 2, -thing.width / 2):
                r = math.hypot(x + a * math.cos(h) - w * math.sin(h) - cx, y + a * math.sin(h) + w * math.cos(h) - cy)
                far, near = max(far, r), min(near, r)
    return far, near


def test_the_turning_circle_of_the_european_rule_stiff_and_steered():
    """96/53/EC, 1.5: a ring of 12.50 m outside, 5.30 m inside. Steered it needs over 1.5 m less, and the strip says the same."""
    m, R = drive_models.make("truck", "Tractor unit"), 10.13
    width = []
    for name in ("Semi-trailer", "Semi-trailer, last axle follows", "Semi-trailer, axles led"):
        t = circle(m, 1 / R, seconds=100.0, u=2.0, fps=20.0)
        b = T.behind(m, t, T.TRAILERS[name])
        far, near = ring(m, t, b, R)
        assert far <= 12.50 and near >= 5.30 and not b.folds
        width.append(far - near)
        s = W.swept(m, t, b)
        assert s.width == pytest.approx(far - near, abs=0.04) and 2.55 < s.wheels < s.width
    assert width[0] > 7.1 and width[0] - width[2] > 1.5 and width[2] < width[1] < width[0]


def steer_axle_along(R, turn, base=3.70, before=40.0, after=30.0, u=2.0, fps=20.0):
    """The track of a truck whose steering axle's middle follows a straight, an arc and a straight, as such trucks are judged."""
    ds = u / fps / 4
    s = np.arange(0.0, before + R * turn + after, ds)
    a, e = np.clip((s - before) / R, 0.0, turn), np.maximum(s - before - R * turn, 0.0)
    fx = np.minimum(s - before, 0.0) + R * np.sin(a) + e * math.cos(turn)
    fy = R * (1.0 - np.cos(a)) + e * math.sin(turn)
    h, rows = 0.0, [(fx[0] - base, 0.0, 0.0)]
    for dx, dy, x, y in zip(np.diff(fx), np.diff(fy), fx[1:], fy[1:]):
        way = math.atan2(dy, dx)
        q = 0.5 * D.wrap(h - way)
        h += D.wrap(way + 2.0 * math.atan2(math.sin(q) * math.exp(-math.hypot(dx, dy) / base), math.cos(q)) - h)
        rows.append((x - base * math.cos(h), y - base * math.sin(h), h))
    x, y, h = np.array(rows[::4]).T
    z = np.zeros(len(x))
    return P.Track(np.arange(len(x)) / fps, x, y, h, np.hypot(np.gradient(x), np.gradient(y)) * fps, z, np.gradient(h) * fps, *([z] * 13), fps=fps)


# (how, swept in a corner of 90 deg, on a full circle, tail swing where the bend begins), m
PUBLISHED = {"fixed": (5.2, 6.3, 0.08), "self-steer": (4.9, 5.9, 0.11), "command steer": (4.6, 5.0, 0.27), "pivotal bogie": (3.8, 3.8, 0.68)}


@pytest.mark.parametrize("how", PUBLISHED)
def test_the_published_swept_paths_of_steered_semi_trailers(how):
    """Jujnovich and Cebon, "Comparative performance of semi-trailer steering systems", 7th Int. Symposium on Heavy Vehicle Weights and
    Dimensions, 2002, figure 4 (the truck: 3.7 m wheelbase, fifth wheel 0.6 m ahead of the rear axle, axles at 6.4 / 7.7 / 9.0 m, 3.0 m
    behind the middle one) and table 2 (the steering axle's middle round 11.25 m radius at 10 km/h):
    https://hvttforum.org/wp-content/uploads/2019/11/Comparative-Performance-Of-Semi-Trailer-Steering-Systems-Jujnovich.pdf
    Its sums have tyres that slip and a castor held to the middle, ours roll; it leaves the nose ahead of the steering axle out."""
    m = C.Wheeled(replace(drive_models.make("truck", "Tractor unit").spec, front=0.0, width=2.50), "truck")
    q = T.Trailer("Tanker", "semi", tuple(C.Axle(-x, 2.04, r=0.52) for x in (6.4, 7.7, 9.0)), 1.40, 1.70, width=2.50)
    q = {"fixed": q, "self-steer": T.steered(q, "self", rad(30.0)), "command steer": T.steered(q, "led", line=-6.4),
         "pivotal bogie": T.steered(q, "bogie", share=1.0)}[how]
    corner, full, tail = PUBLISHED[how]
    for turn, want in ((math.pi / 2, corner), (2.0 * math.pi, full)):
        t = steer_axle_along(11.25, turn)
        b = T.behind(m, t, q)
        s = W.swept(m, t, b)
        if how != "pivotal bogie":                                # its bogie turns freely and lags; ours is led by the king pin at once
            assert s.tails[0][0] == pytest.approx(tail, abs=0.08)
        if how != "pivotal bogie":
            assert s.width == pytest.approx(want, abs=0.25)
        elif turn > 3.0:                                          # its 3.8 m does not count the tail outside the front wheels' path
            i, k = int((40.0 + 11.25 * 5.5) / 2.0 * 20.0), b.tracks[0]
            near = min(math.hypot(k.x[i] + a * math.cos(k.heading[i]) - b.units[0].width / 2 * math.sin(k.heading[i]),
                                  k.y[i] + a * math.sin(k.heading[i]) + b.units[0].width / 2 * math.cos(k.heading[i]) - 11.25)
                       for a in np.linspace(-b.units[0].ends[1], b.units[0].ends[0], 400))
            far = math.hypot(math.sqrt(11.25 ** 2 - 3.70 ** 2) + 1.25, 3.70)
            assert far - near == pytest.approx(want, abs=0.10)


def test_a_steered_trailer_measured_on_the_road():
    """Jujnovich, Roebuck, Odhams and Cebon, "Implementation of active rear steering of a tractor semi-trailer", HVTT10, 2008: a real 40 t truck
    in the 12.5 / 5.3 m ring, measured from the ring's middle while it stood: 5.45 m wide with its three axles led by the king pin ("command
    steer"), 7.23 m with them locked. Given: led, it turns about a line 6.0 m behind the king pin; axles 1.43 m apart; 11.5 m from the
    king pin to its rear; the king pin runs 1.15 m inside the middle of the truck's front. Not given: the truck's own sizes (from that
    1.15 m: 5.0 m from its front to its rear axle), and where the middle axle is (7.87 m, from the locked width: only the led one is a check).
    https://hvttforum.org/wp-content/uploads/2019/11/IMPLEMENTATION-OF-ACTIVE-REAR-STEERING-OF-A-TRACTOR-SEMI-TRAILER-Jujnovich.pdf"""
    m = C.Wheeled(replace(drive_models.make("truck", "Tractor unit").spec, front=1.315, width=2.50), "truck")
    q = T.Trailer("Test trailer", "semi", tuple(C.Axle(-x, 2.04, r=0.52) for x in (6.44, 7.87, 9.30)), 1.40, 2.20, width=2.50)
    R = 10.20                                                     # the rear axle, with the outer front corner on 12.5 m
    front = math.hypot(R, 5.015)
    assert math.hypot(R + 1.25, 5.015) == pytest.approx(12.50, abs=0.01) and front - math.hypot(R, 0.6) == pytest.approx(1.15, abs=0.01)
    got = {}
    for how, p in (("led", T.steered(q, "led", rad(45.0), line=-6.0)), ("locked", q)):
        t = circle(m, 1 / R, seconds=100.0, u=2.0, fps=20.0)
        b = T.behind(m, t, p)
        far, near = ring(m, t, b, R)
        k, back = b.tracks[0], b.units[0].ends[1]
        rear = math.hypot(k.x[-1] - back * math.cos(k.heading[-1]) + math.sin(0.3) * R, k.y[-1] - back * math.sin(k.heading[-1]) - math.cos(0.3) * R)
        got[how] = far - near, front - rear
    assert got["led"][0] == pytest.approx(5.45, abs=0.06) and got["locked"][0] == pytest.approx(7.23, abs=0.03)
    assert got["led"][1] == pytest.approx(1.55, abs=0.15)         # its rear cuts in: 1.60 m in the table, "approximately 1.5 m" in the text


def test_a_straight_drive_needs_its_own_width_and_no_tail_swings():
    m, q = drive_models.make("truck", "Tractor unit"), T.TRAILERS["Semi-trailer, axles led"]
    t = circle(m, 0.0, seconds=30.0)
    s = W.swept(m, t, T.behind(m, t, q))
    assert s.width == pytest.approx(2.55, abs=1e-3) and s.tails == [(0.0, 0.0)] and len(s.notes) == 1 and len(s.legs) == 1
    alone = W.swept(m, t)
    assert alone.width == pytest.approx(2.55, abs=1e-3) and alone.tails == []


def test_the_tail_of_a_steered_trailer_swings_out_where_the_bend_begins():
    """Against the corner itself: the straight before the bend lies along y = 0, half the trailer's width is its edge."""
    m = drive_models.make("truck", "Tractor unit")
    t = bend(m, 10.13, math.pi / 2)
    out = []
    for name in ("Semi-trailer", "Semi-trailer, axles led"):
        b = T.behind(m, t, T.TRAILERS[name])
        s, u, trk = W.swept(m, t, b), b.units[0], b.tracks[0]
        y = trk.y - u.ends[1] * np.sin(trk.heading) - u.width / 2 * np.cos(trk.heading)
        x = trk.x - u.ends[1] * np.cos(trk.heading) + u.width / 2 * np.sin(trk.heading)
        assert s.tails[0][0] == pytest.approx(-(y[x < 30.0].min() + u.width / 2), abs=0.03)
        out.append(s.tails[0][0])
        assert any("tail of the trailer swings" in n for n in s.notes)
    assert out[1] > out[0] + 0.3


def test_the_strip_covers_every_corner_and_its_line_lies_on_the_ground():
    m, q = drive_models.make("truck", "Tractor unit"), T.TRAILERS["Semi-trailer"]
    t = bend(m, 11.0, 1.8)
    b = T.behind(m, t, q)
    leg = W.swept(m, t, b).legs[0]
    left, right = leg.line(leg.left), leg.line(leg.right)
    ok = np.isfinite(leg.left)
    path = np.r_[left[ok], right[ok][::-1]]
    for thing, trk in ((m, t), (b.units[0], b.tracks[0])):
        for a, w in thing.outline():
            X, Y = trk.x + a * np.cos(trk.heading) - w * np.sin(trk.heading), trk.y + a * np.sin(trk.heading) + w * np.cos(trk.heading)
            for x, y in zip(X[::15], Y[::15]):
                e = path - (x, y)
                n = np.roll(e, -1, 0)
                inside = abs(np.arctan2(e[:, 0] * n[:, 1] - e[:, 1] * n[:, 0], (e * n).sum(1)).sum()) > 3.0
                seg = np.roll(path, -1, 0) - path
                f = np.clip(-(e * seg).sum(1) / np.maximum((seg ** 2).sum(1), 1e-12), 0, 1)
                assert inside or np.hypot(*(e + f[:, None] * seg).T).min() < 0.15


def test_long_trains_over_a_long_film_are_quick():
    m = drive_models.make("truck", "Tractor unit")
    q = [T.TRAILERS["Jeep dolly"], T.TRAILERS["Heavy semi-trailer, every line steers"]]
    t = circle(m, 0.04, seconds=120.0, u=8.0, fps=25.0)
    best = steady.best(lambda: W.swept(m, t, T.behind(m, t, q)), 3)
    assert steady.scaled(*best) < 6.0                             # 960 m, 3,000 frames
