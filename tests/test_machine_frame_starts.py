"""Task 0891a: every start is whole and waits for the owner; turned wheels clear the machine (cut from ``test_machine_frame``: too long for one file, task 0891d)."""
import pytest
from test_machine_frame import F, H, STARTS, V, lay, new

SPLIT_FROM = "test_machine_frame"


@pytest.mark.parametrize("i", STARTS)
def test_a_start_is_whole_and_waits_for_the_owner(i):
    label, sp = STARTS[i]
    assert V.problems(sp) == [] and label and not V.design_of(sp).offered
    assert {**V.read(V.write(sp)), "paint": 0} == {**sp, "paint": 0}


@pytest.mark.parametrize("i", ["forklift", "telehandler", "scissor", "wheel_loader"])
def test_turned_wheels_clear_the_machine(i):
    for size in F.module("machine", i).sizes:
        q = lay(new(i, size=size.id))
        mv = next((m for m in q.rig.moves if m.id == "steer"), None)
        for x in (mv.lo, mv.hi) if mv else ():
            assert H.hits(lay({**new(i, size=size.id), "to_steer": mv.on_step(x)})) == [], (size.id, x)
