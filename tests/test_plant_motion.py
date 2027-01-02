"""1047a. Pure motion rules and the evaluated plant geometry."""
import numpy as np
import pytest

from fresing_render.core import plant_motion as motion


def test_front_travels_downwind_and_leaves_a_quiet_wake():
    t = np.linspace(0, 8, 201)
    np.testing.assert_allclose(motion.gust(t, 0), motion.gust(t+1, motion.FRONT_SPEED))
    assert np.ptp(motion.gust(t, 0)) > .5
    plants = np.array([[3., 0, 0], [3, 10, 0], [.51, 0, 0]])
    screen, room = motion.shelter(plants, np.ones(3), [((-.5, -2, 0), (.5, 2, 3))])
    assert screen[0, 0] > .5 and screen[1, 0] < .1
    assert room[2] < .011 and room[0] > .5
    assert motion.profile("box_hedge", "shrubs").flex < motion.profile("reed", "herbs").flex
    assert motion.profile("litter", "herbs").flex == 0


def test_recovery_second_pass_tracks_and_air():
    t = np.linspace(0, 6, 121)
    pushes = [(10, 1., 0., 1.), (20, 1., 0., 1.)]
    once = motion.response(t, pushes, True)
    twice = motion.response(t, pushes + [(68, 1., 0., 1.)], True)
    assert once[0, 0] == 0 and once[16, 0] == 1
    assert .1 < once[40, 0] < .9 and once[-1, 0] < .05
    assert twice[-1, 0] > .85
    assert motion.response(t, [(15, 0., 0., 2.)], True)[-1, 2] == 2
    assert motion.response(t, pushes, False)[21:, 0].min() < -.1
    assert motion.response(t, [(10, .3, 0, 0), (68, .25, 0, 0)], True)[-1, 0] < .05
