"""Task 0891d: a narrow telehandler steers less or says why not (cut from ``test_machine_telehandlers``: too long for one file)."""
import pytest
from test_machine_telehandlers import F, H, NARROWEST, STARTS, V

SPLIT_FROM = "test_machine_telehandlers"


@pytest.mark.parametrize("i, size, width, wheelbase", NARROWEST)
def test_a_narrow_one_steers_less_or_says_why_not(i, size, width, wheelbase):
    """What it takes is clear of its own wheels, turned as far as they go."""
    for steer in ("all", "front"):
        sp = {**V.change(STARTS[i][1], size=size), "width": width, "wheelbase": wheelbase, "steer": steer}
        move = next(m for m in F.FRAME.layout(sp).rig.moves if m.id == "steer")
        q = F.FRAME.layout({**sp, "to_steer": move.hi})
        assert all(H.sentence(c.text) for c in q.clashes)
        assert q.clashes or [a for a in H.hits(q) if "TYRE" in a[0]] == [], (steer, move.hi)
