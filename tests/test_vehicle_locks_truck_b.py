"""0932 – the lock sweep, split by vehicle kind for the test runners."""

SECS = 213      # until a run has recorded it (task 1022)
from test_vehicle_locks import check_locks, repeat_draws  # noqa: F401

SPLIT_FROM = "test_vehicle_locks"


def test_truck_locks():
    check_locks("truck", range(25, 50))
