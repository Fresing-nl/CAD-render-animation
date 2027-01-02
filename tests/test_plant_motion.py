"""1047a. Pure motion rules and the evaluated plant geometry."""
import numpy as np
import pytest

from fresing_render.core import plant_motion as motion


def test_front_travels_downwind_and_leaves_a_quiet_wake():
    t = np.linspace(0, 8, 201)
    np.testing.assert_allclose(motion.gust(t, 0), motion.gust(t+1, motion.FRONT_SPEED))
    assert np.ptp(motion.gust(t, 0)) > .5
    plants = np.array([[3., 0, 0], [3, 10, 0], [.51, 0, 0]])
    screen, room = motion.shelter(plants, np.ones(3), [((-.5, -2, 0), (.5, 2, 3))])
    assert screen[0, 0] > .5 and screen[1, 0] < .1
    assert room[2] < .011 and room[0] > .5
    assert motion.profile("box_hedge", "shrubs").flex < motion.profile("reed", "herbs").flex
    assert motion.profile("litter", "herbs").flex == 0


def test_recovery_second_pass_tracks_and_air():
    t = np.linspace(0, 6, 121)
    pushes = [(10, 1., 0., 1.), (20, 1., 0., 1.)]
    once = motion.response(t, pushes, True)
    twice = motion.response(t, pushes + [(68, 1., 0., 1.)], True)
    assert once[0, 0] == 0 and once[16, 0] == 1
    assert .1 < once[40, 0] < .9 and once[-1, 0] < .05
    assert twice[-1, 0] > .85
    assert motion.response(t, [(15, 0., 0., 2.)], True)[-1, 2] == 2
    assert motion.response(t, pushes, False)[21:, 0].min() < -.1
    assert motion.response(t, [(10, .3, 0, 0), (68, .25, 0, 0)], True)[-1, 0] < .05


def test_near_bends_above_a_fixed_foot_and_far_stays_instanced():
    import bpy
    from fresing_render.blender import green_wind, maker_world_parts
    from fresing_render.core import green_plan, weather

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.object.camera_add(location=(0, -1, 1))
    sc.camera = bpy.context.object
    p = green_plan.from_key("green:nettle:0:DETAILED:low:6")
    p.update(role="herbs", size=[.03, .03, .6], turn=.3, place=[1., 0., 0.])
    list(maker_world_parts._plants(sc.collection, [p, dict(p, place=[31, 0, 0])]))
    ob = sc.objects["FR place Seasonal plants"]
    green_wind.bind(sc, ob)

    def mesh(w, frame):
        for ch, value in (("wind", w), ("wind_x", 1.), ("wind_y", 0.)):
            sc[weather.prop(ch)] = float(value)
        sc.update_tag()
        sc.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        far, = [d.matrix_world.copy() for d in dg.object_instances if d.is_instance]
        assert list(far.translation) == pytest.approx([31, 0, 0])
        verts = ob.evaluated_get(dg).data.vertices
        co = np.empty((len(verts), 3), np.float32)
        verts.foreach_get("co", co.ravel())
        return co

    still = mesh(0, 1)
    bent = mesh(9, 8)
    np.testing.assert_array_equal(mesh(0, 3), still)
    np.testing.assert_array_equal(mesh(9, 8), bent)
    dx = (bent-still)[:, 0]
    z = still[:, 2]
    assert np.abs(dx[z < .02]).max() < .003
    assert dx[z > .5].mean() > .035
    assert np.ptp((dx/z.clip(.01))[z > .1]) > .05
