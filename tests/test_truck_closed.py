"""The closed truck bodies (task 0883g): every body at every look, its doors, its limits in triangles, the tail lifts, what goes with what."""
from __future__ import annotations

import itertools

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                       # noqa: E402
from fresing_render.core.vehicles import kit, modular, truck_frame as F   # noqa: E402

BODIES = ("box", "reefer", "curtain", "furniture", "beverage", "livestock")


def made(m, own, level, length=None, **facts):
    v = modular.values(m, own, {"bed": length or m.length[3], "cab_roof": 2.7, "frame_z": .95, **facts})
    v = modular.Values(m, {**v._got, "length": length or m.length[3]})
    with kit.at_level(level):
        got = m.make(v.at(level, False))
        return got, kit.light_only(got.parts) if level == "light" else got.parts, v


def looks(m):
    """Every pair of its choices once with the look, and all open states: not the whole product (seconds, not minutes)."""
    f = {q.id: q.ids() for q in m.fields if q.sort == "one"}
    for a, o in itertools.product(f["look"], f["open"]):
        yield {"look": a, "open": o, **{k: ids[-1 if o != "closed" else 0] for k, ids in f.items() if k not in ("look", "open")}}
    for k, ids in f.items():
        for i in ids:
            yield {k: i}


@pytest.mark.parametrize("i", BODIES)
@pytest.mark.parametrize("level, k", (("close", 0), ("near", 1), ("light", 2)))
def test_every_look_within_its_limit(i, level, k):
    m = F.module("body", i)
    for own in looks(m):
        got, parts, v = made(m, own, level, m.length[1])
        n = sum(len(p.T) for p in parts)
        assert n <= F.BUDGET["body"][k], (own, n)
        V_ = np.concatenate([p.V for p in parts])
        assert np.isfinite(V_).all()
        if own.get("open", "closed") == "closed":                            # it stays in the room it says it takes
            assert np.abs(V_[:, 1]).max() <= m.width(v) / 2 + .10, own
            assert V_[:, 2].max() <= m.high(v) + .02, own
            assert V_[:, 0].min() >= -v.length - .10, own
        assert len(got.boxes) * 12 <= F.FAR["body"], own


@pytest.mark.parametrize("i", BODIES)
def test_what_opens_moves(i):
    m = F.module("body", i)
    ids = [o for q in m.fields if q.id == "open" for o in q.ids()]
    shut, _, _ = made(m, {"open": "closed"}, "near")
    for o in ids[1:]:
        got, parts, _ = made(m, {"open": o, **({"side_door": "right"} if i in ("box", "reefer") else {})}, "near")
        assert not np.array_equal(np.concatenate([p.V for p in parts]).mean(0), np.concatenate([p.V for p in shut.parts]).mean(0)), (i, o)
        assert set(got.doors) <= {p.node for p in parts}, (i, o)


def test_open_leaves_lie_beside_the_body_and_do_not_cut_it():
    for i in ("box", "reefer", "curtain", "furniture"):
        m = F.module("body", i)
        _, parts, v = made(m, {"open": "rear"}, "near")
        leaf = np.concatenate([p.V for p in parts if p.node == "rear_door_l" and p.name == "BOX DOOR"])
        assert leaf[:, 1].min() > m.width(v) / 2 - .005 and leaf[:, 1].max() < m.width(v) / 2 + .20, i


def test_drop_sides_hang_outside():
    _, parts, _ = made(F.module("body", "curtain"), {"look": "boards", "open": "both"}, "near")
    side = np.concatenate([p.V for p in parts if p.name == "DROP SIDE" and p.node.endswith("_l")])
    assert side[:, 1].min() > 1.24 and side[:, 2].min() < -.3


def test_swinging_wall_clears_the_load():
    _, parts, _ = made(F.module("body", "beverage"), {"look": "swing", "open": "side", "cargo": "crates"}, "near")
    wall = np.concatenate([p.V for p in parts if p.name == "BOX WALL" and p.node == "wall_l"])
    load = max(p.V[:, 2].max() for p in parts if p.name == "CRATES")
    assert wall[:, 2].min() > load and wall[:, 1].max() > 2.0


def test_the_ramp_reaches_the_road():
    for f in (.85, .95, 1.05):
        _, parts, _ = made(F.module("body", "livestock"), {"open": "rear"}, "near", frame_z=f)
        low = min(p.V[:, 2].min() for p in parts if p.node in ("ramp", "ramp_toe", "toe"))        # (its end folds: a piece of its own)
        assert abs(low + f) < .09, (f, low)


