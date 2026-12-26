"""Task 0388 (hunt 9 = 0380, fix group F3): the Client view lock, Back and the app's render in Full access.

Row 4: Menu Search (Edit menu, F3) reached every one of Blender's menu entries – "cube" + Return added a cube to the
locked project. Off outside Full access: not in the quiet Edit menu, F3 swallowed.
Row 6: Back to the Fresing window always goes to the app's layout ("Layout") – never the tab Full access began in.
Row 14: Ctrl+F12 / Render > Render Animation starts only the new job; the waiting ones stay waiting.
Row 19 (the owner's choice, 29 Nov): F12, Ctrl+F12 and the Render menu are the app's render in Full access too;
Blender's own render is in the sub-menu Render > Blender.
Row 29: Blender's own key settings (Keys tab) only in Full access.
Row 30: the right-click menu's title, the Keys tab's "`" row, the render header's width, "Anim Player".
In a window (the keys pressed, Back from Modeling with a Graph Editor in the timeline): tools/ui_test_keys.py,
tools/ui_test_quiet.py."""

import os
from types import SimpleNamespace

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import context_menu, keys, lock, queue, quiet, workspaces  # noqa: E402
from fresing_render.core import keys as core_keys  # noqa: E402

CRANE = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def crane():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    yield scene
    workspaces.switch(scene, "All functions")


class _Rec:
    def __init__(self, out=None):
        self.out = [] if out is None else out
        self.operator_context = "EXEC_DEFAULT"

    def operator(self, idname, text="", icon="NONE", **_kw):
        self.out.append(("op", idname, text))
        return SimpleNamespace(animation=False, key="", path="", fit_view=False)

    def menu(self, idname, text="", **_kw):
        self.out.append(("menu", idname, text))

    def prop(self, _data, name, **_kw):
        self.out.append(("prop", name, ""))

    def label(self, text="", icon="NONE"):
        self.out.append(("label", text, icon))

    def separator(self, **_kw):
        pass

    def separator_spacer(self):
        pass

    def row(self, **_kw):
        return _Rec(self.out)


def _drawn(fn, context=None):
    me = SimpleNamespace(layout=_Rec())
    fn(me, context or bpy.context)
    return me.layout.out


class _Shown:
    """Blender's tabs shown (Full access) or hidden for a moment, as lock.blender_ui leaves them."""

    def __init__(self, on):
        self.on = on

    def __enter__(self):
        self.was = lock._SHOWN[0]
        lock._SHOWN[0] = self.on

    def __exit__(self, *_a):
        lock._SHOWN[0] = self.was


# --- row 4: Menu Search ----------------------------------------------------------------------------------------------

def test_menu_search_is_not_in_the_quiet_edit_menu():
    ids = [i for _k, i, _t in _drawn(quiet._edit)]
    assert "wm.search_menu" not in ids and "wm.search_menu" in quiet.EDIT_DROPS
    assert ids == ["ed.undo", "ed.redo", "TOPBAR_MT_undo_history", "fresing.settings"]


def test_f3_is_swallowed_outside_full_access_where_blender_has_it():
    assert ("Window", "EMPTY", "F3", {}, "Menu Search") in lock.BLENDER_KEYS
    wanted = {(w[0], w[2], tuple(sorted(w[3])), w[4]) for w in lock._wanted()}
    assert ("Window", "F3", (), "fresing.blender_key") in wanted
    # Blender's own F3 is wm.search_menu in the keymap "Window": the same keymap, so the add-on's key comes first
    kc = bpy.context.window_manager.keyconfigs.default
    if kc is not None and kc.keymaps.get("Window") is not None:
        own = [k for k in kc.keymaps["Window"].keymap_items if k.idname == "wm.search_menu"]
        assert any(k.type == "F3" for k in own) or not own


def test_the_keys_tab_lists_f3_as_off(crane):
    off = {r.key: r for r in keys.off_rows()}
    assert "F3" in off and off["F3"].what == "Menu Search" and off["F3"].where == "everywhere"
    assert not any(k == "F3" for _w, k, _wh in keys.KEPT)


def test_f3_in_the_client_view_gives_the_locks_message(crane):
    try:
        workspaces.switch(crane, "Client view")
        sw = lock.SWALLOWED[0]
        n = len(crane.objects)
        assert bpy.ops.fresing.blender_key(key="F3") == {"FINISHED"}
        assert lock.SWALLOWED[0] == sw + 1 and len(crane.objects) == n
    finally:
        workspaces.switch(crane, "All functions")


