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


@pytest.mark.parametrize("cab,options", [
    ("long_round", {}), ("town", dict(body="box", rear=["lamps","tail_lift"])),
    ("long_square", dict(left=["gas"],right=["gas"])),
    ("old_bonnet", dict(drive="right")),
    ("electric", dict(engine="electric_axle", axles="4x2")),
    ("site", dict(axles="8x4", body="tipper")),
    ("site", dict(axles="6x4",body="flat",crane="loader",crane_size="m")),
])
def test_installed_circuits(cab, options):
    from fresing_render.core.vehicles import lines, modular
    lay = truck(cab, **options)
    p = rail(lay)
    net = lines.truck(lay)
    assert not net.check()
    assert "compressor discharge" in net.lines
    assert "charging bridge" in net.lines
    for i in range(len(lay.xs)):
        for side in ("left","right"):
            for name in ("branch","pickup","brake","speed"):
                assert f"axle{i+1}.{side} {name}" in net.lines
    model = modular.model_of(p, "full", True, F.BUDGET)
    names = {q.name for q in model.parts}
    assert {"LOOM CLIP","AIR DRYER","SERVICE MANIFOLD","BULKHEAD UNION"} <= names
    assert min(q.V[:,2].min() for q in model.parts)+lay.frame_z > .09
    assert ("COMPACT SILENCER" in names) == (cab != "electric")
    if cab == "town":
        assert "LIFT FEED" in names
    if cab == "long_square":
        assert "GAS SUPPLY" in names
    if lay.tractor:
        assert "TRAILER FEED" in names
