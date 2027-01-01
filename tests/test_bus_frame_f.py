"""Cut from test_bus_frame_d.py by task 0888d (pieces of at most 5 minutes): the double-deckers and the old buses drawn whole."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

import test_bus_frame_c as C                                         # noqa: E402
import test_bus_frame_d as D                                         # noqa: E402
import test_bus_old_double as O                                      # noqa: E402
from bus_shapes import drawn_once, over                              # noqa: E402,F401

SPLIT_FROM = "test_bus_frame_d"                                      # a lane run that picks that file picks this one too
LARGE = [t for t in D.TYPES if t not in D.SMALL]


@pytest.mark.parametrize("t", LARGE)
def test_every_part_keeps_its_limit(t):
    assert over(t) == []


@pytest.mark.parametrize("t", LARGE)
def test_a_whole_bus_keeps_the_rules(t, tmp_path):
    D.whole(t, str(tmp_path))


def test_the_far_shape_is_as_large_as_the_bus():
    C.far_as_large("double_coach")


@pytest.mark.parametrize("t", LARGE)
@pytest.mark.parametrize("level", ("close", "near", "light"))
def test_the_ends_meet_the_roof_at_every_level(t, level):
    O.ends_meet(t, level)


@pytest.mark.parametrize("t", LARGE)
def test_no_step_where_an_end_meets_the_side(t):
    O.no_step(t)


@pytest.mark.parametrize("t", LARGE)
def test_the_whole_bus_full_of_people_keeps_its_limit(t):
    D.filled(t)
