"""Import popup options (task 0342) in the app: what the window leaves out is not imported and is listed in the import
report, a model update with other settings brings it back as new, the floor, the tick tree, and "Use these next time
without asking".

Model: ``tests/data/test_crane_a.step`` (made-up crane: bolts, three sub-assemblies)."""

import os
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, import_settings as IS, ops_import  # noqa: E402
from fresing_render.core import import_options as IO  # noqa: E402
from fresing_render.importer import step_meta, step_reader  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    return bpy.context.scene


def window(**kw):
    data = IS.defaults()
    data.update({"picked": [], "paint_look_changed": False})
    data.update(kw)
    data["leave"] = IS.leave_of(data)
    return data


def imported(sc=None, path=CRANE, **kw):
    sc = sc or fresh()
    if kw:
        IS.PENDING[IS.path_key(path)] = window(**kw)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def names(sc):
    return sorted(o.get(build.PROP_NAME, "") for o in build.iter_parts(sc))


def fastener_count(sc):
    return sum(1 for o in build.iter_parts(sc) if step_reader.is_standard_part(o.get(build.PROP_NAME, "")))


def test_left_out_parts_are_not_imported_and_are_reported():
    sc = imported(fasteners="LEAVE", min_mm=260.0)
    assert fastener_count(sc) == 0
    s = sc.fresing
    assert s.report_title.startswith("Imported ") and "left out by the import settings" in s.report_title
    texts = [ln.text for ln in s.report_left]
    assert any("bolts, nuts and washers" in t for t in texts) and any("smaller than 260 mm" in t for t in texts)
    root = build.model_roots(sc)[0]
    st = IS.settings(root)
    assert st.fasteners == "LEAVE" and abs(st.min_mm - 260.0) < 1e-6
    assert IS.stored_leave(root) == {"min_mm": 260.0, "fasteners": "leave"}


def test_an_import_with_the_defaults_is_as_before():
    sc = imported()
    assert fastener_count(sc) == 8 and sc.fresing.report_title == "" and len(sc.fresing.report_left) == 0
    root = build.model_roots(sc)[0]
    assert IS.stored_leave(root) == {} and not IS.settings(root).floor


def test_a_model_update_with_all_parts_brings_them_back_as_new():
    sc = imported(fasteners="LEAVE")
    root = build.model_roots(sc)[0]
    IS.PENDING[IS.path_key(CRANE)] = window(fasteners="INCLUDE")
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft", update_root=root.name) == {"FINISHED"}
    s = sc.fresing
    assert fastener_count(sc) == 8
    assert len(s.report_new) == 8 and len(s.report_missing) == 0
    assert all(step_reader.is_standard_part(x.text) for x in s.report_new)


def test_a_model_update_that_leaves_parts_out_lists_them_as_left_out_not_missing():
    sc = imported()
    root = build.model_roots(sc)[0]
    IS.PENDING[IS.path_key(CRANE)] = window(fasteners="LEAVE")
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft", update_root=root.name) == {"FINISHED"}
    s = sc.fresing
    assert fastener_count(sc) == 0 and len(s.report_missing) == 0
    assert "8 left out by the import settings" in s.report_title
    assert any("bolts, nuts and washers" in ln.text for ln in s.report_left)
    # without the window the update keeps the model's own choices
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft", update_root=root.name) == {"FINISHED"}
    assert fastener_count(sc) == 0 and len(s.report_missing) == 0


def test_on_the_floor_centred():
    sc = imported(floor=True)
    root = build.model_roots(sc)[0]
    bpy.context.view_layer.update()
    lo, hi = build.world_bounds(list(build.iter_parts(sc)))
    from fresing_render.blender import place
    assert abs(place.lowest_z(sc, [root])) < 1e-4
    assert abs((lo[0] + hi[0]) / 2) < 1e-4 and abs((lo[1] + hi[1]) / 2) < 1e-4
    assert IS.settings(root).floor
    # a model update never moves it
    before = root.matrix_world.copy()
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft", update_root=root.name) == {"FINISHED"}
    new = build.model_roots(sc)[0]
    bpy.context.view_layer.update()
    assert (new.matrix_world.translation - before.translation).length < 1e-6


