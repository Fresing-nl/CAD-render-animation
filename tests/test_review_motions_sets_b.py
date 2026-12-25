"""Task 0779 (cut from test_review_motions.py by task 0877a: pieces of at most 5 minutes): no false alarm on
a third of the tour sets. The check, the known remarks and the set-up: test_review_motions.py."""

import math
import os
import pytest
bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import build, joints, lead_motions, tour  # noqa: E402
from fresing_render.blender import review_motions as M  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.core import review_checks as C  # noqa: E402
from fresing_render.core import review_store as S  # noqa: E402

from test_review_motions import (_clean, addon, check_no_false_alarm)  # noqa: E402,F401
SPLIT_FROM = "test_review_motions"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("set_id", sorted(tour.SETS)[1::3])
def test_no_false_alarm_on_the_tour_sets(set_id, tmp_path):
    check_no_false_alarm(set_id, tmp_path)
