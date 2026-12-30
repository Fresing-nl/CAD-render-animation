"""0994g – independent checks of film timing, camera geometry and Web 3D pictures."""

import time

import numpy as np
import pytest

from fresing_render.core import camera_path, estimate, render_pace, shot_rules, web3d_size


def test_time_rounds_into_the_next_hour_and_rescales_a_long_clip():
    # 58 minutes rounds to the next five-minute mark, carrying into the hour.
    assert estimate.short((2 * 60 + 58) * 60) == "3 h"
    message = "90.0 s per frame on CPU: about 5.0 h for 200 frames at 960x540"
    # 80 rendered frames take 80 * 90 = 7200 seconds. The 25 card frames cost nothing.
    assert estimate.test_line(message, 80, cards=25) == (
        "90.0 s per frame on CPU: about 2.0 h for 105 frames (80 to render) at 960x540"
    )


def test_camera_midpoint_between_unequal_chords():
    # Chord lengths 1, 4, 1 give centripetal knot intervals 1, 2, 1.
    # At either inner corner the horizontal speed has magnitude 2/3
    # (weight 2/(1+2) on the unit horizontal chord). Opposite signs
    # give x = 1 + (2/3) * t * (2-t) / 2. Halfway, y = 2 by symmetry.
    path = camera_path.Path([(0, 0, 0), (1, 0, 0), (1, 4, 0), (0, 4, 0)], samples=4)
    assert len(path.dense) == 3 * 4 + 1
    assert path.dense[6] == pytest.approx((1 + 1 / 3, 2, 0))


def test_overlapping_camera_ramps_use_the_whole_step():
    # Two 3 s ramps in 4 s meet at 2 s. A quarter of the time
    # covers (1/2)^2 of the accelerating half of the distance.
    assert camera_path.ramp_shares("SMOOTH", 3, 4) == pytest.approx((0.5, 0.5))
    assert camera_path.ramped(0.25, 0.75, 0.75) == pytest.approx(1 / 8)
    assert camera_path.ramped(0.75, 0.75, 0.75) == pytest.approx(7 / 8)


def test_portrait_framing_keeps_the_widest_point_and_rejects_the_eye_plane():
    # 36 mm lens and sensor at 8 m give an 8 m high, 4 m wide picture.
    # The rightmost point reaches 1.5 of the available 2 m.
    points = [(0, -1, -8), (1.5, 1, -8)]
    assert shot_rules.framing(points, (0, 0, 0), np.eye(3), 36, 0.5) == pytest.approx(
        (1.5 / 4, 2 / 8, 1.5 / 2)
    )
    on_eye_plane = [(0, 0, 0), (1, 0, -2)]
    assert shot_rules.framing(on_eye_plane, (0, 0, 0), np.eye(3), 36, 1)[2] == np.inf


def test_a_second_shot_needs_twice_the_width_or_a_new_direction():
    first = ((2, 0, 0), 2)
    assert not shot_rules.differ(first, ((3, 0, 0), 3))
    assert shot_rules.differ(first, ((3, 0, 0), 4))
    # A 60 degree turn counts even with both direction vectors longer than one.
    assert shot_rules.differ(first, ((1, 3 ** 0.5, 0), 2))


def test_close_up_size_for_wide_tall_and_compact_machines():
    # Allow 20% margin. A detail takes 23% of the resulting short side,
    # capped at a quarter of the longest machine dimension.
    # Wide: corner view spans (8 + 2) * 0.7 = 7 m across.
    assert shot_rules.detail_side((8, 2, 1), 2) == pytest.approx(0.23 * 7 / 0.8 / 2)
    # Tall enough to set the picture height directly.
    assert shot_rules.detail_side((5, 1, 3), 2) == pytest.approx(0.23 * 3 / 0.8)
    # Square view of a compact machine reaches the cap.
    assert shot_rules.detail_side((4, 3, 2), 1) == pytest.approx(4 / 4)


def test_quiet_hours_start_on_the_chosen_minute():
    choices = render_pace.clean(dict(quiet_on=True, quiet_start="13:20", quiet_end="14:45"))
    for minute, expected in [(19, False), (20, True)]:
        when = time.mktime((2026, 2, 10, 13, minute, 0, 0, 0, -1))
        assert render_pace.in_quiet(choices, when) == expected
    assert render_pace.say_time(75 * 60) == "1 h 15 min"
    assert render_pace.say_time(4 * 60) == "4 min"
    assert "goes on at 72 °C" in render_pace.cooling_words(78, 75)  # 75 minus 3


@pytest.mark.parametrize("recipe", ["brick", "brick_painted", "block"])
def test_wall_pattern_includes_one_joint_and_two_courses(recipe):
    rule = web3d_size.workshop_rule(recipe, "", dict(brick=0.21, block=0.39, joint=0.01, course=0.08))
    width = 0.39 if recipe == "block" else 0.21
    assert (rule.unit_u, rule.unit_v) == pytest.approx((width + 0.01, 2 * 0.08))


@pytest.mark.parametrize("recipe, pitches", [("roof_liner", 5), ("chequer", 2), ("roof_standing_seam", 4)])
def test_whole_pitches_in_a_repeat(recipe, pitches):
    rule = web3d_size.workshop_rule(recipe, "", dict(pitch=0.12))
    assert rule.unit_u == pytest.approx(pitches * 0.12)


@pytest.mark.parametrize("recipe", ["wood_blocks", "floor_tiles"])
def test_floor_bond_repeats_after_two_rows(recipe):
    rule = web3d_size.workshop_rule(recipe, "", dict(tile=0.3, row=0.15))
    assert rule.unit_v == pytest.approx(2 * 0.15)


def test_turned_picture_fades_at_pixel_centres():
    tile = web3d_size.picture_tile(0.05, 512, turned=True)
    # Four whole repeats fit exactly in 20 cm. Keep 1/8 extra on each axis.
    assert (tile.pu, tile.eu, tile.ev) == pytest.approx((4 * 0.05, 64, 64))
    # With two extra columns, centres sit at 1/4 and 3/4 of the fade.
    strip = web3d_size.Tile(1, 1, 3, 1, eu=2)
    result = web3d_size.join_edges(np.array([[2, 2, 4, 10, 10]]), strip)
    np.testing.assert_allclose(result, [[8, 4, 4]])


def test_picture_coordinates_on_three_offset_faces():
    # One tile = 20 cm. The common corner is at (2, 3, 5) tiles.
    # Viewed along the outward normals +X, +Y and +Z, the respective
    # picture axes are (Z, -Y), (Z, X) and (X, Y). Reverse Z as well.
    pos = np.array([[2, 3, 5], [3, 3, 5], [2, 4, 5], [2, 3, 6]]) * 0.2
    faces = [[0, 2, 3], [0, 3, 1], [0, 1, 2], [0, 2, 1]]
    uv = web3d_size.picture_uv(pos, np.array(faces))
    np.testing.assert_allclose(uv[:, 0], [[5, -3], [5, 2], [2, 3], [2, -3]])