# --- row 6: Back to the app's layout ---------------------------------------------------------------------------------

def test_back_never_goes_to_a_blender_tab():
    for was in ("Modeling", "Animation", "Sculpting", ""):
        quiet.LOUD_WS[0] = was
        if bpy.data.workspaces.get("Layout") is not None:
            assert quiet.back_workspace() == "Layout", was
        else:
            assert quiet.back_workspace() == "", was
    quiet.LOUD_WS[0] = ""


def test_a_window_put_back_is_checked_and_sent_again(monkeypatch):
    calls = []
    monkeypatch.setattr(quiet, "main_windows", lambda: [SimpleNamespace(workspace=SimpleNamespace(name="Modeling"))])
    monkeypatch.setattr(quiet, "_go_back_workspace", lambda: calls.append(quiet._TOOL["workspace"]) or True)
    quiet._TOOL["verify"], quiet._TOOL["moves"] = "Layout", 0
    assert quiet._landed() and calls == ["Layout"]          # not there: sent again
    quiet._TOOL["moves"] = quiet.MOVE_TRIES
    assert not quiet._landed() and quiet._TOOL["verify"] == ""   # gives up after MOVE_TRIES
    monkeypatch.setattr(quiet, "main_windows", lambda: [SimpleNamespace(workspace=SimpleNamespace(name="Layout"))])
    quiet._TOOL["verify"] = "Layout"
    assert not quiet._landed() and quiet._TOOL["verify"] == ""   # landed
    quiet._TOOL["workspace"] = ""


# --- row 14: Ctrl+F12 starts only its own job ------------------------------------------------------------------------

def test_ctrl_f12_starts_only_the_new_job(crane, monkeypatch):
    s = crane.fresing
    a = s.animations.add()
    a.name = "Boom up"
    s.animations_index = len(s.animations) - 1
    waiting = queue.add_job(crane, "STILL", shot="")          # a job the user lined up before
    started = []
    monkeypatch.setattr(queue, "is_running", lambda _sc: False)
    monkeypatch.setattr(queue, "describe_others", lambda _sc: "")
    monkeypatch.setattr(queue, "start", lambda _ctx, only=None: started.append(set(only) if only else None) or "/q")
    try:
        before = {j.job_id for j in s.queue}
        assert bpy.ops.fresing.key_render(animation=True) == {"FINISHED"}
        new = {j.job_id for j in s.queue} - before
        assert len(new) == 1 and started == [new]                 # only the new job, never None (= every job)
        assert waiting.job_id not in started[0]
        assert "1 other job" in s.last_message and "still waits" in s.last_message
        # a queue that already runs: the job joins it, nothing is started
        monkeypatch.setattr(queue, "is_running", lambda _sc: True)
        assert bpy.ops.fresing.key_render(animation=True) == {"FINISHED"}
        assert len(started) == 1 and "after the jobs before it" in s.last_message
    finally:
        s.queue.clear()
        s.animations.remove(len(s.animations) - 1)


# --- row 19: the app's render in Full access -------------------------------------------------------------------------

def test_f12_is_the_apps_in_every_workspace(crane):
    try:
        for name in ("All functions", "Client view", "Full access"):
            workspaces.switch(crane, name)
            assert bpy.ops.fresing.key_render.poll(), name
        assert not lock.keys_quiet()                              # Full access: the other keys are Blender's
    finally:
        workspaces.switch(crane, "All functions")


def test_the_render_menu_in_full_access_has_blenders_render_one_level_down(crane):
    with _Shown(True):
        seen = quiet.lines(quiet._render)
    assert seen[:4] == list(quiet.RENDER_KEEPS) and seen[-1] == quiet.RENDER_MENU
    assert not any(i in seen for i in quiet.RENDER_DROPS)
    with _Shown(False):                                          # quiet: no Blender sub-menu
        assert quiet.lines(quiet._render) == list(quiet.RENDER_KEEPS)
    # the sub-menu draws Blender's own Render menu (render.render …) – here the class's own draw (not swapped)
    sub = SimpleNamespace(layout=_Rec())
    quiet.TOPBAR_MT_fresing_render_blender.draw(sub, bpy.context)
    ids = [i for _k, i, _t in sub.layout.out]
    assert "render.render" in ids and "render.view_show" in ids and "fresing.key_render" not in ids


