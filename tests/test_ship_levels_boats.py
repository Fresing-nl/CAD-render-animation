"""1042c: a change in the design list must not rotate these boats out of the animation checks."""
import pytest

from test_ship_levels import _through_all_levels
from test_ship_moves import ship
from test_ship_scene import app, parts, scene  # noqa: F401

SPLIT_FROM = "test_ship_levels"
SECS = 65


@pytest.mark.parametrize("design,joints", [
    ("canoe", ("paddle_aft", "paddle_fore")),
    ("crew_small_waterplane", ("mob",)),
    ("ctv_axe_bows_2", ("mob", "door_engine_p", "door_engine_s")),
    ("lifeboat_closed", ("door_stern", "hatch_top")),
])
def test_keys_and_attachments_survive_light(scene, design, joints):  # noqa: F811
    root = _through_all_levels(scene, ship(design), 1042, "near")
    got = parts(root)
    for name in joints:
        assert got[name].animation_data.action
