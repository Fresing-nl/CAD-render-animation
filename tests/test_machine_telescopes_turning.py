"""Task 0891d: the telehandlers whose upper part turns, at both ends of everything that moves (cut from ``test_machine_telescopes``: too long for one file)."""
import pytest
from test_machine_telescopes import POSES, lay, whole

SPLIT_FROM = "test_machine_telescopes"


@POSES
@pytest.mark.parametrize("i", ("rotating_16m", "rotating_30m"))
def test_nothing_through_each_other_and_nothing_in_the_air(i, pose):
    whole(lay(i, **pose))
