"""Task 0536b: the user's units in the app (``blender/units_choice.py``, ``ui_units.py``) – bpy module (from prep P0536b)."""

from __future__ import annotations

import json
import os

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.core import units as U  # noqa: E402
from fresing_render.core import units_store as S  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("units choice")
    os.environ["FRESING_UNITS_FILE"] = str(d / "config é" / S.FILE_NAME)
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    fresing_render.register()
    yield
    fresing_render.unregister()
    for k in ("FRESING_UNITS_FILE", "FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


@pytest.fixture()
def uc():
    from fresing_render.blender import units_choice as UC
    try:
        os.remove(UC.path())
    except FileNotFoundError:
        pass
    UC._S["store"] = None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.length_unit = "METRIC", "MILLIMETERS"   # as the app template makes it
    UC.refresh()
    yield UC
    UC._S["store"] = None
    U.set_current(U.Choice(U.METRIC))


def test_imperial_switches_texts_and_blender_fields_and_is_kept(uc):
    sc = bpy.context.scene
    assert uc.store().label() == "Metric" and sc.unit_settings.length_unit == "MILLIMETERS"
    assert bpy.ops.fresing.units_use(name="Imperial") == {"FINISHED"}
    assert sc.unit_settings.system == "IMPERIAL" and sc.unit_settings.length_unit == "INCHES"
    assert U.show(0.0135, "size") == "0.531 in"                 # units.current() follows
    data = json.load(open(uc.path(), encoding="utf-8"))
    assert data["from"] == "Imperial" and data["working"]["units"]["distance"] == "ft"
    uc._S["store"] = None                                         # a new start reads the file
    uc.refresh()
    assert uc.store().label() == "Imperial"
    bpy.ops.fresing.units_use(name="Metric")
    assert sc.unit_settings.length_unit == "MILLIMETERS" and not os.path.exists(uc.path())


def test_a_switch_sets_the_scene_only_where_it_differs(uc):
    assert uc.apply_all() == 0                                    # Metric on a millimetre scene: nothing to set
    bpy.ops.fresing.units_use(name="Imperial")
    assert uc.apply_all() == 0


def test_the_settings_page_fields_write_through(uc):
    w = bpy.context.window_manager.fresing_units
    w.unit_distance = "ft"
    assert uc.store().label() == "Metric (changed)"
    w.dec_size = 3
    assert U.show(0.0125, "size") == "12.500 mm"
    w.decimal = "COMMA"
    assert U.show(0.0125, "size") == "12,500 mm" and uc.tip_due()
    w.knot = "kt"
    assert U.show(1.0, "sea_speed", stored="kn").endswith("kt")
    w.unit_size = "ft_in"
    w.fraction = "64"
    assert uc.store().working.fraction == 64
    assert bpy.context.scene.unit_settings.length_unit == "INCHES"   # Blender has no good ft + in: inches
    bpy.ops.fresing.units_tip()
    assert not uc.tip_due()


def test_save_as_and_the_menu_label(uc):
    from fresing_render.blender import ui_units
    w = bpy.context.window_manager.fresing_units
    w.unit_distance = "ft"
    assert ui_units.menu_text() == "Units: Metric (changed)"
    assert bpy.ops.fresing.units_save_as(name="Offshore") == {"FINISHED"}
    assert ui_units.menu_text() == "Units: Offshore"
    w.unit_mass = "kg"
    assert bpy.ops.fresing.units_save.poll()
    bpy.ops.fresing.units_save()
    assert S.find(uc.store(), "Offshore").units["mass"] == "kg"
    bpy.ops.fresing.units_delete(name="Offshore")
    assert ui_units.menu_text() == "Units: Custom"


def test_undo_puts_the_users_units_back_on_the_scene(uc):
    sc = bpy.context.scene
    bpy.ops.fresing.units_use(name="Imperial")
    sc.unit_settings.system, sc.unit_settings.length_unit = "METRIC", "MILLIMETERS"   # as an undo step would
    uc._after_undo()
    assert sc.unit_settings.length_unit == "INCHES"


def _save_as_before_0536k(uc, path):
    """Save as an app before 0536k did: no ``fr_plan_length`` mark at the save."""
    h = bpy.app.handlers.save_pre
    h.remove(uc._before_save)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path)
    finally:
        h.append(uc._before_save)


