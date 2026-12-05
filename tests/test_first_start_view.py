"""Task 0519 (user tests P1, P2, P3, P4, P10, P11, C6): the first start, the view and the set-up windows.

Pure Python where it can: the joined workspace, the tidy list and the three-start offer, the start file's view part,
the set-up's last page. Blender as a module for the rest: the set-up's text-size row and house button, Zoom to Mouse
Position once, Hide what I don't use…, Show the whole model. (The Set-up window's Done: tests/test_setup_window.py;
the real app: tools/ui_test_first_setup.py and its 2560 px start.)
"""

import json
import os

import pytest

from fresing_render.core import first_setup as C
from fresing_render.core import functions as F
from fresing_render.core import start as S
from fresing_render.core import usage as U
from fresing_render.core import workspaces as W


# ---------------------------------------------------------------------------
# P1: the joined workspace
# ---------------------------------------------------------------------------

def test_a_joined_workspace_shows_what_any_of_its_kinds_shows_and_nothing_else():
    keys = ["sales", "animator"]
    ws = W.joined(keys)
    assert ws.name == "Sales + Animator" and ws.own and not ws.lock and not ws.blender_ui
    both = W.shown_functions(W.builtin("sales")) | W.shown_functions(W.builtin("animator"))
    assert W.shown_functions(ws) == both
    assert W.shown_functions(ws) != W.shown_functions(W.builtin("all"))          # not All functions
    again = W.from_json(json.dumps(ws.to_dict()))                                # as its file reads back
    assert again.name == ws.name and W.shown_functions(again) == both


def test_every_pair_of_ticks_joins_and_reads_back():
    for a in C.WORK_KEYS:
        for b in C.WORK_KEYS:
            if a >= b:
                continue
            name, why = C.workspace_for([a, b])
            assert " + " in name and "your own" in why
            assert not W.name_problem(name), name
            assert sorted(C.ticks_for(name)) == sorted([a, b])
            assert W.file_name(name).endswith(".json")


def test_many_ticks_give_a_short_name():
    name = W.joined_name([w[2] for w in C.WORK])
    assert len(name) <= W.MAX_NAME and name.endswith("more") and not W.name_problem(name)
    assert C.ticks_for(name) == []                       # a cut name gives no ticks back (the start file keeps them)
    assert W.joined_keys("Sales") == [] and W.joined_keys("Sales + Nonsense") == []
    with pytest.raises(ValueError):
        W.joined(["client"])                              # the Client view is never joined


# ---------------------------------------------------------------------------
# P2: the last page
# ---------------------------------------------------------------------------

def test_the_last_page_offers_the_house_the_step_or_both():
    from fresing_render.blender import first_setup as fs
    assert fs.first_buttons([]) == (False, True)
    assert fs.first_buttons(["cnc"]) == (False, True)
    assert fs.first_buttons(["houses"]) == (True, False)
    assert fs.first_buttons(["houses", "sales"]) == (True, True)


# ---------------------------------------------------------------------------
# P3: tidy up sooner
# ---------------------------------------------------------------------------

def _state(sessions):
    s = U.fresh()
    s["sessions"] = sessions
    return s


def test_the_offer_comes_after_three_starts():
    assert U.THRESHOLD_DEFAULT == 3
    s = _state(2)
    shown = set(F.FUNCTIONS)
    assert U.declutter_candidate(s, shown, set()) == ""
    s["sessions"] = 3
    assert U.declutter_candidate(s, shown, set())


def test_an_older_usage_file_with_the_old_default_gets_three_a_chosen_ten_stays():
    assert U.clean({"declutter": {"threshold": 10}})["declutter"]["threshold"] == 3
    assert U.clean({"declutter": {"threshold": 7}})["declutter"]["threshold"] == 7
    kept = U.clean({"declutter": {"threshold": 10}})          # written back by this version …
    kept["declutter"]["threshold"] = 10                       # … then 10 chosen in My usage
    assert U.clean(json.loads(json.dumps(kept)))["declutter"]["threshold"] == 10


