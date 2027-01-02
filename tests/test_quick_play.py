"""1054g – drag bursts, held keys and the exact picture at release."""
import math

import pytest

bpy = pytest.importorskip("bpy")
from test_anim_bars import addon, lift_ride_back, scene  # noqa: E402,F401
from fresing_render.blender import animation, joints, ops_anim_bars  # noqa: E402
from fresing_render.core import anim_bars as core  # noqa: E402


def test_drag_burst_reads_only_the_picture_drawn(scene):
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    d = ops_anim_bars.Drag(scene, a, 0, core.SCRUB, 50)
    cam = scene.camera
    start = cam.matrix_world.copy()
    frames = []

    def record(sc, *_):
        frames.append(sc.frame_current)

    bpy.app.handlers.frame_change_post.append(record)
    try:
        for i in range(2, 27):
            d.to(10, frame=i)
        assert scene.frame_current == 26 and not frames
        scene.frame_set(scene.frame_current)  # Blender evaluates the latest request at redraw
        assert (cam.matrix_world.translation - start.translation).length < 1e-6
        assert 5 < math.degrees(joints.get_value(joints.find(scene, "Boom"))) < 25
        d.to(20, frame=100)
        d.finish()
        assert frames == [26, 51]
        assert math.degrees(joints.get_value(joints.find(scene, "Boom"))) == pytest.approx(30, abs=.01)
        assert (cam.matrix_world.translation - start.translation).length > .01
    finally:
        bpy.app.handlers.frame_change_post.remove(record)


def test_client_takes_over_mid_scrub(scene):
    from fresing_render.blender import workspaces
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    scene.frame_set(50)
    boom = joints.find(scene, "Boom")
    expected = joints.get_value(boom)
    d = ops_anim_bars.Drag(scene, a, 1, core.SCRUB, 50)
    ops_anim_bars.ACTIVE[0] = d
    try:
        d.to(12, frame=50)
        assert joints.get_value(boom) != expected
        workspaces.switch(scene, "Client view")
        assert ops_anim_bars.ACTIVE[0] is None
        assert joints.get_value(boom) == expected
        assert not animation._bag(boom.motion).fcurves[0].mute
    finally:
        ops_anim_bars._before()
