"""Task 0850b: ``core/water.with_drop`` – a step of the asked height put in a river, its water level above it and dug
level below it. No Blender.

    ~/venv/bin/python -m pytest -q tests/test_water_drop.py
"""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from fresing_render.core import falls as F
from fresing_render.core import terrain as T
from fresing_render.core import water as W


def river(levels=(0.0, -0.4), points=((0.0, 0.0), (80.0, 0.0)), **kw):
    return W.River(points=points, levels=levels, width=5.0, depth=0.8, **kw)


def dropped(r, s, h):
    out = dataclasses.replace(r, **W.with_drop(r, s, h))
    out.check()                                          # never uphill, a level per point
    return out


def level(r, s):
    """The river's own water just before and after ``s``."""
    L = W._arc(r._P())
    return tuple(float(np.interp(q, L, r.water_levels())) for q in (s - 1e-4, s + 1e-4))


def the_falls(r):
    return W.falls(None, r)


@pytest.mark.parametrize("h", [0.3, 1.5, 10.0])
def test_a_gentle_river_gets_a_step_of_that_height(h):
    r = dropped(river(), 40.0, h)
    fs = the_falls(r)
    assert len(fs) == 1 and abs(fs[0].height - h) < 2e-3 and fs[0].length == 0 and abs(fs[0].s - 40.0) < 1e-3
    assert level(r, 40.0)[0] - level(river(), 40.0)[0] < 0.05                 # hardly raised: no dam in a flat field
    assert r.length() == pytest.approx(80.0)                                  # its way stays
    assert F.propose(fs[0]) == ("rapid" if h < F.LOW else "waterfall")


def test_a_slope_becomes_a_pool_a_step_and_the_slope_again():
    r = dropped(river(levels=(0.0, -16.0)), 40.0, 2.0)                        # 1 : 5: all of it "steep"
    step = [f for f in the_falls(r) if f.length < 1.0]
    assert len(step) == 1 and abs(step[0].height - 2.0) < 1e-3
    assert not F.is_slope(step[0].height, step[0].length)                     # so a waterfall can stand there
    assert level(r, 40.0) == pytest.approx((-7.0, -9.0), abs=1e-3)            # half above, half dug
    assert level(r, 20.0)[0] == pytest.approx(-4.0, abs=1e-3) and level(r, 60.0)[0] == pytest.approx(-12.0, abs=1e-3)


def test_it_never_digs_under_the_lake_it_runs_into():
    r = dropped(river(into="lake 1", meets=-0.5), 40.0, 2.0)
    assert the_falls(r)[0].height == pytest.approx(2.0, abs=1e-3)
    assert float(r.water_levels().min()) >= -0.5 - 1e-6


def test_a_second_drop_and_a_corner():
    pts = ((0.0, 0.0), (30.0, 10.0), (80.0, 0.0))
    r = dropped(river(levels=(0.0, -0.2, -0.4), points=pts), 25.0, 1.0)
    r = dropped(r, 60.0, 0.7)
    assert [round(f.height, 3) for f in the_falls(r)] == [1.0, 0.7]
    assert (30.0, 10.0) in r.points
    up = dropped(r, 8.0, 1.5)                                                 # one made above the first: it stays where it was
    assert the_falls(up)[0].height == pytest.approx(1.5, abs=1e-3)


@pytest.mark.parametrize("s, h, words", [(1.0, 1.0, "too near"), (79.5, 1.0, "too near"), (40.0, 0.1, "0.3 to 10"),
                                         (40.0, 11.0, "0.3 to 10"), (40.0, float("nan"), "height")])
def test_refusals_in_words(s, h, words):
    with pytest.raises(W.WaterError, match=words):
        W.with_drop(river(), s, h)


def test_nearest_is_along_and_beside():
    assert W.nearest(river(), 30.0, -3.0) == pytest.approx((30.0, 3.0))


def test_the_ground_follows_and_no_water_stands_on_dry_land():
    t = T.Terrain.new(80.0, 60.0, step=0.5)
    r = W.fit_river(t, ((-36.0, 0.0), (36.0, 0.0)), width=5.0, depth=0.8)
    W.add_body(t, r)
    W.move_body(t, r.id, **W.with_drop(t.stamp(r.id), 36.0, 2.0))
    b = W.sync(t).body(r.id)
    assert len(b.falls) == 1 and b.wet.any()
    assert float(t.height(20.0, 0.0)) < float(t.height(-20.0, 0.0)) - 1.5     # the lower bed is dug
