"""The large, many-windowed cases of 1018c at all four levels with the combined close details."""
import pytest
from test_building_draw import STYLES, check_kinds

SPLIT_FROM = "test_building_draw"


@pytest.mark.parametrize("style", STYLES)
def test_large_kinds_at_every_level(style):
    check_kinds(style, large=True)
