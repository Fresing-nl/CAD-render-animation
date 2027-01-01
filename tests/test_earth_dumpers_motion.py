"""Dumper motion and end positions."""

SECS = 93      # until a run has recorded it (task 1022)
import pytest
import test_earth_dumpers as T

SPLIT_FROM = "test_earth_dumpers"


@pytest.mark.parametrize('kind', ('rigid_dumper', 'track_dumper_cab_10t', 'site_dumper_dual'))
def test_the_new_ones_stand_clear_at_every_end(kind):
    T.the_new_ones_stand_clear_at_every_end(kind)


@pytest.mark.parametrize('kind', sorted(T.MOVES))
def test_what_moves_and_that_it_is_not_offered_yet(kind):
    T.what_moves_and_that_it_is_not_offered_yet(kind)