def test_the_tidy_list_takes_panels_not_used_lately_never_one_in_use():
    from fresing_render.core import places
    titles = list(places.PLACES)
    s = _state(1)                                            # no threshold: also on the first day
    shown = set(F.FUNCTIONS)
    all_ = U.tidy_candidates(s, shown, set(), titles=titles)
    assert all_ and all_ == [p for p in titles if p in all_]          # the side panel's order
    first = all_[0]
    s["panels"][first] = [1, 1]                               # used this start
    assert first not in U.tidy_candidates(s, shown, set(), titles=titles)
    s["sessions"] = 1 + U.TIDY_RECENT                          # not used in the last 3 starts
    assert first in U.tidy_candidates(s, shown, set(), titles=titles)
    used = set(U.panel_functions(first))                      # the open project uses it
    assert first not in U.tidy_candidates(s, shown, used, titles=titles)
    assert U.hide_panels(s, [first]) == len(U.panel_functions(first))
    assert first not in U.tidy_candidates(s, shown, set(), titles=titles)      # hidden already
    assert all(F.FUNCTIONS[f].family not in U.NEVER_ASK_FAMILIES
               for p in all_ for f in U.panel_functions(p))


# ---------------------------------------------------------------------------
# P4 / P10: the start file's view part
# ---------------------------------------------------------------------------

def test_the_start_file_keeps_the_view_part(tmp_path):
    path = str(tmp_path / S.FILE_NAME)
    st = S.load(path)
    assert st["view"] == {"zoom": False, "text_size": False}
    st["view"]["zoom"] = True
    S.save(path, st)
    assert S.load(path)["view"] == {"zoom": True, "text_size": False}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"last_run": "0.2.300", "view": "junk"}, fh)
    assert S.load(path)["view"] == {"zoom": False, "text_size": False}     # an older or damaged file


def test_the_text_size_is_asked_on_a_wide_screen_once():
    st = S.fresh()
    assert not S.text_size_asked(st, 1920, 1.0, new_user=True)
    assert not S.text_size_asked(st, 2000, 1.0, new_user=True)
    assert S.text_size_asked(st, 2560, 1.0, new_user=True)
    assert S.text_size_asked(st, 2560, 1.0, new_user=False)
    assert not S.text_size_asked(st, 2560, 1.25, new_user=False)       # an existing user who changed it
    assert S.text_size_asked(st, 2560, 1.25, new_user=True)
    st["view"]["text_size"] = True
    assert not S.text_size_asked(st, 3840, 1.0, new_user=True)


# ---------------------------------------------------------------------------
# Blender as a module
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def addon(tmp_path_factory):
    pytest.importorskip("bpy")
    import fresing_render
    d = tmp_path_factory.mktemp("first_start_view")
    os.environ["FRESING_LOCATIONS_FILE"] = str(d / "fresing_locations.json")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_WORKSPACES_DIR"] = str(d / "Workspaces")
    fresing_render.register()
    import bpy
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield d
    fresing_render.unregister()
    for k in ("FRESING_LOCATIONS_FILE", "FRESING_SETTINGS_FILE", "FRESING_WORKSPACES_DIR"):
        os.environ.pop(k, None)


class _Rec:
    """A layout that writes down labels and buttons."""

    def __init__(self, seen=None):
        self.seen = seen if seen is not None else {"labels": [], "ops": []}
        self.scale_y = 1
        self.enabled = self.active = True
        self.alignment = "LEFT"
        self.ui_units_y = 0

    def _child(self, *a, **k):
        return _Rec(self.seen)

    row = column = box = split = grid_flow = _child

    def label(self, text="", **k):
        self.seen["labels"].append(text)

    def separator(self, *a, **k):
        pass

    def prop(self, *a, **k):
        pass

    def operator(self, idname, text="", **k):
        props = type("P", (), {})()
        self.seen["ops"].append((idname, text, props))
        return props

    def operator_menu_enum(self, *a, **k):
        pass


