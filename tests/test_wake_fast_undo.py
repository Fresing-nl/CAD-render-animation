"""Task 0838d: Ctrl+Z and redo of a fast boat's Speed (the hollow, the spray and the rig come and go with it), in a real
Blender – Blender as a Python module keeps no undo stack."""

SECS = 48      # until a run has recorded it (task 1022)

import os
import re
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


def test_undo_and_redo_of_a_fast_boats_speed(tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    manifold3d = pytest.importorskip("manifold3d")
    env = dict(os.environ, BLENDER_USER_RESOURCES=str(tmp_path / "user"))
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "wake_fast_undo_child.py"), "--",
                        os.path.dirname(HERE), os.path.dirname(os.path.dirname(manifold3d.__file__))
                        if os.path.basename(manifold3d.__file__).startswith("__init__") else os.path.dirname(manifold3d.__file__)],
                       capture_output=True, text=True, timeout=300, env=env)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+)", out, re.M)
    assert done is not None, out[-3000:]
    bad = [c for c in re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M) if c[1] != "ok"]
    assert done.group(1) == "0" and not bad, (bad, out[-3000:])
