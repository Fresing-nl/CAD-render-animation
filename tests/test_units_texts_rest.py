"""Task 0536h: the rest of the app's texts in the user's units – the measure tool's "As my units" + its override,
messages of people / welds / clash / CNC-run / import, `core/units_text.py`. Metric with the point choice reads as
before; an Imperial and a decimal-comma case per area."""

import math

import pytest

from fresing_render.core import cnc_run, clash, measure as ms, units, units_text as ut, weld_cad

METRIC = units.METRIC_CHOICE
from units_feet import FEET as IMPERIAL  # noqa: E402  (task 0705: written for decimal feet)
COMMA = units.Choice(units.METRIC, decimal=",")


@pytest.fixture
def chosen():
    """Sets the screen's choice for the test and puts it back."""
    old = units.current()

    def use(choice):
        units.set_current(choice)
    yield use
    units.set_current(old)


# ---- units_text -----------------------------------------------------------------------------------------------------

def test_like_keeps_the_old_decimals_in_metric_only():
    assert ut.mm(0.0123, 0, choice=METRIC) == "12 mm"
    assert ut.mm(0.0123, 1, choice=METRIC) == "12.3 mm"
    assert ut.mm(0.0123, 0, choice=IMPERIAL) == "0.484 in"      # the unit's own decimals
    assert ut.mm(0.0123, 1, choice=COMMA) == "12,3 mm"
    assert ut.m(1.2345, 2, choice=METRIC) == "1.23 m"
    assert ut.m(120.5, 1, choice=IMPERIAL) == "395.3 ft"
    assert ut.deg(35, 0, choice=METRIC) == "35°"
    assert ut.mm(0.0025, 1, trim=True, choice=METRIC) == "2.5 mm"
    assert ut.mm(0.005, 1, trim=True, choice=METRIC) == "5 mm"


def test_a_decimal_setting_of_his_own_wins():
    ch = units.Choice(units.METRIC.copy(decimals={"size": 2}), decimal=".")
    assert ut.mm(0.0123, 0, choice=ch) == "12.30 mm"


# ---- the measure tool -----------------------------------------------------------------------------------------------

def test_old_measure_units_read_the_same():
    assert ms.fmt(0.5, "MM") == "500.00 mm" and ms.fmt(0.5, "M") == "0.5000 m" and ms.fmt(0.0254, "INCH") == "1.000 in"
    assert ms.size_numbers((5.0, 3.0, 0.5), "MM") == "5 000 × 3 000 × 500 mm"
    assert ms.parts_line((0.01, -0.0025, 0.0), "MM").endswith("mm")
    assert ms.UNITS[:3] == ("MM", "M", "INCH")                 # the old items keep their places


def test_as_my_units_metric(chosen):
    chosen(METRIC)
    assert ms.fmt(0.5, ms.MINE) == "500.0 mm"                    # below 1 m: Sizes
    assert ms.fmt(2.5, ms.MINE) == "2.50 m"                     # from 1 m: Distances
    assert ms.size_numbers((0.5, 0.25, 0.1), ms.MINE) == "500.0 × 250.0 × 100.0 mm"
    assert ms.size_numbers((5.0, 3.0, 0.5), ms.MINE) == "5.00 × 3.00 × 0.50 m"
    assert ms.size_text((0.5, 0.25, 0.1), ms.MINE).startswith("Size: 500.0")
    assert ms.parts_line((0.01, -0.0025, 0.0), ms.MINE) == "X 10.0 · Y −2.5 · Z 0.0 mm"
    r = ms.Result("points", [""], dist=1.23454)
    assert r.value_text(ms.MINE) == "1.23 m"
    assert ms.parts((0, 0, 0), (0.5, 0, 0), ms.MINE)[0]["text"] == "X 500.0 mm"


def test_as_my_units_imperial_and_comma(chosen):
    chosen(IMPERIAL)
    assert ms.fmt(0.0254, ms.MINE) == "1.000 in"
    assert ms.fmt(3.048, ms.MINE) == "10.0 ft"
    assert ms.size_numbers((0.0254, 0.0508, 0.0127), ms.MINE) == "1.000 × 2.000 × 0.500 in"
    chosen(COMMA)
    assert ms.fmt(0.5, ms.MINE) == "500,0 mm"


def test_the_clipboard_value_has_no_grouping_spaces(chosen):
    chosen(METRIC)
    txt = ms.Result("points", [""], dist=12.5).value_text(ms.MINE)
    assert units.NBSP not in txt and " " in txt


@pytest.fixture(scope="module")
def addon():
    bpy = pytest.importorskip("bpy")
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


def test_the_measure_setting_keeps_old_numbers(addon):
    from fresing_render.blender import measure
    items = {i[0]: i[4] for i in measure.UNIT_ITEMS}
    assert items == {"MM": 0, "M": 1, "INCH": 2, "MINE": 3}


def test_a_new_project_starts_on_my_units_and_an_old_projects_saved_mm_reads_mm(addon, tmp_path):
    bpy = addon
    scene = bpy.context.scene
    assert scene.fresing_measure.units == "MINE"
    scene.fresing_measure.units = "MM"
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    scene.fresing_measure.units = "INCH"
    bpy.ops.wm.open_mainfile(filepath=path)
    assert bpy.context.scene.fresing_measure.units == "MM"


# ---- messages -------------------------------------------------------------------------------------------------------

def test_clash_and_cnc_texts_in_units(chosen):
    chosen(METRIC)
    assert clash.mm(0.0123) == "12.3 mm" and clash.mm(0.5) == "500 mm"
    row = cnc_run.Breach("X", 40.0, 112, 1)
    assert cnc_run.breach_text(row) == "X goes 40 mm past its travel at line 112"
    chosen(IMPERIAL)
    assert "in past" in cnc_run.breach_text(row)


def test_weld_words_in_units(chosen):
    chosen(METRIC)
    assert weld_cad._mmw(0.0155) == "15.5 mm" and weld_cad._mmw(0.005) == "5 mm"
    assert weld_cad._mmw(0.01, False) == "10"
    chosen(IMPERIAL)
    assert weld_cad._mmw(0.0254).endswith(" in")
