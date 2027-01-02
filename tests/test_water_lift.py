"""0862f – the tool, a low lip, a deck, and a thin line in the app's river."""

SECS = 3      # until a run has recorded it (task 1022)

import numpy as np
import pytest

from fresing_render.core.water_lift import FAST, Lift, edge
from fresing_render.core.water_out import Film
from test_moving_water import Thing, at, box, flat


def level(q, clip=False):
    return np.zeros(q.shape[:-1])


def test_fast_entry_closes_and_the_slow_one_only_makes_rings():
    p = flat(36, 36, .1, 1.2)
    for speed in [FAST-.01, FAST]:
        f = Lift(Film(25))
        f.enter(1, np.array([1.8, 1.8, 0.]), .29, speed)
        f.finish()
        assert bool(len(f.crowns)) == (speed >= FAST)
        assert len(f.surfaces(3, level)[0])
        assert not len(f.surfaces(30, level)[0])
        before = p.surface().copy()
        heights = []
        for k in (1, 6, 12):
            q = p.picture()
            f.holes(k, p, q, np.ones_like(q["z"]))
            heights.append(q["z"].min())
        if speed >= FAST:
            assert heights[0] < heights[1] < heights[2] == 0
        else:
            assert heights == [0]*3
        np.testing.assert_array_equal(before, p.surface())


def test_over_the_lip_only_after_flooding():
    th = Thing(*box(1., .8, 0., .6, deck=False))
    dry, small = edge(th, at(0, 0), .32, .05)
    wet, big = edge(th, at(0, 0), .8, .05)
    assert small < big
    assert np.allclose(dry[:, 2], 0)
    assert np.allclose(wet[:, 2], .6)
    m = at(0, 0, lean=.18)
    low, _ = edge(th, m, .9, .05)
    assert low[0] @ m[2, :3] == pytest.approx((th.P[4:] @ m[2, :3]).min(), abs=.03)


def test_sheet_then_strings_then_fewer_beads_and_drying_spots():
    def lift(area, deck):
        film = Film(25)
        f = Lift(film)
        path = np.repeat(at(0, 0, 1.)[None], 125, axis=0)
        f.leave(1, path, np.array([[-.2, 0., 0.], [.2, 0., 0.]]), area)
        f.land(lambda xy, start, k: (np.full(len(k), deck), np.zeros(len(k))))
        f.finish()
        film.finish()
        return film, f
    film, f = lift(2., .45)
    assert len(f.surfaces(1, level)[0]) == 4
    assert len(f.surfaces(7, level)[0]) > 4
    assert not len(f.surfaces(24, level)[0])
    assert len(film.drops(24)[0]) > len(film.drops(65)[0])
    assert len(film.prints(40)[0]) and not len(f.rings)
    assert not len(film.prints(1700)[0])
    assert film.air[-1, 0] > lift(.08, .45)[0].air[-1, 0]
    wet, rings = lift(2., -.5)
    assert len(rings.rings) and not len(wet.road)
    for k in (25, 68, 7):
        a = rings.surfaces(k, level)
        b = lift(2., -.5)[1].surfaces(k, level)
        for x, y in zip(a, b):
            np.testing.assert_array_equal(x, y)


def test_solver_spray_respects_the_same_entry_threshold():
    for speed in [2.4, 3.55]:
        p = flat(40, 40, .1, 1.3, fps=25)
        th = Thing(*box(.6, .6, 0., .9))
        p.start([(th, at(2., 2., .08))])
        for k in range(1, 6):
            p.frame([(th, at(2., 2., .08-speed*k/25))])
        assert bool(len(p.drops.r)) == (speed >= FAST)
