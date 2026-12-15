"""Task 0693 (0667 row J): the sea end with grips, the cable above the water, one meaning of "Min. bend 0".

- 0667 cable 0532c #1: once the tensioners grip, a changed water depth left the touch-down off the typed layback for
  good (typed 30 m at 40 m of water showed 29.633 m) – the anchor knew nothing of the free bend the drawn cable makes
  where it leaves the chute at its end.
- 0667 catenary #2, owner's pick (choice 2): the cable between the waterline and the hang-off is weighed at its weight
  in air – the top tension is what the tensioner holds (5.3 % low on the 3 m chute of the test line; ~0.9–1.1 kN low on
  an 8 m one).
- owner's pick (choice 3): "Min. bend 0" means 10 x Ø on deck and in the sea alike, shown with a quiet "(default)".
"""
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
pytest.importorskip("OCP")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
from fresing_render.blender import flex, paths, paths_sea  # noqa: E402
from fresing_render.core import catenary as C  # noqa: E402

LAY_STEP = os.path.join(HERE, "data", "test_lay.step")


# ---------------------------------------------------------------------------------------------------------------------
# the formula (no Blender)
# ---------------------------------------------------------------------------------------------------------------------

def test_dry_weight_adds_the_water_pushed_aside():
    wet = C.wet_weight(0.12)
    assert wet == pytest.approx(13.68, abs=0.01)
    assert C.dry_weight(wet, 0.12) == pytest.approx(wet + 1025.0 * math.pi / 4 * 0.12 ** 2)
    assert C.dry_weight(wet, 0.12) == pytest.approx(25.27, abs=0.01)          # the report's 25.27 kg/m


def test_top_tension_counts_the_cable_above_the_water_dry():
    wet = C.wet_weight(0.12)
    dry = C.dry_weight(wet, 0.12)
    a, h = 22.636, 22.965                                  # the lay line: 20 m of water, layback 30 m (report 0667)
    bottom, top_wet = C.tensions(a, h, wet)
    assert float(top_wet) == pytest.approx(6.12, abs=0.005)                   # what the app said before
    _b, top = C.tensions(a, h, wet, air=2.99, dry=dry)
    assert float(_b) == float(bottom)                      # the bottom tension is the same
    assert float(top) == pytest.approx(6.46, abs=0.005)                       # the hand calculation of 0667
    assert (float(top) - float(top_wet)) / float(top) == pytest.approx(0.053, abs=0.002)    # "5.3 % low"
    # an 8 m chute: the same cable 8 m in the air at its dry weight – about 0.9 kN more than the wet count
    _b, top8 = C.tensions(a, h + 5.0, wet, air=8.0, dry=dry)
    _b, top8_wet = C.tensions(a, h + 5.0, wet)
    assert float(top8 - top8_wet) == pytest.approx((dry - wet) * C.G * 8.0 / 1000.0, rel=1e-12)
    assert 0.85 < float(top8 - top8_wet) < 1.15
    # nothing above the water (a hang-off under the waterline): the wet count, bit for bit
    assert float(C.tensions(a, h, wet, air=0.0, dry=dry)[1]) == float(top_wet)
    # never more air than the height itself
    assert float(C.tensions(a, 3.0, wet, air=9.0, dry=dry)[1]) == pytest.approx(
        float(C.tensions(a, 3.0, dry)[1]) - a * (dry - wet) * C.G / 1000.0)
    # arrays of moments work as before
    got = C.tensions(np.array([a, a]), np.array([h, h]), wet, air=np.array([0.0, 2.99]), dry=dry)[1]
    assert got[0] == pytest.approx(6.12, abs=0.005) and got[1] == pytest.approx(6.46, abs=0.005)


# ---------------------------------------------------------------------------------------------------------------------
# the lay line in the app
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def lay_line(folder, **kw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=LAY_STEP, quality="draft") == {"FINISHED"}
    update()
    made = paths.set_up_lay_line(sc, **kw)
    update()
    return sc, made["cable"]


@pytest.fixture(scope="module")
def gripped(tmp_path_factory):
    return lay_line(tmp_path_factory.mktemp("sea_end_0693"), sea=True, tracks=True)


def test_the_top_tension_of_the_lay_line_counts_the_air_dry(gripped):
    sc, name = gripped
    it = paths.find(sc, name)
    n = paths_sea.numbers(sc, it)
    assert n["layback"] == pytest.approx(30.0, abs=1e-4)
    air = n["height"] + paths_sea.bottom_z(sc, it)
    assert air == pytest.approx(2.99, abs=0.01)            # the chute 2.99 m above the water
    assert n["top"] == pytest.approx(6.46, abs=0.005), n   # 6.12 before (5.3 % low)
    assert n["bottom"] == pytest.approx(3.04, abs=0.005), n


def test_a_gripped_cable_keeps_its_typed_layback_when_the_water_changes(gripped):
    """0667 cable 0532c #1: 29.633 / 44.839 / 38.652 / 25.895 m before."""
    sc, name = gripped
    for d, L in ((40.0, 30.0), (40.0, 45.0), (50.0, 39.0), (20.0, 26.0), (20.0, 30.0)):
        paths.find(sc, name).sea_depth = d
        paths.find(sc, name).sea_layback = L
        it = paths.find(sc, name)
        n = paths_sea.numbers(sc, it)
        assert n["layback"] == pytest.approx(L, abs=1e-4), (d, L, n["layback"])
    # the weight typed: the layback stays where it is typed
    it = paths.find(sc, name)
    it.sea_weight = 30.0
    assert paths_sea.numbers(sc, paths.find(sc, name))["layback"] == pytest.approx(30.0, abs=1e-4)
    paths.find(sc, name).sea_weight = 0.0
    paths.find(sc, name).sea_depth = 20.0


def test_a_bottom_tension_typed_is_the_one_drawn_with_grips(gripped):
    sc, name = gripped
    it = paths.find(sc, name)
    it.sea_depth = 40.0
    it.sea_mode = "TENSION"
    paths.find(sc, name).sea_tension = 3.0
    n = paths_sea.numbers(sc, paths.find(sc, name))
    assert n["bottom"] == pytest.approx(3.0, abs=1e-4), n
    paths.find(sc, name).sea_mode = "LAYBACK"
    paths.find(sc, name).sea_depth = 20.0
    paths.find(sc, name).sea_layback = 30.0


def test_min_bend_0_is_10_x_the_diameter_on_deck_too(tmp_path):
    """0667 choice 3: before, a cable on deck with Min. bend 0 had no bend check at all (its 'CABLE ROLLER', R 0.16 m,
    is tighter than 10 x 120 mm)."""
    sc, name = lay_line(tmp_path, sea=False)
    it = paths.find(sc, name)
    assert it.b_kind != "SEA" and float(it.mbr) == 0.0
    assert paths_sea.mbr_default(it) and paths_sea.min_bend(it) == pytest.approx(1.2, abs=1e-5)
    assert "smallest bend" in it.problem and paths_sea.default_mbr_note(it.problem), it.problem
    assert "MBR 1.2 m" in it.problem and "Min. bend" in it.problem     # where to type the data sheet's
    assert paths.status(sc, it)[1] != "OK"
    it.mbr = 0.1                                                   # a typed MBR: checked against it
    update()
    it = paths.find(sc, name)
    assert "smallest bend" not in it.problem, it.problem
    it.mbr = 0.0                                                   # back to the default: it warns again
    update()
    assert paths_sea.default_mbr_note(paths.find(sc, name).problem)
