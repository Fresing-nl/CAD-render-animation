"""Task 0710: the search window's fixes (report 0668 BC 5–7, 0663 "Sales first looks").

* Go there on a menu function never runs its button (three explanation rows saved the project, one rendered, one started
  Update now): the menu opens and the window says which line it is.
* Go there on a function the project's workspace hides offers to switch (the button is no longer greyed), and with a yes
  the project goes to All functions and the function opens.
* A keystroke redraws only the search window, not every area of every window.
"""

import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render
from fresing_render.core import functions as F

MENU_ROWS = ("help.newer_project", "help.save_in_use", "help.project_names", "help.update_window",
             "help.blender_keys", "help.travel_check")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    addon_utils.enable("cycles", default_set=True)
    os.environ["FRESING_WORKSPACES_DIR"] = str(tmp_path_factory.mktemp("lib") / "Workspaces")
    os.environ["FRESING_NO_USAGE"] = "1"
    fresing_render.register()
    yield
    fresing_render.unregister()
    os.environ.pop("FRESING_WORKSPACES_DIR", None)
    os.environ.pop("FRESING_NO_USAGE", None)         # task 0791: left on, the usage tests after it counted nothing


def _sw():
    from fresing_render.blender import search_window
    return search_window


def test_go_there_on_a_menu_row_runs_nothing(tmp_path):
    bpy.ops.wm.read_homefile(use_empty=True)
    path = str(tmp_path / "proj.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    for fid in MENU_ROWS:
        f = F.FUNCTIONS[fid]
        assert f.panel in F.MENUS, fid
        bpy.data.objects.new("change " + fid, None)
        before = os.path.getmtime(path)
        time.sleep(0.02)
        why = _sw().go_there(bpy.context, fid)
        assert why == "", (fid, why)
        assert os.path.getmtime(path) == before, f"{fid}: the project was saved"
        note = _sw()._STATE.pop("note", "")
        assert F.MENUS[f.panel] in note, (fid, note)


def test_the_window_says_where_the_line_is_without_an_alert():
    bpy.ops.wm.read_homefile(use_empty=True)
    assert bpy.ops.fresing.search_do("EXEC_DEFAULT", how="GO", fid="help.save_in_use") == {"FINISHED"}
    st = _sw()._STATE
    assert st["msg"].startswith("It is in the ") and not st["alert"]


def test_a_hidden_function_offers_to_switch_the_workspace():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    names = [n for n, _note, _own in workspaces.names() if n not in ("All functions", "Full access", "Client view")]
    hidden = None
    for name in names:
        workspaces.switch(scene, name)
        hidden = next((fid for fid, f in F.FUNCTIONS.items() if f.panel.startswith("FRESING_PT_")
                       and hasattr(bpy.types, f.panel) and not workspaces.shows(scene, fid)), None)
        if hidden:
            break
    assert hidden, "every workspace shows every function?"
    sw = _sw()
    why = sw.go_there(bpy.context, hidden)
    assert "is not shown in the workspace" in why
    assert "switches the project to" in bpy.types.FRESING_OT_search_do.description(
        bpy.context, type("P", (), {"how": "GO", "fid": hidden, "lesson": "", "anchor": ""})())
    assert sw.go_there(bpy.context, hidden, switch=True) == ""
    assert workspaces.name_of(scene) == sw.switch_to(hidden) == "All functions"
    assert workspaces.shows(scene, hidden)


def test_a_keystroke_redraws_only_the_search_window(monkeypatch):
    from fresing_render.blender import ops_setup
    calls = []
    monkeypatch.setattr(ops_setup, "redraw_all", lambda: calls.append(1))
    sw = _sw()
    sw._typed(None, bpy.context)
    assert calls == [], "a keystroke redrew every window"


def test_one_letter_says_type_more():
    sw = _sw()
    assert sw.letters("é") == 1 and sw.letters(" x ") == 1 and sw.letters("3d") == 2
    assert sw.index().find("e") == []
