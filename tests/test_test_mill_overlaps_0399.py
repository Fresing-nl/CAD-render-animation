"""Task 0399 (0378's open point): the test mill's spindle was drawn 32 mm into the spindle housing (the cartridge's
2 mm floor lay across the shaft) and its three servo motors' 4 mm spigots 4 mm into the bed, table and column: the mill
tour project listed them under 'In the model itself'. Fixed in tools/make_test_mill.py (+ ``servo_motor(pilot=)``)."""
from __future__ import annotations

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import clash  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.mark.parametrize("step", ["test_mill.step", "test_mill_cabinet.step", "test_toolpath.step"])
def test_the_mills_spindle_and_motors_are_not_drawn_into_other_parts(step, tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", step), quality="draft") == {"FINISHED"}
    sc.frame_start, sc.frame_end = 1, 2
    sc.fresing.anim_baked = "Test"
    sc.frame_set(1)
    sc.fresing.clash.model_overlaps = True
    run = clash.check(sc, store=False)
    bad = [(r.a, r.b) for r in run.model_rows
           if {r.a, r.b} == {"SPINDLE", "SPINDLE HOUSING"} or "SERVO MOTOR" in r.a + r.b]
    assert bad == [], bad


def test_the_shipped_copies_equal_the_test_data():
    for step in ("test_mill", "test_mill_cabinet", "test_4axis", "test_5axis", "test_atc", "test_toolpath"):
        a = open(os.path.join(HERE, "data", step + ".step"), "rb").read()
        b = open(os.path.join(HERE, "..", "fresing_render", "data", step + ".step"), "rb").read()
        assert a == b, step
