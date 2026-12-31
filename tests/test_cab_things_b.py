"""More cab sizes with all the personal things and plates fitted."""

SECS = 255      # until a run has recorded it (task 1022)
import pytest

from test_cab_things import CABS, accessory_model, check_mounts, inside_count  # noqa: F401

SPLIT_FROM = "test_cab_things"


@pytest.mark.parametrize("kind,size", CABS[6:13])
@pytest.mark.parametrize("side", ("left", "right"))
def test_every_mount_and_cab(kind, size, side, accessory_model, inside_count):
    check_mounts(kind, size, side, accessory_model, inside_count)
