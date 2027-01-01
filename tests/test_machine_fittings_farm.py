"""Task 0908b: fitting contacts on existing machines compared with the pre-merge shapes."""

SECS = 199      # until a run has recorded it (task 1022)
import pytest

from test_machine_fittings import check_fittings

SPLIT_FROM = "test_machine_fittings"

# Contact, largest gap or penetration in metres, number of occurrences on main.
CONTACTS = {
    "telehandler_farm": [
        ("STEP / STEP WALL", 0.01, 2),
    ],
    "telehandler_farm_old": [
        ("STEP / STEP RAIL", 0.0127, 4),
        ("STEP / TANK", 0.0169, 2),
    ],
}


@pytest.mark.parametrize("name", CONTACTS)
def test_fittings(name):
    check_fittings(name, CONTACTS[name])
