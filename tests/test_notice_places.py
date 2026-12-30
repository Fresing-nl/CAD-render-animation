"""0994a – hand checks for distances, angles and scales in places."""

import math

import numpy as np
from pytest import approx

from fresing_render.core import area_pieces, car_parks, dxf_read, park_ways, path_c2, plan, scatter_cells, terrain, workshop


def test_clearance_to_a_sloping_workshop_wall():
    # The midpoint (6, 9) plus (4, -3) perpendicular to the wall (6, 8).
    assert workshop._seg_dist(10, 6, 3, 5, 9, 13) == approx(5)


def test_road_helpers_along_an_offset_diagonal():
    # A 2 m approach, then 20 m north-east along the unit vector (3/5, 4/5).
    points, indices = path_c2.helpers([(3, 7), (5, 7), (17, 23)])
    expected = [(5 + d * 3 / 5, 7 + d * 4 / 5) for d in (0.7, 1.4, 2.1)]
    np.testing.assert_allclose(points[indices == -1], expected)


def test_smooth_bank_halfway_and_one_quarter_in():
    # Cubic with horizontal ends, 3t² - 2t³. A quarter gives 3/16 - 2/64.
    assert terrain.smoothstep(6, 2, 5) == approx(5 / 32)
    # Last metre of the bank blends ground at 2 m with the minimum height of 6 m.
    assert area_pieces._held(2., 6., 8., 3.5, 4.) == approx((2 + 6) / 2)


def test_turned_outline_and_closed_length():
    # Half length 5 along (3/5, 4/5), half width 2.5 along (-4/5, 3/5).
    corners = area_pieces.rectangle((10, 20), 10, 5, math.degrees(math.atan2(4, 3)))
    np.testing.assert_allclose(corners, [(9, 14.5), (15, 22.5), (11, 25.5), (5, 17.5)])
    assert area_pieces.along(corners, closed=True) == approx([0, 10, 15, 25, 30])


def test_car_park_clearance_to_a_side_and_beyond_a_corner():
    # First side (6, 8). Its midpoint plus (0.8, -0.6) is 1 m outside.
    # Three left and four down from the first corner is 5 m from it.
    outline = [(2, 3), (8, 11), (0, 17), (-6, 9)]
    assert car_parks.edge_dist(outline, [(5.8, 6.4), (-1, -1)]) == approx([1, 5])


def test_parking_quarter_turn():
    # Going east, radius 4 m, centre (3, 9). A quarter circumference is 2π.
    assert park_ways.move(3, 5, 0, 1 / 4, 2 * math.pi) == approx((7, 9, math.pi / 2))


def test_tree_halfway_through_its_last_twelve_percent():
    # The last 12 m start at 88 m. At 94 m the crown is half gone.
    drawn, wider, left = scatter_cells.shown(94, 40, 100)
    assert drawn and wider == approx(94 / 40) and left == approx(0.5)


def test_straighten_near_vertical_on_a_turned_plan():
    # A 5 m line 3 degrees east of north should turn 3 degrees anticlockwise.
    angle = math.radians(3)
    p = plan.Placement(2, math.radians(30), 4, 5)
    result = plan.two_clicks(p, (0, 0), (5 * math.sin(angle), 5 * math.cos(angle)), 10)
    assert result.turned_deg == approx(3)
    assert result.place.turn == approx(math.radians(33))


def test_turn_plan_around_an_offset_pivot():
    # Origin relative to pivot (5, 6) is (3, 4). Turn by cos=3/5, sin=4/5.
    q = plan.turned_about(plan.Placement(x=8, y=10), math.atan2(4, 3), (5, 6))
    assert (q.x, q.y) == approx((5 + (9 - 16) / 5, 6 + (12 + 12) / 5))


def test_dxf_quarter_circle_keeps_its_radius_and_chord_tolerance():
    # Centre (3, 4), radii (3, 4) and (-4, 3). Bulge is tan(90°/4).
    tol = 0.001
    arc = dxf_read._bulge_pts((6, 8), (-1, 7), math.sqrt(2) - 1, tol)
    assert arc[0] == (6, 8) and arc[-1] == (-1, 7)
    for (x, y), (u, v) in zip(arc, arc[1:]):
        assert math.hypot(x - 3, y - 4) == approx(5)
        # A chord is furthest inside the circle at its midpoint.
        assert math.hypot((x + u) / 2 - 3, (y + v) / 2 - 4) >= 5 - tol


def test_dxf_rotated_block_scale():
    # Each axis is a 3-4-5 vector. Translation has no effect on length.
    assert dxf_read._scale_of((3, -4, 4, 3, 7, 9)) == approx(5)