def _op(path=CRANE, **kw):
    op = types.SimpleNamespace(filepath=path, update_root="", again="", finish="PAINT", paint_look="paint_satin",
                               welds=True, quality="draft", up_axis="Z", size_choice="ALL", size_own=10.0,
                               fasteners="INCLUDE", floor=False, more=False, choose=False, remember=False)
    op.__dict__.update(kw)
    return op


def test_the_window_floor_default_and_the_tick_tree():
    sc = fresh()
    op = _op()
    IS.start(bpy.context, op)
    assert op.floor is True                                        # the first model of an empty project
    tree = bpy.context.window_manager.fresing_import_tree
    rows = step_meta.scan(CRANE)["tree"]
    assert [it.name for it in tree] == [r[0] for r in rows]
    assert IS.STATE["fasteners_n"] == 8
    boom = next(it for it in tree if it.label == "BOOM.ASM")
    boom.ticked = False
    assert IS.unticked() == [boom.name] and IS.STATE["tree_left"] == boom.parts
    assert "leaves out 3 parts" in IS.tree_line()
    data = IS.choices(op, bpy.context)
    assert data["skip"] == [boom.name] and data["leave"] == {"skip": [boom.name]} and data["floor"] is True
    IS.stop()
    imported(sc)
    op = _op()
    IS.start(bpy.context, op)
    assert op.floor is False                                       # a second model keeps its CAD place
    IS.stop()


def test_part_size_counts_from_a_stored_import():
    sc = fresh()
    op = _op()
    IS.start(bpy.context, op)
    op.size_choice = "OWN"
    op.size_own = 260.0
    if IS.STATE.get("sizes") is None:
        assert "counted during the import" in IS.size_line(op)
    IS.stop()
    imported(sc)                                                   # now the file is in the import cache
    op = _op(size_choice="OWN", size_own=260.0)
    IS.start(bpy.context, op)
    assert IS.size_line(op) == "Leaves out about 10 parts of 20"          # the reader leaves out 10
    assert IS.min_mm_of(op) == 260.0 and IS.min_mm_of(_op(size_choice="10")) == 10.0
    IS.stop()


def test_use_these_next_time_without_asking():
    sc = fresh()
    from fresing_render.blender import prefs
    if prefs.get() is None:                        # the preferences exist only for an enabled add-on: make its entry
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    p = IS._prefs()
    old = (p.import_ask, p.import_saved)
    try:
        IS.save_choices(window(fasteners="LEAVE", min_mm=5.0, floor=True, quality="draft", up_axis="Z"))
        assert not IS.ask() and IS.saved()["fasteners"] == "LEAVE"
        assert "bolts left out" in IS.saved_line()
        # a file picked with the window switched off comes in with the saved choices, and the message says so
        assert bpy.ops.fresing.import_step(filepath=CRANE, ask=True) == {"FINISHED"}
        assert fastener_count(sc) == 0
        assert "with your saved import settings" in sc.fresing.last_message
        root = build.model_roots(sc)[0]
        from fresing_render.blender import place
        assert abs(place.lowest_z(sc, [root])) < 1e-4                    # the first model: on the floor
        bpy.ops.fresing.import_saved_clear()
        assert IS.ask() and IS.saved() is None
    finally:
        p.import_ask, p.import_saved = old


def test_import_again_with_other_settings_reads_the_file_again():
    from fresing_render.core import import_cache
    sc = imported(fasteners="LEAVE")
    entry = next(e for e in import_cache.entries(ops_import.cache_root())
                 if e.source and os.path.samefile(e.source, CRANE) and "fasteners" in ops_import._stored_leave(e.folder))
    sc = fresh()
    IS.PENDING[IS.path_key(CRANE)] = window(fasteners="INCLUDE")
    assert bpy.ops.fresing.import_step(again=entry.id) == {"FINISHED"}
    assert fastener_count(sc) == 8 and "read again with the new import settings" in sc.fresing.last_message
    sc = fresh()                                               # and without the window: the stored copy as it is
    assert bpy.ops.fresing.import_step(again=entry.id) == {"FINISHED"}
    assert fastener_count(sc) == 0
