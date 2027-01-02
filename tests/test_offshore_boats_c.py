"""More of the offshore sea trials, split for the test runners."""

SECS = 177      # until a run has recorded it (task 1022)
from test_offshore_boats import cases, made  # noqa: F401

SPLIT_FROM = "test_offshore_boats"

TestShips = cases("coaster_low", "coaster_box", "coaster_wide")
