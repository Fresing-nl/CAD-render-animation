"""Task 0350a: the load-time upgrades of five lanes are gone (before the baseline, CLAUDE.md section 6).

A project of 0.2.195 (``tests/data/old_project_0_2_195.blend``) must still open without a crash, and every lane
whose upgrade was taken out still works on it: Machining (acceleration, tool changer, the interface lock), Motion
(joint drivers), Scene & Render (props for scale, weather steps), Start & learn (workspace), Way covers."""

import contextlib
import io
import os
import shutil

import pytest

bpy = pytest.importorskip("bpy")

HERE = os.path.dirname(__file__)
OLD = os.path.join(HERE, "data", "old_project_0_2_195.blend")


@pytest.fixture(scope="module")
def app():
    import addon_utils

    import fresing_render
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield
    fresing_render.unregister()


@pytest.fixture()
def old(app, tmp_path):
    path = str(tmp_path / "old é.blend")
    shutil.copy(OLD, path)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        bpy.ops.wm.open_mainfile(filepath=path)
    return bpy.context.scene, out.getvalue()


def test_the_old_project_opens_without_a_failing_step(old):
    sc, printed = old
    assert sc.fresing.model_count > 0
    assert "failed" not in printed and "Traceback" not in printed, printed


def test_the_removed_upgrades_are_gone(app):
    from fresing_render.blender import gcode, handlers, joints, props_scale, toolchange, waycover, weather
    for mod, name in ((gcode, "upgrade_accel"), (gcode, "mark_accel"), (toolchange, "upgrade"),
                      (joints, "upgrade_drivers"), (props_scale, "upgrade"), (weather, "upgrade_step"),
                      (waycover, "migrate")):
        assert not hasattr(mod, name), f"{mod.__name__}.{name}"
    steps = [s for s, _fn in handlers._upgrade_steps()]
    assert not {"acceleration", "joint drivers", "tool changer"} & set(steps)


def test_machining_lane(old):
    from fresing_render.blender import machining
    sc, _ = old
    cnc = sc.fresing.cnc
    assert cnc.changer in {"MANUAL", "ATC", "ARM"}
    assert isinstance(cnc.use_accel, bool)
    machining.lock_interface(sc)                      # the function stays (used at Build and set-up)


def test_motion_lane(old):
    from fresing_render.blender import joints
    sc, _ = old
    for j in sc.fresing.joints:
        joints.get_value(j)


def test_scene_and_render_lane(old):
    from fresing_render.blender import props_scale, weather
    sc, _ = old
    before = {ob.name: len(ob.data.polygons) for ob in bpy.data.objects if ob.type == "MESH"}
    assert all(props_scale.VER_KEY not in ob for ob in bpy.data.objects)   # nothing was rebuilt at the open
    anim = sc.fresing.animations.add()
    b = anim.blocks.add()
    b.kind = "WEATHER"
    weather.step_init(sc, anim, b)                    # a new step starts as the weather before it, every value set
    assert weather.step_label(b)
    assert weather.step_state(weather.state(sc), b) == weather.state(sc)
    assert before == {ob.name: len(ob.data.polygons) for ob in bpy.data.objects if ob.type == "MESH"}


def test_start_and_learn_lane(old):
    sc, _ = old
    assert sc.fresing.ws_name                          # a workspace is picked for the opened project


def test_way_cover_lane(old):
    from fresing_render.blender import waycover
    sc, _ = old
    assert "waycover" not in type(sc.fresing).bl_rna.properties.keys()
    assert waycover.covers(sc) == list(sc.fresing.waycovers)
    cover = waycover.settings(sc)                       # the first cover is made in the list
    assert len(sc.fresing.waycovers) == 1 and cover == sc.fresing.waycovers[0]
