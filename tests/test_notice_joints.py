"""0978c: hand checks for motion and vehicle calculations."""
import math

import numpy as np
import pytest

from fresing_render.core import cylinders, drive_curve, joint_ways, lead_motions, linkages, spool, swashplate, vehicle_tyres


def test_guide_at_the_length_ratio_and_nonzero_origins():
    # The rail [2, 8] is exactly 1.2 times the five-metre shoe.
    spans = [(2.25, 7.25), (2, 8), (2, 8)]
    ends = joint_ways.guide_ends(spans.__getitem__, [(0, 1), (0, 2)])
    assert ends == ((.25, 1), (.75, 1))  # equal limits keep the first rail
    # Moving the rail instead reverses the two clearances.
    assert joint_ways.guide_ends(spans.__getitem__, [(1, 0)]) == ((.75, 1), (.25, 1))


def test_oblique_pins_with_an_axial_offset():
    # From the base, (4,5,2) = (2,1,-2) across + twice (1,2,2) along the pin.
    base, tip, axis = (3, 5, 7), (7, 10, 9), (1, 2, 2)
    assert cylinders.into_plane(tip, base, axis) == pytest.approx((5, 6, 5))
    x, y, z = cylinders.axis_frame(base, tip, axis)
    np.testing.assert_allclose(np.array([x, y, z]) * 3, [[2, 1, -2], [-2, 2, -1], [1, 2, 2]])


def test_offset_mast_and_ring():
    mast = np.array([0., 0., 1.])
    # Relative to (2, 3) the horizontal displacement is (3, 4).
    assert swashplate.off((5, 7, 12), (2, 3, 1), mast)[0] == pytest.approx(5)
    assert not swashplate.same_line((0, 0, 0), mast, (.0002, 0, 1), mast)
    # Quarter turn takes (2,0,0) to (0,2,0), then (4,5,6). From (1,1,6) this is 3-4-5.
    turn = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    assert swashplate.lengths([[1, 1, 6]], [[2, 0, 0]], turn, [4, 3, 6])[0] == pytest.approx(5)


def test_path_errors_point_to_the_bad_input():
    with pytest.raises(drive_curve.PathError, match="direction"):
        drive_curve.Curve([(1, 1), (2, 2)], start_dir=(0, 0))
    for bad in (math.inf, 10_000_001):
        with pytest.raises(drive_curve.PathError, match="point 3 "):
            drive_curve.clean([(1, 1), (2, 2), (bad, 0)])


def test_twin_tyres_leave_a_gap():
    # 22 cm between centres minus 20 cm width. Each wall may take 40% of
    # that 2 cm gap, i.e. 8 mm for a 40 mm deflection, a share of 1/5.
    twins = vehicle_tyres.Look(.5, .3, 0, .11, .10, ())
    assert vehicle_tyres.bulge_of(twins, .04) == pytest.approx(.2)


@pytest.fixture(scope="module")
def transporter():
    pytest.importorskip("bpy")  # the vehicle kit imports mathutils
    from fresing_render.core import heavy_drive
    return heavy_drive


def test_turn_about_an_offset_point(transporter):
    # A radius of five points along (3,4). One quarter left gives (-4,3).
    p = transporter.round_point((5, 7), 0, (2, 3), 90)
    np.testing.assert_allclose(p.points[[0, -1]], [[5, 7], [-2, 6]])
    assert p.start_dir == pytest.approx((-.8, .6))
    assert p.end_dir == pytest.approx((-.6, -.8))
    assert len(p.points) == 7  # six 15-degree intervals
    with pytest.raises(ValueError, match="under its middle"):
        transporter.round_point((2, 3), 0, (2, 3), 90)


def test_opposite_wheel_travel_when_steering_in_place(transporter):
    # Each wheel sweeps a quarter circle of radius .4 m. Divide by .2 m tyre radius.
    left, right = transporter.rolls(np.zeros((2, 1, 2)), np.zeros(2), np.array([[0], [math.pi / 2]]), 0, .4, .2)
    assert left[:, 0] == pytest.approx([0, -math.pi])
    assert right[:, 0] == pytest.approx([0, math.pi])


