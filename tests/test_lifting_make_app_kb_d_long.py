"""Cut from test_lifting_make_app_kb_d.py by task 0877a (pieces of at most 5 minutes): its long set."""

from __future__ import annotations

import pytest
pytest.importorskip("bpy")
pytest.importorskip("OCP")
import lifting_make_app as MA  # noqa: E402

from test_lifting_make_app_kb_d import (addon)  # noqa: E402,F401
SPLIT_FROM = "test_lifting_make_app_kb_d"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("i", [1])
def test_made_kb_crane_in_the_app(i, tmp_path):
    values = MA.sets("KB", 3)[i]
    MA.assert_ok(MA.check_one("KB", 3 * MA.SETS_PER_FILE + i, values, tmp_path))
