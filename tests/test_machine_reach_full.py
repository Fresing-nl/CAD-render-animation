"""1042d · The two trial machines. Dimensions in tasks/1042/d/REF.md."""

SECS = 31      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import machine_frame as F, modular, spec


@pytest.mark.parametrize("kind, node", [("reach_truck", "tray"), ("reach_stacker", "hood_l")])
def test_service_parts_only_in_full(kind, node):
    sp = next(iter(F.starts(kind).values()))[1]
    assert spec.can_be_full(sp) and not spec.is_full(sp)
    assert spec.is_full({**sp, "quality": "full"})
    for split in (False, True):
        lay = F.FRAME.drawn(sp, split)
        assert any(p.node == node for p in modular.pieces_at(lay, "full"))
        for level in modular.LEVELS:
            assert all(p.node != node for p in modular.pieces_at(lay, level))


def test_drawer_clears_the_post_before_the_cells_leave():
    lay = F.FRAME.layout(F.starts("reach_truck")["reach_1_6t"][1])
    rig = lay.rig
    assert rig.solve({"battery": 20}).M["tray"][1, 3] == 0
    assert rig.solve({"battery": 100}).M["tray"][1, 3] > 1.15
    assert np.isclose(lay.plan.face - lay.plan.rear, 1.293, rtol=.02)
