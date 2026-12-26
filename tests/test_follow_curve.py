"""core/follow_curve.py (task 0857b): the curve a joint follows by, its ready shapes, and the sums the drivers get."""

import math

import numpy as np
import pytest

from fresing_render.core import follow_curve as FC


def points(rng, n, lo=-400.0, hi=400.0, tall=50.0):
    x = np.cumsum(rng.uniform(2.0, (hi - lo) / n, n)) + lo
    return [(float(a), float(b)) for a, b in zip(x, rng.uniform(-tall, tall, n))]


@pytest.mark.parametrize("repeat", (False, True))
def test_through_every_point_and_never_beyond_its_neighbours(repeat):
    rng = np.random.default_rng(1)
    for _ in range(150):
        n = int(rng.integers(2, 9))
        pts = points(rng, n, 0.0, 355.0) if repeat else points(rng, n)
        f = FC.smooth(pts, repeat)
        for x, y in pts:
            assert abs(f(x) - y) < 1e-6
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            ys = f(np.linspace(x0, x1, 40))
            assert ys.min() > min(y0, y1) - 1e-9 and ys.max() < max(y0, y1) + 1e-9
            assert np.all(np.diff(ys) * np.sign(y1 - y0) > -1e-9)                    # it never turns back on the way
        x = np.linspace(-1500.0, 1500.0, 4001)
        far = np.abs(f(x) - FC.exact(pts, x, repeat)).max()
        assert far < 1.6 * max(FC.TOL, FC.TOL_SHARE * np.ptp([p[1] for p in pts]))


def test_beyond_the_ends_it_waits():
    f = FC.smooth([(10.0, 3.0), (20.0, 8.0), (50.0, -2.0)])
    assert f(-1000.0) == pytest.approx(3.0) and f(1000.0) == pytest.approx(-2.0)


def test_a_cam_is_at_the_same_place_every_turn():
    f = FC.smooth(FC.shape("CAM", 20.0, 30.0, 80.0, 60.0), True)
    x = np.linspace(0.0, 360.0, 721)
    for turn in (-10, -1, 1, 2, 800):
        assert np.abs(f(x + 360.0 * turn) - f(x)).max() < 1e-9
    assert f(30.0) == 0.0 and f(110.0) == pytest.approx(20.0) and f(150.0) == pytest.approx(20.0)
    assert f(250.0) == pytest.approx(0.0) and f(-200.0) == f(160.0)


@pytest.mark.parametrize("slots", (3, 4, 6, 8))
@pytest.mark.parametrize("way", (1.0, -1.0))
def test_a_geneva_wheel_is_the_real_wheels_own_motion(slots, way):
    """Pin wheel (radius 1) and slotted wheel, their middles 1 / sin(180° / n) apart: the slot points at the pin."""
    f = FC.smooth(FC.shape("GENEVA", way, 0.0, slots=slots), True)
    half = 90.0 - 180.0 / slots
    d = 1.0 / math.sin(math.pi / slots)
    for a in np.linspace(-half, half, 31):
        r = math.radians(a)
        slot = math.degrees(math.atan2(math.sin(r), d - math.cos(r)))
        assert abs(f(half + a) - way * (180.0 / slots + slot)) < 0.02
    assert f(360.0 * slots) == pytest.approx(way * 360.0)                            # n turns of the pin: one of the wheel
    assert f(2.0 * half + 5.0) == pytest.approx(way * 360.0 / slots) == pytest.approx(f(359.0))


def test_the_other_shapes():
    v = FC.smooth(FC.shape("VALVE", 9.0, 100.0, 55.0), True)
    assert v(99.0) == 0.0 and v(155.0) == pytest.approx(9.0) and v(211.0) == pytest.approx(0.0)
    s = FC.smooth(FC.shape("SINE", 10.0), True)
    x = np.linspace(0.0, 720.0, 999)
    assert np.abs(s(x) - 5.0 * (1.0 - np.cos(np.radians(x)))).max() < 0.01


def test_one_function_behind_another_is_the_same_sum():
    rng = np.random.default_rng(2)
    x = np.linspace(-900.0, 900.0, 3001)
    for _ in range(60):
        f = FC.smooth(points(rng, 4, 0.0, 350.0), True)
        g = FC.smooth(points(rng, 5, -60.0, 60.0), False)
        k = float(rng.choice([-1.0, 1.0]) * rng.uniform(0.2, 3.0))
        assert np.abs(FC.through(f, g)(x) - g(f(x))).max() < 1e-9
        assert np.abs(FC.through(f, FC.held(-10.0, 12.0))(x) - np.clip(f(x), -10.0, 12.0)).max() < 1e-9
        assert np.abs(f.of(k, 7.0)(x) - f(k * x + 7.0)).max() < 1e-9
        both = FC.plus(f, FC.smooth(points(rng, 4, 0.0, 350.0), True))
        assert both is not None and both.repeat


def test_range_over():
    rng = np.random.default_rng(3)
    for _ in range(200):
        rep = bool(rng.integers(2))
        f = FC.smooth(points(rng, 5, 0.0, 355.0), rep)
        if rng.integers(2):
            f = f.sloped(float(rng.uniform(-0.3, 0.3)))
        lo = float(rng.uniform(-1500.0, 1000.0))
        hi = lo + float(rng.uniform(1.0, 2500.0))
        v = f(np.linspace(lo, hi, 60001))
        a, b = f.range_over(lo, hi)
        assert a <= v.min() + 1e-9 and b >= v.max() - 1e-9
        assert a > v.min() - 0.1 and b < v.max() + 0.1


def test_what_is_wrong_is_said_and_the_rest_is_drawn():
    assert "two points" in FC.problems([(0.0, 1.0)])
    assert "Two points at 30°" in FC.problems([(0.0, 0.0), (30.0, 5.0), (30.0, 9.0)])
    assert "more than one turn" in FC.problems([(0.0, 0.0), (200.0, 5.0), (500.0, 9.0)], True)
    assert FC.problems([(0.0, 0.0), (200.0, 5.0), (500.0, 9.0)]) == ""
    for pts in ([], [(5.0, 2.0)], [(0.0, 0.0), (30.0, 5.0), (30.0, 9.0)], [(0.0, 0.0), (200.0, 5.0), (500.0, 9.0)]):
        for rep in (False, True):
            assert np.isfinite(FC.smooth(pts, rep)(np.linspace(-800.0, 800.0, 99))).all()


def test_too_much_at_once_says_so():
    cam = FC.smooth(FC.shape("CAM"), True)
    two = FC.Value({"A": 1.0, "B": 2.0}).through(cam).plus(FC.Value({"B": 0.5}))
    assert len(two.channels()) == 2
    with pytest.raises(FC.TooMuch, match="too much at once"):
        two.through(FC.held(0.0, 1.0))
