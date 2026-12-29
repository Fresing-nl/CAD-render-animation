"""Task 0857e: the numbers of a platform on three or six cylinders (core/platform.py), without Blender."""

import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import make_test_platforms as M  # noqa: E402
from fresing_render.core import platform as P  # noqa: E402


def six(stroke=1.6, back=0.8):
    a, b = np.array(M.NUMBERS["low"]) / 1000, np.array(M.NUMBERS["high"]) / 1000
    mid, R = P.axes(b, a)
    A, B = P.to_frame(a, mid, R), P.to_frame(b, mid, R)
    L = np.linalg.norm(A - B, axis=1)
    return P.legs(A, B, L - back, np.full(6, stroke))


def three():
    a, b = np.array(M.NUMBERS["low3"]) / 1000, np.array(M.NUMBERS["high3"]) / 1000
    mid, R = P.axes(b, a)
    A, B = P.to_frame(a, mid, R), P.to_frame(b, mid, R)
    L = np.linalg.norm(A - B, axis=1)
    return P.legs(A, B, L - 0.3, np.full(3, 0.6))


def test_the_frame_stands_up_and_looks_to_the_front():
    a, b = np.array(M.NUMBERS["low"]) / 1000, np.array(M.NUMBERS["high"]) / 1000
    mid, R = P.axes(b, a)
    assert np.allclose(R, np.eye(3)) and np.allclose(mid, (6.0, 0.0, 4.72))
    _m, R = P.axes(b, a, "-Y")
    assert np.allclose(R[:, 0], (0, -1, 0)) and np.isclose(np.linalg.det(R), 1.0)
    _m, R = P.axes(-b, -a)                                   # hanging under its base: Z goes away from the base
    assert np.allclose(R[:, 2], (0, 0, -1)) and np.isclose(np.linalg.det(R), 1.0)
    turn = np.array(((1, 0, 0), (0, 0, -1), (0, 1, 0)))      # on a wall
    _m, R = P.axes(b @ turn.T, a @ turn.T)
    assert np.isclose(abs(R[:, 2] @ (0, 1, 0)), 1.0) and np.isclose(np.linalg.det(R), 1.0)
    with pytest.raises(ValueError):
        P.axes([(0, 0, 0), (1, 0, 0), (2, 0, 0)], [(0, 0, -1)] * 3)


def test_place_is_the_joints_stacked():
    v = dict(height=0.2, shift_x=0.1, shift_y=-0.05, tilt_x=0.1, tilt_y=-0.2, turn=0.3)
    one = np.eye(4)
    for k in P.KEYS:
        one = one @ P.place({k: v[k]})
    assert np.allclose(one, P.place(v))
    p = P.place({"tilt_y": 0.1}) @ (1, 0, 0, 1)
    assert p[2] < 0                                          # tilt forward: the front goes down
    p = P.place({"tilt_x": 0.1}) @ (0, 1, 0, 1)
    assert p[2] > 0                                          # tilt sideways: the left side goes up


def test_a_slider_stops_at_the_last_good_place():
    for g, keys in ((six(), P.OF[6]), (three(), P.OF[3])):
        for k in keys:
            for want in (-5.0, 5.0):
                v = P.stop(g, {}, k, want)
                assert 0 < abs(v) < 5 and P.worst(g, {k: v}) <= P.TOL + 1e-9
                assert P.worst(g, {k: v + math.copysign(1e-3, want)}) > 0
        lo, hi = P.ranges(g, keys)["height"]
        assert lo < -0.1 and hi > 0.1
        assert P.stop(g, {}, "height", 0.05) == 0.05
        now = {"height": hi}                                 # at the end of its stroke: no tilt that asks for more
        t = P.stop(g, now, "tilt_y", 0.3)
        assert P.worst(g, dict(now, tilt_y=t)) <= P.TOL + 1e-9 and abs(t) < 0.01


def test_out_of_reach_already_it_may_only_get_better():
    g = three()
    now = {"height": 0.5}                                    # 0.2 m past its stroke
    assert P.worst(g, now) > 0.1
    assert P.stop(g, now, "height", 0.8) == pytest.approx(0.5, abs=1e-6)
    assert P.stop(g, now, "height", 0.1) == 0.1


def test_the_sea_counts():
    g = six()
    D = P.place({"height": -0.6})
    assert P.stop(g, {}, "height", 5.0, D) == pytest.approx(P.stop(g, {}, "height", 5.0) + 0.6, abs=1e-6)


def test_what_holds_it():
    assert P.pull(six(), P.OF[6]) > 5 * P.SHAKY and P.pull(three(), P.OF[3]) > 5 * P.SHAKY
    a = np.array([(math.cos(t), math.sin(t), -1.0) for t in np.linspace(0, 2 * math.pi, 7)[:-1]])
    g = P.legs(a, a + (0, 0, 1.0), np.full(6, 0.5), np.ones(6))
    assert P.pull(g, P.OF[6]) < P.SHAKY                      # six upright ones: nothing holds it from shifting


def test_the_words_of_a_film():
    L = np.full((100, 3), 2.0)
    L[35:, 1] = np.linspace(2.5, 2.644, 65)
    L[80:, 2] = 1.0
    rows = P.film(L, np.full(3, 1.5), np.full(3, 0.9), ["Leg 1", "Leg 5", "Leg 6"])
    lines = P.film_lines(rows, 25.0)
    assert len(lines) == 2
    first = next(k for k in range(35, 100) if L[k, 1] > 2.4 + P.TOL)
    assert lines[0].startswith(f"'Leg 5' runs out of stroke at {first / 25:.1f} s: needs ")
    assert "144" in lines[0] and "900" in lines[0] and lines[1].startswith("'Leg 6' is fully in at 3.2 s")
    assert P.count_problem(3) == P.count_problem(6) == "" and "three or on six" in P.count_problem(4)
