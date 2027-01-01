"""Task 0891d: the boom lifts close up: smooth where they are smooth, light enough. Cut off from ``test_machine_boom_lifts_any`` for its time."""
import os
import sys

import pytest
from test_machine_boom_lifts import STARTS

from fresing_render.core.vehicles import kit

SPLIT_FROM = "test_machine_boom_lifts"


@pytest.mark.parametrize("start", STARTS)
def test_smooth_and_light_enough_close_up(start):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
    import smooth_check as SC
    parts = SC.parts_of(start)
    assert kit.triangles(parts) <= 200_000
    faults, _left = SC.check(parts)
    assert len(faults) < 20, "\n".join(f.text() for f in faults)
    assert not [f.text() for f in faults if f.piece in ("HOOD", "BOOM", "RISER BOOM", "JIB BOOM", "TURNTABLE", "CHASSIS", "COUNTERWEIGHT", "RIM") and f.kind != "edge" and f.much > 10]
