"""Terminal tractor · sizes, parts and movements (0891e)."""

SECS = 234      # until a run has recorded it (task 1022)
import pytest

from port_checks import (  # noqa: F401
    test_every_size_and_look_goes_together_and_is_light,
    test_no_piece_is_thinned,
    test_nothing_stands_in_something_else_or_hangs_loose,
    test_every_movement_is_clear_at_both_ends,
)

SPLIT_FROM = "test_machine_port"


@pytest.fixture(params=["terminal_tractor"])
def kind(request):
    return request.param
