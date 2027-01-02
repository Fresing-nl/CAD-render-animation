"""Container forklift · sizes and parts (0891e)."""

SECS = 132      # until a run has recorded it (task 1022)

import pytest

from port_checks import (  # noqa: F401
    test_every_size_and_look_goes_together_and_is_light,
    test_no_piece_is_thinned,
)

SPLIT_FROM = "test_machine_port"


@pytest.fixture(params=["container_forklift"])
def kind(request):
    return request.param
