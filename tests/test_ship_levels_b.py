"""The other thirty ships of the fifty in test_ship_levels (1042c)."""
import pytest

from test_ship_levels import check_ten
from test_ship_scene import app, scene  # noqa: F401

SPLIT_FROM = "test_ship_moves"
SECS = 210


@pytest.mark.parametrize("ten", (0, 2, 3))
def test_fifty_random_ships_through_all_levels_lose_nothing(scene, ten):  # noqa: F811
    check_ten(ten)
