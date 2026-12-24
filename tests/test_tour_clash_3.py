"""Task 0067 (cut from test_tour_clash.py by task 0877a: pieces of at most 5 minutes): the animations of one
seventh of the tour sets clash-checked. The check and its set-up: test_tour_clash.py."""

import glob
import os
import time
import pytest
import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)
bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import animation, clash, tour  # noqa: E402
from fresing_render.core import clash as core  # noqa: E402

from test_tour_clash import (addon, check_counted, check_set, sets_of)  # noqa: E402,F401
SPLIT_FROM = "test_tour_clash"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("sid", sets_of(2))
def test_tour_set_has_no_clash(sid, tmp_path):
    check_set(sid, tmp_path)


def test_every_set_was_checked(request):
    check_counted(request)