def test_the_last_page_draws_the_house_button_when_houses_is_ticked(addon, monkeypatch):
    import bpy
    from fresing_render.blender import first_setup
    v = first_setup.values()
    monkeypatch.setattr(first_setup, "save_joined", lambda t: "Houses + Sales")
    try:
        first_setup._S["quiet"] = True
        v.work_houses, v.work_sales = True, False
        rec = _Rec()
        first_setup.draw_done(rec, bpy.context, v)
        actions = [(t, getattr(p, "action", "")) for i, t, p in rec.seen["ops"] if i == "fresing.first_setup_finish"]
        assert ("Open a House Planner scene…", "HOUSE") in actions
        assert not any(a == "IMPORT" for _t, a in actions)
        v.work_sales = True
        rec = _Rec()
        first_setup.draw_done(rec, bpy.context, v)
        actions = [getattr(p, "action", "") for i, t, p in rec.seen["ops"] if i == "fresing.first_setup_finish"]
        assert actions[:2] == ["HOUSE", "IMPORT"]
    finally:
        v.work_houses = v.work_sales = False
        first_setup._S["quiet"] = False


def test_the_welcome_page_asks_the_text_size_on_a_wide_screen(addon, monkeypatch, tmp_path):
    import bpy
    from fresing_render.blender import first_setup, view_start, welcome
    monkeypatch.setattr(welcome, "state_path", lambda: str(tmp_path / S.FILE_NAME))
    monkeypatch.setitem(view_start._RUN, "marked", False)
    v = first_setup.values()
    monkeypatch.setenv(view_start.ENV_WIDTH, "1920")
    rec = _Rec()
    first_setup.draw_welcome(rec, bpy.context, v)
    assert not any(i == "fresing.text_size_pick" for i, _t, _p in rec.seen["ops"])
    monkeypatch.setenv(view_start.ENV_WIDTH, "2560")
    rec = _Rec()
    first_setup.draw_welcome(rec, bpy.context, v)
    sizes = [(t, p.size) for i, t, p in rec.seen["ops"] if i == "fresing.text_size_pick"]
    assert sizes == [("100 %", "100"), ("125 %", "125"), ("150 %", "150")]
    assert welcome.load()["view"]["text_size"]                  # asked: an update does not ask again
    was = bpy.context.preferences.view.ui_scale
    monkeypatch.setattr(first_setup, "save_prefs", lambda: True)
    try:
        assert bpy.ops.fresing.text_size_pick(size="125") == {"FINISHED"}
        assert abs(bpy.context.preferences.view.ui_scale - 1.25) < 1e-4
        assert view_start.current_size() == "125"
    finally:
        bpy.context.preferences.view.ui_scale = was


def test_zoom_to_the_mouse_is_switched_on_once(addon, monkeypatch, tmp_path):
    import bpy
    from fresing_render.blender import first_setup, view_start, welcome
    monkeypatch.setattr(welcome, "state_path", lambda: str(tmp_path / S.FILE_NAME))
    monkeypatch.setattr(first_setup, "save_prefs", lambda: True)
    inputs = bpy.context.preferences.inputs
    was = inputs.use_zoom_to_mouse
    try:
        inputs.use_zoom_to_mouse = False
        assert not view_start.zoom_once()                         # background: never
        monkeypatch.setattr(welcome, "suppressed", lambda: False)
        assert view_start.zoom_once() and inputs.use_zoom_to_mouse
        inputs.use_zoom_to_mouse = False                           # the user switches it off again …
        assert not view_start.zoom_once() and not inputs.use_zoom_to_mouse      # … and keeps it off
        assert welcome.load()["view"]["zoom"]
    finally:
        inputs.use_zoom_to_mouse = was


