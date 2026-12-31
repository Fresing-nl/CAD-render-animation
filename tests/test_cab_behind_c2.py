"""1017c2 – real mounts on every cab, including crew doors and open running boards."""

SECS = 216      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit, cab_room as room, kit, looks, modular, spec, truck_frame
from fresing_render.core.vehicles.parts import opened

ALL = [(c.id, s.id) for c in cab_kit.cabs().values() for s in c.sizes]
SLOTS = ("behind_door", "behind_roof", "behind_steps")
SETS = ("work", "comfort", "show")


def test_three_independent_choices():
    for slot in SLOTS:
        assert {m.choice for m in room.SHELF.list("inner") if m.slot == slot} == {slot + "_" + s for s in SETS}
    sp = spec.new("truck", design="truck_long_round", seed=3, quality="full")
    pick = dict(zip(SLOTS, (i + "_" + s for i, s in zip(SLOTS, SETS))))
    sp = spec.change(sp, **pick)
    sp = spec.change(sp, behind_door_finish="body")
    lay = truck_frame.FRAME.layout(sp)
    assert not lay.inner[1]
    assert {s.place.slot: s.part.choice for s in lay.inner[0] if s.place.slot in SLOTS} == pick
    assert next(s.v.finish for s in lay.inner[0] if s.place.slot == "behind_door") == "body"
    assert all(p.kind != "behind" for p in lay.pieces())


def mounts(r, style):
    want = {i: i + "_" + style for i in SLOTS}
    stands, refused = room.filled(r, want)
    assert not refused
    parts = [st for st in stands if st.place.slot in want]
    assert {st.place.slot for st in parts} == set(want)
    assert {st.place.on for st in parts} == {"cab", "frame", *r.doors}
    return parts


@pytest.mark.parametrize("kind,size", ALL[:5])
def test_sets_fit(kind, size):
    check_sets_fit(kind, size)


def check_sets_fit(kind, size):
    # Drive changes neither the mounting holes nor the routes on a pair of doors.
    for style in SETS:
        left, right = (room.room(kind, size, drive) for drive in ("left", "right"))
        lhs, rhs = mounts(left, style), mounts(right, style)
        assert [s.v.key() for s in lhs] == [s.v.key() for s in rhs]
        total = 0
        for st in lhs:
            m = st.part.make(st.v.at("full", True))
            assert room.misplaced(st.part, st.place, left, st.v, model=m) == []
            assert all(p.mat in looks.KEYS and p.name.isupper() for p in m.parts)
            assert all(np.isfinite(p.V).all() and np.isfinite(p.N).all() for p in m.parts)
            assert 0 < kit.triangles(m.parts) <= modular.FULL_MOST["behind"]
            total += kit.triangles(m.parts) * (2 if st.place.pair else 1)
            if st.place.slot == "behind_door":
                # Real hardware, not scaled to the length of the door.
                head = next(p for p in m.parts if p.name == "HINGE BOLT")
                assert np.ptp(head.V[:, 2]) == pytest.approx(.013, abs=.002)
                assert -.52 <= m.doors["lift"].far[2] < -.10
                assert len([p for p in m.parts if p.name == "REGULATOR PULLEY"]) == 4
            if st.place.slot == "behind_steps":
                assert st.place.on == "frame"
                assert sum(p.name == "TREAD TAB" for p in m.parts) == 2 * len(st.v.treads)
                assert sum(p.name == "STEP LIGHT" for p in m.parts) == int(not st.v.open_steps)
            if st.place.slot == "behind_roof":
                assert m.doors["vent"].far == -12
                assert m.doors["vent"].pivot[0] == pytest.approx(st.v.vent[0] + st.v.vent[1] / 2, abs=.02)
        # Leave at least five eighths of the shared budget to the five front slots.
        assert total <= 250_000 * 3 / 8


