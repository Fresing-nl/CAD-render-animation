"""0978b – hand checks for cable moves, ground and tracks."""

import math

import numpy as np
import pytest

from fresing_render.core import cable_lift, cable_run, chain_make, ground_cable, ground_catch, ground_cut
from fresing_render.core import land_lay, lift_over, paths, soil, track_chain, track_ride
from fresing_render.core.drive_car import TrackedSpec
from tests import test_lift_over as lift_scene


def test_crossing_axes_with_the_same_centre_have_no_free_run():
    # The two 0.5 m wheels have zero centre separation. Tilting one axis
    # cannot give this route room for a straight between the two contacts.
    wheels = [paths.Wheel(np.zeros(3), np.array([0., 0, 1]), 0.5, 1),
              paths.Wheel(np.zeros(3), np.array([0., 1, 10]) / math.sqrt(101), 0.5, 1)]
    p = paths.solve((-2, 0, 0), wheels, (2, 0, 0), held=False)
    assert not p.ok and "overlap" in p.problem


def test_drum_frame_removes_the_axial_component_before_normalising():
    # Looking along +y, (3, 5, 4) projects to (3, 0, 4) of length 5.
    frame = cable_lift.frame([1, 2, 3], [0, 2, 0], x=[3, 5, 4])
    np.testing.assert_allclose(frame[:3, 0], [0.6, 0, 0.8])
    np.testing.assert_allclose(frame[:3, 1], [0.8, 0, -0.6])
    np.testing.assert_allclose(frame[:3, 2], [0, 1, 0])


def test_groove_rims_reach_one_cable_diameter_above_the_bottom():
    w = paths.Wheel(np.zeros(3), np.array([0., 0, 1]), 2, 1)
    bottom, right, left = [s.body for s in cable_lift.groove(w, 0.1)]
    # Bottom at 2 - 0.1 m, width 1.3 diameters, each rim one radius thick.
    assert bottom.r == pytest.approx(1.9)
    assert (right.r, right.z0, right.z1) == pytest.approx((2.1, 0.13, 0.23))
    assert (left.r, left.z0, left.z1) == pytest.approx((2.1, -0.23, -0.13))


def test_right_angle_bend_has_half_the_hypotenuse_as_radius():
    points = [[1, 1, 1], [4, 1, 1], [4, 1, 5]]
    assert cable_lift.bend_radii(points)[0] == pytest.approx(5 / 2)


def test_two_slings_may_reach_exactly_nine_tenths_of_their_length():
    off = np.array([[-9., 0, 0], [9., 0, 0]])
    assert lift_over.drop(off, 10) == pytest.approx(math.sqrt(100 - 81))
    with pytest.raises(lift_over.LiftError, match="too short"):
        lift_over.drop(off, 9.99)


@pytest.mark.parametrize("seconds, warn", [(2.9, True), (3.0, False)])
def test_a_lift_shorter_than_three_seconds_warns(seconds, warn):
    rig, place, now, solve = lift_scene.crane()
    turn = lift_over.turn_of(lift_scene.begin(), True, 1.5, fetch=8, lift=seconds)
    plan = lift_over.plan(rig, place, now, [turn], 25, 2.5, solve)
    assert plan.seconds == [(8, seconds)]
    assert any("too quick" in note for note in plan.notes) == warn


def test_reach_sector_is_centred_on_the_offset_pivot():
    p = cable_run.reach(5, -1, 2, 0, math.pi / 2)
    # Centre, end of the radius along +x, then along +y.
    np.testing.assert_allclose([p[0], p[1], p[-1]], [[5, -1], [7, -1], [5, 1]])


def test_the_middle_of_a_guide_can_set_the_turn_radius():
    # At 1 m depth the guide reaches 5 m back. At both ends it reaches only 4.
    cutter = cable_run.Blade("cutter", [(-2, 0), (-3, 0), (-3, -2), (-2, -2)], 0.6, cuts=1)
    guide = cable_run.Blade("guide", [(-3, 0), (-4, 0), (-5, -1), (-4, -2), (-3, -2)], 0.6)
    spec = TrackedSpec("Trial", 3, 4, 4, 1, top=0.4, acc=0.1, spin=0.1)
    machine = cable_run.Machine(spec, cable_run.Tool([cutter, guide]))
    turn = cable_run.smallest_turn(machine, 2)
    # At contact 2² + (R + 0.5)² = 5² + (R + 0.3)².
    radius = (25 - 4 + 0.3**2 - 0.5**2) / 0.4
    assert turn.level == pytest.approx(1)
    assert turn.radius == pytest.approx(radius)
    assert turn.each[1] == pytest.approx((radius, radius))


def test_simplification_keeps_only_bends_above_tolerance():
    points = np.array([[2., 3, 1], [4, 3, 1.01], [6, 3, 1]])
    # The middle is 10 mm above the 4 m chord.
    assert ground_cable.simple(points, tol=0.011).tolist() == [0, 2]
    assert ground_cable.simple(points, tol=0.009).tolist() == [0, 1, 2]


def test_digging_between_two_pictures_on_a_later_section_of_the_cut():
    line = ground_cut.straight(0, 0, 15, 0)
    # At x=10 and 12 a 20 cm cutter digs 1 m deep. It sweeps through x=11.
    places = np.tile(np.eye(4), (2, 1, 1))
    places[:, 0, 3] = [10, 12]
    low, _ = ground_cut.digging(line, [10, 11, 12], [0, 0, 0],
                                [(-0.1, 0, -1), (0.1, 0, -1)], places)
    np.testing.assert_allclose(low, [-1, -1, -1])


