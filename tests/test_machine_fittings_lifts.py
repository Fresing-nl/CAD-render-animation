"""Task 0908b: fitting contacts on existing machines compared with the pre-merge shapes."""

SECS = 104      # until a run has recorded it (task 1022)
import pytest

from test_machine_fittings import check_fittings

SPLIT_FROM = "test_machine_fittings"

# Contact, largest gap or penetration in metres, number of occurrences on main.
CONTACTS = {
    "boom_lift_bent": [
        ("RAILING / BOX BRACKET", 0.0077, 3),
        ("RAILING / CONTROL BOX", 0.0219, 2),
        ("RAILING / GATE HINGE", 0.0053, 4),
        ("RAILING / GATE KEEPER", 0.0054, 1),
        ("RAILING / GUARD LOOP", 0.0152, 1),
    ],
    "boom_lift_old": [
        ("RAILING / BOX BRACKET", 0.0077, 3),
        ("RAILING / CONTROL BOX", 0.0219, 2),
    ],
    "boom_lift_straight": [
        ("RAILING / BOX BRACKET", 0.0077, 3),
        ("RAILING / CONTROL BOX", 0.0219, 2),
        ("RAILING / GATE HINGE", 0.0053, 4),
        ("RAILING / GATE KEEPER", 0.0054, 1),
        ("RAILING / GUARD LOOP", 0.0152, 1),
    ],
}


@pytest.mark.parametrize("name", CONTACTS)
def test_fittings(name):
    check_fittings(name, CONTACTS[name])
