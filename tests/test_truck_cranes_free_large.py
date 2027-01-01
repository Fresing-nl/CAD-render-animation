"""What hangs on the truck's five largest loader cranes lies free of their booms (tasks 0883j, 0897a): the checks of ``test_truck_cranes_free.py``."""
from __future__ import annotations

SECS = 1061      # until a run has recorded it (task 1022)

import pytest

pytest.importorskip("bpy")

from test_truck_cranes_free import SIZES, at_work, jib, stowed                             # noqa: E402

SPLIT_FROM = "test_truck_cranes"  # a lane run that picks that file picks this one too


@pytest.mark.parametrize("size", SIZES[5:])
def test_the_stowed_hook_lies_free(size):
    stowed(size)


@pytest.mark.parametrize("size", SIZES[5:])
def test_the_jib_lies_free_beside_the_boom(size):
    jib(size)


@pytest.mark.parametrize("size", SIZES[5:])
def test_at_work_nothing_hangs_in_the_boom(size):
    at_work(size)
