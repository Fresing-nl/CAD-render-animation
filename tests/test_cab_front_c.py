"""More cab sizes for front. Share the same measurements and assertions."""

SECS = 109      # until a run has recorded it (task 1022)
import pytest

from test_cab_front import CABS, check_front_sets

SPLIT_FROM = "test_cab_front"


@pytest.mark.parametrize("kind,size", CABS[13:])
def test_front_sets(kind, size):
    check_front_sets(kind, size)
