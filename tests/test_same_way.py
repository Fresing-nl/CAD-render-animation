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
    # on the chuck's back: its place does not say which way the scroll's spiral runs there
    assert SW.way(turn(X, 180.0), "ROTATE", (O, Z), (O, Z), "SLIDE", jaw, ratio=0.01) == (None, 1.0)
    # a nut on a screw turned end for end: it goes against its own arrow
    nut = ((0.0, 0.0, 0.1), Z)
    assert SW.way(turn(X, 180.0), "ROTATE", (O, Z), (O, Z), "SLIDE", nut, ratio=0.01) == (-1, 1.0)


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


# ---------------------------------------------------------------------------------------------------------------------
# found by the independent test: each of these went the wrong way, or at the wrong speed, without a word
# ---------------------------------------------------------------------------------------------------------------------

C = (2.0, 0.0, -0.1)                      # a support roller under a disc (its under face at z = 0), 2 m out, axis along X


def disc(T, k=-20.0, roller=(C, 0.1, 0.14), out=None):
    return SW.way(T, "ROTATE", (O, Z), (O, Z), "ROTATE", (C, X), roller, k, None, out)


def test_a_support_roller_lifted_onto_the_disc_or_turned_over_in_place():
    for az in (0.0, 120.0, 250.0):
        assert disc(turn(Z, az, move=(0.0, 0.0, 0.25)))[0] is None         # over the disc, or under one above it?
        assert disc(turn(Z, az)) == (1, 1.0)
    assert disc(turn(X, 180.0, at=C)) == (1, 1.0)                          # the roller is where it was
    assert disc(turn(X, 180.0, at=(0.0, 0.0, 0.025))) == (-1, 1.0)         # upside down on the top face


def test_a_flange_is_not_taken_for_the_tread():
    for flange in (0.11, 0.15):
        for d in (1.0, 3.5):
            got = disc(turn(Z, 0.0, move=(d - 2.0, 0.0, 0.0)), roller=(C, flange, 0.23, (0.1, flange)))
            assert got == (1, pytest.approx(d / 2.0)), (flange, d)


def test_a_roller_beyond_the_disc_is_not_worked_out():
    assert disc(turn(Z, 0.0, move=(10.0, 0.0, 0.0)), out=4.0) == (None, None)
    assert disc(turn(Z, 0.0, move=(1.5, 0.0, 0.0)), out=4.0) == (1, pytest.approx(1.75))


@pytest.mark.parametrize("y", [0.0, 0.22, 0.3, 0.5])
def test_a_long_roller_over_a_line_beside_its_middle(y):
    c = (0.0, y, -0.12)
    assert SW.way(turn(Z, 0.0, move=(1.0, 0.0, 0.24)), "SLIDE", (O, X), (O, X), "ROTATE", (c, Y), (c, 0.1, 0.6),
                  10.0) == (-1, 1.0)


def test_a_wheel_nearer_the_axis_may_run_inside_a_ring():
    c = (1.1, 0.0, 0.0)
    assert SW.way(turn(Z, 0.0, move=(-0.4, 0.0, 0.0)), "ROTATE", (O, Z), (O, Z), "ROTATE", (c, Z), (c, 0.1, 0.11),
                  -10.0) == (None, None)


@pytest.mark.parametrize("deg", [3, 20, 40, 55])
def test_a_roller_askew_turns_with_the_speed_square_to_its_axis(deg):
    c = (0.0, 0.0, -0.12)
    sign, scale = SW.way(turn(Z, deg), "SLIDE", (O, X), (O, X), "ROTATE", (c, Y), (c, 0.1, 0.2), 10.0)
    assert sign == 1 and scale == pytest.approx(math.cos(math.radians(deg)), abs=0.01)


def test_a_slide_whose_arrow_lies_elsewhere():
    c, line = (0.0, 0.0, -0.1), ((0.0, 0.0, 0.5), X)
    go = lambda T: SW.way(T, "SLIDE", line, line, "ROTATE", (c, Y), (c, 0.1, 0.2), 10.0)       # noqa: E731
    assert go(turn(Z, 0.0, move=(0.0, 0.0, 0.25)))[0] is None              # under the slab, or on top of it?
    assert go(turn(Z, 0.0, move=(3.0, 1.0, 0.0))) == (1, 1.0)              # the next one in the row
    assert go(turn(Z, 180.0)) == (-1, 1.0)
    slide = ((0.3, 0.0, 0.0), X)
    assert SW.way(turn(Z, 45.0), "SLIDE", (O, X), (O, X), "SLIDE", slide) == (None, 1.0)


def test_a_moved_hole_in_a_dense_part():
    rng = np.random.default_rng(1)
    a = rng.random((100000, 3)) * [0.1, 0.05, 0.01]
    t = np.arange(12) * math.pi / 6
    ring = np.stack([0.05 + 0.003 * np.cos(t), 0.02 + 0.003 * np.sin(t), 0 * t], 1)
    hole = np.concatenate([ring, ring + [0, 0, 0.01]])
    one, other = np.concatenate([a, hole]), np.concatenate([a, hole + [0, 0.02, 0]])
    assert not SW.same_points(one, other, 1e-4)
    mix = one[rng.permutation(len(one))] + rng.uniform(-5e-5, 5e-5, one.shape)
    assert SW.same_points(one.astype(np.float32), mix.astype(np.float32), 1e-4)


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
