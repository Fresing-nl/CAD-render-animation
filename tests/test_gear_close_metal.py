"""0825c – rendered plates at zero wear and fully worn."""

SECS = 69      # until a run has recorded it (task 1022)
import pytest

from test_gear_close_beams import GC, check_paint

SPLIT_FROM = "test_gear_close_beams"


@pytest.mark.parametrize("k", range(5, GC.LOOKS))
def test_nothing_worn_is_left_when_new(k, tmp_path):
    check_paint(k, tmp_path)
