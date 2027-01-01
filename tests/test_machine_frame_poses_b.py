"""Task 0891d: random machines of every kind in random poses, nothing through anything else: other half of the kinds (the other: ``test_machine_frame_poses_a``)."""
import pytest
from test_machine_frame import OTHER_KINDS, nothing_stands_in_something_else

SPLIT_FROM = "test_machine_frame"


@pytest.mark.parametrize("design", OTHER_KINDS[1::2])
def test_nothing_stands_in_something_else(design):
    nothing_stands_in_something_else(design)
