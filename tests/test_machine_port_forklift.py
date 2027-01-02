"""Container forklift · clearances and movements (0891e)."""

SECS = 192      # until a run has recorded it (task 1022)

import pytest

from port_checks import (  # noqa: F401
    test_nothing_stands_in_something_else_or_hangs_loose,
    test_every_movement_is_clear_at_both_ends,
)

SPLIT_FROM = "test_machine_port"


@pytest.fixture(params=["container_forklift"])
def kind(request):
    return request.param
