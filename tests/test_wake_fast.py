"""Task 0838d: a fast boat – how she lies, the hollow and the rooster tail behind her, as numbers (``core/wake_fast.py``)."""

from __future__ import annotations

SECS = 3      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

from fresing_render.core import wake as W
from fresing_render.core import wake_fast as F

RIB = F.Boat(length=8.1, beam=1.85, draught=0.45, weight=3.7, lcg=3.5, deadrise=20.0, stern=-4.05)
CREW = F.Boat(length=21.6, beam=5.4, draught=1.25, weight=89.0, lcg=9.4, deadrise=16.0, stern=-10.8)
SHIP = F.Boat(length=100.0, beam=22.0, draught=6.0, weight=9000.0, lcg=50.0, deadrise=0.0, stern=-50.0)
KNOTS = np.arange(0.0, 45.01, 0.1)


def test_a_slow_boat_and_a_ship_are_as_before():
    assert F.TOP == 45.0
    for b, kn in ((RIB, 5.0), (CREW, 8.0), (SHIP, 20.0), (RIB, 0.0), (RIB, -10.0)):
        p = F.running(b, kn)
        assert (p.trim, p.rise, p.planes) == (0.0, 0.0, 0.0) and p.depth == b.draught
        assert F.hollow(b, kn).depth == 0.0 and F.hollow(b, kn).tail == 0.0
        assert F.spray(b, kn) == (0.0, 0.0, 0.0)
    assert not F.is_fast(8.0, CREW.length) and not F.is_fast(20.0, SHIP.length) and F.is_fast(20.0, RIB.length)


def test_the_v_is_wide_for_a_slow_boat_and_narrows_without_a_jump():
    for b in (RIB, CREW):
        a = np.degrees(W.wake_angle(F.froude(np.maximum(KNOTS, 0.01), b.length)))
        assert a[0] == pytest.approx(19.47, abs=0.01) and np.all(np.diff(a) <= 1e-9)
        assert np.abs(np.diff(a)).max() < 0.5                          # 0.1 kn more
        assert a[-1] < 9.0
    assert math.degrees(W.wake_angle(F.froude(30.0, RIB.length))) == pytest.approx(6.6, abs=0.2)


@pytest.mark.parametrize("boat", [RIB, CREW])
def test_nothing_jumps_from_slow_to_45_knots(boat):
    ps = [F.running(boat, k) for k in KNOTS]
    hs = [F.hollow(boat, k) for k in KNOTS]
    for vals, most in (([math.degrees(p.trim) for p in ps], 0.35), ([p.rise for p in ps], 0.03 * boat.draught * 2),
                       ([h.depth for h in hs], 0.06 * boat.draught * 2), ([h.tail for h in hs], 0.05 * boat.draught * 2)):
        assert np.abs(np.diff(vals)).max() < most


@pytest.mark.parametrize("boat,kn", [(RIB, 20.0), (RIB, 30.0), (CREW, 20.0), (CREW, 30.0)])
def test_she_planes_as_such_boats_do(boat, kn):
    p, h = F.running(boat, kn), F.hollow(boat, kn)
    assert 2.0 < math.degrees(p.trim) < 6.5 and p.planes > 0.5
    assert 0.0 < p.rise < boat.draught                                 # up, never out of the water
    keel_at_the_stern = F.rise_at(boat, p, boat.stern) - boat.draught
    assert keel_at_the_stern == pytest.approx(-p.depth, abs=0.02) and p.depth > 0.1       # the transom's keel is in it
    assert F.rise_at(boat, p, -boat.stern) > p.rise                    # the bow is up
    assert 0.3 * p.depth < h.depth <= p.depth and 2.0 * boat.beam < h.long < 7.0 * boat.beam


def test_weight_speed_and_beam_count():
    heavy = F.Boat(**{**F.to_dict(RIB), "weight": 5.5})
    assert F.running(heavy, 30.0).trim > F.running(RIB, 30.0).trim
    assert F.running(heavy, 30.0).depth > F.running(RIB, 30.0).depth
    assert F.hollow(RIB, 40.0).long > F.hollow(RIB, 20.0).long
    aft = F.Boat(**{**F.to_dict(RIB), "lcg": 2.4})
    assert F.running(aft, 25.0).trim > F.running(RIB, 25.0).trim       # weight further aft: bow up more


