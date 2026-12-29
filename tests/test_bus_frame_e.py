"""Cut from test_bus_frame_c.py by task 0888d (pieces of at most 5 minutes): the same limits for the double-deckers and the old buses."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

import test_bus_frame_c as C                                         # noqa: E402

SPLIT_FROM = "test_bus_frame_c"                                      # a lane run that picks that file picks this one too


def test_every_part_keeps_its_limit():
    assert C.over(C.LARGE) == []


def test_the_far_shape_is_as_large_as_the_bus():
    C.far_as_large("double_coach")