def test_an_existing_user_is_asked_once_only_at_a_quiet_start(addon, monkeypatch, tmp_path):
    from fresing_render.blender import view_start, welcome
    monkeypatch.setattr(welcome, "state_path", lambda: str(tmp_path / S.FILE_NAME))
    monkeypatch.setattr(welcome, "suppressed", lambda: False)
    monkeypatch.setitem(view_start._RUN, "asked", False)
    opened = []
    monkeypatch.setattr(view_start.bpy.app.timers, "register", lambda fn, **k: opened.append(fn))
    monkeypatch.setenv(view_start.ENV_WIDTH, "2560")
    st = S.fresh()
    st["last_run"] = "0.2.300"
    welcome.save(st)
    assert not view_start.ask_once("whats_new")                   # What's new first
    assert view_start.ask_once("") and opened                      # the next quiet start
    assert welcome.load()["view"]["text_size"]
    view_start._RUN["asked"] = False
    assert not view_start.ask_once("")                             # once


def test_hide_what_i_dont_use_hides_the_ticked_panels(addon, monkeypatch):
    import bpy
    from fresing_render.blender import usage, workspaces
    monkeypatch.setattr(usage, "save", lambda force=False: True)
    bpy.ops.wm.read_homefile(app_template="")
    scene = bpy.context.scene
    workspaces.ensure(scene)
    workspaces.switch(scene, "All functions")
    st = usage.state()
    was = list(st["hidden"])
    try:
        rows = usage.tidy_list(scene)
        assert rows, "a new user's panels are all 'not used lately'"
        wm = bpy.context.window_manager
        from fresing_render.blender import ops_usage
        ops_usage.fill_tidy(bpy.context)                                       # what the window opens with
        assert [r.panel for r in wm.fresing_tidy] == rows                       # all ticked
        for r in wm.fresing_tidy[1:]:
            r.hide = False                                                     # keep all but the first
        assert bpy.ops.fresing.usage_tidy("EXEC_DEFAULT") == {"FINISHED"}
        assert set(U.panel_functions(rows[0])) <= set(st["hidden"])
        assert not set(U.panel_functions(rows[1])) & set(st["hidden"])
        assert rows[0] not in usage.tidy_list(scene)
    finally:
        st["hidden"][:] = was
        usage.apply_personal(scene)


def test_show_the_whole_model_frames_the_model_not_the_surroundings(addon):
    import bpy
    from fresing_render.blender import build, ui_header
    bpy.ops.wm.read_homefile(app_template="")
    scene = bpy.context.scene
    for o in list(scene.objects):
        bpy.data.objects.remove(o)
    part = bpy.data.objects.new("PART", bpy.data.meshes.new("PART"))
    part.data.from_pydata([(0, 0, 0), (2, 0, 0), (0, 1, 0), (0, 0, 3)], [], [(0, 1, 2), (0, 1, 3)])
    part[build.PROP_KIND] = "part"
    part.location = (10, 0, 0)
    hall = bpy.data.objects.new("FR hall", bpy.data.meshes.new("HALL"))
    hall.data.from_pydata([(-100, -100, 0), (100, -100, 0), (0, 100, 50)], [], [(0, 1, 2)])
    for o in (part, hall):
        scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    objs = ui_header.whole_model_objects(scene)
    assert objs == [part]
    lo, hi = ui_header.frame_box(objs)
    assert list(lo) == pytest.approx([10, 0, 0]) and list(hi) == pytest.approx([12, 1, 3])
    assert ui_header.frame_box([]) is None
    assert bpy.ops.fresing.view_whole() == {"CANCELLED"}          # no 3D view in a background run: says so
    desc = bpy.ops.fresing.view_whole.get_rna_type().description
    assert "hall" in desc and "sea" in desc


def test_the_new_buttons_work_in_the_client_view():
    from fresing_render.blender import form_window, lock
    for op in ("fresing.view_whole", "fresing.text_size", "fresing.text_size_pick", "fresing.usage_tidy"):
        assert lock.allowed(op), op
    assert "fresing.usage_tidy" in form_window.WINDOWS and "fresing.text_size" in form_window.WINDOWS
