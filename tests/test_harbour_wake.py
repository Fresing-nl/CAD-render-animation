"""1026e – one bow wave per hull, through a stop and across a depth change (1007k, fault 6)."""

SECS = 207      # until a run has recorded it (task 1022)

from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import sail_scenes as S  # noqa: E402
from fresing_render.blender import animation, maker_terrain, maker_water, moving_water as MW, moving_water_harbour as MB
from fresing_render.blender import moving_water_hulls as MH, vessel_sail as VS, wading, wake
from fresing_render.core import moving_water_hulls as H, terrain


@pytest.fixture(scope="module", autouse=True)
def app():
    import fresing_render
    fresing_render.register()
    yield
    MW.forget()
    fresing_render.unregister()


def sea(width, bed, level=0):
    MW.forget()
    sc = S.empty()
    ob = S.model() if level else None
    t = terrain.Terrain.new(width, 80, step=2)
    t.base[:] = bed
    t.refresh_all()
    maker_terrain.make(sc, made=t)
    maker_terrain.take_the_floor(sc)
    s = sc.fresing
    s.env_detail, s.water_edge, s.weather.bow = "DETAILED", True, "POS_X"
    S.sea(sc, level=level, ocean="NORTH_SEA")
    s.sea.beaufort, s.sea.current = 2, 0
    S.update()
    return sc, ob


def test_a_short_departure_by_hand_and_both_stops():
    sc, _ = sea(100, -3)
    ob = MB.barge(sc, (0, 0, 0), 0)
    S.update()
    MW.add(sc, [ob])
    bpy.ops.fresing.env_place()
    sc.frame_start, sc.frame_end, sc.render.fps = 1, 37, 24
    for distance in (4, 0.55):
        for f, x in zip((1, 13, 25, 37), (0, 0, distance, distance)):
            ob.location.x = x
            ob.keyframe_insert("location", frame=f)
        S.at(sc, 1)
        MW.prepare(sc)
        assert not MW.ringed(sc) and not wake.shown(sc)
        pictures = []
        for f in (1, 19, 37, 19):
            S.at(sc, f)
            MW.sync(sc)
            assert MW.words_for(sc, ob)[1] == "CHECKMARK"
            assert len(MW.runtime(sc).areas) == 1
            assert wading.sea_object(sc).modifiers[wading.MOD].show_render
            pic = MW.runtime(sc).areas[0].pic
            pictures.append(pic["z"].copy())
            assert pic["z"].min() < -0.5
            if f == 19:
                assert pic["foam"].max() > 0
        np.testing.assert_array_equal(pictures[1], pictures[3])


def test_a_sailing_line_without_a_drive_does_not_have_a_wake_map():
    sc, ob = sea(130, -8, 4)
    assert maker_water.sea_level(sc) == pytest.approx(-1.15)
    sh = VS.add(sc, [ob])
    x, y = VS.start_of(sc, sh)
    VS.set_line(sh, [(x, y), (x + 36, y)])
    sh.begins = "SAILING"
    MW.add(sc, [ob])
    film = S.film(sc, 2)
    for kn in (10, 2):
        sh.speed = kn
        animation.bake(sc, film)
        S.at(sc, 35)
        MW.sync(sc)
        assert wake.shown(sc) in ("", "none")
        assert not MW.ringed(sc) and len(MW.runtime(sc).areas) == 1
        assert MW.runtime(sc).areas[0].pic["foam"].max() > 0.01
        assert not any(o.get("fr_env") == "hull_foam" for o in sc.objects)
        animation.clear_keys(sc)


def test_same_water_at_the_same_place_in_both_directions(monkeypatch):
    t = terrain.Terrain.new(200, 80, step=2)
    t.h[:] = np.where(t.origin[0] + np.arange(t.shape[1]) * t.step < 0, -12, -3)
    monkeypatch.setattr(maker_terrain, "current", lambda sc: t)
    monkeypatch.setattr(maker_water, "sea_level", lambda sc: 0.0)
    sc = SimpleNamespace(render=SimpleNamespace(fps=24, fps_base=1))
    h = SimpleNamespace(length=24, beam=6, keel=-1.1)

    def trip(start, end):
        path = np.tile(np.eye(4), (abs(end - start) * 24 + 1, 1, 1))
        path[:, 0, 3] = np.linspace(start, end, len(path))
        return MH.outside(sc, h, path, np.ones(len(path), bool))

    a, b = trip(-45, 25), trip(-25, 45)
    np.testing.assert_allclose(a[480:], b[:-480])
    np.testing.assert_allclose(a, trip(25, -45)[::-1])
    np.testing.assert_allclose(b, trip(45, -25)[::-1])
    assert a[0] == 1 and a[-1] == 0
    assert 24 <= np.count_nonzero((a > 0) & (a < 1)) <= 48
    assert np.abs(np.diff(a)).max() < 0.05


def test_a_gap_in_the_drive_and_a_stop_return_the_whole_wave():
    fps = 25
    run = H.Place(24, 1.1, 4, 3, 5)
    still = H.Place(24, 1.1, 0, 3, 5)
    places = [still] * 50 + [run] * 150 + [still] * 50
    can = np.array([p is run for p in places])
    can[120] = False
    out = H.wake_share(places, can, fps)
    assert not out[:50].any() and not out[-50:].any()
    assert out[80] == out[160] == 1 and out[120] == 0
    assert np.abs(np.diff(out)).max() <= 1 / fps + 1e-6
    assert not H.wake_share(places, np.zeros(len(places), bool), fps).any()


def test_bow_height_and_shading_get_the_same_share(tmp_path):
    import test_wake_nodes as N
    from fresing_render.core import wake as W
    _, track = N._film()
    _, meta, b = N._map_case(track, W.Hull(length=2 * N.SHIP[0], hb=N.SHIP[1]), tmp_path, 50)
    x, y = N._places(n=1000, long=100)
    ins = N._ins(x + 3, y - 2, *N.SHIP, t=50)

    def wave(local):
        b.ch[wake.PREFIX + "local"] = local
        got = wake.wake_nodes(b, ins, meta, plain=True)
        return np.stack([got["bow"], got["kelvin"], *got["slope"]])

    full = wave(0)
    assert np.all(np.abs(full).max(axis=1) > 1e-4)
    np.testing.assert_allclose(wave(0.65), 0.35 * full, atol=1e-6)
    assert not wave(1).any()