def test_the_render_menu_entries_say_what_they_do():
    still = lock.FRESING_OT_key_render.description(bpy.context, SimpleNamespace(animation=False))
    anim = lock.FRESING_OT_key_render.description(bpy.context, SimpleNamespace(animation=True))
    assert "box" not in still and "Open and Show in folder" in still           # 0380 row 30: no box in a menu
    assert "only this job" in anim and "stay waiting" in anim
    assert "Render > Blender" in " ".join(lock.FRESING_OT_key_render.__doc__.split())


# --- row 29: Blender's own key settings ------------------------------------------------------------------------------

def test_blenders_key_settings_only_in_full_access(crane):
    try:
        workspaces.switch(crane, "All functions")
        assert not bpy.ops.fresing.keys_blender.poll()
        assert keys.FRESING_OT_keys_blender.description(bpy.context, None).startswith(keys.QUIET_TEXT)
        workspaces.switch(crane, "Full access")
        assert bpy.ops.fresing.keys_blender.poll()
        workspaces.switch(crane, "Client view")
        assert keys.FRESING_OT_keys_blender.description(bpy.context, None).startswith(keys.CLIENT_TEXT)
    finally:
        workspaces.switch(crane, "All functions")


def test_an_area_given_another_editor_is_put_back(monkeypatch):
    area = SimpleNamespace(x=0, y=0, ui_type="FCURVES")
    other = SimpleNamespace(x=0, y=300, ui_type="VIEW_3D")
    ws = bpy.data.workspaces.get("Layout") or bpy.data.workspaces[0]
    monkeypatch.setattr(quiet, "APP_LAYOUT", ws.name)
    monkeypatch.setattr(quiet, "main_windows",
                        lambda: [SimpleNamespace(workspace=ws, screen=SimpleNamespace(areas=[area, other]))])
    quiet.LAYOUT_AREAS[:] = [(0, 0, "TIMELINE"), (0, 300, "VIEW_3D")]
    try:
        assert quiet._restore_areas() == 1 and area.ui_type == "TIMELINE" and other.ui_type == "VIEW_3D"
        assert quiet._restore_areas() == 0
    finally:
        quiet.LAYOUT_AREAS.clear()


# --- row 30: words and edges -----------------------------------------------------------------------------------------

def test_the_right_click_menu_is_titled_fresing():
    assert context_menu.TITLE == "Fresing"


def test_the_grave_key_has_words():
    assert core_keys.key_name("ACCENT_GRAVE") == "` (left of 1)"
    view = [r for r in keys._view_rows(bpy.context) if r.what.startswith("View directions")]
    assert view and view[0].key != "`"


def test_the_render_header_drops_its_words_when_narrow():
    need = quiet.header_width("Saved: crane_0001.png", True)
    assert 511 < need < 900                                     # the F12 window under xvfb was 511 px wide
    assert quiet.header_width("The rendered picture", False) < need


def test_no_anim_player_in_the_quiet_status_bar(monkeypatch):
    class _L(_Rec):
        def template_input_status(self):
            self.out.append(("t", "input", ""))

        def template_reports_banner(self):
            self.out.append(("t", "reports", ""))

        def template_running_jobs(self):
            self.out.append(("t", "jobs", ""))

        def template_status_info(self):
            self.out.append(("t", "info", ""))

    def drawn(playing, on):
        me = SimpleNamespace(layout=_L())
        ctx = SimpleNamespace(screen=SimpleNamespace(is_animation_playing=playing))
        was = quiet.ON[0]
        quiet.ON[0] = on
        try:
            quiet._status(me, ctx)
        finally:
            quiet.ON[0] = was
        return [i for _k, i, _t in me.layout.out]
    monkeypatch.setattr(quiet, "_jobs_running", lambda: False)
    assert "jobs" not in drawn(True, True)                      # quiet, playing: no "Anim Player"
    assert "jobs" in drawn(False, True) and "jobs" in drawn(True, False)
    monkeypatch.setattr(quiet, "_jobs_running", lambda: True)   # a render runs: its progress shows
    assert "jobs" in drawn(True, True)
