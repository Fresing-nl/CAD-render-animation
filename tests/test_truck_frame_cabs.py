"""Whole trucks with alternate cab designs, including their lamps and distant shapes."""

SECS = 194      # until a run has recorded it (task 1022)

import pytest
from test_truck_frame import WHOLE, check_whole

SPLIT_FROM = "test_truck_frame"


@pytest.mark.parametrize("cab,choices", WHOLE[1::2], ids=lambda x: x if isinstance(x, str) else "")
def test_a_whole_truck_keeps_the_rules(cab, choices, tmp_path):
    check_whole(cab, choices, tmp_path)
