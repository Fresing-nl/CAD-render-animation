"""Ship frame checks by design, group 8 of 12 (1042c)."""
import pytest

from test_ship_frame import HullChecks, designs
from test_ship_frame_b import OutfitChecks

SPLIT_FROM = "test_ship_frame"
SECS = 100  # estimate until the first recorded run


@pytest.mark.parametrize("design", designs(8))
class TestShip(HullChecks, OutfitChecks):
    pass
