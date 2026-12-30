"""Nothing of a tool hangs in the air or lies in another sheet's plane; broom and plough on the ground (cut from ``test_machine_tools``: too long for one file, task 0891d)."""
import pytest
from test_machine_tools import F, FINE, M, PAIRS, SEEN, choices, loose, twins, with_tool

SPLIT_FROM = "test_machine_tools"


@pytest.mark.parametrize("machine,tool", PAIRS)
def test_no_two_sheets_lie_in_one_plane(machine, tool):
    bad = {}
    for what, s in [("as it is", with_tool(machine, tool)), *choices(with_tool(machine, tool))]:
        for pc in F.FRAME.layout(s).pieces():
            if pc.kind != "tool" and pc.module.id not in ("quick", "hitch"):
                continue
            k = ("twins", pc.module.id, pc.v.key())
            if k not in SEEN:
                SEEN[k] = twins(M.model_of(pc, "near", False, F.BUDGET))
            bad.update({(pc.module.id, *q): round(x, 2) for q, x in SEEN[k].items()})
    assert not bad


@pytest.mark.parametrize("machine,tool", PAIRS)
def test_nothing_of_a_tool_hangs_in_the_air(machine, tool):
    assert {n: d for n, d in loose(F.FRAME.layout(with_tool(machine, tool))) if n not in FINE} == {}


@pytest.mark.parametrize("machine,tool", [p for p in PAIRS if p[1] in ("broom", "plough")])
def test_a_broom_and_a_plough_stand_on_the_ground(machine, tool):
    q = F.FRAME.layout(with_tool(machine, tool))
    low = min(p.V[:, 2].min() for pc in q.pieces() if pc.kind == "tool" for p in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts)
    assert abs(low) < .02
