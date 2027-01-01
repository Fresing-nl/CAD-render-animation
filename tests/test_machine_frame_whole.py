"""Task 0891a: every start whole and nothing of it in the air (cut from ``test_machine_frame``: too long for one file, task 0891d)."""
import pytest
from test_machine_frame import DRAWN, H, STARTS, lay

SPLIT_FROM = "test_machine_frame"


@pytest.mark.parametrize("i", DRAWN)
def test_nothing_hangs_in_the_air(i):
    fine = {"BEACON FOOT / BEACON", "MAST CROSS / CHAIN WHEEL", "MAST RAIL / CHAIN WHEEL", "MAST CROSS / CYLINDER PORT"}         # a lamp in its dome; the wheels of a mast of three or four are 0891c's
    got = {n: d for n, d in H.loose(lay(STARTS[i][1])) if n not in fine}
    assert got == {}
