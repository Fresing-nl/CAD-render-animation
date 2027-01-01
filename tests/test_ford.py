"""0862d – a tick on a wheel, a steered tread at a ford, and its prints."""

SECS = 17      # until a run has recorded it (task 1022)
import json
from types import SimpleNamespace

import numpy as np
import pytest


def test_wheels_use_the_rig_sides():
    pytest.importorskip("bpy")
    from fresing_render.blender import moving_water as mw
    wheel = dict(parts=["tyre"], r=.52, axis=[0, 1, 0])
    rig = SimpleNamespace(top=object(), made=json.dumps(dict(axles=[dict(sides=dict(L=dict(wheel=wheel)))])))
    scene = SimpleNamespace(fresing=SimpleNamespace(vehicle_rigs=[rig]))
    assert mw._wheels(scene)["tyre"] == (.52, [0, 1, 0], rig)


def roll(depth=.1, speed=3., track=False):
    from fresing_render.core.water_out import Film
    f = Film(25)
    hub = np.zeros((90, 3))
    hub[:, 0] = np.arange(90) * speed / 25
    hub[:, 2] = .52
    water = np.where(np.arange(90) < 30, depth, np.nan)
    f.roll(hub, np.tile([-.6, .8, 0], (90, 1)), .52, .36, water, 1.4 if track else 0)
    f.finish()
    return f


def test_fan_is_steered_and_shallower_throws_more():
    f = roll()
    assert len(f.drops(20)[0]) > len(roll(.6).drops(20)[0]) > 0
    assert len(f.drops(20)[0]) > len(roll(speed=1.5).drops(20)[0])
    v = f.drops(20)[1].mean(axis=0)
    assert v[1] > .25 * v[0] > 0
    assert len(f.drops(42)[0]) and len(roll(track=True).drops(20)[0])
    assert roll(track=True).drops(20)[0][:, 2].max() > .98


def test_jump_print_width_and_two_drying_times():
    f = roll()
    assert not len(f.prints(15)[0])
    q, strength = f.prints(65)
    assert len(q) and strength[0] > strength[-1] > 0
    assert np.allclose(np.linalg.norm(q[:, 0] - q[:, 1], axis=1), .36)
    assert not len(f.prints(1700)[0])
    for a, b in zip(f.drops(35), roll().drops(35)):
        np.testing.assert_array_equal(a, b)
    assert not len(roll(speed=0).prints(70)[0])


def test_one_tick_on_a_trailer_takes_its_puller_and_both_axles():
    bpy = pytest.importorskip("bpy")
    import fresing_render
    from fresing_render.blender import moving_water as mw, vehicle_rig
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        roots, wheels = [], []
        for name in ("Truck", "Trailer"):
            top = bpy.data.objects.new(name, None)
            scene.collection.objects.link(top)
            roots.append(top)
            rig = vehicle_rig.rigs(scene).add()
            rig.top = top
            rig.data = json.dumps(dict(axles=[dict(sides=dict(L=dict(wheel=dict(parts=[name], r=.5))))]))
            bpy.ops.mesh.primitive_cube_add(size=1)
            wheel = bpy.context.object
            wheel.parent = top
            wheels.append(wheel)
        pair = scene.fresing.combos.add()
        pair.puller, pair.trailer, pair.on = *roots, True
        bpy.context.view_layer.update()
        assert mw.add(scene, [wheels[1]]) == roots[:1]
        assert mw.ticked(scene, wheels[0]) == roots[0] == mw.ticked(scene, wheels[1])
        assert mw.Out.title(scene, wheels[1]) == "Truck, 2 wheels"
        assert set(mw._meshes(scene, mw.runtime(scene))) == set(wheels)
        mw.remove(scene, wheels)
        assert not mw.nodes(scene)
    finally:
        fresing_render.unregister()


def test_six_small_wheels_and_tracks_survive_a_crowded_window():
    pytest.importorskip("bpy")
    from fresing_render.blender import moving_water as mw
    parts = [SimpleNamespace(thing=SimpleNamespace(wheel=.35 if i<6 else 0), key=i,
                             lo=np.zeros(3), hi=np.ones(3)*(i+1)) for i in range(70)]
    rt = SimpleNamespace(parts=parts, tracks={6: [], 7: []})
    chosen = mw._in_water(rt, list(range(len(parts))))
    assert len(chosen) == mw.MOST_THINGS and chosen[:8] == list(range(8))


def test_a_bow_wave_is_local_and_no_water_is_added_to_the_solver():
    from test_moving_water import flat
    f = roll(.3)
    p = flat(90, 60, .1, .3)
    before = p.surface().copy()
    pic = p.picture()
    f.crest(None, 12, p, pic, np.ones_like(pic["z"]))
    assert pic["z"].max() > .1
    assert pic["foam"].max() > .2
    assert not pic["z"][0].any()
    np.testing.assert_array_equal(before, p.surface())