def test_the_water_is_still_outside_and_has_no_step():
    h = F.hollow(RIB, 30.0)
    before, back, side = F.reach(h)
    x, y = np.meshgrid(np.linspace(-before - 2.0, back + 3.0, 900), np.linspace(-side - 1.0, side + 1.0, 500), indexing="ij")
    z, white, glass = F.shape(x, y, h)
    out = (x < -before) | (x > back) | (np.abs(y) > side)
    assert np.abs(z[out]).max() < 0.01 and white[out].max() < 0.05
    assert z.min() == pytest.approx(-h.depth, abs=0.15 * h.depth) and 0.0 < z.max() < 1.3 * h.tail
    assert white.min() >= 0.0 and white.max() <= 1.0 and glass.min() >= 0.0 and glass.max() <= 1.0
    # no wall steeper than some 75 degrees, no step at the centre line
    dz = np.abs(np.diff(z, axis=1)) / (y[0, 1] - y[0, 0])
    assert dz.max() < 3.7
    # the bare hollow: smooth right behind the transom, white where it has closed
    assert F.shape(0.3, 0.0, h)[2] > 0.9 and F.shape(1.1 * h.long, 0.0, h)[2] < 0.05
    assert F.shape(1.1 * h.long, 0.0, h)[1] > 0.6 > 0.05 > F.shape(0.3, 0.0, h)[1]
    # the same to both sides
    assert np.allclose(z, z[:, ::-1])


def soundings(L=8.0, B=2.0, T=0.5, dead=20.0, legs=False):
    """A V bottom ``L`` long, transom at -L / 2, drawn on a grid like the app's."""
    xs, ys = np.linspace(-1.1 * L / 2, 1.04 * L / 2, 90), np.linspace(-0.65 * B, 0.65 * B, 41)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    d = T - np.abs(Y) * math.tan(math.radians(dead))
    d *= np.clip((L / 2 - X) / (0.35 * L), 0.0, 1.0) ** 0.5
    d = np.where((np.abs(X) <= L / 2) & (np.abs(Y) <= B / 2), np.maximum(d, 0.0), 0.0)
    if legs:                                                            # two outboards behind and under the transom
        d = np.where((X < -L / 2) & (np.abs(np.abs(Y) - 0.35) < 0.12), 0.9, d)
    return xs, ys, d


@pytest.mark.parametrize("legs", [False, True])
def test_the_hull_is_read_from_its_bottom_not_from_its_outboards(legs):
    b = F.from_grid(*soundings(legs=legs), 4.0)
    assert b.length == pytest.approx(8.0, abs=0.35) and b.beam == pytest.approx(2.0, abs=0.12)
    assert b.draught == pytest.approx(0.5, abs=0.03) and b.deadrise == pytest.approx(20.0, abs=1.5)
    assert b.stern == pytest.approx(-4.0, abs=0.2) and abs(b.side) < 0.03
    assert 2.7 < b.lcg < 3.7 and b.hulls == 1


def test_nothing_in_the_water_is_no_boat_and_a_kept_boat_comes_back():
    xs, ys, d = soundings()
    assert F.from_grid(xs, ys, d * 0.0, 4.0) is None
    assert F.from_dict(F.to_dict(RIB)) == RIB
    g = F.guess(4.0, 1.2, 0.5)
    assert g.length == 8.0 and 2.0 < math.degrees(F.running(g, 25.0).trim) < 7.0


def test_the_panel_says_when_she_is_faster_than_such_a_hull_goes():
    slow, fast = " ".join(F.words(CREW, 20.0)), " ".join(F.words(CREW, 45.0))
    assert "Faster than" not in slow and "She planes" in slow
    assert "Faster than a hull like this usually goes" in fast and "all the same" in fast
    assert F.words(SHIP, 8.0) == []
    assert F.usual_top(CREW)[1] == "Crew transfer vessel" and F.usual_top(RIB)[1] == "RIB"


def test_the_kept_speeds_begin_where_the_hollow_does():
    kn = F.speeds(45.0, RIB.length)
    assert kn[0] == 0.0 and np.all(np.diff(kn) > 0.0) and kn[-1] >= 45.0
    assert F.hollow(RIB, kn[1]).depth == pytest.approx(0.0, abs=1e-6)
    # a line between them is as good as the formula (2 cm, 0.1 degree)
    want = [F.hollow(RIB, k).depth for k in KNOTS]
    assert np.abs(np.interp(KNOTS, kn, [F.hollow(RIB, k).depth for k in kn]) - want).max() < 0.02
    trims = np.degrees([F.running(RIB, k).trim for k in KNOTS])
    assert np.abs(np.interp(KNOTS, kn, np.degrees([F.running(RIB, k).trim for k in kn])) - trims).max() < 0.1
