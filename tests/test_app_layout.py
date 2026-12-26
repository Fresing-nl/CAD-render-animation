"""Started without the Fresing Render layout (task 0563): the rule, New project's template, the button's command."""

from __future__ import annotations

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import app_layout as A  # noqa: E402
from fresing_render.blender import quiet, ui_app_layout, updates  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def fresh():
    A._FOLDER.clear()
    yield
    A._FOLDER.clear()


def _install(root, mark=True, exe="blender.exe"):
    folder = root / "FresingRender"
    bdir = folder / "blender-5.2.3-windows-x64"
    bdir.mkdir(parents=True)
    if mark:
        (folder / "installed.txt").write_text("x\n")
    return str(bdir / exe)


def test_the_apps_own_blender_without_its_layout_gets_the_line(tmp_path):
    own = _install(tmp_path)
    assert A.missing(own, "", False, True)
    assert not A.missing(own, "fresing_render", False, True)       # the shortcut's start
    assert not A.missing(own, "", True, True)                      # a background run (PC check, queue)
    assert not A.missing(own, "", False, False)                    # no app template installed: a restart can't help


def test_fresing_render_exe_counts_as_the_apps_own(tmp_path):
    copy = _install(tmp_path, exe="Fresing Render.exe")
    assert A.app_folder(copy) == str(tmp_path / "FresingRender")
    assert A.missing(copy, "", False, True)


def test_another_blender_with_the_extension_gets_no_line(tmp_path):
    other = _install(tmp_path, mark=False)                         # no installed.txt: not Install.bat's folder
    assert A.app_folder(other) == ""
    assert not A.missing(other, "", False, True)
    assert not A.own_template(other, True)


def test_new_project_takes_the_apps_template_in_its_own_blender(tmp_path, monkeypatch):
    own = _install(tmp_path)
    monkeypatch.setattr(A, "_installed", lambda: True)
    monkeypatch.setattr(A, "_current_template", lambda: "")
    A._FOLDER[bpy.app.binary_path] = str(tmp_path / "FresingRender")       # this Blender = the app's own
    assert quiet.template() == "fresing_render"
    A._FOLDER[bpy.app.binary_path] = ""                                    # a plain Blender with the extension
    assert quiet.template() == ""
    monkeypatch.setattr(A, "_current_template", lambda: "fresing_render")
    assert quiet.template() == "fresing_render"                           # the normal start: as before


def test_the_buttons_command_carries_the_app_template_and_the_project(tmp_path):
    own = _install(tmp_path)
    cmd = updates.build_restart(own, A.TEMPLATE, str(tmp_path / "Crane.blend"), False)
    assert cmd == [own, "--app-template", "fresing_render", str(tmp_path / "Crane.blend")]
    cmd = A.command("")
    assert cmd[1:] == ["--app-template", "fresing_render"]


def test_the_button_in_a_background_run_starts_nothing(monkeypatch):
    monkeypatch.setenv(A.DRY_ENV, "1")
    assert bpy.ops.fresing.open_app_layout("EXEC_DEFAULT", save="DONT_SAVE") == {"FINISHED"}
    assert A.STATE["command"][1:3] == ["--app-template", "fresing_render"]
    assert A.STATE["starts"] == 0


def test_the_panel_hides_in_a_background_run():
    assert not ui_app_layout.FRESING_PT_app_layout.poll(bpy.context)


def test_the_line_sits_above_the_update_notice():
    order = [c.__name__ for c in fresing_render._all_classes() if getattr(c, "_fr_left", False)]
    assert order.index("FRESING_PT_app_layout") < order.index("FRESING_PT_update")
    assert os.path.basename(A.__file__) == "app_layout.py"


# ---------------------------------------------------------------------------
# after a crash by itself (task 0821; the real starts: tools/ui_test_crash_start.py)
# ---------------------------------------------------------------------------

def _crash(folder, ago, now, name="blender.crash.txt"):
    path = folder / name
    path.write_text("# Blender\n")
    os.utime(path, (now - ago, now - ago))


def test_only_a_crash_of_the_last_minutes_opens_the_app_by_itself(tmp_path):
    now = 1_800_000_000.0
    assert A.crash_to_use(str(tmp_path), {}, now) == ""                    # no crash file
    assert A.crash_to_use(str(tmp_path / "gone"), {}, now) == ""
    _crash(tmp_path, 1200, now)
    assert A.crash_to_use(str(tmp_path), {}, now) == ""                    # an old one
    _crash(tmp_path, 60, now, "Kraan é.crash.txt")
    assert A.crash_to_use(str(tmp_path), {}, now).startswith("Kraan é.crash.txt|")


def test_once_per_crash_and_never_round_in_circles(tmp_path):
    now = 1_800_000_000.0
    _crash(tmp_path, 5, now)
    key = A.crash_to_use(str(tmp_path), {}, now)
    assert A.crash_to_use(str(tmp_path), {"crash": key, "at": now - 500}, now) == ""       # the same crash
    _crash(tmp_path, 1, now)                                                                # the next one …
    assert A.crash_to_use(str(tmp_path), {"crash": key, "at": now - 60}, now) == ""        # … right after: the button
    assert A.crash_to_use(str(tmp_path), {"crash": key, "at": now - 500}, now) != ""
    assert A.crash_to_use(str(tmp_path), {"crash": 3, "at": "x"}, now) != ""               # a broken file is no lock


def test_nothing_written_down_nothing_started(tmp_path, monkeypatch):
    """Without the note it could go round for ever: then the button."""
    (tmp_path / "config").write_text("a file, no folder")
    monkeypatch.setattr(A, "_kept_path", lambda: str(tmp_path / "config" / "x.json"))
    assert A._write_kept("k", 1.0) is False


def test_the_session_that_crashed_is_passed_on(tmp_path):
    from fresing_render.core import backups as core
    path = str(tmp_path / "state.json")
    core.save_state(path, {"handled": ["a"], "session": {"project": "/p/Kraan.blend", "ended": False, "pid": 12}})
    before = core.note_session(path, project="", ended=False)              # the start that only opens the app again
    core.put_session(path, before)
    assert core.last_session_of(core.load_state(path)) == {"project": "/p/Kraan.blend", "ended": False, "pid": 12}
    assert core.load_state(path)["handled"] == ["a"]


def test_the_start_that_only_opens_the_app_again_lets_the_project_go(tmp_path, monkeypatch):
    """Task 0832: the next app is started before this one has closed – it must not find the project "in use"."""
    from fresing_render.blender import backups, project_lock as L
    blend = str(tmp_path / "Kraan é.blend")
    monkeypatch.setitem(L._STATE, "path", blend)
    L.write(blend)
    assert os.path.exists(L.lock_path(blend))
    backups.pass_on_session()
    assert not os.path.exists(L.lock_path(blend))
    taken = []
    monkeypatch.setattr(L, "_take", taken.append)          # (a background run takes no lock of its own)
    backups.keep_session()                                 # the app did not start: the project is this window's again
    backups.keep_session()
    assert taken == [blend]
