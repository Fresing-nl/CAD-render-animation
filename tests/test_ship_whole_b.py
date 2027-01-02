"""The Close-up plating of every ship (1042c)."""
import pytest

from test_ship_whole import check_visible_hull, frame

SPLIT_FROM = "test_ship_whole"
SECS = 165


@pytest.mark.parametrize("design", sorted(frame._TYPES))
def test_visible_hull_is_closed(design):
    check_visible_hull(design, "close")
