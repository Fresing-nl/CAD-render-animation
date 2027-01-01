"""Task 0908b: fitting contacts on existing machines compared with the pre-merge shapes."""

SECS = 95      # until a run has recorded it (task 1022)
import pytest

from test_machine_fittings import check_fittings

SPLIT_FROM = "test_machine_fittings"

# Contact, largest gap or penetration in metres, number of occurrences on main.
CONTACTS = {
    "scissor": [
        ("RAILING / BOX BOW", 0.0089, 2),
        ("RAILING / GATE HINGE", 0.0125, 2),
        ("RAILING / GATE LATCH", 0.0121, 1),
        ("RAILING / RAIL DIAGONAL", 0.0058, 2),
        ("RAILING / RAIL SOCKET", 0.0226, 6),
    ],
    "scissor_old": [
        ("RAILING / BOX HOOK", 0.006, 1),
        ("RAILING / CONTROL BOX", 0.0135, 1),
        ("STEP / LADDER SIDE", 0.0076, 8),
    ],
    "scissor_rough": [
        ("RAILING / GATE", 0.0139, 4),
        ("RAILING / GATE HINGE", 0.015, 2),
        ("RAILING / RAIL SOCKET", 0.0262, 8),
    ],
    "spider": [
        ("STEP / CHASSIS", 0.0054, 2),
    ],
    "trailer_lift": [],
    "mast_lift": [],
}


@pytest.mark.parametrize("name", CONTACTS)
def test_fittings(name):
    check_fittings(name, CONTACTS[name])
