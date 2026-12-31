"""0994c – hand checks for the sea, the vessel and its wake."""

from math import atan2, exp, hypot, pi, radians, sin, sqrt

import pytest

from fresing_render.core import sea, vessel_motion as motion, wake


def test_halfway_from_developed_to_fetch_limited():
    # Choose the fetch so the peak is 25% above the fully developed peak.
    # Gamma then lies halfway from 1 to 3.3 (full enhancement at +50%).
    wind = 10
    developed = 0.877 * 9.81 / (1.026 * wind)
    x = (22 * 9.81 / (wind * 1.25 * developed)) ** (1 / 0.33)
    peak, _, gamma = sea.peak(wind, x * wind**2 / 9.81)
    assert peak == pytest.approx(1.25 * developed)
    assert gamma == pytest.approx(2.15)


def test_integrated_height_of_a_light_wind_sea():
    # For fully developed seas S = alpha g² w^-5 exp(-B/w^4).
    # Its primitive is alpha g² exp(-B/w^4)/(4B). At small wind speeds
    # the upper limit must still reach 40 times the high peak frequency.
    peak = 0.877 * 9.81 / (1.026 * 0.5)
    b = 1.25 * peak**4
    energy = 0.0081 * 9.81**2 / (4 * b) * (exp(-1.25 / 40**4) - exp(-1.25 / 0.3**4))
    assert sea.hs_spectrum(0.5, None) == pytest.approx(4 * sqrt(energy))


def test_spreading_either_side_of_peak():
    assert sea.spreading_s(1, 2) == pytest.approx(10 / 32)  # half frequency, fifth power
    assert sea.spreading_s(8, 2) == pytest.approx(10 / 32)  # four times, inverse power 5/2


def test_crossing_seas():
    # Two perpendicular trains, energies in ratio 9:16. A half wavelength
    # east reverses the first, a full wavelength north keeps the second.
    rows = [(3, 1, 0, 0.25, 0), (4, 0, 1, 2, 0)]
    assert sea.correlation(rows, 4 * pi, pi) == pytest.approx((16 - 9) / 25)
    norm = hypot(9, 16)
    assert sea.mean_direction(rows) == pytest.approx((9 / norm, 16 / norm))
    # Energy per frequency favours the longer wave (9 / 0.5 > 16 / sqrt(2)).
    assert sea.peak_wavelength(rows) == pytest.approx(8 * pi)


def test_oblique_wave_at_a_moving_phase():
    # At (4, 2) the distance along the wave is 4 m. Two seconds
    # at 1 rad/s cancel that spatial phase, leaving pi/6.
    rows = [(3, 0.6, 0.8, 0.5, pi / 6, 1)]
    assert sea.height(4, 2, 2, rows) == pytest.approx(1.5)
    assert sea.slope(4, 2, 2, rows) == pytest.approx((0.45 * sqrt(3), 0.6 * sqrt(3)))
    # Downward acceleration at the crest is amplitude times omega squared.
    assert sea.acceleration(0, 0, 0, [(3, 1, 0, 0.5, pi / 2, 3)]) == pytest.approx(27)
    assert sea.acceleration(0, 0, 0, [(3, 1, 0, 0.5, pi / 2)]) == pytest.approx(3 * 9.81 / 2)


def test_wave_energy_and_diagonal_lag():
    # Doubling amplitude quadruples energy. Tripling frequency costs
    # a factor three, so the shorter wave still wins 4:3.
    rows = [(1, 1, 0, 0.1, 0), (2, 0, 1, 0.9, 0)]
    assert sea.peak_wavelength(rows) == pytest.approx(2 * pi / 0.9)
    # Project (3, 4) onto its own direction. Five metres at pi/5 rad/m
    # take the wave exactly out of phase.
    assert sea.correlation([(2, 0.6, 0.8, pi / 5, 0)], 3, 4) == pytest.approx(-1)
    assert sea.omega(4 / 9.81) == pytest.approx(2)


def test_one_third_of_the_way_from_calm_to_rough():
    # Beaufort 4 is one step up from 3 on the way to 6.
    assert motion.targets("WIND", 4) == pytest.approx(
        dict(roll=(2 * 1.25 + 4) / 3, pitch=(2 * 0.45 + 1.5) / 3, heave=0.6))
    assert motion.swell_height("WIND", 4) == pytest.approx((2 * 0.3 + 1.2) / 3)


def test_phase_at_an_offset_hull():
    wave = motion.Wave(1, 0.6, 0.8, 4 / 9.81, 0.2)
    assert wave.period == pytest.approx(pi)  # omega = sqrt(g k) = 2
    m = motion.raw([wave], 10, 4, centre=(3, 4), roll_period=pi)
    phase = 5 * 4 / 9.81 + 0.2  # centre lies 5 m along the wave
    assert m.heave.terms[0][2] == pytest.approx(phase)
    # Slopes lead height by pi/2. With phase decreasing in time, add
    # another quarter turn for roll at resonance. Pitch has T = 6.5 s.
    assert m.roll.terms[0][2] == pytest.approx(phase + pi)
    ratio = 6.5 / pi
    lag = atan2(0.5 * ratio, 1 - ratio**2)
    assert m.pitch.terms[0][2] == pytest.approx(phase + pi / 2 + lag)


def test_track_projects_velocity_onto_bow_and_port():
    # Displacement (12, 4) in two seconds less current (1, -1) gives
    # (5, 3) m/s. Bow and port are (3, 4)/5 and (-4, 3)/5.
    track = wake.track([1, 3], [2, 14], [1, 5], atan2(4, 3), current=(1, -1))
    assert track.u == pytest.approx([27 / 5] * 2)
    assert track.v == pytest.approx([-11 / 5] * 2)


def test_ahead_in_a_cross_current():
    # At 10 knots, a 1 m/s following current and 2 m/s to port
    # leave (4.14444, -2) m/s relative to the water. Rotate by the heading.
    tr = wake.ahead([0, 2], [10, 10], heading=atan2(4, 3), current=(1, 2))
    forward = 10 * 0.514444 - 1
    assert tr.ox[-1] == pytest.approx(2 * (0.6 * forward + 1.6))
    assert tr.oy[-1] == pytest.approx(2 * (0.8 * forward - 1.2))


def test_halfway_through_the_wake_fade():
    # Halfway from 0.5 to 2 knots, blend ground and water speeds equally.
    assert wake.shown_speed(3, 1.25) == pytest.approx((1.25 * 0.514444 + 3) / 2)
    # Halfway between the drift limits (in sine), the trail starts
    # halfway back. Project 15 m along the hull and half the 2 m half-beam.
    side = (sin(radians(10)) + sin(radians(45))) / 2
    forward = sqrt(1 - side**2)
    _, _, lead = wake.seen(side, forward, wake.Hull(length=20, hb=2))
    assert lead == pytest.approx(15 * forward + side)


def test_period_ignores_the_water_level():
    # Up through the mean of 10 at samples 1, 3 and 5, half a second apart.
    assert motion.mean_period([9, 11] * 3, 0.25) == pytest.approx(0.5)
