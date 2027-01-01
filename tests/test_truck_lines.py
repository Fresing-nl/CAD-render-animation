"""1019a. Service connections on assembled trucks, in truck metres."""
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F


def test_engine_needs_both_legs():
    from fresing_render.core.vehicles import lines
    net = lines.truck(F.FRAME.layout(V.new("truck", design="truck_long_round")))
    del net.lines["coolant return"]
    assert any("coolant return" in why for why in net.check())
