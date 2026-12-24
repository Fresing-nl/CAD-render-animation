"""Model for 3D printing (task 0871): any mesh made into a closed body that can be printed (core/print_solid.py)."""

from __future__ import annotations

import math

import manifold3d as mf
import numpy as np
import pytest

from print_jobs import closed

from fresing_render.core import print_solid as ps

M = mf.Manifold
SQUARE = np.array([[0, 0, 0], [20, 0, 0], [20, 10, 0], [0, 10, 0.0]])


def size(m):
    a, b = ps.box_of(m)
    return b - a


def made(V, T, **rules):
    s = ps.shape(np.asarray(V, float), np.asarray(T), ps.Rules(**rules))
    for b in s.bodies:
        assert closed(*ps.as_mesh(b)) and b.volume() > 0
    return s


def cylinder(r, h, n=32):
    return M.cylinder(h, r, r, n)


def test_a_plain_box_stays_what_it_is():
    s = made(*ps.as_mesh(M.cube((10, 10, 10))))
    assert len(s.bodies) == 1 and s.bodies[0].volume() == pytest.approx(1000, rel=1e-6)


@pytest.mark.parametrize("both", (False, True))
def test_an_open_plate_gets_the_wall(both):
    T = [[0, 1, 2], [0, 2, 3]] + ([[0, 2, 1], [0, 3, 2]] if both else [])
    s = made(SQUARE, T)
    assert len(s.bodies) == 1 and size(s.bodies[0]) == pytest.approx([20, 10, 0.8], abs=0.9)
    assert size(s.bodies[0])[2] == pytest.approx(0.8, abs=0.02)


def test_inside_out_is_turned_and_an_open_tray_gets_walls():
    V, T = ps.as_mesh(M.cube((10, 10, 10)))
    assert made(V, T[:, ::-1]).bodies[0].volume() == pytest.approx(1000, rel=1e-6)
    P = V[T]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    s = made(V, T[n[:, 2] <= 0.5])
    assert len(s.bodies) == 1 and s.sheets and 300 < s.bodies[0].volume() < 500        # five walls 0.8 thick, open on top


def test_two_boxes_that_share_a_face_become_one():
    V, T = ps.as_mesh(M.cube((10, 10, 10)))
    s = made(np.r_[V, V + [10, 0, 0]], np.r_[T, T + len(V)])
    assert len(s.bodies) == 1 and s.bodies[0].volume() == pytest.approx(2000, rel=1e-3)


def test_a_wire_and_a_thin_plate_get_the_wall():
    s = made(*ps.as_mesh(cylinder(0.0025, 40, 12)))                    # 1 mm wire at 1 : 200
    assert (np.sort(size(s.bodies[0]))[:2] >= 0.6).all() and size(s.bodies[0])[2] >= 40
    s = made(*ps.as_mesh(M.cube((30, 20, 0.1))))
    assert size(s.bodies[0])[2] == pytest.approx(0.8, abs=0.05)


def test_small_holes_close_and_big_ones_stay():
    p = M.cube((30, 20, 2)) - cylinder(0.3, 5).translate((5, 5, -1)) - cylinder(3, 5).translate((15, 10, -1))
    s = made(*ps.as_mesh(p))
    assert s.holes == 1
    assert s.bodies[0].volume() == pytest.approx(30 * 20 * 2 - math.pi * 9 * 2, rel=0.01)


def test_nothing_in_nothing_out():
    assert not ps.shape(np.zeros((0, 3)), np.zeros((0, 3), int), ps.Rules()).bodies
