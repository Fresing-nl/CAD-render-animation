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
