"""1042g · Exercise new vehicles through the same catalogue as Add vehicle."""
import pytest
import numpy as np

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, parts


@pytest.mark.parametrize("kind", ["car","pickup"])
def test_catalogue(kind):
    sp = V.new(kind)
    assert V.design_of(sp).frame.full
    assert not V.problems(sp)