@pytest.mark.parametrize("length,unit,text", [("MILLIMETERS", "mm", "12 350 mm"), ("METERS", "m", "12.35 m")])
def test_an_older_project_keeps_its_plan_unit_until_outputs_are_set_0536k(uc, tmp_path, length, unit, text):
    from fresing_render.blender import lifting_plan as PL
    from fresing_render.core import lifting_drawing as LD
    sc = bpy.context.scene
    sc.unit_settings.length_unit = length                           # a project whose sheet was in this unit
    assert uc.PLAN_KEY not in sc                                    # (0536k: the user's units write no mark)
    p = str(tmp_path / f"old {unit}.blend")
    _save_as_before_0536k(uc, p)
    bpy.ops.fresing.units_use(name="Imperial")
    bpy.ops.wm.open_mainfile(filepath=p)                            # load_post: read once, then the scene follows
    sc = bpy.context.scene
    assert sc[uc.PLAN_KEY] == unit and sc.unit_settings.length_unit == "INCHES"
    assert LD.length_text(12.35, PL.units(sc)) == text              # the user's inches change no older plan sheet
    w = bpy.context.window_manager.fresing_units
    w.output = "Imperial"                                           # Units for outputs set: the plan follows them
    assert sc[uc.PLAN_KEY] == "" and LD.length_text(12.35, PL.units(sc)) == "40.5 ft"
    w.output = "MINE"                                               # As my units: the user's (Imperial)
    assert PL.units(sc).unit("distance").key == "ft"


