"""More cab sizes for trim. Share the same measurements and assertions."""

SECS = 181      # until a run has recorded it (task 1022)
import pytest

from test_cab_trim import CABS, check_fit_and_travel

SPLIT_FROM = "test_cab_trim"


@pytest.mark.parametrize("kind,size", CABS[14:])
@pytest.mark.parametrize("drive", ("left", "right"))
def test_fit_and_travel(kind, size, drive):
    check_fit_and_travel(kind, size, drive)
