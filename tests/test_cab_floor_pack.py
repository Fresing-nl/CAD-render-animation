"""1017j. Check the installed power train in the three stepped footwells."""

SECS = 149      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import pytest

from test_cab_joined import tree
from fresing_render.core.vehicles import modular, spec, truck_frame as F

SPLIT_FROM = "test_cab_joined"


@pytest.mark.parametrize("kind,size", [("town", "crew"), ("site", "day"), ("long_square", "high")])
def test_floor_over_engine_and_header_tank(kind, size):
    sp = spec.new("truck", design="truck_" + kind, seed=3, quality="full")
    layout = F.FRAME.layout(spec.change(sp, cab=size, cab_set="show"))
    groups = {}
    for p in layout.full_pieces():
        if p.kind not in ("engine", "cooling") and p.prefix not in ("in_floor.", "in_tunnel."):
            continue
        model = modular.model_of(p, "full", True, F.BUDGET)
        groups[p.prefix if p.kind == "inside" else p.kind] = tree(model.parts, p.at)
        if p.kind == "engine":
            fan = tree([q for q in model.parts if q.name == "FAN BLADE"], p.at)
        if p.kind == "cooling":
            hoses = tree([q for q in model.parts if q.name == "WATER HOSE"], p.at)
    for lower in ("engine", "cooling"):
        for upper in ("in_floor.", "in_tunnel."):
            assert not groups[lower].overlap(groups[upper]), (lower, upper)
    assert not fan.overlap(hoses)
