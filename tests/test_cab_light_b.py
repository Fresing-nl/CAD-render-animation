"""Task 1017a: no light through a joint of a cab at "Full", where the doors are pieces of their own (they open then)."""

SECS = 64      # until a run has recorded it (task 1022)
import os
import sys

import bpy  # noqa: F401  (mathutils)
import pytest

from fresing_render.core.vehicles import cab_kit as K

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import cab_light  # noqa: E402

SPLIT_FROM = "test_cab_light"            # a lane run that picks that file picks this one too


@pytest.mark.parametrize("kind", list(K.cabs()))
def test_nor_where_the_doors_are_pieces_of_their_own(kind):
    """They open then: what is behind their joints is drawn in another way."""
    g = cab_light.light(kind, K.cabs()[kind].sizes[0].id, "full", 800, split=True)
    assert g.rays > 3000 and not g.nothing and not g.backs, g.where
