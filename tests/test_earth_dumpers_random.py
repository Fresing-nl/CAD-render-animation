"""Dumper clearance at random combinations of sizes."""

SECS = 256      # until a run has recorded it (task 1022)
import pytest
import test_earth_dumpers as T

SPLIT_FROM = "test_earth_dumpers"


@pytest.mark.parametrize('kind', sorted(T.MOVES))
def test_random_ones_stand_clear(kind):
    T.random_ones_stand_clear(kind)
