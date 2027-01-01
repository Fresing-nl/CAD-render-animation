"""Nothing of a tool hangs in the air or lies in another sheet's plane; broom and plough on the ground (cut from ``test_machine_tools``: too long for one file, task 0891d)."""
import pytest
import test_machine_tools as T

SPLIT_FROM = "test_machine_tools"


@pytest.mark.parametrize("machine,tool", T.OTHERS)
def test_no_two_sheets_lie_in_one_plane(machine, tool):
    T.no_two_sheets_lie_in_one_plane(machine, tool)


@pytest.mark.parametrize("machine,tool", T.OTHERS)
def test_nothing_of_a_tool_hangs_in_the_air(machine, tool):
    T.nothing_of_a_tool_hangs_in_the_air(machine, tool)
