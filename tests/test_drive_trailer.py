"""Trailers behind a leader (task 0846b, ``core/drive_trailer.py``)."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

import steady
from fresing_render.core import drive as D, drive_car as C, drive_models, drive_plan as P, drive_trailer as T, units
from fresing_render.core.drive_controls import Controls
from test_drive_car import circle

TRAINS = [("truck", "Tractor unit", ("Semi-trailer",)), ("truck", "Truck, two axles", ("Trailer on a drawbar",)),
          ("truck", "Truck, three axles", ("Trailer, axles in the middle",)), ("car", "Car", ("Car trailer",)),
          ("truck", "Tractor unit", ("Short semi-trailer with a fifth wheel", "Semi-trailer")),
          ("truck", "Tractor unit", ("Semi-trailer", "Trailer on a drawbar")),
          ("truck", "Truck, three axles", ("Trailer on a drawbar", "Trailer on a drawbar"))]


def train(kind, preset, names):
    return drive_models.make(kind, preset), [T.TRAILERS[n] for n in names]


def straight_back(m, seconds=30.0, u=-1.0, fps=25.0):
    return circle(m, 0.0, seconds=seconds, u=u, fps=fps)


def test_against_the_cores_own_towing_and_a_fine_sum():
    """One hitch: the core's ``towed`` gives the same; frames 50 times as close give the same."""
    m, q = train("truck", "Tractor unit", ("Semi-trailer",))
    t = circle(m, 0.09, seconds=20.0, u=2.0, fps=25.0)
    b = T.behind(m, t, q)
    u = b.units[0]
    fine = P.towed(circle(m, 0.09, seconds=20.0, u=2.0, fps=2500.0), m.hitch(True), u.pull)
    old = P.towed(t, m.hitch(True), u.pull)
    assert np.hypot(b.tracks[0].x - fine.x[::100], b.tracks[0].y - fine.y[::100]).max() < 1e-3
    assert np.abs(b.tracks[0].heading - fine.heading[::100]).max() < 1e-4
    assert np.hypot(b.tracks[0].x - old.x, b.tracks[0].y - old.y).max() < 0.01
    # few pictures a second: the same place, for it goes along the arc between them
    slow = T.behind(m, circle(m, 0.09, seconds=20.0, u=2.0, fps=2.0), q)
    assert math.hypot(slow.tracks[0].x[-1] - fine.x[-1], slow.tracks[0].y[-1] - fine.y[-1]) < 0.01


@pytest.mark.parametrize("kind,preset,names", TRAINS)
def test_round_and_round_it_settles_where_the_circle_says(kind, preset, names):
    m, q = train(kind, preset, names)
    for sign in (1.0, -1.0):
        bend = sign * 0.8 / max(T.tightest(m, q), m.limits(0).r_min)
        b = T.behind(m, circle(m, bend, seconds=150.0, u=2.0, fps=10.0), q)
        want = T.standing(m, q, bend)
        assert np.allclose(b.angles[-1], want, atol=2e-3) and (np.array(want) * sign < 0).all()
        assert not b.folds and not b.notes
        # each unit goes round the same middle
        cx, cy = -math.sin(0.3) / bend, math.cos(0.3) / bend
        for k, trk in enumerate(b.tracks):
            r = np.hypot(trk.x[-200:] - cx, trk.y[-200:] - cy)
            assert np.ptp(r) < 0.01


def test_no_wheel_of_a_trailer_slides_and_every_wheel_has_its_way():
    m, q = train("truck", "Truck, two axles", ("Trailer on a drawbar",))
    t = circle(m, 0.1, seconds=20.0)
    b = T.behind(m, t, q)
    assert len(b.units) == 2 and "front axle" in b.units[0].name
    for unit, trk in zip(b.units, b.tracks):
        assert np.abs(trk.v[1:-1]).max() < 5e-3
        w = C.wheels(unit, trk)
        assert not w.steer.any() and w.names == ["1L", "1R"]
        way = np.hypot(np.diff(trk.x), np.diff(trk.y)).sum()
        assert w.way[-1].mean() == pytest.approx(way, rel=2e-3) and w.way[-1, 0] < w.way[-1, 1]      # to the left: the left ones less
    # three axles: the middle one does not slide, the others a little
    m, q = train("truck", "Tractor unit", ("Semi-trailer",))
    b = T.behind(m, circle(m, 0.08, seconds=30.0), q)
    w = C.wheels(b.units[0], b.tracks[0])
    assert len(w.names) == 6 and np.allclose(w.way[-1, 0], w.way[-1, 2], rtol=1e-3)