def test_a_wavy_layer_boundary_moves_down_for_a_positive_wave():
    # A 2 m layer wanders by 10% at full wave. At half wave it ends at 2.1 m.
    got = ground_cut.layer_at([2.05, 2.1, 2.15], [2, 4], wave=0.5)
    assert got.tolist() == [0, 0, 1]


def test_ground_shift_follows_the_unit_drag_direction():
    assert ground_catch.typed("10", (3, 4)) == ("shift", 6, 8)


def test_catch_at_an_offset_from_the_origin():
    # Gap along +x is 5.2 - 3.1 = 2.1 m. Move right 0.1 m for a 2 m gap.
    edge = ground_catch.Edge((5.2, 0), (5.2, 2), (-1, 0), "Box", "wall")
    face = ((3.1, 0), (3.1, 2), (1, 0))
    p = ground_catch.catch(ground_catch.Placed(0, 0, 0), [face], [edge], [(1, 0)], 0.3)
    assert p.dx == pytest.approx(0.1)


def test_soil_samples_both_sides_of_zero_at_the_cell_centres():
    f = soil.Field(cell=0.2, base=lambda x, y: 2 * x + y)
    # The two cells have centres (-0.1, 0.1) and (0.1, 0.1).
    assert f.at([-0.01, 0.01], [0.01, 0.01]) == pytest.approx([-0.1, 0.3])


def test_tool_samples_sit_just_inside_a_flat_face():
    # This upward face spans 2 x 3 m. The inset is 0.4% of one 10 cm cell
    # regardless of the area of the triangle.
    tool = soil.Tool([(0, 0, 0), (2, 0, 0), (0, 3, 0)], [(0, 1, 2)], cell=0.1)
    np.testing.assert_allclose(tool.points[2], -0.004 * 0.1)


def test_slot_closure_distance_does_not_depend_on_the_world_origin():
    from tests.test_soil_slot import digger

    sim = digger("Dry sand", depth=1)
    # An offset 30 cm forward and 40 cm left advances the slot closure distance by 50 cm.
    for x, y in [(4, 2), (4.3, 2.4)]:
        pose = np.eye(4)
        pose[:2, 3] = [x, y]
        sim.step([pose], 0.04)
    assert sim.tools[0]._way == pytest.approx(0.5)


def test_small_sideways_bend_of_a_three_point_cable():
    # With one second difference (1,-2,1) the two ends move by d, the
    # middle by -2d. Balance gives d = c*(2*0.1 - 6*d) for the initial
    # stiffness c. This gentle bend already clears the 2 m minimum radius.
    c = (0.1 * 2 / math.sqrt(1 + 0.1**2))**4
    d = 0.2 * c / (1 + 6 * c)
    line = land_lay.stiff_line([[0, 0, 0], [1, 0.1, 0], [2, 0, 0]], bend=2, play=0.1)
    assert line[:, 1] == pytest.approx([d, 0.1 - 2 * d, d])


def test_a_nearly_axis_aligned_face_rounds_the_projected_gap():
    # Projecting 2.5 m onto this slightly skew normal gives 2.4995 m,
    # just below half way. The two faces are parallel to each other.
    nx, ny = math.sqrt(1 - 0.02**2), 0.02
    face = ((0, 0), (-ny, nx), (nx, ny))
    edge = ground_catch.Edge((2.5, 0), (2.5 - ny, nx), (-nx, -ny), "Box", "wall")
    p = ground_catch.catch(ground_catch.Placed(0, 0, 0), [face], [edge], [(1, 0)], 0.6)
    assert p.dx == pytest.approx(2.5 - 2 * nx)


def test_translated_track_uses_only_the_rollers_below_its_mid_height():
    spec = chain_make.Spec(what=chain_make.TRACK, width=0.5, pitch=0.17)
    m = chain_make.solve(spec, [(-1.5, 0), (1.5, 0)], [0.4, 0.4], 0.4)
    # Centre at z=1.5. The wheels have equal radii, so only the roller at
    # z=1.25 is below the mid-plane. Its x after translation is 3 - 0.5.
    plane = [[1, 0, 3], [0, 1, 1.5]]
    chain = track_chain.of_loop(m.loop, m.links, plane, m.out, rollers=[(-0.5, -0.25), (0.5, 0.25)])
    # Both runs must fit within one circuit of the chain.
    assert 0 < chain.low[0] < chain.low[1] < chain.top[0] < chain.top[1] < m.loop.length
    assert chain.rollers == pytest.approx([2.5])
    assert (chain.points[:, 1].min() + chain.points[:, 1].max()) / 2 == pytest.approx(1.5, abs=0.001)


def test_a_track_bridges_a_dip_on_an_already_sloping_bank():
    # The banks rise by 20 cm per step relative to the world, zero relative
    # to the given slope. The bridge is at their mean, 1.2 m.
    h = np.array([[1.0, 0.5, 1.4]])
    got = track_ride.bridged(h, span=2, lean=0.2, most=0.05)
    assert got[0, 1] == pytest.approx(1.2)


def test_unequal_track_footprints_share_weight_by_area():
    # Areas 2 * 1 = 2 m² and 1 * 0.5 = 0.5 m². Sampling densities differ.
    left = track_ride.Track(2, 0.5, [(-1, 0), (1, 0)])
    right = track_ride.Track(-2, 0.25, [(-0.5, 0), (0.5, 0)])
    points, weights = track_ride.footprint(track_ride.Set((0, 0, 0), [left, right]))
    # Fine samples are indexed from the negative edge of each track.
    assert points[0, 1] == pytest.approx(2 - 0.5)
    assert weights.sum() == pytest.approx(1)
    assert weights[points[:, 1] > 0].sum() == pytest.approx(2 / 2.5)
    assert (points[:, 1].min(), points[:, 1].max()) == pytest.approx((-2.25, 2.5))
