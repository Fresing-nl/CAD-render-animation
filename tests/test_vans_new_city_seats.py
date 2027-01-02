"""Task 0887b2: city van seats variants."""

SECS = 242      # until a run has recorded it (task 1022)
import pytest

from test_vans_new_city import check_build

SPLIT_FROM = "test_vans_new_city"


@pytest.mark.parametrize("size,more", (("l2", {"form": "crew"}), ("", {"form": "glazed"})))
def test_every_build(size, more):
    check_build(size, more)