def test_a_tractor_and_its_semi_trailer_pass_the_turning_circle_of_the_european_rule():
    """96/53/EC, 1.5: inside a ring of 12.50 m outside and 5.30 m inside. The corners are taken from the tracks."""
    m, q = train("truck", "Tractor unit", ("Semi-trailer",))
    R = 10.13                                                     # the leader's circle whose front corner goes round 12.5 m
    t = circle(m, 1 / R, seconds=80.0, u=2.0)
    b = T.behind(m, t, q)
    cx, cy = -math.sin(0.3) * R, math.cos(0.3) * R
    far, near = 0.0, 99.0
    for thing, trk in ((m, t), (b.units[0], b.tracks[0])):
        c, s = np.cos(trk.heading), np.sin(trk.heading)
        for f in np.linspace(0, 1, 40):
            for side in (1, -1):
                (ax, _), (bx, _) = thing.outline()[0], thing.outline()[1]
                x, y = ax + f * (bx - ax), side * thing.width / 2
                r = np.hypot(trk.x + c * x - s * y - cx, trk.y + s * x + c * y - cy)
                far, near = max(far, r[-1]), min(near, r[-1])
    assert 12.3 < far <= 12.5 and near >= 5.30


@pytest.mark.parametrize("kind,preset,names", TRAINS)
def test_straight_back_it_folds_and_says_when(kind, preset, names):
    m, q = train(kind, preset, names)
    n = sum(len(T.units(x)) for x in q)
    b = T.behind(m, straight_back(m, 60.0), q, [math.radians(3.0)] + [0.0] * (n - 1))
    assert b.folds, names
    t, back, k = b.folds[0]
    i = int(round(t * 25))
    assert back == pytest.approx(t, abs=0.05)                     # 1 m/s
    assert abs(b.angles[i, k]) == pytest.approx(b.units[k].fold, abs=1e-6)
    assert (np.abs(b.angles) <= np.array([u.fold for u in b.units]) + 1e-9).all()               # never through what pulls it
    assert "folds too far" in b.notes[0] and f"At {t:.1f} s" in b.notes[0] and "into reversing" in b.notes[0]
    assert ("trailer 1" in b.notes[0] or "trailer 2" in b.notes[0]) == (len(q) == 2)
    for trk in b.tracks:                                          # no jump at the end stop
        assert np.hypot(np.diff(trk.x), np.diff(trk.y)).max() < 0.5


def test_the_notes_speak_the_users_units():
    m, q = train("car", "Car", ("Car trailer",))
    for choice, way in ((units.METRIC_CHOICE, " m into"), (units.IMPERIAL_CHOICE, "″ into")):
        with units.using(choice):
            notes = T.behind(m, straight_back(m, 20.0), q, [0.4]).notes
        assert len(notes) == 2 and way in notes[0] and "into reversing" in notes[1]


def test_dead_straight_it_does_not_fold_and_ahead_it_comes_back_into_line():
    m, q = train("truck", "Tractor unit", ("Semi-trailer",))
    b = T.behind(m, straight_back(m), q)
    assert np.abs(b.angles).max() < 1e-6 and not b.notes
    b = T.behind(m, straight_back(m, 40.0, u=1.5), q, [1.0])
    a = np.abs(b.angles[:, 0])
    assert (np.diff(a) <= 1e-12).all() and a[-1] < 0.01 and not b.notes


def test_beyond_a_certain_angle_steering_cannot_bring_it_back():
    """``lost``: from just inside that angle full lock straightens it while reversing, from just outside it folds."""
    m, q = train("car", "Car", ("Car trailer",))
    f = T.Follower(m, q, 0.0, 0.0, 0.0)
    most = f.back_most
    assert math.radians(45) < most < math.radians(70)
    for share, comes_back in ((0.97, True), (1.03, False)):
        f = T.Follower(m, q, 0.0, 0.0, 0.0, [share * most])
        assert f.lost is not comes_back
        s = m.start(0.0, 0.0, 0.0, -1.0)
        s.own["bend"] = -m.kmax
        for _ in range(3000):
            s = m.step(s, Controls(go=-0.3, steer=-1.0), 0.01)
            f.step(s.x, s.y, s.heading)
            if abs(f.angles[0]) < 0.1 or f.jammed[0]:
                break
        assert f.jammed[0] is not comes_back and (abs(f.angles[0]) < 0.1) is comes_back
    # and a plan says it before it jams
    b = T.behind(m, straight_back(m, 20.0), q, [0.4])
    assert len(b.notes) == 2 and "cannot straighten" in b.notes[1]
    assert float(b.notes[1].split()[1]) < b.folds[0][0]


