"""Every choice of every tool drawn, within its limits (cut from ``test_machine_tools``: too long for one file, task 0891d)."""
import pytest
from test_machine_tools import F, PAIRS, choices, drawn, with_tool

SPLIT_FROM = "test_machine_tools"


@pytest.mark.parametrize("machine,tool", PAIRS)
def test_every_choice_of_a_tool_can_be_drawn_and_is_light(machine, tool):
    sp = with_tool(machine, tool)
    for what, s in [("as it is", sp), *choices(sp)]:
        lay = F.FRAME.layout(s)
        assert not lay.clashes, (what, [c.text for c in lay.clashes])
        for level, most in (("near", 60000), ("light", 6000)):
            got = [drawn(pc, level) for pc in lay.pieces()]
            assert sum(g[0] for g in got) <= most and not [b for g in got for b in g[1]], (what, level, sum(g[0] for g in got), [b for g in got for b in g[1]])
