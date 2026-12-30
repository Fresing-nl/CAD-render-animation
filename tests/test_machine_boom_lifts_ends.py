"""Task 0891d: boom lifts whole at both ends of every move, over the ground, as big as they say (cut from ``test_machine_boom_lifts``: too long for one file)."""
import pytest
from test_machine_boom_lifts import ENDS, F, IN_GROUND, REAL, STARTS, V, drawn, layout, refused, whole

SPLIT_FROM = "test_machine_boom_lifts"


@pytest.mark.parametrize("size,move", ENDS)
def test_whole_at_both_ends_of_every_move(size, move):
    q = {q.id: q for q in layout(size).rig.moves}[move]
    for x in (q.lo, q.hi):
        whole(layout(size, **{"to_" + move: x}))


@pytest.mark.parametrize("stand", ("half", "up", "out"))
@pytest.mark.parametrize("start", STARTS)
def test_ready_poses_go(start, stand):
    lay = F.FRAME.layout({**F.starts()[start][1], "stand": stand})
    assert not lay.clashes, [c.text for c in lay.clashes]


@pytest.mark.parametrize("start", STARTS)
def test_every_end_of_a_move_can_be_chosen(start):
    """A number dragged to its end from the driving pose: the machine stands ready for it, and stays the machine it is (not another size, not refused)."""
    sp = F.starts()[start][1]
    for m in F.FRAME.layout(sp).rig.moves:
        for x in (m.lo, m.hi):
            now = V.change(sp, **{"to_" + m.id: x})
            assert now["to_" + m.id] == x and not F.FRAME.layout(now).clashes
            assert {k for k in {*sp, *now} if now.get(k) != sp.get(k)} <= {"stand", *("to_" + q.id for q in F.FRAME.layout(sp).rig.moves)}


@pytest.mark.parametrize("size,pose", IN_GROUND, ids=[f"{s} {k}" for k, (s, _p) in enumerate(IN_GROUND)])
def test_no_part_of_the_arm_goes_into_the_ground(size, pose):
    """The level head, the nose, the jib's cylinder, the basket's mount – not only the basket's corners (found by the independent tester)."""
    assert any("in the ground" in t for t in refused(size, pose))


@pytest.mark.parametrize("size", REAL)
def test_no_longer_and_no_higher_than_it_says(size):
    """The loop over the controls, the boom's tail: in the size it gives, that a door is checked with."""
    lay = layout(size)
    lo, hi = drawn(lay, but=())
    s = lay.size()
    assert hi[2] < s.height + .04
    assert hi[0] - lo[0] < s.front - s.rear + .04 and hi[0] - lo[0] == pytest.approx(REAL[size][0], rel=.03)
