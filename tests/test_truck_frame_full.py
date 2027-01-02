"""1017d. Check installed parts and routes, including repeated placements."""
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F


def truck(cab="site", **options):
    sp = V.new("truck", design="truck_"+cab, quality="full", seed=3)
    return F.FRAME.layout(V.change(sp, **options) if options else sp)


def rail(lay):
    return next(p for p in lay.full_pieces() if p.kind == "rails")


def test_map_changes_with_equipment():
    a = truck(axles="6x4", body="flat")
    b = truck(axles="6x4", body="flat", crane="loader", crane_size="m")
    first, second = rail(a), rail(b)
    assert "installation" in second.v._got
    assert "installation" not in next(p.v._got for p in b.pieces() if p.kind == "rails")
    assert first.key != second.key
    space = second.v.installation
    assert {q[0] for q in space["boxes"]} >= {"loader", "leg", "tank", "flat", "shaft_1"}
    assert space["runs"] != first.v.installation["runs"]
