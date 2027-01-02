"""1054g – drag bursts, held keys and the exact picture at release."""

SECS = 74      # until a run has recorded it (task 1022)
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


def test_camera_build_only_reads_what_moved(scene, monkeypatch):
    from fresing_render.blender import camera_path
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    from contextlib import contextmanager
    reads = []
    original = camera_path.reading

    def record(sc, *_):
        reads.append(sc.frame_current)

    @contextmanager
    def counted(*args):
        with original(*args):
            bpy.app.handlers.frame_change_post.append(record)
            try:
                yield
            finally:
                bpy.app.handlers.frame_change_post.remove(record)

    monkeypatch.setattr(camera_path, "reading", counted)
    a.blocks[2].duration += .2  # return trip starts after the camera stopped
    animation.bake(scene, a)
    assert reads == [1]  # refresh the bounds
    reads.clear()
    a.blocks[0].to_angle = math.radians(10)
    animation.bake(scene, a)
    assert 50 in reads


def test_retiming_a_drive_reuses_the_ride_but_new_ground_does_not(monkeypatch):
    from test_vehicle_ride_app import drives, floor, fresh, ridge
    from fresing_render.blender import vehicle_ride
    sc, root, rig = fresh("test_truck")
    floor()
    a, b = drives(sc, root, [(0, 0), (12, 0), (24, 0)])
    calls = []
    solve = vehicle_ride.R.solve

    def count(*args, **kwargs):
        calls.append(1)
        return solve(*args, **kwargs)

    monkeypatch.setattr(vehicle_ride.R, "solve", count)
    animation.bake(sc, a)
    b.start_rule, b.start = "AT", .4
    animation.bake(sc, a)
    assert len(calls) == 1
    ridge(8, 3, .12)
    bpy.context.view_layer.update()
    animation.bake(sc, a)
    assert len(calls) == 2


def test_water_samples_are_the_same_as_reading_every_frame(scene):
    import numpy as np
    from fresing_render.blender import flex, tour
    a = lift_ride_back(scene)
    animation.bake(scene, a)
    boom = tour._ob(scene, "BOOM")
    scene.frame_set(9, subframe=.25)
    offsets = np.array([0, 5, 10, 15, 17])
    ref = flex.read_places(scene, [boom], 2, 18)
    before = flex._STATE["steps"]
    got = flex.read_places(scene, [boom], 2, 18, offsets=offsets)
    assert flex._STATE["steps"] - before == len(offsets)
    assert np.array_equal(got[boom.name], ref[boom.name][offsets])
    assert scene.frame_current == 9 and scene.frame_subframe == .25
    try:
        partial = flex.read_places(scene, [boom], 2, 18, keep=True, offsets=offsets)
        assert np.array_equal(partial[boom.name], got[boom.name])
        assert np.array_equal(flex.read_places(scene, [boom], 2, 18)[boom.name], ref[boom.name])
    finally:
        flex.drop_read()


def test_sea_reads_the_wave_table_once_and_sees_an_edit(monkeypatch):
    from fresing_render.blender import underwater
    import json
    read, calls = json.loads, []

    def count(s):
        calls.append(s)
        return read(s)

    with monkeypatch.context() as patch:
        patch.setattr(underwater.json, "loads", count)
        for f in range(10):
            assert not underwater._in_waves(0., 0., 5., f, "[[0.125]]", 0.)
        assert underwater._in_waves(0., 0., -5., 10, "[[0.25]]", 0.)
    assert calls == ["[[0.125]]", "[[0.25]]"]


def test_still_labels_keep_their_geometry_and_follow_a_part(scene):
    from fresing_render.blender import measure, tour
    part = tour._ob(scene, "BOOM")
    st = measure.settings(scene)
    measure.add(scene, "DISTANCE", [(part, measure.core.point((x, 0, 0))) for x in (0., 1.)])
    st.in_renders = True
    try:
        box = bpy.data.meshes["FR measure box 001"]
        lines = bpy.data.curves["FR measure lines"]
        box.attributes.new("unchanged", "FLOAT", "POINT")
        start = lines.splines[0].points[0].co[:]
        scene.frame_set(2)
        assert "unchanged" in box.attributes
        assert lines.splines[0].points[0].co[:] == start
        part.location.x += 1
        scene.frame_set(3)
        assert lines.splines[0].points[0].co[:] != start
    finally:
        st.in_renders = False
