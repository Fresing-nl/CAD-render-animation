"""Clearances on 500 random trucks using the original choices."""

SECS = 153      # until a run has recorded it (task 1022)

import pytest
from test_truck_frame import check_clearances

SPLIT_FROM = "test_truck_frame"


@pytest.mark.parametrize("current", [False])
def test_no_two_things_stand_in_one_place(current):
    check_clearances(current)
