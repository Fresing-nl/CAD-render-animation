"""0994d – hand checks for water, coolant and floating bodies."""

from math import cos, pi, sin, sqrt

import numpy as np
import pytest

from fresing_render.core import coolant, float_body, underwater, weather


def test_wind_from_starboard_across_the_angle_wrap():
    # Turning clockwise 60 degrees from -150 gives -210, or +150.
    state = weather.State(wind_ref="BOW", bow_az=-150, wind_from=60)
    assert weather.wind_from_az(state) == pytest.approx(150)


def test_half_blue_preserves_the_brightness_of_grey():
    # At hue +50 the three channels of 50% grey change by -20%, -25%, +45%.
    # Restore the lost luminance equally in every channel at full strength.
    lost = 0.2126 * 0.1 + 0.7152 * 0.125 - 0.0722 * 0.225
    assert underwater.tuned((0.5,) * 3, 50, 100) == pytest.approx(
        (0.4 + lost, 0.375 + lost, 0.725 + lost))


def test_beams_and_tint_in_dim_water():
    # Red is the minimum. The other channels exceed it by 1/4 and
    # 3/4 of peak, with half that share retained in the tint.
    colour = (0.1, 0.2, 0.4)
    assert underwater.tint(colour) == pytest.approx((0, 0.125, 0.375))
    # A beam starts at 0.16 and adds up to 0.24 at peak intensity.
    assert underwater.beam_colour(colour) == pytest.approx((0.22, 0.28, 0.4))


def test_clearance_below_two_wave_trains():
    rows = [(0.3, 1, 0, 1, 0), (0.4, 0, 1, 2, 0)]
    # Variance (0.3² + 0.4²)/2. Allow 4.8 standard deviations plus a metre.
    assert underwater.trough(rows) == pytest.approx(1 + 4.8 * sqrt(0.125))


def test_mist_and_cut_include_the_first_frame_only_at_each_boundary():
    # Mist gives a third of flood splash, falling to 30% of that in air.
    mist = [(2, 6, coolant.MIST)]
    assert coolant.splash_level([2, 3, 5, 6], mist, [(3, 5)]) == pytest.approx([0.1, 1 / 3, 0.1, 0])


def test_four_hoses_turned_onto_the_axes():
    # A 45 degree turn puts the first mount at +Y, then -X, -Y, +X.
    # A 3:4:5 triangle sets the nozzle 30 mm out and 40 mm up.
    hoses = coolant.auto_nozzles(4, 0.06, 0.1, (0, 0, -0.02), turn=pi / 4,
                                 standoff=0.05, elevation=np.arctan2(4, 3))
    for hose, (x, y) in zip(hoses, [(0, 1), (-1, 0), (0, -1), (1, 0)], strict=True):
        assert hose.mount == pytest.approx((0.06 * x, 0.06 * y, 0.1))
        assert hose.o == pytest.approx((0.03 * x, 0.03 * y, 0.02))
        assert hose.d == pytest.approx((-0.6 * x, -0.6 * y, -0.8))
        # The hose starts two units out for one down.
        assert hose.mount_dir == pytest.approx(np.array([2 * x, 2 * y, -1]) / sqrt(5))


def test_offset_pallet_and_a_change_of_weight():
    body = float_body.of_prop("Boxes", "PALLET", (1, 2, 3), (2.5, 3, 3.5))
    assert body.mid == pytest.approx((1.75, 2.5, 3.25))
    assert body.volume == pytest.approx(1.5 * 1 * 0.5 * 0.8)
    # A 120 kg box has inertia 10 times the sum of the other two
    # squared sides about each axis. Half the mass halves every moment.
    assert body.inertia == pytest.approx((12.5, 25, 32.5))
    assert body.weighing(60).inertia == pytest.approx((6.25, 12.5, 16.25))


@pytest.mark.parametrize("degrees,axis", [(60, (2, 1, 1)), (135, (2, 1, 1)),
                                          (135, (1, 2, 1)), (135, (1, 1, 2))])
def test_oblique_rotations_of_a_floating_body(degrees, axis):
    # Rotate each basis vector by Rodrigues' formula. The same turn
    # as a quaternion has scalar cos(half angle) and axis times sin(half angle).
    unit = np.array(axis) / sqrt(6)
    angle = degrees * pi / 180
    axes = np.eye(3)
    rotated = (cos(angle) * axes + sin(angle) * np.cross(unit, axes)
               + (1 - cos(angle)) * np.outer(unit, unit))
    expected = np.r_[cos(angle / 2), sin(angle / 2) * unit]
    actual = float_body.quaternions([rotated.T])[0]
    # Either sign represents the same orientation.
    assert actual * np.sign(actual[0]) == pytest.approx(expected)
