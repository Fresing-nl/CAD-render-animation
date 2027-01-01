"""1019a. A turn at the crank, wheel travel and the joint plan."""
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F, truck_rig


def test_reverse():
    lay = F.FRAME.layout(V.new("truck", design="truck_long_round"))
    motion = truck_rig.drive(lay, 1, gear=-3)
    assert motion["wheel_rl"] == pytest.approx(-1 / (3 * 2.6))
