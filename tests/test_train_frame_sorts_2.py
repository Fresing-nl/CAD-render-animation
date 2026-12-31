"""Rail vehicles drawn inside their size and their limits, file 2 of the sorts (task 1027): which ones says ``train_sorts.py``."""
import pytest

pytest.importorskip("bpy")

from test_train_frame import STARTS, drawn_inside                                    # noqa: E402
import train_sorts                                                                   # noqa: E402

SPLIT_FROM = "test_train_frame"


@pytest.mark.parametrize("i", train_sorts.part(2, STARTS))
def test_a_sort_is_drawn_inside_its_size_and_its_limits(i):
    drawn_inside(i)
