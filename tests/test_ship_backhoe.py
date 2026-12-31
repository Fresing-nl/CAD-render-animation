"""0890e4 · backhoe_dredger, backhoe_plant, backhoe_arm, backhoe_legs, backhoe_deck and backhoe_scow."""
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F


@pytest.mark.parametrize("length", (35.87, 48, 72))
def test_supported(length):
    sp = B.new("offshore", design="backhoe_dredger", length=length)
    lay = F.FRAME.layout(sp)
    assert not lay.clashes
    assert lay.hull_module.id == "walking_pontoon"
    assert [p.module.id for p in lay.puts] == ["backhoe"]
