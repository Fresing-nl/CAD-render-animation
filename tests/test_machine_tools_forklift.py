"""The forklift's tools (task 1027: cut from ``test_machine_tools.py``, which has the checks themselves and the other machines)."""
import pytest

import test_machine_tools as T

SPLIT_FROM = "test_machine_tools"


@pytest.mark.parametrize("machine,tool", T.FORKLIFT)
def test_a_tool_stands_clear_and_moves_from_end_to_end(machine, tool):
    T.a_tool_stands_clear_and_moves_from_end_to_end(machine, tool)


@pytest.mark.parametrize("machine,tool", T.FORKLIFT)
def test_every_choice_of_a_tool_can_be_drawn_and_is_light(machine, tool):
    T.every_choice_of_a_tool_can_be_drawn_and_is_light(machine, tool)


@pytest.mark.parametrize("machine,tool", T.FORKLIFT)
def test_no_two_sheets_lie_in_one_plane(machine, tool):
    T.no_two_sheets_lie_in_one_plane(machine, tool)


@pytest.mark.parametrize("machine,tool", T.FORKLIFT)
def test_nothing_of_a_tool_hangs_in_the_air(machine, tool):
    T.nothing_of_a_tool_hangs_in_the_air(machine, tool)
