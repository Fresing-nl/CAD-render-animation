"""Which way a copy moves and what counts as the same shape (task 0835c) – plain geometry, no Blender."""

import math

import numpy as np
import pytest

from fresing_render.core import same_way as SW

O = (0.0, 0.0, 0.0)
X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


def turn(axis, deg, at=O, move=O):
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    T = np.eye(4)
    T[:3, :3] = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
    T[:3, 3] = np.asarray(at) - T[:3, :3] @ np.asarray(at) + np.asarray(move)
    return T


def test_the_jaws_of_a_chuck_all_go_in():
    """The leader's axis is carried onto itself: every quarter turn keeps the ratio, the chuck's back does not."""
    jaw = ((0.2, 0.0, 0.1), (-1.0, 0.0, 0.0))
    for k in range(1, 4):
        assert SW.way(turn(Z, 90.0 * k), "ROTATE", (O, Z), (O, Z), "SLIDE", jaw, ratio=0.01) == (1, 1.0)
    # turned upside down on the same axis: the scroll turns the other way seen from there
    assert SW.way(turn(X, 180.0), "ROTATE", (O, Z), (O, Z), "SLIDE", jaw, ratio=0.01) == (-1, 1.0)


def test_a_roller_under_over_and_turned_round_a_line():
    """Under a cable along X, radius 0.1, its axis +Y 0.12 below it (touches it at the top)."""
    axis, roll = ((0.0, 0.0, -0.12), Y), ((0.0, 0.0, -0.12), 0.1, 0.22)

    def sign(T):
        return SW.way(T, "SLIDE", (O, X), (O, X), "ROTATE", axis, roll, 10.0, rope=0.02)[0]
    assert sign(turn(Z, 0.0, move=(1.0, 0.0, 0.0))) == 1
    assert sign(turn(X, 180.0)) == 1                      # over it, upside down
    assert sign(turn(X, 90.0)) == 1                       # beside it
    assert sign(turn(Z, 180.0)) == -1                     # turned round
    assert sign(turn(Y, 180.0)) == -1                     # over it and turned round
    # by the plain rule: the surface that touches runs with the line
    for T in (turn(X, 180.0), turn(Z, 180.0), turn(Y, 180.0), turn(X, 37.0), turn(Z, 180.0) @ turn(X, 80.0)):
        c = T[:3, :3] @ np.array(axis[0]) + T[:3, 3]
        a = T[:3, :3] @ np.array(Y)
        v = np.cross(a * 10.0 * sign(T), -c / np.linalg.norm(c) * 0.1)
        assert v[0] == pytest.approx(1.0, abs=1e-9)


def test_a_slide_across_the_leader_is_asked():
    slide = ((0.3, 0.0, 0.0), (-1.0, 0.0, 0.0))
    assert SW.way(turn(Z, 90.0), "SLIDE", (O, X), (O, X), "SLIDE", slide) == (None, 1.0)
    assert SW.way(turn(Z, 180.0), "SLIDE", (O, X), (O, X), "SLIDE", slide) == (-1, 1.0)
    # a slide elsewhere beside a turning leader: a rack above or below the pinion
    assert SW.way(turn(Z, 90.0, move=(1.0, 0.0, 0.0)), "ROTATE", (O, Z), (O, Z), "SLIDE", slide) == (None, 1.0)


def test_limits_swap_round_the_value_at_the_leader_s_zero():
    assert SW.mirrored(-0.2, 1.0, 0.0) == (-1.0, 0.2)
    lo, hi = SW.mirrored(0.1, 0.5, 0.3)
    assert (lo, hi) == pytest.approx((0.1, 0.5))
    lo, hi = SW.mirrored(0.0, 1.0, 0.25)
    assert (lo, hi) == pytest.approx((-0.5, 0.5))


def test_same_points_in_any_order_and_a_mirrored_one():
    rng = np.random.default_rng(835)
    a = rng.random((400, 3)).astype(np.float32)
    assert SW.same_points(a, a[rng.permutation(400)], 1e-4)
    b = a.copy()
    b[:, 0] = 1.0 - b[:, 0]
    assert not SW.same_points(a, b, 1e-4) and SW.is_mirror(a, b[rng.permutation(400)] + 3.0, 1e-4)
    # an L turned a quarter has the same counts and, square, the same size
    ell = np.array([(x, y, z) for z in (0, 1) for x, y in ((0, 0), (1, 0), (1, .2), (.2, .2), (.2, 1), (0, 1))], float)
    other = ell.copy()
    other[:, 0] = 1.0 - other[:, 0]
    assert not SW.same_points(ell, other, 1e-4)
    assert not SW.is_mirror(ell, ell, 1e-4)
