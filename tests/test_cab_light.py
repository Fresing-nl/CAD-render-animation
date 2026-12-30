"""Task 1017a: no light through a joint of a cab at "Full", from 40 directions all round, every kind and size."""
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


@pytest.mark.parametrize("kind", list(K.cabs()))
def test_nor_where_the_doors_are_pieces_of_their_own(kind):
    """They open then: what is behind their joints is drawn in another way."""
    g = cab_light.light(kind, K.cabs()[kind].sizes[0].id, "full", 800, split=True)
    assert g.rays > 3000 and not g.nothing and not g.backs, g.where
