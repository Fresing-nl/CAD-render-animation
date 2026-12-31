"""More cab sizes for behind c2. Share the same measurements and assertions."""

SECS = 103      # until a run has recorded it (task 1022)
import pytest

from test_cab_behind_c2 import ALL, check_sets_fit

SPLIT_FROM = "test_cab_behind_c2"


@pytest.mark.parametrize("kind,size", ALL[5:12])
def test_sets_fit(kind, size):
    check_sets_fit(kind, size)
