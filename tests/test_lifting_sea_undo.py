"""Task 0858d, by the independent tester: Ctrl+Z and redo with a crane's winch at sea – every mode button, the menu Holds still
against, a posed joint, a number of the winch, Build, Stop, the deck and the crane removed, all the way back and forth, save and
open – in a real Blender (``sea_winch_undo_child.py``); Blender as a Python module keeps no undo stack."""

import os
import re
import subprocess

import manifold3d
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


def test_undo_and_redo_with_a_winch_at_sea(tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "sea_winch_undo_child.py"), "--",
                        os.path.dirname(HERE), str(tmp_path), os.path.dirname(manifold3d.__file__)], capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+)", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    bad = [c for c in checks if c[1] != "ok"]
    assert len(checks) >= 60 and done.group(1) == "0" and not bad, (bad, out[-3000:])
