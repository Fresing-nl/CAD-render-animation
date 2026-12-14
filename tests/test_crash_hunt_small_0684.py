"""Task 0684 (crash hunt 0670: E1, E2, E5): the usage box's icon, Measure outside a 3D view, picture helpers that
end with the app."""

import os
import signal
import subprocess
import sys
import time

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402

HERE = os.path.dirname(__file__)
RUNNER = os.path.join(HERE, "..", "fresing_render", "material_picture_runner.py")


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_clear_usage_box_draws_with_icons_blender_has():
    from fresing_render.blender import ops_usage
    valid = {i.identifier for i in bpy.types.UILayout.bl_rna.functions["label"].parameters["icon"].enum_items}
    seen = []

    class Layout:
        def label(self, text="", icon="NONE"):
            seen.append(icon)

        def prop(self, *a, **k):
            pass

    class Op:
        layout = Layout()
        also_list = False

    ops_usage.FRESING_OT_usage_clear.draw(Op, bpy.context)
    assert seen and all(i in valid for i in seen), seen


def test_measure_with_no_kind_gives_no_type_error(monkeypatch):
    from fresing_render.blender import ops_measure, ops_setup
    ctx = bpy.context
    # a 3D view: the call must not hand Blender kind="" (it is no kind of the tool: TypeError)
    ops_measure.start(ctx)
    # no 3D view at all: one line, cancelled
    monkeypatch.setattr(ops_setup, "main_view", lambda context=None: (None, None, None))
    assert ops_measure.start(ctx) == {"CANCELLED"}


@pytest.mark.skipif(sys.platform == "win32", reason="process groups")
def test_picture_helper_is_killed_with_the_app_and_ends_when_its_parent_is_gone(tmp_path):
    from fresing_render.blender import material_picker as mp
    proc = mp._spawn([sys.executable, "-c", "import time; time.sleep(60)"], subprocess.DEVNULL, None, str(tmp_path))
    assert proc.poll() is None and os.getpgid(proc.pid) == proc.pid      # a group of its own
    mp.unregister()                                                      # the add-on is switched off / the app ends
    assert proc.wait(timeout=10) == -signal.SIGKILL

    # a helper whose parent is gone ends itself (a crashed app): the runner's watcher, parent = a dead pid
    code = ("import os, sys, time\nsys.argv = ['x']\n"
            "import importlib.util as u\n"
            f"s = u.spec_from_file_location('r', {os.path.abspath(RUNNER)!r}); m = u.module_from_spec(s); s.loader.exec_module(m)\n"
            "m._end_with_parent(); time.sleep(30); print('STILL HERE')\n")
    env = dict(os.environ, FRESING_PARENT_PID=str(2 ** 22 + 12345))     # no such process
    t0 = time.monotonic()
    p = subprocess.run([sys.executable, "-I", "-c", code], env=env, capture_output=True, text=True, timeout=25)
    assert "STILL HERE" not in p.stdout and p.returncode == 3 and time.monotonic() - t0 < 15
