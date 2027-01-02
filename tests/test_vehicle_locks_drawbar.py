"""0932 – the lock sweep, split by vehicle kind for the test runners."""

SECS = 204      # until a run has recorded it (task 1022)
import pytest

from test_vehicle_locks import PIECES, check_locks, repeat_draws  # noqa: F401

SPLIT_FROM = "test_vehicle_locks"


@pytest.mark.parametrize("kind", PIECES["drawbar"])
def test_each_lock(kind):
    check_locks(kind)
