"""Task 0531 (owner's pick O1, user tests B6 P4): a cable into the sea in offshore units – water depth, layback and the
cable on the seabed typed and shown in metres (stored values unchanged), the sea named with Hs and Tp, the bend radius
at the tightest chute / sheave and at the touch-down, and a warning when either is below the cable's MBR (typed from
the data sheet, else 10 x its diameter, said as such). Models: tests/data/test_moving.step (``paths.set_up_moving_model``:
a 120 mm cable round the block's 0.5 m SHEAVE and over the HORN into 15 m of water) and tests/data/test_sea.step
(``paths_sea.set_up_test_model``: over three 0.16 m ROLLERs and the 2 m HORN)."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import paths, paths_sea, sea_settings, ui_paths  # noqa: E402
from fresing_render.core import catenary as C  # noqa: E402

HERE = os.path.dirname(__file__)
MOVING = os.path.join(HERE, "data", "test_moving.step")
SEA = os.path.join(HERE, "data", "test_sea.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def load(tmp_path, model, setup):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=model, quality="draft") == {"FINISHED"}
    setup(sc)
    return sc


@pytest.fixture()
def moving(tmp_path):
    return load(tmp_path, MOVING, paths.set_up_moving_model)


def cable(sc):
    return paths.find(sc, paths.MOVING_CABLE)


def test_the_half_metre_sheave_warns_at_once(moving):
    it = cable(moving)
    assert it.mbr == 0.0 and it.b_kind == "SEA"
    # nothing built: the warning is there as soon as the cable hangs into the sea, naming the sheave and the default
    assert "bends tighter than its smallest bend at 'SHEAVE': 0.5 m – MBR 1.2 m (10 × Ø, from the diameter" \
        in it.problem, it.problem
    assert paths.status(moving, it) == (it.problem, "WARN")
    assert paths_sea.default_mbr_note(it.problem)
    # the lift wire (not into the sea, no MBR typed) is checked against the same default since task 0693
    wire = paths.find(moving, paths.MOVING_WIRE)
    assert wire.problem == "" or paths_sea.default_mbr_note(wire.problem), wire.problem


def test_the_bend_radii(moving):
    it = cable(moving)
    b = paths_sea.bends(moving, it)
    assert b["default"] and b["mbr"] == pytest.approx(10.0 * it.diameter) and b["mbr"] == pytest.approx(1.2, abs=1e-4)
    assert b["wheel"] == "SHEAVE" and b["wheel_r"] == pytest.approx(0.5, abs=0.01) and b["wheel_low"]
    n = paths_sea.numbers(moving, it)
    assert b["tdp_r"] == pytest.approx(n["a"]) and not b["tdp_low"]
    lines = ui_paths.bend_lines(b)
    assert lines[0] == ("Bend at 'SHEAVE': R 0.5 m", True)
    assert lines[1][0].startswith("Bend at the touch-down: R ") and lines[1][0].endswith(" m") and not lines[1][1]
    assert lines[2][0].startswith("Smallest bend (MBR) 1.2 m = 10 × Ø, from the diameter")


def test_a_typed_mbr_below_the_sheave_takes_the_warning_away(moving):
    it = cable(moving)
    it.mbr_m = 0.4                               # typed in metres, stored as the MBR (m)
    it = cable(moving)
    assert it.mbr == pytest.approx(0.4) and it.problem == ""
    b = paths_sea.bends(moving, it)
    assert not b["default"] and not b["wheel_low"] and b["mbr"] == pytest.approx(0.4)
    assert "10 × Ø" not in ui_paths.bend_lines(b)[2][0]
    it.mbr_m = 0.8                               # a typed MBR above the sheave: the old words (mm), not the default's
    it = cable(moving)
    assert "MBR 800 mm" in it.problem and not paths_sea.default_mbr_note(it.problem), it.problem


def test_a_tight_touch_down_warns(moving):
    it = cable(moving)
    it.mbr_m = 0.4                               # (the sheave quiet)
    it = cable(moving)
    it.sea_mode = "TENSION"
    it.sea_tension = 0.05                        # a = H / w = 50 N / (13.7 kg/m x 9.81) = 0.37 m < 0.4 m
    it = cable(moving)
    b = paths_sea.bends(moving, it)
    assert b["tdp_r"] is not None and b["tdp_r"] < 0.4 and b["tdp_low"], b
    assert "bends tighter than its smallest bend at the touch-down" in it.problem, it.problem


def test_the_numbers_are_typed_in_metres_and_stored_unchanged(moving):
    it = cable(moving)
    assert (it.sea_depth_m, it.sea_layback_m, it.sea_laid_m) == pytest.approx((15.0, 20.0, 40.0))
    it.sea_layback_m = 25.0                      # the shown field sets the stored one, whose update solves again
    it = cable(moving)
    assert it.sea_layback == pytest.approx(25.0) and paths_sea.numbers(moving, it)["layback"] == pytest.approx(25.0)
    it.sea_depth_m = 18.0
    assert cable(moving).sea_depth == pytest.approx(18.0)
    s = moving.fresing
    s.sea_depth_m = 22.0
    assert s.sea_depth == pytest.approx(22.0) and s.sea_depth_m == pytest.approx(22.0)
    # labels say the unit (the fields themselves have none: Blender would show the scene's millimetres)
    for key in ("sea_layback_m", "sea_depth_m", "sea_laid_m", "mbr_m"):
        assert type(it).bl_rna.properties[key].unit == "NONE"


def test_the_sea_is_named_with_hs_and_tp(moving):
    s = moving.fresing
    s.sea_state = "ROUGH"
    line = sea_settings.state_line(moving)
    assert line.startswith("Rough – Hs ") and ", Tp " in line and line.endswith(" s"), line
    s.sea.type = "NORTH_SEA"
    code = s.sea.state_code
    from fresing_render.core import sea as sea_core
    assert sea_settings.state_line(moving) == sea_core.sea_state_words(code)


def test_rollers_are_not_checked_against_the_default(tmp_path):
    sc = load(tmp_path, SEA, paths_sea.set_up_test_model)
    it = next(x for x in sc.fresing.cables if x.b_kind == "SEA")
    assert it.problem == "", it.problem          # three 0.16 m rollers it runs over, the 2 m horn above 1.2 m
    b = paths_sea.bends(sc, it)
    assert b["wheel"] == "HORN" and b["wheel_r"] == pytest.approx(2.0, abs=0.01) and not b["wheel_low"]
    assert C.MBR_DIAMETERS == 10.0


def test_the_panel_draws(moving):
    """The fold Into the sea draws with the new rows (no error), open."""
    from fresing_render.blender import ui
    it = cable(moving)
    for i, x in enumerate(moving.fresing.cables):
        if x.name == it.name:
            moving.fresing.cables_index = i

    class Layout:                               # a layout that takes every call (draw logic only)
        def __getattr__(self, name):
            return lambda *a, **k: Layout() if name not in ("panel", "panel_prop") else (Layout(), Layout())

    class Ctx:
        scene = moving
        region = type("R", (), {"width": 400})()
        preferences = bpy.context.preferences
        window_manager = bpy.context.window_manager

    was = ui._OPEN_FOLDS
    ui._OPEN_FOLDS = True
    try:
        ui_paths._sea_fold(Layout(), Ctx(), it)
    finally:
        ui._OPEN_FOLDS = was