@pytest.mark.parametrize("own, x, z", (
    ({"pose": "auto"}, .30, None), ({"pose": "level"}, 1.95, .192), ({"pose": "ground"}, 1.95, None), ({"kind": "under"}, .10, None), ({"kind": "under", "pose": "level"}, 1.50, .192)))
def test_tail_lift(own, x, z):
    m = F.module("thing", "tail_lift")
    for level, k in (("close", 0), ("near", 1), ("light", 2)):
        v = modular.values(m, own, {"frame_z": .95, "floor": .18, "rear_open": False})
        with kit.at_level(level):
            got = m.make(v.at(level, False))
            parts = kit.light_only(got.parts) if level == "light" else got.parts
        assert sum(len(p.T) for p in parts) <= F.BUDGET["thing"][k], (own, level)
        P = np.concatenate([p.V for p in parts])
        assert -P[:, 0].min() <= x and P[:, 2].min() >= -.95 and -P[:, 0].min() <= m.room(v) + .03, (own, level, P.min(0))
        if z:
            flat = next(p.V for p in parts if p.name == "LIFT PLATFORM")
            assert abs(flat[:, 2].max() - z) < .01


def truck(**choices):
    sp, said = V.change_said(V.new("truck", design="truck_town"), body=choices.pop("body"))
    for k, x in choices.items():
        sp, said = V.change_said(sp, **{k: x})
    return sp


@pytest.mark.parametrize("i", BODIES)
def test_on_a_truck(i):
    m = F.module("body", i)
    for L in (m.length[0], 6.0, m.length[1]):
        sp = truck(body=i, body_length=L)
        assert V.problems(sp) == []
    lay = F.FRAME.layout(sp)
    floor, = lay.floors()
    assert floor["z"] == pytest.approx(lay.frame_z + m.floor_at) and floor["x"][0] > floor["x"][1] and len(floor["strong"]) >= 6
    assert all(floor["x"][0] + .1 >= x >= floor["x"][1] - .1 for x, _y in floor["strong"])


def test_a_lift_goes_with_a_floor_and_not_with_a_ramp():
    sp = V.change(truck(body="box"), rear=["lamps", "tail_lift"])
    assert V.problems(sp) == [] and any(p.module.id == "tail_lift" for p in F.FRAME.layout(sp).pieces())
    assert "loading floor" in str(V.why_not(truck(body="livestock"), "rear", ["lamps", "tail_lift"]))


def test_a_cooler_over_the_cab_needs_room_and_says_so():
    low = V.why_not(truck(body="reefer"), "body_height", 2.2)
    assert "cooling unit over the cab" in str(low)
    under = truck(body="reefer", body_unit="under")
    assert any(p.module.id == "cooler" for p in F.FRAME.layout(under).pieces()) and V.problems(under) == []


def test_a_door_that_is_not_there_does_not_open():
    assert "no door in its side" in str(V.why_not(truck(body="box", body_side_door="none"), "body_open", "side"))


def test_a_new_truck_has_only_its_own_body_s_choices():
    for d in ("truck_long_round", "truck_electric", "truck_town"):
        sp = V.new("truck", design=d)
        names = {f.id for f in V.fields(sp)}
        assert not {n for n in sp if n.startswith("body_")} - names, d


def test_the_swinging_wall_opens_in_the_scene_too():
    """As moving parts (``parts=True``) every door turns about its own hinge the way ``parts.opened`` turns it."""
    from fresing_render.blender import vehicles as B
    from fresing_render.core.vehicles import parts
    import bpy
    from mathutils import Matrix, Vector
    door = kit.Door((0.0, 1.0, 2.0), "x", 90.0)
    p = kit.rbox("W", "body", (1, .02, 1.0), (0, 1.2, 1.5), 0, 0, "wall_l")
    q, = parts.opened([p], {"wall_l": door}, {"wall_l": 1.0})
    e = bpy.data.objects.new("hinge", None)
    e.rotation_euler = B.turned("x", 90.0, 1.0)
    M = Matrix.Translation(door.pivot) @ e.rotation_euler.to_matrix().to_4x4() @ Matrix.Translation([-c for c in door.pivot])
    assert np.allclose(np.array([M @ Vector(v) for v in p.V.tolist()]), q.V, atol=1e-5)
    assert q.V[:, 1].mean() > p.V[:, 1].mean()
