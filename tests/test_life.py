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
