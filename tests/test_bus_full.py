"""The first two Full interiors. Measures refer to the placed geometry in metres."""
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


def test_all_seated_poses_rest_on_cloth_and_clear_the_rigid_shell():
    from mathutils.bvhtree import BVHTree
    from fresing_render.core.vehicles.bus_inside import people, seats

    def tree(parts):
        verts, faces = [], []
        for p in parts:
            faces.extend((p.T + len(verts)).tolist())
            verts.extend(p.V.tolist())
        return BVHTree.FromPolygons(verts, faces, all_triangles=True)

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
    assert min(p.V[:, 2].min() for p in ramp.parts) == pytest.approx(.20, abs=.015)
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
    assert len(posed) == sum(2 if p.module.id == "travel" else 1 for p in ps if p.module.id in ("rack", "kitchen", "toilet", "travel"))
