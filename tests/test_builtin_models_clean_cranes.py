"""Cut from test_builtin_models_clean.py by task 0877a (pieces of at most 5 minutes): every built-in crane's own
model has no part drawn into another. The loads, the check itself and the app's check stay there."""

from __future__ import annotations

import os
import sys
import tempfile
import pytest
pytest.importorskip("OCP")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "tools"), HERE]
import model_overlaps as MO  # noqa: E402
from fresing_render.lifting_model import classes as C  # noqa: E402

SPLIT_FROM = "test_builtin_models_clean"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("name", list(C.CLASSES))
def test_a_built_in_crane_has_no_parts_drawn_into_each_other(name):
    assert MO.crane(name) == []
