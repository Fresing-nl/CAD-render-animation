"""Cut from test_lifting_make_app_kb_b.py by task 0877a (pieces of at most 5 minutes): its long set."""

from __future__ import annotations

import pytest
pytest.importorskip("bpy")
pytest.importorskip("OCP")
import lifting_make_app as MA  # noqa: E402

from test_lifting_make_app_kb_b import (addon)  # noqa: E402,F401
SPLIT_FROM = "test_lifting_make_app_kb_b"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("i", [3])
def test_made_kb_crane_in_the_app(i, tmp_path):
    values = MA.sets("KB", 1)[i]
    MA.assert_ok(MA.check_one("KB", 1 * MA.SETS_PER_FILE + i, values, tmp_path))
