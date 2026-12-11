"""Prep P0536b prototype: the user's units in the app (``blender/units_choice.py``, ``ui_units.py``) – bpy module."""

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


def test_a_loaded_project_follows_and_the_plan_sheet_keeps_its_unit(uc, tmp_path):
    from fresing_render.blender import lifting_plan as PL
    sc = bpy.context.scene
    sc.unit_settings.length_unit = "METERS"                         # a project whose sheet was in metres
    p = str(tmp_path / "metres.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    assert PL.units(sc) == "m"
    bpy.ops.fresing.units_use(name="Imperial")
    assert PL.units(bpy.context.scene) == "m"                       # the user's inches change no plan sheet
    bpy.ops.wm.open_mainfile(filepath=p)                            # load_post: the scene follows the user
    sc = bpy.context.scene
    assert sc.unit_settings.length_unit == "INCHES" and PL.units(sc) == "m"


def test_a_learning_hub_project_stays_metric(uc, monkeypatch):
    from fresing_render.blender import tour, ui_units
    bpy.ops.fresing.units_use(name="Imperial")
    monkeypatch.setattr(tour, "is_tour", lambda scene: True)
    uc.refresh()
    assert U.show(0.0135, "size") == "13.5 mm" and bpy.context.scene.unit_settings.length_unit == "MILLIMETERS"
    assert ui_units.menu_text() == "Units: Metric (test tour)"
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