def test_a_new_project_follows_its_outputs_after_a_save_0536k(uc, tmp_path):
    from fresing_render.blender import lifting_plan as PL
    sc = bpy.context.scene
    p = str(tmp_path / "new.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    assert sc[uc.PLAN_KEY] == ""                                    # the save marks it
    bpy.ops.fresing.units_use(name="Imperial")
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    assert sc[uc.PLAN_KEY] == "" and PL.units(sc).unit("distance").key == "ft"
    bpy.ops.fresing.units_use(name="Metric")
    assert PL.units(sc).unit("distance").key == "m" and PL.units(sc).unit("mass").key == "t"


def test_a_learning_hub_project_stays_metric(uc, monkeypatch):
    from fresing_render.blender import tour, ui_units
    bpy.ops.fresing.units_use(name="Imperial")
    monkeypatch.setattr(tour, "is_tour", lambda scene: True)
    uc.refresh()
    assert U.show(0.0135, "size") == "13.5 mm" and bpy.context.scene.unit_settings.length_unit == "MILLIMETERS"
    assert ui_units.menu_text() == "Units: Metric (Learning hub)"
    assert uc.store().label() == "Imperial"                         # the file keeps the user's choice


def test_units_for_outputs_are_kept_in_the_project(uc):
    w = bpy.context.window_manager.fresing_units
    assert w.output == "MINE" and uc.output_choice().unit("size").key == "mm"
    w.output = "Imperial"
    sc = bpy.context.scene
    assert json.loads(sc[S.OUTPUT_KEY])["units"]["size"] == "in"
    assert uc.output_choice().unit("size").key == "in"
    bpy.ops.fresing.units_use(name="Metric")                        # the user's screen changes nothing there
    assert uc.output_choice().unit("size").key == "in"
    w.output = "MINE"
    assert S.OUTPUT_KEY not in sc


def test_the_settings_tab_and_the_menu_draw(uc):
    from fresing_render.blender import ui_settings
    assert "units" in ui_settings.draw_all(bpy.context)
    from fresing_render.blender.ui_settings import _Any
    from fresing_render.blender import ui_units
    ui_units.TOPBAR_MT_fresing_units.draw(type("M", (), {"layout": _Any()})(), bpy.context)


def test_an_own_preset_is_renamed_and_the_page_draws_it(uc):
    from fresing_render.blender import ui_units
    from fresing_render.blender.ui_settings import _Any
    bpy.ops.fresing.units_use(name="Imperial")
    assert bpy.ops.fresing.units_save_as(name="Offshore") == {"FINISHED"}
    assert bpy.ops.fresing.units_rename(name="Offshore", new_name="Survey") == {"FINISHED"}
    assert uc.store().label() == "Survey" and [p.name for p in uc.store().mine] == ["Survey"]
    assert json.load(open(uc.path(), encoding="utf-8"))["from"] == "Survey"
    assert bpy.ops.fresing.units_rename(name="Survey", new_name="Metric") == {"CANCELLED"}   # refused, said in words
    assert uc.store().label() == "Survey"
    ui_units.draw_page(_Any(), bpy.context)                          # with an own preset (pencil + ×)
    uc.ui().unit_size = "mm"                                         # "(changed)": the kinds' fold opens
    assert uc.store().label() == "Survey (changed)"
    ui_units.draw_page(_Any(), bpy.context)


def test_the_unit_drop_downs_show_the_unit_word_only(uc):
    items = bpy.types.WindowManager.bl_rna.properties["fresing_units"].fixed_type.properties["unit_feed"].enum_items
    assert all("(" not in it.name and len(it.name) <= 8 for it in items), [it.name for it in items]
    assert all(it.description for it in items)


def test_the_decimal_comma_tip_once(uc):
    from fresing_render.blender import ui_top
    from fresing_render.blender.ui_settings import _Any
    assert not uc.tip_due()                                          # a point: no tip
    uc.ui().decimal = "COMMA"
    assert uc.tip_due() and U.show(0.0125, "size") == "12,5 mm"
    ui_top._draw_units_tip(_Any(), bpy.context)
    assert bpy.ops.fresing.units_tip() == {"FINISHED"}
    assert not uc.tip_due()
    uc._S["store"] = None                                            # kept over a restart
    assert not uc.tip_due() and uc.store().decimal == ","
    assert "2 + 5" in __import__("fresing_render.blender.ui_units", fromlist=["x"]).TIP_HINT   # the hint stays


def test_a_switch_keeps_the_part_tree(uc):
    from fresing_render.blender import logic
    sc = bpy.context.scene
    a = bpy.data.objects.new("A", None)
    sc.collection.objects.link(a)
    bpy.context.view_layer.update()
    logic.cached_tree(sc)
    gen = logic._TREE["gen"]
    bpy.ops.fresing.units_use(name="Imperial")
    bpy.context.view_layer.update()
    assert logic._TREE["tree"] is not None and logic._TREE["gen"] == gen   # a scene-only update: kept


def test_the_shared_check_of_the_tour_and_the_pc_check(uc):
    bpy.ops.fresing.units_use(name="Imperial")
    before = open(uc.path(), "rb").read()
    assert "your units: Imperial, not changed" in uc.check()
    assert open(uc.path(), "rb").read() == before and bpy.context.scene.unit_settings.length_unit == "INCHES"


def test_every_scene_of_a_file_follows_the_shown_one_too(uc):
    for n in ("A", "Z"):                                             # Blender 5.2.3: another scene's system set after
        s = bpy.data.scenes.new(n)                                   # the shown one turned the shown one to FEET
        s.unit_settings.system, s.unit_settings.length_unit = "METRIC", "MILLIMETERS"
    bpy.ops.fresing.units_use(name="Imperial")
    assert {s.unit_settings.length_unit for s in bpy.data.scenes} == {"INCHES"}
