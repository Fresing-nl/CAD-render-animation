"""Cut from test_bus_frame_d.py by task 0888d (pieces of at most 5 minutes): the double-deckers and the old buses drawn whole."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

import test_bus_frame_d as D                                         # noqa: E402

SPLIT_FROM = "test_bus_frame_d"                                      # a lane run that picks that file picks this one too


@pytest.mark.parametrize("t", [t for t in D.TYPES if t.startswith(("double", "old"))])
def test_a_whole_bus_keeps_the_rules(t, tmp_path):
    D.whole(t, str(tmp_path))
