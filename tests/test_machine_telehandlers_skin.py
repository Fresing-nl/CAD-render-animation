"""Task 0891d: the skin of telehandlers on a fixed frame close up (cut from ``test_machine_telehandlers``: too long for one file)."""
import pytest
from test_machine_telehandlers import drawn, kit, smooth_check

SPLIT_FROM = "test_machine_telehandlers"


@pytest.mark.parametrize("i", ("compact_6m", "farm_7m"))                   # one that is quick to make and one that is not: the others were looked at by hand (REF-telehandlers.md)
def test_its_surfaces_stay_smooth(i):
    P = drawn(i, "close").parts
    assert kit.triangles(P) <= 200000
    got, _out = smooth_check.check(P)
    painted = [q for q in got if P[q.index].mat == "body"]
    assert len(got) <= 40 and len(painted) <= 20 and max([q.much for q in painted if q.kind != "edge"] or [0]) < 10, "\n".join(q.text() for q in [*painted, *got][:20])