@pytest.mark.parametrize("kind,size", [("long_round", "sleeper"), ("electric", "low_entry"), ("town", "crew"), ("old_bonnet", "day")])
def test_closed_hardware_and_wires(kind, size):
    from mathutils.bvhtree import BVHTree
    for st in mounts(room.room(kind, size), "show"):
        m = st.part.make(st.v.at("full", True))
        for p in m.parts:
            assert not kit.loops(kit.weld(p.V, p.T)[1]), p.name
        # Both sockets even with the skins and frame out of the picture.
        hosts = {"DRUM DRIVE CABLE": ("REGULATOR PULLEY", "LIFT DRUM"), "MOTOR WIRE": ("DOOR CONNECTOR", "MOTOR PLUG"),
                 "RELEASE CABLE": ("LOCK CASE", "RELEASE SOCKET"), "ROOF WIRE": ("MARKER SOCKET", "MARKER SOCKET"),
                 "STEP LIGHT WIRE": ("STEP CONNECTOR", "LAMP TERMINAL")}
        for p in m.parts:
            if p.name in hosts:
                for pt, name in zip(p.V[-2:], hosts[p.name]):
                    faces = [BVHTree.FromPolygons(q.V.tolist(), q.T.tolist(), all_triangles=True) for q in m.parts if q.name == name]
                    assert min(tree.find_nearest(pt)[3] for tree in faces) < .014, (p.name, name)


def test_panes_follow_lifts_and_the_right_leaf_in_a_split_truck():
    sp = spec.new("truck", design="truck_town", cab="crew", seed=3, quality="full")
    lay = truck_frame.FRAME.layout(sp)
    pieces = [p for p in lay.full_pieces() if p.kind in ("cab", "behind")]
    core = next(p for p in pieces if p.kind == "cab")
    baked = modular.model_of(core, "full", True, truck_frame.BUDGET)
    for p in baked.parts:
        if p.name in ("DOOR GLASS", "ROOF HATCH"):
            assert p.node in baked.doors and p.node.endswith((".lift", ".vent"))
    m = modular.joined(pieces, [], "full", True, truck_frame.BUDGET)
    glass = [p for p in m.parts if p.name == "DOOR GLASS"]
    assert len(glass) == 4
    assert {m.doors[p.node].on for p in glass} == {"door_fl", "door_fr", "door_rl", "door_rr"}
    assert [p.node for p in m.parts if p.name == "ROOF HATCH"] == ["behind_roof.vent"]
    assert len([p for p in m.parts if p.name == "STEP LIGHT"]) == 2
    for p in glass:
        assert p.node.endswith(".lift")
        joint = m.doors[p.node]
        leaf = m.doors[joint.on]
        assert leaf.far * p.V[:, 1].mean() < 0
        for f in (0., .5, 1.):
            moved = opened([p], m.doors, {p.node: f, joint.on: f})[0]
            assert np.allclose(moved.V[:, 2], p.V[:, 2] + f * joint.far[2])
            assert np.allclose(np.linalg.norm(moved.V[:, :2] - leaf.pivot[:2], axis=1),
                               np.linalg.norm(p.V[:, :2] - leaf.pivot[:2], axis=1))


def test_low_entry_pockets_clear_the_service_pressings():
    from mathutils.bvhtree import BVHTree

    sp = spec.new("truck", design="truck_electric", cab="low_entry", seed=3, quality="full")
    pieces = [p for p in truck_frame.FRAME.layout(sp).full_pieces() if p.kind in ("cab", "behind")]
    m = modular.joined(pieces, [], "full", True, truck_frame.BUDGET)

    def mesh(name, node):
        p = next(p for p in m.parts if p.name == name and p.node == node)
        return BVHTree.FromPolygons(p.V.tolist(), p.T.tolist(), all_triangles=True)

    for node in ("door_fl", "door_fr"):
        assert not mesh("DOOR LINING POCKET", node).overlap(mesh("DOOR SERVICE PRESSING", node))
    lid = next(p for p in m.parts if p.name == "ROOF HATCH")
    raised = opened([lid], m.doors, {lid.node: 1.})[0]
    assert raised.V[:, 2].mean() > lid.V[:, 2].mean() + .04
