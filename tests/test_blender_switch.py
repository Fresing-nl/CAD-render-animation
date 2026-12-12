"""The Blender / Fresing switch at the top bar's right end (task 0647).

What runs without a window: the setting (off by default, the user's layout file, read once and kept in memory, the other
choices of the file kept), the draw list of the top bar (the pill's draw only while the setting is on), the draw itself
with a stand-in layout (right region only, both halves, the filled half where you are, nothing in the Client view, the
slide's pieces, the short words in a narrow window), the slide's clock, the button (both ways, the filled half does
nothing, no undo step) and the top bar's redraw from its kept area. The window itself: tools/ui_test_switch.py."""

import json
import types

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import blender_switch as B  # noqa: E402
from fresing_render.blender import editors, lock, workspaces  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def layout_file(tmp_path, monkeypatch):
    path = tmp_path / "fresing_layout.json"
    monkeypatch.setattr(editors, "state_path", lambda: str(path))
    B.forget()
    yield path
    B.set_setting(False, save=False)
    B.forget()


class _Row:
    def __init__(self, log):
        self.log = log
        self.ui_units_x = 0.0

    def row(self, align=False):
        r = _Row(self.log)
        self.log.append(r)
        return r

    def operator(self, idname, **kw):
        self.kw = dict(kw, idname=idname)
        return types.SimpleNamespace(to=None)


def _draw(alignment="RIGHT", width=1920, scale=1.0, scene=None):
    log = []
    region = types.SimpleNamespace(alignment=alignment, tag_redraw=lambda: None)
    win = types.SimpleNamespace(width=width, as_pointer=lambda: 1)
    ctx = types.SimpleNamespace(region=region, window=win, scene=scene or bpy.context.scene,
                                preferences=types.SimpleNamespace(system=types.SimpleNamespace(ui_scale=scale)))
    B.draw(types.SimpleNamespace(layout=_Row(log)), ctx)
    return [r for r in log if hasattr(r, "kw")]


def test_off_by_default_and_nothing_in_the_top_bar(layout_file):
    assert not layout_file.exists()
    assert B.shown_setting() is False
    B._hook(B.shown_setting())
    assert not B.drawn_in_bar()
    assert editors.fresh()["switch"] is False
    assert not bpy.context.window_manager.fresing_blender_switch


def test_the_setting_is_kept_in_the_layout_file_with_the_other_choices(layout_file):
    layout_file.write_text(json.dumps({"editors": "shown", "overlap_off": True}))
    B.forget()
    assert B.shown_setting() is False                       # a file from before this task: off
    bpy.context.window_manager.fresing_blender_switch = True
    data = json.loads(layout_file.read_text())
    assert data == {"editors": "shown", "overlap_off": True, "switch": True}
    assert B.drawn_in_bar()
    B.forget()                                              # a restart reads it back
    assert B.shown_setting() is True
    bpy.context.window_manager.fresing_blender_switch = False
    assert json.loads(layout_file.read_text())["switch"] is False
    assert not B.drawn_in_bar()
    editors.choose(True)                                    # Show Blender's editors keeps the switch's key
    assert "switch" in json.loads(layout_file.read_text())


def test_read_once_never_per_draw(layout_file, monkeypatch):
    B.set_setting(True)
    calls = []
    real = editors.load
    monkeypatch.setattr(editors, "load", lambda: calls.append(1) or real())
    for _ in range(20):
        _draw()
        assert B.shown_setting()
    assert calls == []


def test_off_draws_nothing_and_returns_at_once(layout_file):
    B.set_setting(False)
    before = dict(B.DRAWN)
    assert _draw() == []
    assert B.DRAWN == before


def test_the_pill_right_region_only(layout_file):
    B.set_setting(True)
    assert _draw(alignment="LEFT") == []                    # the top bar's left region: nothing
    rows = _draw()
    assert [r.kw["text"] for r in rows] == ["Fresing Render", "Blender"]
    here = B.where()
    assert [r.kw["depress"] for r in rows] == [here == "fresing", here == "blender"]
    assert rows[0].kw.get("icon_value", 0) >= 0 and "icon_value" not in rows[1].kw
    assert sum(r.ui_units_x for r in rows) == pytest.approx(B.UNITS)


