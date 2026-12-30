"""Task 0891d: boom lifts in sizes of one's own, at any pose, and their skin close up (cut from ``test_machine_boom_lifts``: too long for one file)."""
import os
import random
import sys

import pytest
from test_machine_boom_lifts import F, H, STARTS, drawn, kit, layout, of, whole

SPLIT_FROM = "test_machine_boom_lifts"


@pytest.mark.parametrize("size,change", [(s, c) for s in ("bent 11", "bent 14", "straight 20", "old 12") for c in (.90, 1.10)])
def test_whole_in_a_size_of_its_own(size, change):
    n = layout(size)
    sp = of(size, wheelbase=round(n.wheelbase * change, 2), width=round(n.width * (2 - change), 2), top=round(n.top * change, 2))
    lay = F.FRAME.layout(sp)
    assert not lay.clashes, [c.text for c in lay.clashes]
    whole(lay)


@pytest.mark.parametrize("kind", ("boom_lift_bent", "boom_lift_straight", "boom_lift_old"))
@pytest.mark.parametrize("seed", range(4))
def test_whole_at_any_pose(kind, seed):
    rng = random.Random(f"{kind}{seed}")
    d = next(d for d in F.designs() if d.id == "machine_" + kind)
    for _ in range(40):
        lay = F.FRAME.layout(H.anyone(rng, [d], sizes=0, pose=.9))
        if not lay.clashes:
            whole(lay)
            return
        assert all(H.sentence(c.text) for c in lay.clashes)
    pytest.fail("no pose of forty goes")


@pytest.mark.parametrize("start", STARTS)
def test_smooth_and_light_enough_close_up(start):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
    import smooth_check as SC
    parts = SC.parts_of(start)
    assert kit.triangles(parts) <= 200_000
    faults, _left = SC.check(parts)
    assert len(faults) < 20, "\n".join(f.text() for f in faults)
    assert not [f.text() for f in faults if f.piece in ("HOOD", "BOOM", "RISER BOOM", "JIB BOOM", "TURNTABLE", "CHASSIS", "COUNTERWEIGHT", "RIM") and f.kind != "edge" and f.much > 10]


@pytest.mark.parametrize("size", ("bent 11", "bent 18", "straight 14", "straight 40", "old 12"))
def test_what_it_lets_one_do_is_over_the_ground(size):
    """Low poses at random: what is not refused is drawn over the ground, and no higher than it says."""
    r, went = random.Random(size), 0
    moves = {m.id: m for m in layout(size).rig.moves}
    for _k in range(60):
        pose = {k: r.uniform(m.lo, m.hi) for k, m in moves.items() if k != "riser"}
        pose["raise"] = r.uniform(moves["raise"].lo, moves["raise"].lo + 15)
        lay = layout(size, **{"to_" + k: round(v, 2) for k, v in pose.items()})
        if lay.clashes:
            continue
        lo, hi = drawn(lay)
        assert lo[2] > -.045 and hi[2] < lay.size().height + .12, pose
        went += 1
        if went == 6:
            return
    assert went
