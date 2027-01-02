"""1023e. Inspect the actual Close-up parts, including repeated doors, before baking."""
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core import boats, build_check as check
from fresing_render.core.boats import ship_frame as frame


def drawing(kind, design, seed):
    # A new design can change both the default and the seeded choice within a kind.
    spec = boats.new(kind, design=design) if not seed else boats.random_spec(
        seed, {"kind": kind, "design": design})
    return frame.joined(frame.FRAME.layout(spec), "close", units=True)


@pytest.mark.parametrize("kind,design,seed,lines", [
    ("platform", "crane_platform", 0, ("CRANE WIRE",)),
    ("offshore", "service_ship", 0, ("CRANE HOSE",)),
    ("offshore", "hopper_dredger", 10231, ("FRAME ROPE", "HOIST ROPE", "FRAME HOSE", "PUMP HOSE", "GIRDER PIPE", "DECK PIPE")),
    ("cargo", "bulk_carrier", 0, ("CRANE WIRE", "COVER PIPE", "DECK PIPE", "BELL")),
    ("cargo", "tanker", 10231, ("DECK PIPE", "BELL")),
    ("carrier", "car_carrier", 0, ("RAMP WIRE", "WHISTLE", "DECK PIPE")),
    ("heavy", "heavy_transport", 10232, ("DOOR LEAF", "BELL", "DECK PIPE")),
])
def test_ship_connections(kind, design, seed, lines):
    model = drawing(kind, design, seed)
    assert set(lines) <= {p.name for p in model.parts}
    faults = check.inspect(model.parts, detailed=True)
    bad = [f for f in faults if f.names[0] in lines or set(f.names) in (
        {"CRANE BOOM", "CRANE CAB"}, {"CRANE BOOM", "CRANE CAB GLASS"},
        {"DOOR LEAF", "LAMP ARM"}, {"CABLE", "DECK BEAM"})]
    assert not bad, [(f.names, f.point) for f in bad]


def piece(kind, design, module):
    layout = frame.FRAME.layout(boats.new(kind, design=design))
    return next(p for p in layout.pieces() if p.module.id == module)


@pytest.mark.parametrize("kind,design,module,setting,angles", [
    ("platform", "crane_platform", "big_crane", "rest", (0, 20, 40, 60, 80)),
    ("cargo", "bulk_carrier", "cargo_crane", "lifted", (0, 20, 40, 60, 78)),
])
def test_wires_at_each_boom_angle(kind, design, module, setting, angles):
    from fresing_render.core.vehicles import kit

    p = piece(kind, design, module)
    for angle in angles:
        v = p.v.at("close", False)
        setattr(v, setting, angle)
        with kit.at_level("close"):
            model = p.module.make(v)
        assert any(q.name == "CRANE WIRE" for q in model.parts)
        faults = check.inspect(model.parts, detailed=True)
        assert not [f for f in faults if f.names[0] == "CRANE WIRE" or (
            "CRANE BOOM" in f.names and {"CRANE CAB", "CRANE CAB GLASS", "CRANE BED"}.intersection(f.names))], angle


@pytest.mark.parametrize("state", ["deck", "out", "dig"])
def test_hopper_connections_at_work(state):
    from fresing_render.core.vehicles import kit

    p = piece("offshore", "hopper_dredger", "suction_pipe")
    v = p.v.at("close", False)
    v.state = state
    with kit.at_level("close"):
        parts = p.module.make(v).parts
    names = {"FRAME ROPE", "HOIST ROPE", "FRAME HOSE", "PUMP HOSE", "JET PIPE"}
    assert names <= {q.name for q in parts}
    faults = check.inspect(parts, detailed=True, ground=-200.)
    assert not [f for f in faults if f.names[0] in names]


def test_ramp_down_and_doors_through_their_swing():
    spec = boats.new("carrier", design="car_carrier", hull_ramp="down", hull_side_ramp="down")
    layout = frame.FRAME.layout(spec)
    hull = frame.model_of(layout.hull_put, "close")
    assert any(p.name == "RAMP WIRE" for p in hull.parts)
    assert not [f for f in check.inspect(hull.parts, detailed=True) if f.names[0] == "RAMP WIRE"]
    bridge = frame.model_of(next(p for p in layout.pieces() if p.module.id == "car_bridge"), "close")
    parts = [p for p in bridge.parts if p.name in ("DOOR LEAF", "LAMP ARM")]
    assert {p.name for p in parts} == {"DOOR LEAF", "LAMP ARM"}
    for t in np.linspace(0, 1, 5):
        values = {key: m.lo + t * (m.hi - m.lo) for key, m in bridge.moves.items()}
        posed = check.posed(parts, bridge.moves, values)
        assert not [f for f in check.inspect(posed) if f.kind == "overlap"]


def test_boom_clears_cab_and_bed_through_travel():
    from mathutils.bvhtree import BVHTree

    model = frame.model_of(piece("platform", "crane_platform", "big_crane"), "close")
    parts = [p for p in model.parts if p.name in ("CRANE BOOM", "CRANE CAB", "CRANE CAB GLASS", "CRANE BED")]
    assert len({p.name for p in parts}) == 4
    move = model.moves["crane_boom"]
    for angle in np.linspace(move.lo, move.hi, 17):
        posed = check.posed(parts, model.moves, {"crane_boom": angle})
        trees = [(p.name, BVHTree.FromPolygons(p.V, p.T, all_triangles=True)) for p in posed]
        for name, fixed in trees:
            if name != "CRANE BOOM":
                assert not any(fixed.overlap(boom) for n, boom in trees if n == "CRANE BOOM"), (name, angle)
