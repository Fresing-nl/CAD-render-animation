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


def test_contact_map_from_built_movement_survives_reopen_and_clears(tmp_path):
    import bpy
    from fresing_render.blender import maker_world_parts, plant_touch
    from fresing_render.core import green_plan

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    p = green_plan.from_key("green:reed:0:LIGHT:low:6")
    p.update(role="herbs", size=[.03, .03, 1.2], turn=.3, place=[0., 0., 0.])
    list(maker_world_parts._plants(sc.collection, [p, dict(p, place=[0., 5., 0.])]))
    bpy.ops.mesh.primitive_cube_add(size=.6)
    box = bpy.context.object
    box["fr_kind"] = "part"
    for f, x in [(1, -3.), (25, 0.), (49, 3.)]:
        box.location = x, 0, .3
        box.keyframe_insert(data_path="location", frame=f)
    sc.frame_set(9)
    plant_touch.bake(sc, 100)
    assert sc.frame_current == 9

    def press(f):
        s = bpy.context.scene
        s.frame_set(f)
        ob, = plant_touch.planters(s)
        from fresing_render.blender import maker_scatter as ms
        mod = ob.modifiers["Plants"]
        a = ob.data.attributes["fr_strip"]
        assert a.data[1].vector.length == 0
        base, start, last = a.data[0].vector
        if not base:
            return 0
        sample = (f-1)/ms.get_input(mod, "Interval")
        index = int(base+np.clip(sample-start, 0, last))
        return ms.get_input(mod, "Contacts").data.vertices[index].co.z

    assert press(1) == 0 and press(25) == 1

    def read_bent():
        ob, = plant_touch.planters(bpy.context.scene)
        verts = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
        assert len(verts)
        return max(v.co.z for v in verts)

    assert read_bent() < .001
    assert 0 < press(70) < .5
    fn = str(tmp_path/"motion.blend")
    bpy.ops.wm.save_as_mainfile(filepath=fn)
    bpy.ops.wm.open_mainfile(filepath=fn)
    sc = bpy.context.scene
    assert press(25) == 1
    assert read_bent() < .001
    box = sc.objects["Cube"]
    box["fr_name"] = "TRACK L"
    plant_touch.bake(sc, 100)
    assert press(90) == 2 and press(1) == 0
    plant_touch.clear(sc)
    assert press(25) == 0


def test_machine_air_and_swept_load():
    field = motion.Field(np.array([[0., 0., 0.], [1.5, 0., 0.]]), [1., 1.], [True, False])
    lo, hi = np.array([-.3, -.3, 0.]), np.array([.3, .3, 1.])
    field.visit(1, lo, hi, np.zeros(3), "vehicle")
    assert set(field.touches) == {0}
    for i, kind in enumerate(("vehicle", "rotor", "exhaust")):
        field.visit(i+2, lo, hi, np.array([12, 0, 0]), kind)
        assert field.touches[1][-1][0] == i+2
        assert field.touches[1][-1][1] > 0 and not field.touches[1][-1][3]


def test_sway_slider_refreshes_a_paused_frame_and_touch_can_be_disabled():
    import bpy
    import fresing_render
    from fresing_render.blender import green_wind, maker_world_parts, plant_touch
    from fresing_render.core import green_plan, weather

    bpy.ops.wm.read_factory_settings(use_empty=True)
    own = not hasattr(bpy.types.Scene, "fresing")
    if own:
        fresing_render.register()
    try:
        sc = bpy.context.scene
        p = green_plan.from_key("green:hay_tuft:0:LIGHT:low:6")
        p.update(role="herbs", size=[.03, .03, .7], turn=.3, place=[0., 0., 0.])
        list(maker_world_parts._plants(sc.collection, [p]))
        ob, = plant_touch.planters(sc)
        green_wind.bind(sc, ob)
        for k, v in (("wind", 5.), ("wind_x", 1.), ("wind_y", 0.)):
            sc[weather.prop(k)] = v
        sc.update_tag()
        sc.frame_set(9)
        maker = sc.fresing.maker
        values = []
        for amount in (0., .5, 1.):
            maker.plant_wind = amount
            dg = bpy.context.evaluated_depsgraph_get()
            values.append(next(d.matrix_world.col[2].x for d in dg.object_instances if d.is_instance))
        assert sc.frame_current == 9
        assert values[0] == 0 and values[2] > values[1] > 0
        bpy.ops.mesh.primitive_cube_add(size=.5)
        bpy.context.object["fr_kind"] = "part"
        for enabled in (False, True, False):
            maker.plant_touch = enabled
            plant_touch.bake(sc, 24)
            assert bool(ob.data.attributes["fr_strip"].data[0].vector.length) == enabled
    finally:
        if own:
            fresing_render.unregister()
