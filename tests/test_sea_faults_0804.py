"""Task 0804: two faults in today's sea, and the bow of a small boat.

* the ship's own fine waves close to her track stood steeper than water can and drew a comb of lines near a low camera;
* the foam belt round a hull follows its length and beam (a 9 m boat had a big ship's belt);
* "Bow: From the hull" on a boat whose outboards make the stern's end as narrow as the bow's."""
import math
from types import SimpleNamespace

import numpy as np
import pytest

from fresing_render.blender import surroundings as su
from fresing_render.core import sea
from fresing_render.core import vessel_work as W

# the waterline of the invented 9 m RIB of study 0597 (tasks/0597/wake/make_boat.py): outboards at -x, the bow at +x
RIB = np.array([(-4.64, -0.49), (-4.22, -0.85), (-3.58, -0.89), (-2.94, -0.90), (0.06, -0.91), (0.70, -0.90),
                (1.35, -0.88), (2.31, -0.80), (2.85, -0.73), (2.95, -0.69), (3.13, -0.56), (3.57, -0.23),
                (3.73, -0.07), (3.69, 0.04), (3.65, 0.15), (3.09, 0.60), (2.97, 0.67), (2.85, 0.73), (2.42, 0.79),
                (1.13, 0.89), (0.49, 0.91), (-0.15, 0.92), (-2.94, 0.90), (-3.58, 0.89), (-4.22, 0.85), (-4.64, 0.49)])
SHIP = np.array([(0.0, -13.5), (95.0, -13.5), (112.0, -7.0), (120.0, 0.0), (112.0, 7.0), (95.0, 13.5), (0.0, 13.5)])
AUTO = SimpleNamespace(weather=SimpleNamespace(bow="AUTO"))


@pytest.mark.parametrize("knots", [2.0, 5.0, 10.0, 15.0, 20.0])
def test_the_ships_waves_are_never_steeper_than_water_can_stand(knots):
    """A wave breaks at a slope of 0.44 (height / length 1/7). Before: 0.8 at 0.7 m long, 10 knots."""
    ta = np.linspace(0.002, 0.999 / math.sqrt(8.0), 2000)
    _tt, td = W.kelvin_roots(ta)
    k = 2 * math.pi / (W.wavelength(knots) / (1.0 + td * td))
    share = W.DIVERGENT * W.smoothstep(W.DIVERGENT_FROM[0], W.DIVERGENT_FROM[1], ta * math.sqrt(8.0))
    slope = k * share * W.amplitude(knots)
    assert slope.max() < 0.44, (knots, slope.max(), ta[slope.argmax()])
    assert share[-1] == pytest.approx(W.DIVERGENT)                # the wedge's feathers at its edge stand as before


def test_a_big_ships_belt_is_as_before_and_a_small_boats_fits_it():
    assert sea.hull_foam_share(120.0, 20.0) == pytest.approx(1.0, abs=0.05)
    assert sea.hull_foam_share(120.0, 27.0) == sea.hull_foam_share(300.0, 50.0) == 1.0
    before = sea.hull_foam_width(2.0, 20.0)
    assert before > 8.0                                                # what the RIB had on each side
    assert 0.8 < sea.hull_foam_share(*np.ptp(RIB, axis=0)) * before < 1.6
    sizes = [(6, 2), (9, 2.5), (24, 6), (60, 14), (120, 20)]
    shares = [sea.hull_foam_share(*s) for s in sizes]
    assert shares == sorted(shares) and len(set(shares)) == len(shares)
    assert sea.hull_foam_share(0.0, 0.0) == 0.0


def _reach(outline, width):
    """The strip's largest and smallest distance outside the hull at the foam's edge (fr_d nearest 1), m."""
    verts, _faces, d, _u = su._hull_foam_arrays(outline, width)
    n = int(np.count_nonzero(d == d[0]))
    rows = verts.reshape(-1, n, 3)
    ring = rows[2]                                                     # (row 0.0: on the waterline)
    return np.linalg.norm(rows[-1] - ring, axis=1) / 1.8


def test_each_hull_in_one_sea_gets_its_own_belt():
    width = sea.hull_foam_width(2.0, 20.0)
    ship, rib = _reach(SHIP, width), _reach(RIB, width)
    assert ship.min() == pytest.approx(0.75 * width, rel=0.02) and ship.max() <= 1.45 * width + 1e-6   # as before 0804
    assert rib.max() < 2.0 and rib.min() > 0.5
    # both in one strip (task 0578): the boat beside the ship keeps its own
    verts, *_ = su._hull_foam_rings([SHIP, RIB + (60.0, 60.0)], width)
    boat = verts[verts[:, 1] > 40.0]
    assert np.ptp(boat[:, 1]) < 1.83 + 2 * 1.8 * 2.0


def test_the_belt_goes_round_a_sterns_corner_in_small_steps():
    """Task 0838b: at a transom's corners the strip's points stood 10 m apart; the waves came through it."""
    width = sea.hull_foam_width(2.0, 10.0)
    apart = {}
    for name, hull in (("ship", SHIP), ("boat", RIB)):
        verts, faces, d, _u = su._hull_foam_arrays(hull, width)
        rows = verts.reshape(-1, int(np.count_nonzero(d == d[0])), 3)
        assert len(verts) == d.size and faces.max() == len(verts) - 1
        belt = rows[np.unique(d).searchsorted(0.95)]                    # (the foam's edge: beyond it is clear)
        apart[name] = np.linalg.norm(np.roll(belt, -1, axis=0) - belt, axis=1).max()
        assert len(verts) == len(su._hull_foam_arrays(hull, 2 * width)[0])      # any speed: the same points
    assert apart["ship"] < 3.0 and apart["boat"] < 1.0, apart
    t = np.linspace(0, 2 * math.pi, 64, endpoint=False)                 # a turbine's round foot: nothing added
    foot = np.column_stack([5.0 * np.cos(t), 5.0 * np.sin(t)])
    n = len(su._resample(foot, 0.25))
    assert np.count_nonzero(su._hull_foam_arrays(foot, width)[2] == 0.0) == n


def test_the_bow_of_a_boat_with_outboards():
    lo, hi = su._end_width(RIB, False), su._end_width(RIB, True)
    assert max(lo, hi) < 1.15 * min(lo, hi)                              # its ends alone say nothing
    assert su.stern_side(AUTO, RIB) == -1                                # the stern at -x: the bow at +x
    assert su.stern_side(AUTO, RIB * [-1, 1]) == 1
    assert su.stern_side(AUTO, (RIB * [-1, 1])[::-1] + 200.0) == 1


def test_hulls_read_right_before_are_read_the_same():
    assert su.stern_side(AUTO, SHIP) == -1 and su.stern_side(AUTO, SHIP * [-1, 1]) == 1
    box = np.array([(-40.0, -8.0), (40.0, -8.0), (40.0, 8.0), (-40.0, 8.0)])
    t = np.linspace(0, 2 * math.pi, 64, endpoint=False)
    double_ended = np.column_stack([20.0 * np.cos(t), 4.0 * np.sin(t)])
    for alike in (box, double_ended, double_ended * [-1, 1], double_ended + 0.004 * np.sin(5 * t)[:, None]):
        assert su.stern_side(AUTO, alike) == 1                         # alike at both ends: the old side
