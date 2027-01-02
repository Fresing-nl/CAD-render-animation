"""1047c. World metres, arbitrary frame rate, no Blender."""
import numpy as np

from fresing_render.core import life


def test_water_only():
    kinds = life.kinds()
    for key in ("mackerel", "pouting", "sprat", "cod", "wrasse", "plaice"):
        assert not kinds[key].fits(life.World(1, 24))


def water(frames=240, fps=24):
    from fresing_render.core.life_marine import Habitat
    return life.World(frames, fps, sea=True, centre=(0, 0, -4), extra={"mackerel": Habitat(0., -6.)})


def test_each_fish_and_pose():
    from fresing_render.core.life_fish import FISH, STEPS
    for key in FISH:
        k = life.kinds()[key]
        for pose in range(STEPS + (key == "plaice")):
            for far in [False, True]:
                p, f, c = k.shape(pose, far)
                assert p.shape == c.shape and len(p) > 10
                assert life.distance(p).max() < k.radius
                assert max(max(face) for face in f) < len(p)
                assert np.isfinite(p).all()
        for frames in (1, 200):
            w = water(frames)
            assert k.fits(w)
            tracks = list(k.paths(w, 30, np.random.default_rng(42)))
            assert tracks and all(t.xyz.shape == (frames, 3) for t in tracks)
            assert all(np.isfinite(t.rot).all() for t in tracks)


def test_open_and_close_for_crossing_cable():
    from fresing_render.core.life_marine import part
    w = water()
    lo = np.c_[w.t-5, w.t*0-1, w.t*0-4.1]
    w.boxes.append(life.Box(lo, lo+[.1, 2, .2]))
    paths = []
    for sign in (-1, 1):
        p = np.tile([0., 0., -4.+sign*.04], (240, 1))
        paths.append(part(w, p.copy(), .15, sign))
        assert np.allclose(paths[-1][[0, -1]], p[[0, -1]])
        assert life.clear(w, life.Track(paths[-1], None, None), .15)
    assert paths[1][120, 2]-paths[0][120, 2] > .8


def test_speed_and_replay():
    from fresing_render.core.life_fish import swim
    w = water()
    a = life.plan(w, 40, 12)
    b = life.plan(w, 40, 12)
    assert len(a) == len(b) > 3
    for x, y in zip(a, b):
        assert np.array_equal([t.xyz for t in x.tracks], [t.xyz for t in y.tracks])
    def beats(v):
        p = np.c_[w.t*v, w.t*0, w.t*0]
        return (np.diff(swim(p, w.fps, .3, 0.).pose) < 0).sum()
    assert beats(0) == 0 and beats(.5) >= 2*beats(.25)
