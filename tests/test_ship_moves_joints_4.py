"""Baked ship joints, group 4 of 6 (1042c)."""
import pytest

from test_ship_moves_joints import check_joints, ships

SPLIT_FROM = "test_ship_scene"
SECS = 150


@pytest.mark.parametrize("design,own", ships(4))
def test_every_ship_has_the_same_joints_at_every_level(design, own, tmp_path):
    check_joints(design, own, str(tmp_path))
