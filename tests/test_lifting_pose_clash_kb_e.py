"""Cut from test_lifting_pose_clash_kb.py by task 0877a (pieces of at most 5 minutes): a KB crane in its own
poses through the clash check. The set-up and the check: test_lifting_pose_clash_kb.py."""

from __future__ import annotations

import pytest
pytest.importorskip("bpy")
import lifting_rig as LR  # noqa: E402

from test_lifting_pose_clash_kb import (addon, check_fixed_hook, check_own_poses)  # noqa: E402,F401
SPLIT_FROM = "test_lifting_pose_clash_kb"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("name", ["KB-20"])
def test_every_own_pose_is_clean(name, tmp_path):
    check_own_poses(name, tmp_path)


@pytest.mark.parametrize("name", ["KB-20"])
def test_the_fixed_hook_hangs_free(name, tmp_path):
    check_fixed_hook(name, tmp_path)
