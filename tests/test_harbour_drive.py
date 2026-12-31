"""1026e – a Drive that has a real map. Check the actual keys and the sea solver's inputs."""

SECS = 339      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import sail_scenes as S  # noqa: E402
import test_wake_fast_driven as D  # noqa: E402
from fresing_render.blender import maker_terrain, moving_water as MW, surroundings, vessel_sail as VS, wading, wake
from fresing_render.core import terrain
from test_harbour_wake import app  # noqa: F401


def test_drive_gives_the_bow_back_before_stopping():
    MW.forget()
    sc = S.empty()
    ob = D.boat()
    D.boat(y=20)  # 1011c, 5 – the second model keeps an outline on the sea with terrain.
    t = terrain.Terrain.new(200, 80, step=2)
    t.base[:] = -5
    t.refresh_all()
    maker_terrain.make(sc, made=t)
    maker_terrain.take_the_floor(sc)
    sc.fresing.env_detail = "DETAILED"
    S.sea(sc, level=1, ocean="NORTH_SEA")
    sc.fresing.sea.current, sc.fresing.sea.beaufort = 0, 2
    VS.add(sc, [ob], "Fast")
    S.update()
    MW.add(sc, [ob])
    surroundings.outline_again(sc)
    D.drive(sc, ob, [(60, 0)], knots=12)
    rt = MW.runtime(sc)
    assert wake.shown(sc) == "map" and len(rt.areas) == 1
    a = rt.areas[0]
    outside = rt.parts[0].outside
    assert outside[0] == outside[-1] == 0 and outside[99] == 1
    assert a.film.path[1][0] is not None and a.film.path[100][0] is None
    assert a.film.path[sc.frame_end][0] is not None
    assert np.abs(np.diff(outside)).max() <= 1 / 25 + 1e-6
    from fresing_render.blender import animation, wake_fast, wake_waves
    key = wake.PREFIX + "local"
    fc = animation._bag(sc).fcurves.find(f'["{key}"]')
    local = np.array([fc.evaluate(float(i)) for i in range(1, sc.frame_end + 1)])
    np.testing.assert_allclose(local + outside, 1, atol=1e-6)
    mod = wading.sea_object(sc).modifiers[wake_waves.MOD]
    socket = wake_fast._ids(mod.node_group)[key]
    for f in (1, 25, 100, sc.frame_end, 25):
        S.at(sc, f)
        assert getattr(mod.properties.inputs, socket).value == pytest.approx(local[f - 1], abs=1e-5)
    # A name, even the right one, cannot replace a missing outline or a missing keyed speed.
    sea = wading.sea_object(sc)
    outline = list(sea["fr_wake"])
    del sea["fr_wake"]
    assert not wake.mapped(sc, VS.ships(sc)[0], 1, rt.parts[0].path).any()
    sea["fr_wake"] = outline
    speed = animation._bag(sc).fcurves.find(f'["{wake.PREFIX}kn"]')
    speed.mute = True
    assert not wake.mapped(sc, VS.ships(sc)[0], 1, rt.parts[0].path).any()
    speed.mute = False
    MW.remove(sc, [ob])
    MW.sweep(sc)
    assert sc[key] == 0 and animation._bag(sc).fcurves.find(f'["{key}"]') is None
