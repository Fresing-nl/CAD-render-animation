"""Task 0908b: fitting contacts on existing machines compared with the pre-merge shapes."""

SECS = 156      # until a run has recorded it (task 1022)
import os
import subprocess
import sys
from pathlib import Path

import pytest

import cab_prints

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
    if name == "telehandler_turning":
        # The hood mesh crosses the rounding threshold for a closed solid on some CPUs.
        # Use the same numerical kernels from process start, as for the truck reference prints.
        env = {**os.environ, **cab_prints.PLAIN, "OPENBLAS_CORETYPE": "Nehalem"}
        subprocess.run([sys.executable, "-c", "from test_machine_fittings_heavy import CONTACTS, check_fittings; "
                        "check_fittings('telehandler_turning', CONTACTS['telehandler_turning'])"],
                       cwd=Path(__file__).resolve().parents[1], env={**env, "PYTHONPATH": str(Path(__file__).resolve().parent)}, check=True)
    else:
        check_fittings(name, CONTACTS[name])
