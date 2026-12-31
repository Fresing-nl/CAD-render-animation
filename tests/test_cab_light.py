"""Task 1017a: no light through a joint of a cab at "Full", from 40 directions all round, every kind and size."""

SECS = 203      # until a run has recorded it (task 1022)
import os
import sys

import bpy  # noqa: F401  (mathutils)
import pytest

from fresing_render.core.vehicles import cab_kit as K

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import cab_light  # noqa: E402

ALL = [(c.id, s.id) for c in K.cabs().values() for s in c.sizes]


@pytest.mark.parametrize("kind,size", ALL)
def test_no_light_through_a_joint(kind, size):
    g = cab_light.light(kind, size, "full", 1000)
    assert g.points > 200 and g.rays > 4000
    assert not g.nothing and not g.backs, g.where