def test_a_bend_too_tight_ahead_is_said_too():
    m, q = train("truck", "Truck, three axles", ("Trailer, axles in the middle",))
    assert T.tightest(m, q) > 1 / m.kmax
    b = T.behind(m, circle(m, m.kmax, seconds=40.0, u=2.0), q)
    assert len(b.notes) == 1 and "make it wider" in b.notes[0]


def test_step_by_step_while_driving_is_the_same_as_afterwards_and_goes_back():
    m, q = train("truck", "Truck, two axles", ("Trailer on a drawbar",))
    s = m.start(1.0, 2.0, 0.4)
    f = T.Follower(m, q, s.x, s.y, s.heading)
    rows, kept = [s], None
    for i in range(1500):
        s = m.step(s, Controls(go=0.4 if i < 900 else -0.6, steer=math.sin(i / 160)), 0.02)
        rows.append(s)
        f.step(s.x, s.y, s.heading)
        if i == 700:
            kept, then = f.state(), f.places
    z = np.zeros(len(rows))
    t = P.Track(np.arange(len(rows)) / 50, *(np.array([getattr(r, c) for r in rows]) for c in ("x", "y", "heading", "u", "v", "r")),
                *([z] * 13), fps=50.0)
    b = T.behind(m, t, q)
    for k, (x, y, h) in enumerate(f.places):
        assert (b.tracks[k].x[-1], b.tracks[k].y[-1], b.tracks[k].heading[-1]) == pytest.approx((x, y, h), abs=1e-9)
    f.restore(kept)
    assert f.places == [pytest.approx(p) for p in then]
    # the same way with a tick four times as long
    g = T.Follower(m, q, rows[0].x, rows[0].y, rows[0].heading)
    for r in rows[4::4]:
        g.step(r.x, r.y, r.heading)
    assert np.hypot(g.places[1][0] - b.tracks[1].x[-1], g.places[1][1] - b.tracks[1].y[-1]) < 0.02


def test_heading_never_jumps_over_many_turns_and_far_from_the_origin():
    m, q = train("car", "Car", ("Car trailer",))
    t = circle(m, 0.15, seconds=150.0, u=2.0)
    b = T.behind(m, replace(t, x=t.x + 5e5, y=t.y - 5e6), q)
    near = T.behind(m, t, q)
    assert np.abs(np.diff(b.tracks[0].heading)).max() < 0.05 and b.tracks[0].heading[-1] > 40.0
    assert np.abs(b.tracks[0].x - 5e5 - near.tracks[0].x).max() < 1e-5


def test_what_does_not_fit_together_is_refused_in_a_sentence():
    tractor, semi = drive_models.make("truck", "Tractor unit"), T.TRAILERS["Semi-trailer"]
    t = straight_back(tractor, 1.0)
    bar = T.TRAILERS["Trailer on a drawbar"]
    for bad in (lambda: T.behind(drive_models.make("car"), t, semi), lambda: T.behind(drive_models.make("tracked"), t, semi),
                lambda: T.behind(tractor, t, [semi, semi]), lambda: T.behind(tractor, t, []), lambda: T.behind(tractor, t, [bar] * 3),
                lambda: T.behind(tractor, t, ["Semi-trailer"]), lambda: T.behind(tractor, t, semi, [0.1, 0.2]),
                lambda: T.behind(tractor, t, semi, [math.nan]), lambda: replace(semi, kind="sledge"), lambda: replace(semi, axles=()),
                lambda: replace(bar, bar=0.0), lambda: replace(semi, fold=0.0), lambda: replace(semi, axles=(C.Axle(1.0, 2.0),))):
        with pytest.raises(ValueError, match=r"^[A-Z].*\.$"):
            bad()
    none = replace(t, **{c: getattr(t, c)[:0] for c in P.ROW if hasattr(t, c)}, piece=np.zeros(0))
    assert len(T.behind(tractor, none, semi).tracks[0]) == 0
    for u in T.behind(tractor, t, semi).units:
        assert D.number(u.length, "x") > 10


def test_two_trailers_over_a_long_film_are_quick():
    m, q = train("truck", "Tractor unit", ("Short semi-trailer with a fifth wheel", "Semi-trailer"))
    t = circle(m, 0.05, seconds=120.0, u=8.0)
    best = steady.best(lambda: T.behind(m, t, q), 3)
    assert steady.scaled(*best) < 1.0                             # 960 m, 3,000 frames; 0.10 s on the web machine