def test_short_words_in_a_narrow_window(layout_file):
    B.set_setting(True)
    rows = _draw(width=1920, scale=1.25)                    # 76.8 UI units
    assert [r.kw["text"] for r in rows] == ["Fresing", "Blender"]
    assert sum(r.ui_units_x for r in rows) == pytest.approx(B.UNITS_SHORT)
    rows = _draw(width=2560, scale=1.25)
    assert rows[0].kw["text"] == "Fresing Render"


def test_not_in_the_client_view(layout_file, monkeypatch):
    B.set_setting(True)
    monkeypatch.setattr(lock, "ON", [True])
    assert _draw() == []


def test_the_slide_clock():
    assert B.ease(0) == 0 and B.ease(1) == pytest.approx(1) and B.ease(0.5) == pytest.approx(0.5)
    assert B.fill_at("fresing", "blender", 0, 6) == 0 and B.fill_at("fresing", "blender", 1, 6) == pytest.approx(6)
    assert B.fill_at("blender", "fresing", 1, 6) == pytest.approx(0)
    assert B.SLIDE_MS == 150
    B.S.update(busy=True, t0=10.0)
    assert B.progress(10.075) == pytest.approx(0.5)
    assert B.progress(11.0) == 1.0
    B.S["busy"] = False
    assert B.progress(10.0) == 1.0                          # no slide running: at rest


def test_a_slide_draws_three_pieces_then_rests(layout_file, monkeypatch):
    B.set_setting(True)
    _draw()                                                 # at rest: where you are now
    cur = B.where()
    other = "blender" if cur == "fresing" else "fresing"
    monkeypatch.setattr(B, "where", lambda scene=None: other)
    B._start(cur, other)                                   # as the draw does when it sees the switch
    B.S.update(busy=True, t0=B.time.perf_counter(), shown=other)
    rows = _draw()
    assert len(rows) in (2, 3) and sum(1 for r in rows if r.kw["depress"]) == 1
    assert all(r.kw["text"] in (" ", B.LABEL[other]) for r in rows)
    B.stop()
    rows = _draw()
    assert [r.kw["depress"] for r in rows] == [other == "fresing", other == "blender"]


def test_slide_ms_zero_jumps(monkeypatch):
    monkeypatch.setattr(B, "SLIDE_MS", 0)
    B._start("fresing", "blender")
    assert not B.S["busy"] and B.progress() == 1.0


def test_the_button_both_ways_no_undo_step():
    assert "UNDO" not in B.FRESING_OT_blender_switch.bl_options
    scene = bpy.context.scene
    before = workspaces.name_of(scene)
    try:
        workspaces.switch(scene, "Product design & R&D")
        assert bpy.ops.fresing.blender_switch(to="fresing") == {"CANCELLED"}    # the filled half: nothing
        assert workspaces.name_of(scene) == "Product design & R&D"
        assert bpy.ops.fresing.blender_switch(to="blender") == {"FINISHED"}
        assert workspaces.name_of(scene) == "Full access" and B.where(scene) == "blender"
        assert bpy.ops.fresing.blender_switch(to="blender") == {"CANCELLED"}
        assert bpy.ops.fresing.blender_switch(to="fresing") == {"FINISHED"}
        assert workspaces.name_of(scene) == "Product design & R&D" and B.where(scene) == "fresing"
        workspaces.switch(scene, "Client view")
        assert not bpy.ops.fresing.blender_switch.poll()
    finally:
        workspaces.switch(scene, "Full access")
        workspaces.switch(scene, before if before != "Client view" else "All functions")


