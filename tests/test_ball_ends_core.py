"""Task 0857a: ball ends without Blender (core/ball_ends.py): the ball in a face, the frame, the words."""

import math

import numpy as np
import pytest

from fresing_render.core import ball_ends as B


def cap(r, centre, z0, z1, n=48, m=12, axis=(0, 0, 1)):
    """Points and area of a ball's zone between two heights along ``axis``."""
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = np.cross(axis, (1.0, 0.0, 0.0) if abs(axis[0]) < 0.9 else (0.0, 1.0, 0.0))
    a /= np.linalg.norm(a)
    b = np.cross(axis, a)
    pts = []
    for z in np.linspace(z0, z1, m):
        w = math.sqrt(max(0.0, r * r - z * z))
        for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
            pts.append(np.asarray(centre) + axis * z + w * (math.cos(t) * a + math.sin(t) * b))
    return B.Face(np.array(pts), axis, 2 * math.pi * r * abs(z1 - z0))


def cylinder(r, h, n=48, rings=2, taper=0.0):
    pts = [((r - taper * z) * math.cos(t), (r - taper * z) * math.sin(t), z) for z in np.linspace(0, h, rings)
           for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    return B.Face(np.array(pts), np.array((0.0, 0.0, 1.0)), 2 * math.pi * r * h)


@pytest.mark.parametrize("centre", [(0, 0, 0), (1.5, -0.55, 0.42), (40.0, 12.0, -3.0)])
def test_a_ball_is_found_where_it_is(centre):
    f = cap(0.045, centre, -0.045, 0.03, axis=(1, 2, 0.3))
    f = f._replace(points=f.points.astype(np.float32).astype(float))          # as an imported mesh holds it
    (b,) = B.balls([f])
    assert np.linalg.norm(b.centre - centre) < (1e-6 if max(map(abs, centre)) < 10 else 5e-6)
    assert abs(b.radius - 0.045) < 5e-6 and b.sure and abs(b.share - 0.075 / 0.09) < 1e-6


@pytest.mark.parametrize("face", [cylinder(0.02, 0.1), cylinder(0.02, 0.1, rings=5), cylinder(0.02, 0.1, taper=0.1),
                                  cylinder(0.02, 0.1, rings=4, taper=0.05), cylinder(0.3, 0.02),
                                  cylinder(0.02, 1e-9)])
def test_pins_holes_and_cones_are_no_balls(face):
    assert B.balls([face]) == []


def test_a_torus_fillet_is_no_ball():
    pts = [((0.05 + 0.01 * math.cos(u)) * math.cos(v), (0.05 + 0.01 * math.cos(u)) * math.sin(v), 0.01 * math.sin(u))
           for u in np.linspace(0, math.pi / 2, 8) for v in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    assert B.balls([B.Face(np.array(pts), np.array((0, 0, 1.0)), 1e-3)]) == []


def test_a_rounded_corner_and_a_domed_end_are_found_but_not_sure():
    r = 0.01
    t = np.linspace(0, math.pi / 2, 9)
    corner = np.array([(r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r * math.cos(a)) for a in t for b in t])
    (b,) = B.balls([B.Face(corner, np.array((0, 0, 1.0)), 4 * math.pi * r * r / 8)])
    assert not b.sure
    (d,) = B.balls([cap(0.2, (0, 0, 0), 0.19, 0.2)])
    assert not d.sure


def test_two_halves_of_one_ball_are_one():
    a, b = cap(0.02, (0, 0, 0), -0.02, 0.0), cap(0.02, (0, 0, 0), 0.0, 0.012)
    (got,) = B.balls([a._replace(index=3), b._replace(index=7)])
    assert got.faces == (3, 7) and abs(got.share - 0.8) < 1e-6


def test_partner_wants_the_same_middle_and_size():
    mk = lambda c, r: B.Ball(np.array(c, float), r, 0.6, (0,))                                   # noqa: E731
    others = [mk((0, 0, 0.001), 0.02), mk((0, 0, 0), 0.05), mk((0, 0, 0), 0.0205)]
    assert B.partner(np.zeros(3), 0.02, others) == 2
    assert B.partner(np.zeros(3), 0.02, others[:2]) == -1
    assert B.partner(np.zeros(3), 0.0, others[:2]) == 1                     # any size


@pytest.mark.parametrize("q", [(1, 0, 0), (0, 0, 1), (0, 0, -1), (0.01, 0, -3), (1, 2, 3), (0, -1, 0)])
def test_the_frame_points_at_the_other_ball(q):
    x, y, z = (np.array(v) for v in B.frame((0, 0, 0), q))
    assert np.allclose(x, np.array(q) / np.linalg.norm(q))
    assert np.allclose(np.cross(x, y), z) and abs(np.linalg.norm(y) - 1) < 1e-12


def test_two_balls_at_one_place_are_refused():
    with pytest.raises(ValueError):
        B.frame((1, 2, 3), (1, 2, 3))


def test_the_words_say_the_name_and_how_much():
    assert B.beyond(0.0, 0.5) == 0 and B.beyond(0.5, 0.5) == 0 and B.beyond(4e-5, 0.0, True) == 0
    assert B.beyond(0.512, 0.5) == pytest.approx(0.012) and B.beyond(-0.003, 0.5) == -0.003
    assert B.reach_words("Leg 1", 0.0) == ""
    assert B.reach_words("Leg 1", 0.012).startswith("'Leg 1' is 12.0 mm too short: ")
    assert B.reach_words("Tie rod", -0.0032, True, " at frame 9").startswith("'Tie rod' is 3.2 mm too long at frame 9: ")
    assert B.short_words(-0.00008) == "0.08 mm too long" and B.short_words(0.2) == "200 mm too short"


def test_nearly_right_round_is_said():
    assert B.turned((1, 0, 0), (0, 2, 0)) == pytest.approx(math.pi / 2)
    assert B.turn_words("A", math.radians(120)) == ""
    assert "175°" in B.turn_words("A", math.radians(175))
