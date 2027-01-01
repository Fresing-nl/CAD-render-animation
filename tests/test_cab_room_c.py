"""Check every local mesh in its installed position and against its neighbours."""

SECS = 177      # until a run has recorded it (task 1022)
import pytest

from test_cab_room import ALL, RoomGeometry, shape  # noqa: F401

SPLIT_FROM = "test_cab_room"


@pytest.mark.parametrize("kind,size", ALL[6:12])
class TestRoomGeometry(RoomGeometry):
    pass
