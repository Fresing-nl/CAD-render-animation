"""Cut from test_fast3axis_hole.py by task 0877a (pieces of at most 5 minutes): the second half of the frames.
Set-up and the check: test_fast3axis_hole.py."""

import os
import numpy as np
import pytest
bpy = pytest.importorskip("bpy")
mf = pytest.importorskip("manifold3d")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import animation, gcode, machining, toolpath  # noqa: E402
HERE = os.path.dirname(__file__)

from test_fast3axis_hole import (PIECES, check_piece, scene)  # noqa: E402,F401
SPLIT_FROM = "test_fast3axis_hole"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("piece", range(PIECES // 2, PIECES))
def test_no_column_of_the_block_is_dropped(scene, piece):
    check_piece(scene, piece)
