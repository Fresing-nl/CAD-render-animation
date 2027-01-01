"""Every choice of every tool drawn, within its limits (cut from ``test_machine_tools``: too long for one file, task 0891d)."""
import pytest
import test_machine_tools as T

SPLIT_FROM = "test_machine_tools"


@pytest.mark.parametrize("machine,tool", T.OTHERS)
def test_every_choice_of_a_tool_can_be_drawn_and_is_light(machine, tool):
    T.every_choice_of_a_tool_can_be_drawn_and_is_light(machine, tool)
