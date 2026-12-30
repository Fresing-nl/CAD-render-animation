"""Trains, the frame (cut from test_train_frame.py by task 0904d: pieces of at most 5 minutes): one quarter of the sorts of rail vehicle, each
drawn inside its size and its limits. The check: test_train_frame.py."""

import pytest

pytest.importorskip("bpy")

from test_train_frame import PIECES, STARTS, check_drawn        # noqa: E402

SPLIT_FROM = "test_train_frame"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("i", STARTS[0::PIECES])
def test_a_sort_is_drawn_inside_its_size_and_its_limits(i):
    check_drawn(i)
