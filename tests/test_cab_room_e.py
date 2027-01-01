"""Room measurements against the built shell, and hinges inside two complete trucks."""

SECS = 143      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from test_cab_room import K, Model, R, kit, rbox

SPLIT_FROM = "test_cab_room"


@pytest.mark.parametrize("kind", ("town", "old_bonnet", "long_square"))
def test_the_number_is_where_the_lining_is(kind):
    """The numbers against the drawn cab: rays from its middle to the left meet the outside a little beyond the room's wall, the back wall and the roof too."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    size = K.cabs()[kind].sizes[-1].id
    r, ps = R.room(kind, size), K.cab(kind, size, "near").parts
    n = np.cumsum([0] + [len(p.V) for p in ps])
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + k for p, k in zip(ps, n)]).tolist(), all_triangles=True)

    def hits(at, way):
        out, at, way = [], Vector(at), Vector(way)
        while True:
            hit = tree.ray_cast(at, way)[0]
            if hit is None:
                return out
            out.append(hit)
            at = hit + way * 1e-4
    x = r.hip[0]
    for z in (r.floor + .5, r.floor + .9):
        out = hits((x, 0, z), (0, 1, 0))[-1].y
        assert .02 < out - float(r.across(x, z)) < .22, (z, out)
    up = hits((x, .1, r.eye[2]), (0, 0, 1))[-1].z
    assert .02 < up - float(r.above(x, .1)) < .45
    assert min(abs(q.z - r.floor) for q in hits((r.dash - .08, r.passenger[1], r.eye[2]), (0, 0, -1))) < .02


@pytest.mark.parametrize("stands", ("closed", "driver"))
def test_what_moves_in_a_part_goes_along_with_its_door(stands):
    """A latch in a door, a cap behind a lamp: left and right are two, each with a hinge of its own, and on an open door the latch is where the door is."""
    from fresing_render.core.vehicles import spec as SP, truck_frame as F

    def door(v):
        x = min(q for q, _z in v.outline) + .15
        return Model([rbox("TEST BEAM", "steel", (.10, .02, .06), (x, -.035, .75), .004, 1), rbox("TEST LATCH", "steel", (.05, .02, .05), (x, -.035, .95), .003, 1, "latch")],
                     doors={"latch": kit.Door((x, -.035, .95), "y", 25)})

    def lamp(v):
        return Model([rbox("TEST CAP", "black", (.01, .05, .05), (-.115, 0, v.high / 2), .002, 1, "cap")], doors={"cap": kit.Door((-.115, .025, v.high / 2), "z", 90)})
    mine = [R.Inner("test_latch", "Test latch", door, slot="behind_door", asks=("outline",), weight=9), R.Inner("test_cap", "Test cap", lamp, slot="behind_lamps", weight=9)]
    for m in mine:
        R.SHELF.add(m)
    try:
        m = F.make(SP.new("truck", design="truck_long_round", seed=2, quality="full", doors=stands), "full")
        latches, caps = [p for p in m.parts if p.name == "TEST LATCH"], [p for p in m.parts if p.name == "TEST CAP"]
        assert {p.node for p in latches} == {"behind_door.latch", "behind_door_r.latch"} and {p.node for p in caps} == {"behind_lamps.cap", "behind_lamps_r.cap"}
        assert m.doors["behind_door.latch"].on == "door_fl" and m.doors["behind_door_r.latch"].on == "door_fr"
        assert m.doors["behind_lamps.cap"].pivot[1] == pytest.approx(-m.doors["behind_lamps_r.cap"].pivot[1]) and m.doors["behind_lamps.cap"].far == -m.doors["behind_lamps_r.cap"].far
        for side in (1, -1):
            a, b = (next(p for p in m.parts if p.name == n and np.sign(p.V[:, 1].mean()) == side) for n in ("TEST BEAM", "TEST LATCH"))
            assert np.linalg.norm(a.V.mean(0) - b.V.mean(0)) == pytest.approx(.20, abs=.002)                               # together, wherever the door is
    finally:
        for m in mine:
            R.SHELF.drop(m.role, m.id)
