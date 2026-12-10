"""Task 0587: the PC check's Stress lines in Blender as a Python module (the venv's bpy), so a sampling profiler can
tell Python's own work (python3.13), Blender's (bpy/__init__.so), NumPy's and the C++ libraries' apart.

    FRESING_PCCHECK_ONLY=<ids> ~/venv/bin/py-spy record --native -r 50 -f raw -o <out>.txt --subprocesses -- \
        ~/venv/bin/python tasks/0587/run_stress.py <work dir>

Lines that need a window (solid, orbit, live) are left out by the caller's ONLY list.
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
work = os.path.abspath(sys.argv[1])
os.makedirs(work, exist_ok=True)
os.environ.setdefault("FRESING_PCCHECK_DIR", os.path.join(work, "hist"))
os.environ.setdefault("FRESING_SELFTEST_NO_GPU", "1")
os.environ.setdefault("FRESING_PCCHECK_NO_OPEN", "1")
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.pccheck import runner  # noqa: E402

t = time.time()
run = runner.run("stress", work, open_report=False)
print("WALL", round(time.time() - t, 1))
for r in run.results:
    print("LINE", r.id, r.status, round(r.seconds, 2), r.reason[:200], {k: v[0] for k, v in r.metrics.items()})
