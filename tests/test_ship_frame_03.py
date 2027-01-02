"""Ship frame checks by design, group 3 of 12 (1042c)."""
import pytest

from test_ship_frame import HullChecks, designs
from test_ship_frame_b import OutfitChecks

SPLIT_FROM = "test_ship_frame"
SECS = 190  # estimate until the first recorded run


@pytest.mark.parametrize("design", designs(3))
class TestShip(HullChecks, OutfitChecks):
    pass
