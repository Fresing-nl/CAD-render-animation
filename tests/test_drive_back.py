"""Reversing a trailer to a dock (task 0884b, ``core/drive_back.py``)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import steady
from fresing_render.core import drive as D, drive_back as B, drive_models, drive_plan as P, drive_trailer as T

TRACTOR, TRUCK, CAR = drive_models.make("truck", "Tractor unit"), drive_models.make("truck", "Truck, three axles"), drive_models.make("car", "Car")
SETS = [(TRACTOR, "Semi-trailer"), (TRACTOR, "Semi-trailer, axles led"), (TRACTOR, "Semi-trailer, last axle follows"),
        (TRACTOR, "Long load on a turning bogie"), (TRUCK, "Trailer, axles in the middle"), (CAR, "Car trailer")]


def rear_of(m, q, angle=0.0):
    """Where the trailer's rear is while the truck stands at (0, 0) along +x."""
    return B._rear(B._Rig(m, q), T.Follower(m, q, 0.0, 0.0, 0.0, [angle] if len(T.units(q)) == 1 else None))


def ways(b):
    return [p.reverse for p in b.drive.pieces if p.kind == "drive"]


def played(b, m, q, fps=25.0):
    """What the app will do with it: plan the drive, hang the trailer behind it -> (rear's place, heading, what the plan and trailer say)."""
    t = P.plan(b.drive, m, fps)
    n = T.behind(m, t, q, b.angles, lands=b.lands)
    u, trk = n.units[0], n.tracks[0]
    x, y, h = trk.x[-1], trk.y[-1], trk.heading[-1]
    return (x - u.ends[1] * math.cos(h), y - u.ends[1] * math.sin(h), h), t, n


@pytest.mark.parametrize("m,name", SETS)
@pytest.mark.parametrize("dock", [(-30.0, 4.0, 0.0), (-34.0, -9.0, 0.7)])
def test_it_stands_at_the_dock_when_the_film_plays(m, name, dock):
    q = T.TRAILERS[name]
    x = rear_of(m, q)[0]
    at = (x + dock[0], dock[1], dock[2])
    b = B.back_in(m, q, 0.0, 0.0, 0.0, dock=at)
    if b.ahead:
        assert not b.ok and "start" in b.why and "further back" in b.why
        b = B.back_in(m, q, 0.0, 0.0, 0.0, dock=at, first=b.ahead)
    assert b.ok, b.why
    assert b.miss[0] < B.NEAR and b.miss[1] < B.TURNED and ways(b)[-1]
    for fps in (24.0, 60.0):
        (rx, ry, h), t, n = played(b, m, q, fps)
        assert math.hypot(rx - at[0], ry - at[1]) < 0.12 and abs(D.wrap(h - at[2])) < math.radians(1.5)
        assert not n.folds and not n.notes
        d = np.hypot(np.diff(t.x), np.diff(t.y))                  # the truck stays within its steering
        k = np.abs(np.diff(np.unwrap(t.heading)))[d > 1e-3] / d[d > 1e-3]
        assert k.max() < m.kmax * 1.03


def test_the_same_mirrored_and_anywhere():
    q = T.TRAILERS["Semi-trailer"]
    a = B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, dock=(-42.0, 7.0, 0.3))
    b = B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, dock=(-42.0, -7.0, -0.3))
    c, s = math.cos(2.0), math.sin(2.0)
    e = B.back_in(TRACTOR, q, 900.0, -400.0, 2.0, dock=(900.0 - 42.0 * c - 7.0 * s, -400.0 - 42.0 * s + 7.0 * c, 2.3))
    assert a.ok and b.ok and e.ok
    assert np.allclose(b.rear[:2], (a.rear[0], -a.rear[1]), atol=1e-6)
    assert (a.rear[0] * c - a.rear[1] * s + 900.0, a.rear[0] * s + a.rear[1] * c - 400.0) == pytest.approx(e.rear[:2], abs=1e-3)