def test_guide_allows_a_tenth_of_a_millimetre_of_roundoff():
    # A shoe protruding by exactly 0.1 mm still has a guide, with no travel on that side.
    spans = [(-.0001, 1), (0, 3), (-1, .0001), (-3, 0)]
    assert joint_ways.guide_ends(spans.__getitem__, [(0, 1)]) == ((0, 1), (2, 1))
    assert joint_ways.guide_ends(spans.__getitem__, [(2, 3)]) == ((2, 3), (0, 3))


def test_slide_direction_and_pin_tolerance():
    guide = linkages.Slide(1, 0, (0, 0), (3, -4))
    mechanism = linkages.Linkage(["base", "shoe"], slides=[guide], input=("slide", 0))
    assert mechanism.slides[0].d == pytest.approx((3 / 5, -4 / 5))
    tiny = linkages.Slide(1, 0, (0, 0), (0, 1e-15))
    assert linkages.Linkage(["base", "shoe"], slides=[tiny], input=("slide", 0)).slides[0].d == (0, 1)
    # Opposite directions describe the same line, even with no angular allowance.
    assert cylinders.parallel((0, 2, 0), (0, -3, 0), tol=0)


def test_tilted_mast_front_and_blade_positions():
    # At exactly .9 alignment the front is still the projection of +X.
    z = math.sqrt(.19)
    frame = swashplate.frame([.9, 0, z])
    np.testing.assert_allclose(frame[:, 0], [z, 0, -.9], atol=1e-14)
    origin = np.array([3, 4, 5])
    turn = swashplate.round_mast(origin, (0, 0, 2), math.pi / 2)
    # One unit ahead rotates to one unit left about the displaced mast.
    np.testing.assert_allclose(turn @ [4, 4, 5, 1], [3, 5, 5, 1])
    half = swashplate.round_mast(origin, (0, 0, 2), math.pi)
    np.testing.assert_allclose(half @ [4, 4, 5, 1], [2, 4, 5, 1])
    assert swashplate.azimuth([3, 3, 5], origin, np.eye(3)) == pytest.approx(3 * math.pi / 2)
    assert swashplate.missing_blades(np.arange(7) * math.pi / 4) == 1  # seven of eight


def test_skew_axes_and_foot():
    x = np.array([1., 0., 0.])
    np.testing.assert_allclose(swashplate.foot((1, 2, 3), x, (5, 6, 7)), (5, 2, 3))
    # The lines cross in plan, three metres apart vertically. At the angular
    # cutoff they still count as skew. Parallel lines would give sqrt(4²+3²).
    assert swashplate.apart((0, 0, 2), x, (0, 4, 5), (1, 1e-9, 0)) == pytest.approx(3)


def test_play_reverses_at_the_threshold():
    assert lead_motions.play_target(99.95) == 0


def test_loop_joins_within_one_millimetre():
    # Three distinct corners. One duplicate at the start and one where the loop closes.
    points, indices = drive_curve.clean([(2, .001), (2, .002), (3, 2), (1, 2), (2, .002)], closed=True)
    np.testing.assert_array_equal(points, [(2, .001), (3, 2), (1, 2)])
    np.testing.assert_array_equal(indices, [0, 0, 1, 2, -1])


def test_transporter_slide_ignores_one_millimetre(transporter):
    places = np.array([[[0., 0.]], [[0., .001]], [[0., .003]]])
    # Wheels face along x. The first step is ignored, the second is fully sideways.
    angles = transporter.slide(places, np.zeros(3), np.zeros((3, 1)), 0)
    np.testing.assert_allclose(angles[:, 0], [0, 90])


def test_carousel_capacity_above_a_raised_floor():
    # Five 100 mm ropes exactly fill the 500 mm between the floor and the top.
    coil = spool.Spool("CAROUSEL", d=.1, a_bot=.3, a_top=.8, r_in=1, r_out=2)
    assert spool.wind(coil).layer_count == 5


