"""Truck bodies in every size, group 3."""

SECS = 228      # until a run has recorded it (task 1022)

import pytest
from test_truck_frame import BODIES, check_module

SPLIT_FROM = "test_truck_frame"


@pytest.mark.parametrize("role,i", BODIES[16:23], ids=lambda x: x)
def test_a_module_keeps_its_limits_in_every_size(role, i):
    check_module(role, i)
