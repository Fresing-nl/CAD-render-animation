"""1017j. Check the installed power train under stepped and conventional floors."""

SECS = 149      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import numpy as np
import pytest

from test_cab_joined import tree
from fresing_render.core.vehicles import kit, modular, spec, truck_frame as F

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


@pytest.mark.parametrize("motor", ["six_13", "six_16", "v8_16"])
def test_pump_elbow_meets_return_hose_on_both_floors(motor):
    """Use the same engine twice so a cached port from the other floor cannot pass."""
    inlets = {}
    for kind, stepped in (("long_round", False), ("long_square", True)):
        sp = spec.new("truck", design="truck_" + kind, seed=3, quality="full")
        layout = F.FRAME.layout(spec.change(sp, engine=motor))
        engine, cooler = [p for p in layout.drive.pieces(full=True) if p.kind in ("engine", "cooling")]
        port = next(q[1:] for q in cooler.v.ports if q[0] == "water_in")
        inlets[kind] = port
        joint = np.array(port) + cooler.at
        assert cooler.v._got.get("low_elbow", False) is stepped
        if motor != "v8_16":  # The V8 always has the longer elbow.
            assert engine.v._got.get("low_elbow", False) is stepped
        for p, name in ((engine, "WATER PIPE"), (cooler, "WATER HOSE")):
            # Check the caps before mesh reduction removes their centres.
            with kit.at_level("close"):
                parts = p.module.make(p.v.at(modular.level_of(p.module, "full"), True)).parts
            if p is engine:
                fan = tree([q for q in parts if q.name == "FAN BLADE"], p.at)
            water = [q for q in parts if q.name == name]
            assert not fan.overlap(tree(water, p.at)), (kind, name)
            # Both capped tubes have a vertex at the joint. Ports round to 0.1 mm.
            assert min(np.linalg.norm(q.V + p.at - joint, axis=1).min()
                       for q in water) < .0002, (kind, name)
    if motor == "v8_16":
        assert inlets["long_square"] == inlets["long_round"]
    else:
        assert inlets["long_square"][0] < inlets["long_round"][0]