def test_too_near_says_how_far_to_pull_ahead_and_that_is_true():
    q = T.TRAILERS["Semi-trailer"]
    at = (rear_of(TRACTOR, q)[0] - 6.0, 5.0, 0.0)
    b = B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, dock=at)
    assert not b.ok and b.drive is None and b.ahead in B.AHEAD
    assert b.why.startswith("It cannot be done from here: start ") and "further back" in b.why
    less = B.AHEAD[B.AHEAD.index(b.ahead) - 1]
    assert not B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, dock=at, first=less).ok
    then = B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, dock=at, first=b.ahead)
    assert then.ok and ways(then) == [False, True]
    (x, y, _h), _t, n = played(then, TRACTOR, q)
    assert math.hypot(x - at[0], y - at[1]) < 0.12 and not n.notes


def test_a_dock_that_cannot_be_reached_is_said():
    q = T.TRAILERS["Semi-trailer"]
    b = B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, dock=(60.0, 0.0, math.pi))
    assert not b.ok and b.drive is None and b.why.endswith(".")


@pytest.mark.parametrize("m,name", SETS[:2] + SETS[4:])
def test_along_a_drawn_way(m, name):
    q = T.TRAILERS[name]
    x = rear_of(m, q)[0]
    b = B.back_in(m, q, 0.0, 0.0, 0.0, way=[(x, 0.0), (x - 10.0, 0.0), (x - 22.0, 5.0), (x - 28.0, 16.0), (x - 28.0, 30.0)])
    assert b.ok and b.beside < 0.15 and math.hypot(b.rear[0] - (x - 28.0), b.rear[1] - 30.0) < 0.1
    bad = B.back_in(m, q, 0.0, 0.0, 0.0, way=[(x, 0.0), (x - 6.0, 0.0), (x - 8.0, 3.0), (x - 8.0, 20.0)])
    assert not bad.ok and bad.why.endswith(".")


def test_it_starts_with_the_trailer_at_an_angle():
    q = T.TRAILERS["Semi-trailer"]
    x, y = rear_of(TRACTOR, q, 0.35)[:2]
    b = B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, 0.35, dock=(x - 30.0, 3.0, 0.0))
    if b.ahead:
        b = B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, 0.35, dock=(x - 30.0, 3.0, 0.0), first=b.ahead)
    assert b.ok and b.angles[0] == pytest.approx(0.35)
    assert math.hypot(played(b, TRACTOR, q)[0][0] - (x - 30.0), played(b, TRACTOR, q)[0][1] - 3.0) < 0.12


def test_what_is_not_offered_is_said():
    semi, at = T.TRAILERS["Semi-trailer"], (-40.0, 0.0, 0.0)
    with pytest.raises(ValueError, match="two trailers behind each other"):
        B.back_in(TRACTOR, [T.TRAILERS["Short semi-trailer with a fifth wheel"], semi], 0, 0, 0, dock=at)
    with pytest.raises(ValueError, match="turning bar"):
        B.back_in(TRUCK, T.TRAILERS["Trailer on a drawbar"], 0, 0, 0, dock=at)
    with pytest.raises(ValueError, match="on wheels"):
        B.back_in(drive_models.make("tracked"), semi, 0, 0, 0, dock=at)
    for more in ({}, dict(dock=at, way=[(0, 0), (1, 1)]), dict(way=[(0, 0)]), dict(dock=(1.0, math.nan, 0.0)), dict(dock=(1.0, 2.0)),
                 dict(dock=at, angle=3.0)):
        with pytest.raises(ValueError, match=r"^[A-Z].*\.$"):
            B.back_in(TRACTOR, semi, 0.0, 0.0, 0.0, **more)


def test_quick_enough_for_a_click():
    q = T.TRAILERS["Semi-trailer"]
    assert steady.scaled(*steady.best(lambda: B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, dock=(-42.0, 7.0, 0.3)), 3)) < 1.0
    assert steady.scaled(*steady.best(lambda: B.back_in(TRACTOR, q, 0.0, 0.0, 0.0, dock=(60.0, 0.0, math.pi)), 2)) < 4.0
