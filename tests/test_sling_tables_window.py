"""The table window "Sling colours and sizes…" (task 0657c, ``blender/ops_sling_tables.py``): the window's values are
the draft's, its buttons change the draft only, Save writes the library item with the version raised and the library
reads it, a broken row is refused in words, a read-only folder says so, the Settings choice – Blender as a Python
module (the window itself is the real-app test of task 0657d)."""

import json
import os

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.core import locations as L  # noqa: E402
from fresing_render.core import sling_standard as SS  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield
    fresing_render.unregister()


@pytest.fixture()
def win(tmp_path, monkeypatch):
    from fresing_render.blender import locations, ops_sling_tables as O, prefs
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config" / L.STATE_FILE))
    locations.forget()
    locations.set_mine_root(str(tmp_path / "Library"))
    sub = next(k.sub for k in L.KINDS if k.key == "lifting")
    os.makedirs(tmp_path / "Library" / sub, exist_ok=True)
    locations.look_again()
    prefs.get().sling_table = ""
    O._S.update(draft=None, message="", folder="", tables=None, src=None)
    yield O
    prefs.get().sling_table = ""
    O._S.update(draft=None, tables=None, src=None)
    locations.forget()


def _op(name, **kw):
    return getattr(bpy.ops.fresing, name)("EXEC_DEFAULT", **kw)


def test_the_window_opens_on_a_new_table_started_from_en(win):
    assert _op("sling_tables") == {"FINISHED"}
    d = win.draft()
    assert d.fresh and d.std.rows["round_sling"][0].colour == "violet"
    assert win.in_use().builtin


def test_the_window_values_are_the_drafts_and_a_change_goes_to_the_draft(win):
    d = win.draft()
    _op("sling_table_pick", index=2)
    from fresing_render.blender import form_window as fw
    fw.make_group(bpy.types.FRESING_OT_sling_tables)
    g = fw.data("fresing.sling_tables") or bpy.context.window_manager.fr_form_fresing_sling_tables
    assert g.row_wll == d.row().wll
    g.row_colour = "#1E88E5"
    assert d.row().colour == "#1E88E5"
    g.row_swatch = (1.0, 0.0, 0.0)
    assert d.row().colour == "#FF0000"
    g.row_stripes = 4
    assert d.row().stripes == 4
    g.lengths = "1, 2, 5"
    assert d.std.lengths["round_sling"] == [1, 2, 5]
    g.kind = "web_sling"
    assert d.kind == "web_sling" and g.row_wll == d.row().wll
    g.name = "Example Lifting Ltd slings"
    assert d.std.name == "Example Lifting Ltd slings"


def test_add_pick_remove_buttons(win):
    d = win.draft()
    n = len(d.rows())
    _op("sling_table_add")
    assert len(d.rows()) == n + 1
    _op("sling_table_remove")
    assert len(d.rows()) == n
    d.rows().clear()
    _op("sling_table_remove")
    assert "Pick the row" in win._S["message"]


def test_save_writes_the_library_item_and_the_library_reads_it(win):
    d = win.draft()
    d.std.name = "Example Lifting Ltd slings"
    d.select(index=1)
    d.set_field("colour", "#1E88E5")
    _op("sling_table_save")
    assert win._S["message"].startswith("Saved Example Lifting Ltd slings v1"), win._S["message"]
    ts = win.tables()
    assert [t.name for t in ts] == ["Example Lifting Ltd slings"]
    assert ts[0].rows["round_sling"][1].colour == "#1E88E5" and ts[0].level == "mine"
    assert win.in_use().id == ts[0].id                     # Automatic: Mine's table beats the built-in
    _op("sling_table_save")                                # the second save: version 2, the same id
    assert win.tables(force=True)[0].version == 2 and win.tables()[0].id == ts[0].id


def test_a_broken_row_is_refused_in_words_and_nothing_is_written(win):
    d = win.draft()
    d.select(index=0)
    d.set_field("colour", "greenish")
    _op("sling_table_save")
    assert win._S["message"].startswith("Not saved") and "'colour' must be an EN 1492 name" in win._S["message"]
    assert win.tables(force=True) == []


def test_a_read_only_folder_is_marked_and_saving_there_says_so(win, monkeypatch):
    from fresing_render.core import sling_draft as SD
    folder = win.save_folders()[0][0]
    monkeypatch.setattr(SD.L, "writable", lambda p: False)
    _S = win._S
    _S["folder"] = folder
    _op("sling_table_save")
    assert "cannot be written to" in _S["message"] and "read-only" in _S["message"]
    assert not os.listdir(folder)


def test_open_a_table_to_change_it_and_start_again_from_en(win):
    win.draft().std.name = "Acme slings"
    _op("sling_table_save")
    tid = win.tables()[0].id
    _op("sling_table_new")
    assert win.draft().fresh
    _op("sling_table_open", table_id=tid)
    assert win.draft().std.id == tid and not win.draft().fresh and win.draft().next_version() == 2
    _op("sling_table_open", table_id="nope")
    assert "not here" in win._S["message"]


def test_the_settings_choice_picks_the_table_in_use(win):
    from fresing_render.blender import prefs
    win.draft().std.name = "Acme slings"
    _op("sling_table_save")
    tid = win.tables()[0].id
    assert win.in_use_label() == "Automatic"
    _op("sling_table_use", table_id=SS.BUILTIN_ID)
    assert prefs.get().sling_table == SS.BUILTIN_ID and win.in_use().builtin
    assert win.in_use_label() == SS.BUILTIN_NAME
    _op("sling_table_use", table_id=tid)
    assert win.in_use().id == tid and win.in_use_label().startswith("Acme slings v1")
    _op("sling_table_use", table_id="")
    assert prefs.get().sling_table == ""
    prefs.get().sling_table = "gone"
    assert win.in_use().builtin or win.in_use().id == tid          # a table that is not here: Automatic's answer
    assert "not here" in win.in_use_label()


def test_the_choice_is_kept_in_the_settings_file_like_every_setting(win):
    from fresing_render.blender import settings_store
    assert "sling_table" in settings_store.spec()


def test_the_section_is_on_the_general_page(win):
    from fresing_render.blender import ui_settings
    assert any(s.key == "sling_tables" for s in ui_settings.sections("general"))
