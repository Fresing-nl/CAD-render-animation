"""0825c – rendered plates at zero wear and fully worn."""

SECS = 139      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from test_gear_close_beams import check_paint, spread

SPLIT_FROM = "test_gear_close_beams"


@pytest.mark.parametrize("k", range(5))
def test_nothing_worn_is_left_when_new(k, tmp_path):
    check_paint(k, tmp_path)


def test_a_shared_shape_is_as_worn_as_the_thing_that_shows_it(tmp_path):
    from fresing_render.blender import gear_close_looks as BC
    look = BC.mats()[0]
    new, a = spread(look, "New", tmp_path, "copy")
    worn, b = spread(look, "Worn", tmp_path, "copy")
    assert worn > 5 * new and np.abs(a - b).max() > 0.05
