"""Task 0908b: fitting contacts on existing machines compared with the pre-merge shapes."""

SECS = 94      # until a run has recorded it (task 1022)
import pytest

from test_machine_fittings import check_fittings

SPLIT_FROM = "test_machine_fittings"

# Contact, largest gap or penetration in metres, number of occurrences on main.
CONTACTS = {
    "forklift": [
        ("STEP / SILL", 0.008, 1),
    ],
}


@pytest.mark.parametrize("name", CONTACTS)
def test_fittings(name):
    check_fittings(name, CONTACTS[name])
