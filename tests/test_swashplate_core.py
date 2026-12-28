"""Task 0857g: the swashplate's numbers without Blender (core/swashplate.py)."""

import math

import numpy as np
import pytest

from fresing_render.core import swashplate as S


def test_a_tilt_forward_puts_the_front_down_and_a_tilt_right_the_right_side():
    for front in S.FRONTS:
        R = S.frame((0, 0, 1), front)
        assert np.allclose(R.T @ R, np.eye(3)) and np.linalg.det(R) == pytest.approx(1)
        assert np.allclose(R[:, 0], S.FRONTS[front])
        x, y, _z = R.T
        turn = lambda d, v: S.round_mast(np.zeros(3), d, 0.1)[:3, :3] @ v                              # noqa: E731
        assert turn(y, x)[2] < 0                                                       # plus: the front goes down
        assert turn(x, -y)[2] < 0                                                      # plus: the right side goes down
    lying = S.frame((1, 0, 0), "+X")                                                   # a mast along the front: up is the front
    assert np.allclose(lying[:, 0], (0, 0, 1)) and np.allclose(lying[:, 2], (1, 0, 0))


def test_lines():
    x, y, z = np.eye(3)
    assert S.same_line(0 * x, z, 5 * z, -z) and not S.same_line(0 * x, z, 0.001 * x, z) and not S.same_line(0 * x, z, 0 * x, x)
    rows = [np.r_[0 * x, z, 0.1], np.r_[3 * z, -z, 0.3], np.r_[x, z, 0.2]]
    assert [ln[6] for ln in S.distinct(rows)] == [0.3, 0.2]
    assert S.apart(0 * x, z, 0.2 * y, x) == pytest.approx(0.2) and S.apart(0 * x, z, 0.2 * y, z) == pytest.approx(0.2)
    assert np.allclose(S.foot(0 * x, z, (1, 2, 3)), (0, 0, 3))


def test_missing_blades_and_how_many_go():
    deg = np.radians
    assert S.missing_blades(deg([0, 90, 180])) == 1 and S.missing_blades(deg([10, 130, 250])) == 0
    assert S.missing_blades(deg([0, 72, 144, 288])) == 1 and S.missing_blades(deg([0, 180])) == 0
    assert S.missing_blades(deg([0, 100, 190])) == 0                                   # not an even round: says nothing
    assert [bool(S.count_problem(n)) for n in range(10)] == [True, True, *[False] * 7, True]


def _wall(y, way):
    """A square in the plane y = ``y`` whose outside looks along ``way`` (±1)."""
    a, b, c, d = np.array([(-1, y, -1), (1, y, -1), (1, y, 1), (-1, y, 1)], float)
    t = [(a, b, c), (a, c, d)]                                                         # looks to -y
    return t if way < 0 else [(p, r, q) for p, q, r in t]


def test_a_pin_in_a_slot_lies_between_two_faces_that_look_at_each_other():
    z = np.array((0.0, 0.0, 1.0))
    slot = np.array(_wall(0.011, -1) + _wall(-0.011, 1))
    assert S.in_slot(S.slot_side((0, 0, 0), 0.01, slot, z))
    assert not S.in_slot(S.slot_side((0, 0, 0), 0.01, slot[:2], z))                    # one wall is no slot
    assert not S.in_slot(S.slot_side((0, 0, 0), 0.005, slot, z))                       # far too wide for it
    assert not S.in_slot(S.slot_side((3, 0, 0), 0.01, slot, z))                        # beside it


def test_last_good_stops_where_it_ends():
    assert S.last_good(lambda v: v <= 0.3, 0.0, 1.0) == pytest.approx(0.3, abs=1e-5)
    assert S.last_good(lambda v: True, 0.0, 1.0) == 1.0 and S.last_good(lambda v: False, 0.2, 1.0) == pytest.approx(0.2, abs=1e-4)
    assert S.last_good(lambda v: v <= 0.3, 0.0, 1.0) <= 0.3


def test_lengths_and_words():
    A, B = [(0, 0, 0)], [(0, 0, 1)]
    turn = S.round_mast(np.zeros(3), (1, 0, 0), math.pi / 2)[:3, :3]
    assert S.lengths(A, B, turn, (0, 0, 1))[0] == pytest.approx(math.sqrt(2))
    for why in ("stroke", "short", "long", "dead", "limit", "open"):
        assert S.stop_words(why, "LINK.1", 0.0).startswith("Stops here: 'LINK.1' ")
