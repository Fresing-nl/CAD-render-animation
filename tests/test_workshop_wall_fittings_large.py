"""0860c – the assembly halls, warehouses and shipyards of the same sweep."""

SECS = 185      # until a run has recorded it (task 1022)
import pytest

from test_workshop_wall_fittings import KINDS, check_thirty_halls

SPLIT_FROM = "test_workshop_wall_fittings"


@pytest.mark.parametrize("kind", KINDS[4:])
def test_thirty_large_halls_of_a_kind(kind):
    check_thirty_halls(kind)
