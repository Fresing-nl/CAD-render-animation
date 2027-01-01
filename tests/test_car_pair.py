"""1042g · Exercise new vehicles through the same catalogue as Add vehicle."""
import pytest
import numpy as np

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, parts


def test_estate():
    sp = V.new("car", design="car_estate")
    assert V.design_of(sp).frame.full
    assert not V.problems(sp)
