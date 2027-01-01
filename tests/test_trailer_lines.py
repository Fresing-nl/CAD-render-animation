"""Trailer service lines and brackets, including the three reports in 1023."""

SECS = 20      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import pytest

from fresing_render.core import build_check, vehicles as V
from fresing_render.core.vehicles import spec, trailer_frame as F


@pytest.mark.parametrize("design", ["semi_tipper_round", "trailer_car_flat", "semi_tank_silo", "semi_curtain_long", "semi_low_deep"])
def test_lines_end_on_something_and_clear_the_frame(design):
    sp = V.new(spec.design(design).kind, design=design)
    model = F.make(sp, "close")
    assert not build_check.check(model, "close")
