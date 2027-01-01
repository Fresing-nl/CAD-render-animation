"""More cab sizes for driver. Share the same measurements and assertions."""

SECS = 280      # until a run has recorded it (task 1022)
import pytest

from test_cab_driver import CABS, check_fit_and_readings

SPLIT_FROM = "test_cab_driver"


@pytest.mark.parametrize("kind,size", CABS[8:])
def test_fit_and_readings(kind, size):
    check_fit_and_readings(kind, size)
