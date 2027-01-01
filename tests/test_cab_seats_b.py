"""More cab sizes for seats. Share the same measurements and assertions."""

SECS = 229      # until a run has recorded it (task 1022)
import pytest

from test_cab_seats import CABS, check_fit_and_travel

SPLIT_FROM = "test_cab_seats"


@pytest.mark.parametrize("kind,size", CABS[6:13])
def test_fit_and_travel(kind, size):
    check_fit_and_travel(kind, size)
