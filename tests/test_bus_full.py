"""The first two Full interiors. Measures refer to the placed geometry in metres."""

SECS = 20      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bus_frame as F, modular, spec


def layout(kind, **more):
    sp = V.new("bus", design="bus_" + kind, seed=3)
    return F.FRAME.layout(V.change(sp, quality="full", **more))


def model(p):
    return modular.model_of(p, "full", False, F.BUDGET)


@pytest.mark.parametrize("kind", ["city", "coach"])
def test_full_interior(kind):
    q = layout(kind)
    assert spec.is_full(q.sp)
    assert all(not p.module.full for p in q.pieces() if p.kind in ("inside", "seat"))
    ps = q.full_pieces()
    seats = [p for p in ps if p.kind == "seat" and p.v.stand >= 0]
    m = model(seats[0])
    assert {"BEARER", "SEAT SEAM", "STITCH", "SEAT SHELL"} <= {p.name for p in m.parts}
    assert all(np.isfinite(p.V).all() for p in m.parts)
    if kind == "coach":
        rack = next(p for p in ps if p.module.id == "rack")
        assert min(a.V[:, 2].min() for a in model(rack).parts) - (q.level.floor + q.level.seats) > 1.43


def tree(parts):
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for p in parts:
        faces.extend((p.T + len(verts)).tolist())
        verts.extend(p.V.tolist())
    return BVHTree.FromPolygons(verts, faces, all_triangles=True)


def test_all_seated_poses_rest_on_cloth_and_clear_the_rigid_shell():
    from fresing_render.core.vehicles.bus_inside import people, seats

    for t in ("city", "coach"):
        ps = layout(t, people="full").full_pieces()
        row = model(next(p for p in ps if p.kind == "seat" and p.v.stand > 0))
        cloth = tree([a for a in row.parts if a.name == "SEAT"])
        hard = tree([a for a in row.parts if a.name in ("SEAT SHELL", "SEAT BEAM", "BEARER")])
        for who in range(people.SEATED):
            body = tree([people.solid(m, r).moved(t=(0, seats.Y[0], 0)) for m, r in people.figure(who, 10, t)])
            assert body.overlap(cloth), (t, who)
            assert not body.overlap(hard), (t, who)


def test_gate_entry_and_tip_seat():
    q = layout("city")
    sp = V.change(q.sp, cab_gate=75, access_ramp=100, tip_seat=50)
    assert sp["open"] == "all"
    assert not V.change(sp, open="closed")["access_ramp"]
    q = F.FRAME.layout(sp)
    ps = {p.module.id: p for p in q.full_pieces()}
    ramp = model(ps["ramp"])
    assert min(p.V[:, 2].min() for p in ramp.parts) == pytest.approx(.21, abs=.01)
    assert max(p.V[:, 1].max() for p in ramp.parts) > 2.16
    driver = model(ps["driver"])
    assert {"brake", "accelerator", "cab_gate", "lift"} <= driver.doors.keys()
    assert {"SPEEDOMETER TICK", "TACHOMETER TICK"} <= {p.name for p in driver.parts}
    assert sorted(q.shares().values()) == [.5, .75, 1.]


def test_coach_service_and_split_pose():
    sp = V.change(layout("coach").sp, inside=("toilet", "kitchen", "table"))
    q = F.FRAME.layout(V.change(sp, bin_lid=85, tray=35, wc_door=80, galley=65))
    ps = q.full_pieces(True)
    posed = q.shares()
    keys = set()
    for i, fitting, name in (("luggage_room", "MATTRESS", ""), ("rack", "BIN LINER", "bin_lid"),
                             ("kitchen", "DRAIN PIPE", "galley"), ("toilet", "BOWL", "wc_door"), ("travel", "NET EDGE", "tray")):
        p = next(p for p in ps if p.module.id == i and p.module.full)
        m = modular.placed(modular.model_of(p, "full", True, F.BUDGET), p)
        assert any(a.name == fitting for a in m.parts)
        if name:
            assert all(posed[n] == q.sp[name] / 100 for n in m.doors)
            keys.update(m.doors)
    assert len(keys) == 5
    assert len(posed) == sum(2 if p.module.id == "travel" else 1 for p in ps if p.module.id in ("rack", "kitchen", "toilet", "travel") and p.turn[0] == 1)


def test_full_only_on_the_pair_and_only_applicable_choices():
    assert not spec.can_be_full(V.new("bus", design="bus_double_coach"))
    assert "access_ramp" not in layout("city", door_more="single").sp
    assert "tip_seat" not in layout("city", inside=()).sp
    assert "wc_door" not in layout("coach", inside=("table",)).sp


def test_sweep_ramp_past_step_and_table_past_partition():
    from fresing_render.core.vehicles.parts import opened

    for kind, choices, moving, obstacles in (
        ("city", dict(open="all"), "ramp", ("DOOR STEP", "STEP EDGE", "DOOR LEAF")),
        ("coach", dict(inside=("table",)), "travel", ("DRIVER WALL", "DRIVER WALL GLASS")),
    ):
        q = layout(kind, **choices)
        ps = q.full_pieces(True)
        fixed = [a for p in ps if p.kind == "door" or p.module.id == "driver" for a in modular.placed(model(p), p).parts if a.name in obstacles]
        assert fixed
        wall = tree(fixed)
        if kind == "coach":
            reverse = next(p for p in ps if p.module.id == moving and p.turn[0] == -1)
            assert not model(reverse).doors
        p = next(p for p in ps if p.module.id == moving and p.turn[0] == 1)
        m = modular.placed(model(p), p)
        leaves = [a for a in m.parts if a.node in m.doors]
        assert leaves
        for f in np.linspace(0, 1, 25):
            assert not tree(opened(leaves, m.doors, dict.fromkeys(m.doors, f))).overlap(wall), (kind, f)


def test_reader_text_faces_the_passenger_on_both_sides():
    for traffic in ("left", "right"):
        ps = layout("city", traffic=traffic).full_pieces()
        p = next(p for p in ps if p.module.id == "pole" and p.v.what == "reader")
        placed = modular.placed(model(p), p)
        letters = next(a for a in placed.parts if a.name == "READER STATUS")
        # O comes before K as seen from the door, facing the aisle.
        assert (letters.V[-1, 0] - letters.V[0, 0]) * p.turn[1] < 0