def test_cylinder_limits_at_small_scales():
    # A pin one micrometre from the pivot is on the allowed boundary.
    drive = cylinders.Drive("ROTATE", (1e-6, 0, 0), (0, 1e-6, 0))
    assert drive.length_at(0) == pytest.approx(math.sqrt(2) * 1e-6)
    assert cylinders.parallel((0, 0, 1e-9), (0, 0, 1))
    # A 20 mm cylinder directly along the slide can extend by 10 mm.
    straight = cylinders.Drive("SLIDE", (0, 0, 0), (0, 0, .02))
    assert straight.length_at(.01) == pytest.approx(.03)


def test_diagonal_slot_error_is_perpendicular_distance():
    slot = linkages.Slot(1, 0, (0, 0), (.6, .8))
    # 3 m in x and 4 m in y moves along the slot. Another 1 m in x
    # projects to -.8 m on its left normal (-.8, .6).
    assert linkages.residual(slot, [(0, 0, 0), (0, 4, 4)]) == pytest.approx([-.8])


def test_mast_angular_cutoff():
    # The direction cosine must exceed .999999, even at the same origin.
    c = .999999
    assert not swashplate.same_line((0, 0, 0), (1, 0, 0), (0, 0, 0), (c, math.sqrt(1 - c * c), 0))


def test_turntables_and_travel_at_an_angle(transporter):
    # A quarter turn takes the local point (2, 3) to (-3, 2).
    table = transporter.turntables(np.array([5.]), np.array([4.]), np.array([math.pi / 2]), [(2, 3)])
    np.testing.assert_allclose(table, [[[2, 6]]])
    # Bed and steering each contribute 22.5 degrees. Project (3, 4) onto
    # (1, 1) / sqrt(2), then divide by .5 m to get 7 sqrt(2) radians.
    left, right = transporter.rolls(np.array([[[0, 0]], [[3, 4]]]), np.full(2, math.pi / 8),
                                    np.full((2, 1), math.pi / 8), 0, .4, .5)
    for wheel in (left, right):
        assert wheel[:, 0] == pytest.approx([0, 7 * math.sqrt(2)])
    arc = transporter.round_point((.05, 0), 0, (0, 0), 90)
    assert arc.points[-1] == pytest.approx((0, .05))


def test_axle_offset_rotates_with_the_bed(transporter):
    # The turntable is at (7, 7) with heading zero. A 90 degree left turn
    # puts the axle half a metre north of it.
    heading = np.zeros(1)
    t = transporter.turntables(np.array([5.]), np.array([4.]), heading, [(2, 3)])
    np.testing.assert_allclose(transporter.axles(t, heading, np.array([[math.pi / 2]]), .5), [[[7, 7.5]]])


def test_drum_layer_at_the_radius_limit():
    # The third layer sits two equilateral triangle heights above the first.
    drum = spool.Spool("DRUM", d=.1, a_lo=0, a_hi=1, r1=.5, r_max=.5 + .1 * math.sqrt(3))
    assert spool.wind(drum).layer_count == 3
    # For 100 mm pitch the valley is 50 mm from a turn centre. Clamp
    # overshoot to the valley, so the rope never sinks through the layer.
    valley = math.sqrt(.1 ** 2 - .05 ** 2)
    np.testing.assert_allclose(spool.ride_height([0, .05, .051], .1, .1), [.1, valley, valley])


def test_slide_with_too_little_axial_component():
    # Only half a millimetre along the slide in a metre, below 1 in 1000.
    with pytest.raises(ValueError, match="cannot push"):
        cylinders.Drive("SLIDE", (0, 0, 0), (1, 0, .0005))


def test_path_at_the_coordinate_limit():
    points, _ = drive_curve.clean([(0, 0), (10_000_000, 0)])
    assert points[1, 0] == 10_000_000
