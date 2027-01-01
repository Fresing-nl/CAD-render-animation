"""Task 0908b: fitting contacts on existing machines compared with the pre-merge shapes."""

SECS = 218      # until a run has recorded it (task 1022)
import pytest

from test_machine_fittings import check_fittings

SPLIT_FROM = "test_machine_fittings"

# Contact, largest gap or penetration in metres, number of occurrences on main.
CONTACTS = {
    "telehandler_heavy": [
        ("STEP / STEP WALL", 0.01, 3),
    ],
    "telehandler_turning": [
        ("GRAB RAIL / CAB", 0.0091, 1),
        ("GRAB RAIL / HOOD", 0.016, 1),
        ("STEP / STEP EDGE", 0.008, 4),
    ],
}


@pytest.mark.parametrize("name", CONTACTS)
def test_fittings(name):
    check_fittings(name, CONTACTS[name])
