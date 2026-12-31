"""Task 0858f, by the independent tester: Ctrl+Z and redo of a load on two cranes at sea – modes, the slider, a winch's number, the
sea switched, Build, Stop, Propose, the lift and a crane removed; one by one, all the way, many at once, save and open – in a real
Blender (``multi_sea_undo_child.py``)."""

import os
import re
import subprocess

import manifold3d
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


@pytest.mark.parametrize("kind", ["quay", "ship"])
def test_undo_and_redo_of_a_lift_at_sea(tmp_path, kind):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "multi_sea_undo_child.py"), "--",
                        os.path.dirname(HERE), str(tmp_path), os.path.dirname(manifold3d.__file__), kind], capture_output=True,
                       text=True, timeout=300)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+)", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    bad = [c for c in checks if c[1] != "ok"]
    assert len(checks) >= 50 and done.group(1) == "0" and not bad, (bad, out[-3000:])
