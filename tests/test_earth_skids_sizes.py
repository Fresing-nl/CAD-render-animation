"""Clearance at custom dimensions."""

SECS = 161      # until a run has recorded it (task 1022)
import pytest
import test_earth_skids as T

SPLIT_FROM = "test_earth_skids"


@pytest.mark.parametrize('kind', [*T.KINDS, 'skid_steer', 'track_loader'])
def test_longer_shorter_wider_and_narrower_ones_stay_clear(kind):
    T.longer_shorter_wider_and_narrower_ones_stay_clear(kind)


def test_a_skid_steer_s_wheels_closer_together_stay_clear_of_the_ledge():
    T.a_skid_steer_s_wheels_closer_together_stay_clear_of_the_ledge()
