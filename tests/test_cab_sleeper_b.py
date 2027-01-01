"""More cab sizes for sleeper. Share the same measurements and assertions."""

SECS = 112      # until a run has recorded it (task 1022)
import pytest

from test_cab_sleeper import CABS, check_all_furniture_fits

SPLIT_FROM = "test_cab_sleeper"


@pytest.mark.parametrize("kind,size", CABS[4:11])
def test_all_furniture_fits(kind, size):
    check_all_furniture_fits(kind, size)
