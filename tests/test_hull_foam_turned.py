"""The foam belt round a hull that lies at an angle (task 0838c, found by review 0865: length and beam were taken along the
world's axes, so a boat turned by 45 degrees got a belt half as wide again)."""

import math

import numpy as np
import pytest

pytest.importorskip("bpy")

import test_sea_faults_0804 as T  # noqa: E402

from fresing_render.blender import surroundings as su  # noqa: E402
from fresing_render.core import sea  # noqa: E402

WIDTH = sea.hull_foam_width(2.0, 10.0)                                    # 10 knots
BARGE = np.array([(-30, -6), (30, -6), (30, 6), (-30, 6)], float)
HULLS = {"rib": (T.RIB, 0.62), "barge": (BARGE, 2.69), "ship": (T.SHIP, 4.07)}


def _turn(p, deg):
    a = math.radians(deg)
    return np.asarray(p) @ np.array(((math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))))


@pytest.mark.parametrize("deg", [0, 15, 30, 45, 60, 90, 135, 180, 270])
@pytest.mark.parametrize("name", list(HULLS))
def test_the_belt_is_as_wide_at_every_angle(name, deg):
    hull, want = HULLS[name]
    assert float(np.median(T._reach(_turn(hull, deg), WIDTH))) == pytest.approx(want, rel=0.02)


@pytest.mark.parametrize("deg", [20, 45, 70])
@pytest.mark.parametrize("name", list(HULLS))
def test_bow_to_stern_runs_along_the_hull(name, deg):
    """``fr_u`` (0 stern … 1 bow, the bow's foam) and the whole strip: the turned hull's = the hull's, turned."""
    hull, _w = HULLS[name]
    v0, _f, d0, u0 = su._hull_foam_arrays(np.asarray(hull, float), WIDTH, 1.0)
    v1, _f, d1, u1 = su._hull_foam_arrays(_turn(hull, deg), WIDTH, 1.0)
    assert len(v0) == len(v1) and np.allclose(d0, d1) and np.allclose(u0, u1, atol=0.03)
    assert np.allclose(_turn(v1[:, :2], -deg), v0[:, :2], atol=0.12)


def test_a_square_pontoon_and_a_round_buoy_have_a_belt_all_round():
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    square = np.array([(-6, -6), (6, -6), (6, 6), (-6, 6)], float)
    for hull in (square, np.column_stack([3 * np.cos(a), 3 * np.sin(a)])):
        w0 = float(np.median(T._reach(hull, WIDTH)))
        for deg in (10, 45, 80):
            assert float(np.median(T._reach(_turn(hull, deg), WIDTH))) == pytest.approx(w0, rel=0.08)