def test_the_top_bar_area_is_kept_and_tagged(monkeypatch):
    tagged = []
    area = types.SimpleNamespace(tag_redraw=lambda: tagged.append(1))
    win = types.SimpleNamespace(as_pointer=lambda: 7)
    others = [types.SimpleNamespace(as_pointer=lambda: 8), types.SimpleNamespace(as_pointer=lambda: 9)]
    wm = types.SimpleNamespace(windows=[win] + others)
    monkeypatch.setattr(B.bpy, "context", types.SimpleNamespace(window_manager=wm), raising=False)
    B.AREAS.clear()
    B.keep_area(types.SimpleNamespace(area=area, window=win))
    assert B.redraw_bar() == 1 and tagged == [1]

    def gone():
        raise ReferenceError("freed")
    B.AREAS[8] = types.SimpleNamespace(tag_redraw=gone)
    assert B.redraw_bar() == 1 and 8 not in B.AREAS

    # a window that opened: nothing was freed, the kept bars are still tagged
    wm.windows = [win] + others + [types.SimpleNamespace(as_pointer=lambda: 10)]
    assert B.redraw_bar() == 1
    wm.windows = [win] + others
    B.keep_area(types.SimpleNamespace(area=area, window=win))

    # a window that closed: its top bar is freed memory – never tagged, forgotten; the main window's bar is still
    # tagged (forgetting it too left the bar unchanged until the mouse moved over it, seen on GitHub)
    B.AREAS[9] = types.SimpleNamespace(tag_redraw=lambda: tagged.append(9))
    wm.windows = [win, others[0]]
    tagged.clear()
    assert B.redraw_bar() == 1 and tagged == [1] and 9 not in B.AREAS and 7 in B.AREAS

    # a file load forgets them all (the new windows' top bars are kept again at their first draw)
    B._forget_view()
    assert B.AREAS == {}
    B.AREAS.clear()


def test_the_tooltips():
    for text in (B.TIP_FRESING, B.TIP_BLENDER):
        assert "not changed" in text
    assert "Show all of Blender" in B.TIP_SETTING and "Colours" in B.TIP_SETTING
    assert "\n" not in B.TIP_SETTING


def test_no_undo_step_and_the_switch_is_kept_through_an_undo():
    from fresing_render.blender import quiet
    assert "UNDO" not in quiet.FRESING_OT_blender_all.bl_options
    scene = bpy.context.scene
    before = workspaces.name_of(scene)
    try:
        workspaces.switch(scene, "Essentials")
        bpy.ops.fresing.blender_switch(to="blender")
        kept = B._fields(scene)
        assert B.VIEW[scene.name] == kept and kept[0] == "Full access" and kept[3]
        B._undo_pre()                                      # Ctrl+Z to a step made before the switch:
        scene.fresing.ws_name = "Essentials"               # undo puts the scene's old fields back …
        del scene[quiet.KEEP]
        B._undo_post()                                     # … and the switch's are put back after it
        assert B._fields(scene) == kept
        workspaces.switch(scene, "Essentials")             # the Workspace picker: no longer the switch's
        B._undo_pre()
        scene.fresing.ws_name = "Full access"
        B._undo_post()
        assert scene.fresing.ws_name == "Full access" and scene.name not in B.VIEW
    finally:
        B._forget_view()
        workspaces.switch(scene, "Full access")
        workspaces.switch(scene, before if before != "Client view" else "All functions")


def test_leaving_a_lock_that_is_off_walks_no_object(monkeypatch):
    scene = bpy.context.scene
    ob = bpy.data.objects.new("fr_lock_test", None)
    scene.collection.objects.link(ob)
    try:
        lock._forget_clean()
        ob[lock.MARK] = 1                                  # a mark left in a file (saved in the Client view)
        lock.apply(scene, False)
        assert lock.MARK not in ob and lock._CLEAN[0] == len(bpy.data.objects)
        walks = []
        monkeypatch.setattr(lock, "marked", lambda: walks.append(1) or 0)
        lock.apply(scene, False)
        assert walks == []                                 # the same file state: no walk
        lock._forget_clean()                               # a load / an undo
        lock.apply(scene, False)
        assert walks == [1]
    finally:
        bpy.data.objects.remove(ob)


def test_the_tour_stop_and_the_pc_check_put_the_users_choice_back(layout_file):
    from fresing_render.blender import tour
    B.set_setting(False)                                   # the user's choice: off (in the file too)
    B.show_for_a_while()                                   # the tour stop / the PC check line: on for a while
    assert B.shown_setting() and B.drawn_in_bar()
    assert json.loads(layout_file.read_text())["switch"] is False      # the file keeps the user's choice
    tour.apply(tour.find("start_here"), bpy.context.scene)              # Go on another stop
    assert not B.shown_setting() and not B.drawn_in_bar()
    B.show_for_a_while()
    B._forget_view()                                       # the tour project closes (load_pre)
    assert not B.shown_setting()
    B.set_setting(True)                                    # a user who has it on keeps it on
    B.show_for_a_while()
    B.put_back()
    assert B.shown_setting() and json.loads(layout_file.read_text())["switch"] is True
    stop = tour.find("blender_switch")
    assert stop is not None and stop.setup is not None and stop.check is not None
