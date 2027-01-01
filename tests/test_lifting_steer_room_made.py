"""0847f. Steering room at the limits of Make a crane."""

SECS = 160      # until a run has recorded it (task 1022)
import pytest

pytest.importorskip("OCP")
pytest.importorskip("bpy")
from test_lifting_mobile_look import CORNERS, P, mobile  # noqa: E402
from test_lifting_steer_room import touches  # noqa: E402

SPLIT_FROM = "test_lifting_steer_room"


@pytest.mark.parametrize("key", CORNERS)
def test_a_made_crane_steers_freely(key):
    c = P.to_class("AT", CORNERS[key](), "MADE")
    root, L = mobile.build(c)
    assert touches(c, root, L.pts["axles"]) == set()
