"""1017d. Check installed parts and routes, including repeated placements."""

SECS = 150  # Full truck meshes, until the first timed run (1022)

import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F


def truck(cab="site", **options):
    sp = V.new("truck", design="truck_" + cab, quality="full", seed=3)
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


@pytest.mark.parametrize(
    "cab,options",
    [
        ("long_round", {}),
        ("town", {"body": "box", "rear": ["lamps", "tail_lift"]}),
        ("long_square", {"left": ["gas"], "right": ["gas"]}),
        ("old_bonnet", {"drive": "right"}),
        ("electric", {"engine": "electric_axle", "axles": "4x2"}),
        ("site", {"axles": "8x4", "body": "tipper"}),
        ("site", {"axles": "6x4", "body": "flat", "crane": "loader", "crane_size": "m"}),
    ],
)
def test_installed_circuits(cab, options):
    from fresing_render.core.vehicles import lines, modular

    lay = truck(cab, **options)
    p = rail(lay)
    net = lines.truck(lay)
    assert not net.check()
    assert "compressor discharge" in net.lines
    assert "charging bridge" in net.lines
    for i in range(len(lay.xs)):
        for side in ("left", "right"):
            for name in ("branch", "pickup", "brake", "speed"):
                assert f"axle{i + 1}.{side} {name}" in net.lines
    model = modular.model_of(p, "full", True, F.BUDGET)
    names = {q.name for q in model.parts}
    assert {"LOOM CLIP", "AIR DRYER", "SERVICE MANIFOLD", "BULKHEAD UNION"} <= names
    assert min(q.V[:, 2].min() for q in model.parts) + lay.frame_z > 0.09
    assert ("COMPACT SILENCER" in names) == (cab != "electric")
    if cab == "town":
        assert "LIFT FEED" in names
    if cab == "long_square":
        assert "GAS SUPPLY" in names
    if lay.tractor:
        assert "TRAILER FEED" in names


@pytest.mark.parametrize("hand", [1, -1])
def test_drag_link_and_motor_lead_at_both_stops(hand):
    import numpy as np

    from fresing_render.core import vehicle_rig
    from fresing_render.core.vehicles import lines, modular, truck_rig

    lay = truck(axles="8x4", body="tipper", **({"drive": "right"} if hand < 0 else {}))
    ps = [p for p in lay.full_pieces() if p.kind in ("axle", "wheel")]
    m = modular.joined(ps, [], "full", True, F.BUDGET)
    nodes = {p.node for p in m.parts}
    assert {"axle1.drag", "axle1.pitman", "axle2.track_rod"} <= nodes
    assert {q.name for q in m.parts} >= {"BRAKE PAD", "PULSE RING", "ABS PICKUP", "STEERING SERVO", "SERVO LOOM"}
    assert all(q.node.endswith(("L", "R", "beam")) for q in m.parts if q.name == "ABS PICKUP")
    assert all(
        q.node in a.wheels.values()
        for a in lay.axle_list()
        for q in m.parts
        if q.name == "PULSE RING" and abs(q.V[:, 0].mean() - a.x) < 0.2
    )
    spec, plan = truck_rig.running_gear(lay, nodes, m.doors)
    (_, a, b), side = spec["drag_link"]
    assert hand == side
    net = lines.truck(lay)
    for k in range(8):
        steer = (-1 if k < 4 else 1) * vehicle_rig.largest_steer(spec)
        travel = [[ax["travel"][k % 2], ax["travel"][(k // 2) % 2]] for ax in spec["axles"]]
        pose = truck_rig.pose(spec, plan, truck_rig.drive(lay, 1.0, steer=steer), travel, steer=steer)
        for pt, node in [(a, "pitman"), (b, "knuckle." + ("L" if hand > 0 else "R"))]:
            assert np.allclose((pose["axle1." + node] - pose["axle1.drag"]) @ np.append(pt, 1), 0)
        assert not net.posed(pose).check()
        assert min(q.V[:, 2].min() for q in truck_rig.moving_lines(net, pose)) > 0.05


def test_small_rim_and_tail_lift_clear_the_services():
    from fresing_render.core import build_check
    from fresing_render.core.vehicles import modular

    lay = truck("town", body="box", rear=["tail_lift", "lamps"])
    pieces = [p for p in lay.full_pieces() if p.kind in ("axle", "wheel", "rails") or p.module.id == "tail_lift"]
    parts = modular.joined(pieces, [], "full", True, F.BUDGET).parts
    by_name = {}
    for i, p in enumerate(parts):
        by_name.setdefault(p.name, []).append(build_check._Part(i, p))

    def clear(first, second):
        for a in first:
            for b in second:
                for x in by_name[a]:
                    for y in by_name[b]:
                        if (x.hi > y.lo).all() and (x.lo < y.hi).all():
                            assert not x.tree.overlap(y.tree), (a, b)

    clear(("LIFT RAM",), ("AIR MAIN", "FRAME LOOM", "TAIL LOOM"))
    clear(("DRAG LINK",), ("SENSOR CABLE",))
    clear(("RIM",), ("CALIPER BRIDGE", "PAD RETAINER"))
    clear(
        ("ENCODER TOOTH", "PULSE RING", "BRAKE DISC"),
        ("STEERING ARM", "STEERING HORN", "KNUCKLE", "KNUCKLE ARM", "BRAKE PAD", "ADJUSTER CASE", "ABS PICKUP"),
    )


def test_short_pusher_uses_the_bay_behind_the_last_drive():
    from fresing_render.core.vehicles import frame_room, lines

    lay = truck("long_round", axles="6x2_pusher", wheelbase=3.8)
    v = rail(lay).v
    x, length, offset = frame_room.reservoirs(v)
    # Both caps and two 28 mm straps need straight barrel between them.
    assert length >= 0.28
    assert x < lay.xs[-1][0] - 0.29
    assert x - length - 0.16 > -v.length
    assert 0.108 < offset < 0.16
    assert not lines.truck(lay).check()
