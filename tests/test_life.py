"""Task 1047b. Table replay and whole-path exclusions."""
import numpy as np

from fresing_render.core import life


def test_flight_repeats_and_respects_list():
    w = life.World(240, 24, sea=True, wind=(4, -2))
    def gulls(seed, omit=()):
        return [t for b in life.plan(w, 35, seed, omit) if b.kind.id == "gull" for t in b.tracks]
    a, b = gulls(44), gulls(44)
    assert a and len(a) == len(b) and not gulls(44, {"gull"})
    assert not np.array_equal(a[0].xyz, gulls(45)[0].xyz)
    for x, y in zip(a, b):
        for key in ("xyz", "rot", "pose"):
            assert np.array_equal(getattr(x, key), getattr(y, key))
    assert any(np.ptp(x.pose) > 20 for x in a)


def test_midway_and_foreground():
    w = life.World(3, 24, eye=np.array([0, -20, 0]), target=np.zeros(3))
    def allowed(p):
        return life.clear(w, life.Track(np.tile(p, (3, 1)), None, None), .5)
    assert not allowed([0, -9, 0]) and allowed([0, 9, 0])
    assert not allowed([0, -19, 2])
    lo = np.array([[6, -1, 0], [6, -1, 4], [6, -1, 8]])
    w.boxes.append(life.Box(lo, lo + 1, True))
    assert not allowed([6, 0, 4]) and not allowed([6, 0, 2])
    assert not allowed([3, -10, 2]) and allowed([14, 0, 4])


def test_perch_alarm_return_and_sole():
    from fresing_render.core import life_birds as bird
    w = life.World(300, 24)
    w.perches = [(np.zeros(3), 0., 1., None)]
    lo = np.column_stack((w.t*4-16, w.t*0+2, w.t*0))
    w.boxes.append(life.Box(lo, lo+2))
    for key in ("crow", "gull", "pigeon", "cormorant"):
        track, = bird.perch_paths(w, 45, np.random.default_rng(42), key)
        z = track.xyz[:, 2]
        assert z.max() > 4 and np.isclose(z[0], z[-1])
        assert np.any(track.pose < bird.GLIDE)
        for i in [0, -1, 15]:
            v, _, _ = life.kinds()[key].shape(track.pose[i], False)
            assert abs(v[:, 2].min() + z[i]) < .005


def test_water_and_v():
    w = life.World(241, 24, sea=True, water=lambda x, y, t: .1*np.sin(x+t), extra={"outdoors": True})
    gull = list(life.kinds()["gull"].paths(w, 20, np.random.default_rng(6)))[-1]
    assert np.allclose(gull.xyz[-60:, 2], .037 + w.water(gull.xyz[-60:, 0], 0, w.t[-60:]))
    v = list(life.kinds()["geese"].paths(w, 35, np.random.default_rng(6)))
    assert max(v[1].xyz[0, 0], v[2].xyz[0, 0]) < v[0].xyz[0, 0]
    assert v[1].xyz[0, 1] < v[0].xyz[0, 1] < v[2].xyz[0, 1]


def test_tips_clear_the_floor_including_flare():
    from fresing_render.core import life_birds as bird
    w = life.World(300, 24)
    w.perches = [(np.zeros(3), 0., 1., 0)]
    lo = np.column_stack((w.t*4-16, w.t*0+2, w.t*0))
    w.boxes = [life.Box(np.array([-16,-16,-2]), np.array([16,16,0])), life.Box(lo, lo+2)]
    for key, seed in (("crow", 5), ("gull", 2), ("pigeon", 3), ("cormorant", 0)):
        track, = bird.perch_paths(w, 45, np.random.default_rng(seed), key)
        shapes = {}
        for (x, y, _), (_, _, z), pose in zip(track.rot, track.xyz, track.pose):
            if z > 1.1:
                continue
            if pose not in shapes:
                shapes[pose] = bird.shape(pose, False, key)[0]
            vertical = [-np.sin(y), np.cos(y)*np.sin(x), np.cos(y)*np.cos(x)]
            assert z + min(shapes[pose] @ vertical) > -.001, (key, pose)


def test_each_kind_can_set_its_close_view():
    w = life.World(1, 24, eye=np.zeros(3))
    track = life.Track(np.array([[2., 0., 0.]]), np.zeros((1, 3)), np.zeros(1, int))
    assert not life.clear(w, track, .1)
    assert life.clear(w, track, .1, 1.5)
    assert life.Kind("fry", "Fry", None, None, None, .1, 8, camera_min=1.5).camera_min == 1.5


def test_ship_translation_and_station_in_wind():
    from fresing_render.core.life_gull import paths
    w = life.World(240, 24, wind=(5., 0.), sea=True)
    still = next(paths(w, 45, np.random.default_rng(16)))
    assert np.ptp(still.xyz[:, 0]) < 3 and np.all(np.cos(still.rot[:, 2]) < 0)
    w.extra["ship"] = np.column_stack((w.t, w.t*2, w.t*.01))
    moving = next(paths(w, 45, np.random.default_rng(16)))
    assert np.allclose(moving.xyz, still.xyz + w.extra["ship"])
