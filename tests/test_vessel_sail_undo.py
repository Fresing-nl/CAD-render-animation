"""Task 0839b: Ctrl+Z and redo with vessels that sail (the buttons, their lines, Build, a setting after Build, removing one,
save and open), in a real Blender – Blender as a Python module keeps no undo stack."""

import os
import re
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


def test_undo_and_redo_with_vessels_that_sail(tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "sail_undo_child.py"), "--",
                        os.path.dirname(HERE), str(tmp_path)], capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+)", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    assert len(checks) >= 40, out[-3000:]
    bad = [c for c in checks if c[1] != "ok"]
    assert done.group(1) == "0" and not bad, (bad, out[-3000:])
