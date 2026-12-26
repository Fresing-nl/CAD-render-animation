"""Task 0453: the engineer's small points (AI user tests B3 rows 9, 10, 12, 13, 14 and B4 row 21)."""

import os
import sys
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import fresing_render  # noqa: E402
from fresing_render.blender import build, ops_tracks, ops_waycover, panels, place, tracks, workspaces  # noqa: E402
from fresing_render.core import callouts as C  # noqa: E402
from fresing_render.core import workspaces as W  # noqa: E402


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("eng"))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_tracks.step"),
                                       quality="normal") == {"FINISHED"}
    tracks.set_up_test_model(sc)
    yield sc
    fresing_render.unregister()


def part(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def test_row13_a_wheel_is_round_all_the_way(made):
    for n in ("DRIVE SPROCKET", "IDLER SPROCKET", "SUPPORT ROLLER", "BELT PULLEY A"):
        assert tracks.wheel_round(part(made, n)), n
    # the plate behind a pulley's hole has a round face (the hole) but is no wheel
    for n in ("BELT FRAME", "TOP TRACK FRAME"):
        ob = part(made, n)
        assert tracks.wheel_axis(ob) is not None and not tracks.wheel_round(ob), n


def test_row14_a_second_motor_step_starts_with_the_first(made):
    sc = made
    items = tracks.items(sc)
    a = bpy.context.scene.fresing.animations
    a.clear()
    _an, b1 = ops_tracks.add_motor_step(sc, items[0])
    b1.start = 2.0
    _an, b2 = ops_tracks.add_motor_step(sc, items[2])
    assert b2.start == pytest.approx(2.0)


def test_row9_the_welding_workspace_opens_at_welds(made):
    assert W.OPENS_AT["welding"] == "FRESING_PT_welds" and "FRESING_PT_welds" in panels.PARENT
    panels.OPEN.discard("FRESING_PT_welds")
    workspaces.switch(made, "Welding")
    try:
        assert "FRESING_PT_welds" in panels.OPEN and "FRESING_PT_looks" in panels.OPEN
    finally:
        workspaces.switch(made, "All functions")


def test_row12_a_symbols_glyphs_count_as_wide_letters():
    text = "1  ○ a2 ◸ 155  < 135"
    assert "○" not in C.wide_glyphs(text) and C.wide_glyphs("a5") == "a5"
    px = 20
    assert C.estimate_text_width("○", px) >= px
    w = C.estimate_text_width(text, px)
    box = C.place_labels([(20, 150)], [C.box_size(w, px, px)], (540, 300), (200, 40, 500, 260))[0]
    assert box.inside(540, 300, 0)


def test_row10_add_section_waits_for_clicks_and_still_runs_from_names(made):
    assert hasattr(ops_waycover.FRESING_OT_waycover_add, "modal") and hasattr(
        ops_waycover.FRESING_OT_waycover_add, "invoke")
    assert "parts" in ops_waycover.FRESING_OT_waycover_add.__annotations__


def test_row21_full_access_names_structure_not_a_right_click_unlock(made):
    sc = made
    obj = part(sc, "BELT FRAME")
    obj.lock_location = (True, True, True)
    ctx = types.SimpleNamespace(scene=sc, selected_objects=[obj])
    workspaces.switch(sc, "Full access")
    try:
        msg, n = place.why_not(ctx, "TRANSLATE")
        assert n == 1
        assert "right-click" not in msg and "2 Structure > Locked in place" in msg, msg
    finally:
        workspaces.switch(sc, "All functions")
