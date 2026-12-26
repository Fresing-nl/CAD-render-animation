"""Cut from test_lifting_cranes_own_poses.py by task 0877a (pieces of at most 5 minutes): the CC cranes'
own poses go no deeper. The set-up, the KB cranes and the animation: test_lifting_cranes_own_poses.py."""

from __future__ import annotations

import pytest
pytest.importorskip("bpy")
import lifting_rig as LR  # noqa: E402

from test_lifting_cranes_own_poses import (CLASSES, addon, check_no_deeper)  # noqa: E402,F401
SPLIT_FROM = "test_lifting_cranes_own_poses"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("name", [n for n in CLASSES if n.startswith("CC")])
def test_own_poses_go_no_deeper(name, tmp_path):
    check_no_deeper(name, tmp_path)
