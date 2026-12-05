"""Task 0529 (user tests M6): a track follows a joint the user picks – a motor's turn (radius from a wheel or typed), a
wheel's own joint, a cable's pay-out – and keeps its own speed joint for when Follows is cleared.

Blender as a Python module, the test model of task 0079 (tests/data/test_tracks.step)."""

import math
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, paths, tracks  # noqa: E402

MODEL = os.path.join(HERE, "data", "test_tracks.step")
MOTOR = "Belt motor"


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("tracks_drive"))
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="normal") == {"FINISHED"}
    out = tracks.set_up_test_model(sc)
    assert tracks.add_test_motor(sc).name == MOTOR      # a motor on its own shaft: it turns none of the belt's wheels
    yield out
    fresing_render.unregister()


def _sc():
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def belt():
    return tracks.find(_sc(), "Belt")


def wrapped(x, length):
    return x - length * math.floor(x / length)


def hinges_on_loop(it, what):
    """Every link's first hinge lies on the loop (the drawn parts follow the driver)."""
    from test_tracks import check_on_loop
    check_on_loop(it, what)


def test_follows_a_motor_with_a_typed_radius(made):
    sc = _sc()
    it = belt()
    own = it.joint
    it.drive = MOTOR
    it = belt()
    assert tracks.status(sc, it)[1] == "ERROR" and "radius" in it.problem      # no radius yet: said, not guessed
    it.drive_radius = 0.05
    it = belt()
    assert tracks.status(sc, it) == (f"{it.parts} parts follow '{MOTOR}'", "OK")
    assert tracks.lead_name(it) == MOTOR and it.joint == own                     # its own speed joint stays
    joints.set_value(joints.find(sc, MOTOR), 1.0)
    update()
    t = tracks.travel_now(sc, it)
    assert min(abs(t - wrapped(0.05, it.length)), abs(t - wrapped(-0.05, it.length))) < 1e-6
    hinges_on_loop(it, "motor 1 rad")
    # the wheels follow the motor now (one tooth per link): pulley A turns 0.05 m x its rate
    wa = next(w for w in it.wheels if w.name == "BELT PULLEY A")
    ja = joints.find(sc, wa.joint)
    assert ja.follows == MOTOR
    assert abs(joints.get_value(ja)) == pytest.approx(0.05 * abs(wa.rate), rel=1e-4)
    # "Runs the other way" turns the chain round
    it.reverse = True
    update()
    assert tracks.travel_now(sc, belt()) == pytest.approx(wrapped(-t, it.length) if t else 0.0, abs=1e-6)
    belt().reverse = False
    joints.set_value(joints.find(sc, MOTOR), 0.0)
    # cleared: back on its own speed joint, the wheels follow it again
    belt().drive = ""
    it = belt()
    assert tracks.lead_name(it) == own and tracks.status(sc, it)[1] == "OK"
    assert joints.find(sc, wa.joint).follows == own
    update()


def test_radius_from_the_selected_wheel(made):
    sc = _sc()
    it = belt()
    it.drive = MOTOR
    it = belt()
    k = next(i for i, w in enumerate(it.wheels) if w.name == "BELT PULLEY A")
    it.wheels_index = k
    with bpy.context.temp_override(scene=sc):
        assert bpy.ops.fresing.track_drive_radius() == {"FINISHED"}
    it = belt()
    assert it.drive_radius == pytest.approx(1.0 / it.wheels[k].rate, rel=1e-6)
    # the motor now turns as pulley A would: pulley A turns exactly as much as the motor
    joints.set_value(joints.find(sc, MOTOR), 0.3)
    update()
    assert abs(joints.get_value(joints.find(sc, it.wheels[k].joint))) == pytest.approx(0.3, rel=1e-4)
    joints.set_value(joints.find(sc, MOTOR), 0.0)
    belt().drive = ""
    belt().drive_radius = 0.0
    update()


def test_follows_a_wheels_own_joint(made):
    """Picking a wheel's joint as Follows: that wheel moves by itself, the chain runs 1 / rate per radian."""
    sc = _sc()
    it = belt()
    wa = next(w for w in it.wheels if w.name == "BELT PULLEY A")
    it.drive = wa.joint
    it = belt()
    assert tracks.status(sc, it)[1] == "OK"
    assert not joints.find(sc, wa.joint).follows
    joints.set_value(joints.find(sc, wa.joint), 0.2)
    update()
    t = tracks.travel_now(sc, it)
    d = 0.2 / abs(wa.rate)
    assert min(abs(t - wrapped(d, it.length)), abs(t - wrapped(-d, it.length))) < 1e-6
    hinges_on_loop(it, "by its pulley")
    joints.set_value(joints.find(sc, wa.joint), 0.0)
    belt().drive = ""
    assert joints.find(sc, wa.joint).follows == belt().joint
    update()


def test_follows_a_cables_pay_out_the_right_way(made):
    """The bottom track runs on the cable by default (0079). Following the same cable's joint finds the same way."""
    sc = _sc()
    it = tracks.find(sc, "Bottom track")
    cab = it.joint
    assert paths.find(sc, tracks.TEST_CABLE).joint == cab
    it.drive = cab
    it = tracks.find(sc, "Bottom track")
    assert it.drive_flip == it.flip
    joints.set_value(joints.find(sc, cab), 0.7)
    update()
    on_drive = tracks.travel_now(sc, it)
    it.drive = ""
    update()
    assert tracks.travel_now(sc, tracks.find(sc, "Bottom track")) == pytest.approx(on_drive, abs=1e-6)
    joints.set_value(joints.find(sc, cab), 0.0)
    update()


def test_build_and_the_video_follow_a_motor(made):
    """Build: a Run motor step on the followed motor (added by the panel's button) drives the belt at every frame, with
    no Python in the drivers."""
    sc = _sc()
    it = belt()
    it.drive, it.drive_radius = MOTOR, 0.05
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = "Motor run", 0.0, "25"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    from fresing_render.blender import ops_tracks
    sc.fresing.tracks_index = list(tracks.items(sc)).index(belt())
    a2, b = ops_tracks.add_motor_step(sc, belt())
    assert a2.name == "Motor run" and b.joint == MOTOR
    rad_s = b.speed_rpm * joints.TURN / 60.0
    assert rad_s * 0.05 * 60.0 == pytest.approx(10.0, rel=1e-3)            # 10 m/min of chain
    animation.bake(sc, a)
    it = belt()
    fcs = list(it.run.animation_data.drivers)
    assert len(fcs) == 1 and fcs[0].driver.is_simple_expression
    assert fcs[0].driver.variables[0].targets[0].id == joints.find(sc, MOTOR).motion
    for f in (1, 26, 101):
        sc.frame_set(f)
        update()
        x = (f - 1) / 25.0 * 10.0 / 60.0
        t = tracks.travel_now(sc, it)
        assert min(abs(t - wrapped(x, it.length)), abs(t - wrapped(-x, it.length))) < 1e-4, f
        hinges_on_loop(it, f)
    animation.clear_keys(sc)
    sc.fresing.animations.remove(len(sc.fresing.animations) - 1)
    sc.frame_set(1)
    belt().drive = ""
    belt().drive_radius = 0.0
    joints.set_value(joints.find(sc, MOTOR), 0.0)
    update()
