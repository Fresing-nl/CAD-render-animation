"""1019c. Count all placed triangles on the Full trucks."""

SECS = 106      # until a run has recorded it (task 1022)
import pytest

from test_truck_integration_close import CABS, check_detail_limit

SPLIT_FROM = "test_truck_integration"


@pytest.mark.parametrize("cab", [*CABS, "loaded_crane"])
def test_full_limit(cab, tmp_path):
    check_detail_limit(cab, "full", 1500000, tmp_path)
