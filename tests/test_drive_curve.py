"""Task 0839a: the curve through a path's points (``core/drive_curve.py``), as DRIVE-API section 7 settles it."""
import math

import numpy as np
import pytest

import steady as yard
from fresing_render.core import drive_curve as dc
from fresing_render.core.drive_curve import Curve, PathError

PTS = [(0, 0), (50, 10), (90, 60), (20, 120), (-40, 90)]


def test_through_every_point_with_the_numbers_of_the_line():
    c = Curve(PTS)
    at = c.at_to_s(np.arange(5.0))
    assert c.point(at) == pytest.approx(np.array(PTS, float), abs=1e-9)
    assert c.s_to_at(at) == pytest.approx(np.arange(5.0), abs=1e-9)
    s = np.linspace(0, c.length, 6001)
    p = c.point(s)
    d = np.gradient(p, s, axis=0)
    assert np.hypot(*d.T)[2:-2] == pytest.approx(1.0, abs=1e-5)                 # s really is metres
    assert np.unwrap(np.arctan2(d[:, 1], d[:, 0]))[2:-2] == pytest.approx(c.heading(s)[2:-2], abs=1e-4)
    assert np.gradient(c.heading(s), s)[2:-2] == pytest.approx(c.curvature(s)[2:-2], abs=1e-4)


def test_the_bend_never_jumps():
    c = Curve(PTS)
    for q in c.at_to_s(np.arange(1.0, 4.0)):
        a, b = c.curvature(np.array([q - 1e-6, q + 1e-6]))
        assert a == pytest.approx(b, abs=1e-5)
    assert abs(c.curvature(0.0)) < 1e-9 and abs(c.curvature(c.length)) < 1e-9


def test_doubled_points_count_but_do_not_bend_the_line():
    a, b = Curve([(0, 0), (50, 10), (90, 60)]), Curve([(0, 0), (50, 10), (50, 10.0005), (90, 60), (90, 60)])
    assert a.length == pytest.approx(b.length, abs=1e-9)
    assert b.at_to_s(np.array([1.0, 2.0, 3.0, 4.0])) == pytest.approx(a.at_to_s(np.array([1.0, 1.0, 2.0, 2.0])))


@pytest.mark.parametrize("points,words", [([(0, 0), (math.nan, 1)], "Path point 2 is not a number"),
                                          ([(0, 0), (1, math.inf), (2, 2)], "Path point 2"),
                                          ([(0, 0), ("x", 1)], "Path point 2"), ([], "at least two"),
                                          ([(1, 1)], "at least two"), ([(1, 1), (1, 1), (1, 1.0004)], "at least two")])
def test_what_is_no_path_is_refused_in_words(points, words):
    with pytest.raises(PathError, match=words):
        Curve(points)


def test_two_points_are_a_straight_line_and_directions_are_kept():
    c = Curve([(0, 0), (30, 40)])
    assert c.length == pytest.approx(50.0) and c.curvature(20.0) == pytest.approx(0.0, abs=1e-12)
    assert c.point(25.0) == pytest.approx((15.0, 20.0))
    c = Curve([(0, 0), (30, 40), (80, 40)], start_dir=(0, 5), end_dir=(3, -3))
    assert c.heading(0.0) == pytest.approx(math.pi / 2)
    assert math.remainder(c.heading(c.length) + math.pi / 4, 2 * math.pi) == pytest.approx(0.0, abs=1e-9)


def test_a_loop():
    th = np.linspace(0, 2 * np.pi, 13)[:-1]
    c = Curve(np.c_[30 * np.cos(th), 30 * np.sin(th)], closed=True)
    assert c.length == pytest.approx(2 * math.pi * 30, rel=2e-4)
    assert c.curvature(np.array([0.0, 40.0, c.length])) == pytest.approx(1 / 30, rel=0.03)
    assert c.heading(c.length) - c.heading(0.0) == pytest.approx(2 * math.pi, abs=1e-6)
    assert c.point(c.length + 7.0) == pytest.approx(c.point(7.0))
    with pytest.raises(PathError, match="three"):
        Curve([(0, 0), (1, 0)], closed=True)


def test_a_long_straight_into_a_tight_corner_stays_straight():
    c = Curve([(0, 0), (500, 0), (520, 10), (525, 30)])
    assert len(c.helpers) == 3
    s = np.linspace(0, 450, 500)
    assert np.abs(c.point(s)[:, 1]).max() < 1.0
    assert c.at_to_s(1.0) == pytest.approx(500.0, abs=0.5)                       # helpers are never counted


def test_the_tight_places():
    c = Curve([(0, 0), (100, 0), (100, 100)])
    s = np.linspace(0, c.length, 20001)
    k = np.abs(c.curvature(s))
    tight = c.too_tight(60.0)
    assert len(tight) == 1
    assert tight[0].radius == pytest.approx(1 / k.max(), rel=1e-3)
    assert tight[0].s0 == pytest.approx(s[k > 1 / 60][0], abs=0.3)
    assert tight[0].s1 == pytest.approx(s[k > 1 / 60][-1], abs=0.3)
    assert not c.too_tight(1.0)


def test_there_and_back_does_not_break():
    c = Curve([(0, 0), (100, 0), (0, 0)])
    s = np.linspace(0, c.length, 999)
    assert all(np.isfinite(q).all() for q in (c.point(s), c.heading(s), c.curvature(s)))
    assert c.too_tight(5.0)


def test_locate():
    c = Curve(PTS)
    for s in (3.0, 70.0, 200.0):
        h, p = c.heading(s), c.point(s)
        got, off = c.locate((p[0] - 2 * math.sin(h), p[1] + 2 * math.cos(h)))
        assert got == pytest.approx(s, abs=1e-3) and abs(off) == pytest.approx(2.0, abs=1e-6)
    with pytest.raises(PathError):
        c.locate((math.nan, 0))


def test_nothing_about_ships_or_wheels():
    names = " ".join(n for n in dir(dc) if not n.startswith("__")).lower()
    assert not any(w in names for w in ("ship", "vessel", "wheel", "car", "sail"))


def test_two_hundred_points_are_quick():
    P = np.cumsum(np.random.default_rng(1).normal(size=(200, 2)) * 20 + 5, axis=0)
    took, y = yard.best(lambda: Curve(P).point(np.linspace(0, 500, 5000)))
    assert yard.scaled(took, y) < 0.25                                             # 0.03 s on the web machine


# ---- what the independent tester found (22 Dec 2026) --------------------------------------------------------------------

@pytest.mark.parametrize("points", [[(0, 0), (1000, 0), (700, 0)], [(0, 0), (30, 40), (3, 4)],
                                    [(0, 0), (50000, 0.001), (0, 0)]])
def test_a_line_back_over_itself_is_tight(points):
    """The turn back lies between two rows of the table, without a bend on either side of it."""
    tight = Curve(points).too_tight(8.0)
    assert len(tight) == 1 and tight[0].radius < 1e-3


@pytest.mark.parametrize("bad", [None, 5, [5, 6], [(0, 0), (1,)], [(0, 0), (1e9, 0)], [(0, 0), (1e300, 0)]])
def test_nonsense_is_refused_in_words(bad):
    with pytest.raises(PathError):
        Curve(bad)
    with pytest.raises(PathError):
        Curve(PTS, start_dir=(1, None))
