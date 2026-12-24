"""A machine on track sets over the ground (task 0868a): the sums of core/track_ride.py and the text of core/track_sets.py.
No Blender. The machine: four sets of two 2.4 m tracks (tests/track_ride_kit.py)."""
import math

import numpy as np
import pytest
from track_ride_kit import beach, four, go, shake, shape, straight, touch

from fresing_render.core import track_ride as T
from fresing_render.core import track_sets as S


def flat(x, y):
    return 0.0 * x


def test_a_flat_floor_moves_nothing_and_a_track_runs_what_it_drives():
    m, r, _g = go(flat, way=straight(100.0, 2.0))
    assert np.abs(r.tilt).max() < 1e-9 and np.abs(r.side).max() < 1e-9 and np.abs(r.slide).max() < 1e-9
    assert np.abs(r.place[:, 2, 3]).max() < 1e-9 and not r.ends
    for run in r.run:                                                       # the brief: within 1 mm in 100 m
        assert np.abs(run[-1] - 100.0).max() < 1e-6


@pytest.mark.parametrize("f, tilt, side", [(lambda x, y: y / 8, 0.0, 0.0), (lambda x, y: x / 8 + 0 * y, 0.0, 0.0),
                                           (lambda x, y: x / 10 - y / 9, 0.0, 0.0)])
def test_a_slope_lies_under_every_track_and_nothing_trembles(f, tilt, side):
    m, r, _g = go(f)
    sunk, high = touch(m, r, f)
    assert sunk < 1e-3 and high < 1e-3
    assert np.abs(r.tilt).max() < 1e-6 and np.abs(r.side).max() < 1e-6      # frame and sets lean alike
    assert max(shake(r)) < 1e-4
    n = np.array([-(f(1.0, 0.0) - f(0.0, 0.0)), -(f(0.0, 1.0) - f(0.0, 0.0)), 1.0])
    assert r.place[50][:3, 2] == pytest.approx(n / np.linalg.norm(n), abs=1e-6)
    long = 22.0 * math.sqrt(1 + (f(1.0, 0.0) - f(0.0, 0.0)) ** 2)           # up a slope the way is longer
    for run in r.run:
        assert run[-1] == pytest.approx([long, long], abs=1e-3)


@pytest.mark.parametrize("name, f", [
    ("a kerb", lambda x, y: .15 * (x > 10)),
    ("a 30 cm step under the left sets", lambda x, y: .3 * ((x > 10) & (y > 0))),
    ("a 30 cm step down", lambda x, y: -.3 * (x > 10)),
    ("a ramp", lambda x, y: np.clip((x - 8) / 6, 0, 1.5)),
    ("a rough beach", beach),
    ("a beach, level", lambda x, y: beach(x, y, 0.0)),
])
def test_no_track_floats_or_sinks_over_rough_ground(name, f):
    """The brief: at most 3 cm."""
    m, r, _g = go(f)
    sunk, high = touch(m, r, f)
    assert sunk < 0.03 and high < (0.05 if "step" in name else 0.03), (name, sunk, high)   # (a step: 1 or 2 frames)
    assert shake(r)[0] < 1.2 and shake(r)[1] < 12, (name, shake(r))


def test_a_hollow_shorter_than_the_track_is_bridged():
    for wide in (1.0, 1.5, 2.0):
        m, r, _g = go(lambda x, y: -2.0 * ((x > 10) & (x < 10 + wide)))
        assert np.abs(r.tilt).max() < math.radians(0.6) and np.abs(r.place[:, 2, 3]).max() < 0.02, wide
        assert not [e for e in r.ends if e[0] == "air"]


def test_a_set_over_a_wide_trench_hangs_and_is_named_with_its_frames():
    f = lambda x, y: -2.0 * ((x > 10) & (x < 18) & (y > 0))  # noqa: E731
    m, r, _g = go(f)
    air = [e for e in r.ends if e[0] == "air"]
    assert {e[1] for e in air} == {0, 2}                                    # the two left sets, one after the other
    a, b = next((e[2], e[3]) for e in air if e[1] == 0)
    x = r.place[[a, b], 0, 3] + 3.0
    assert 10.0 < x[0] < 13.0 and 15.0 < x[1] < 19.5
    assert touch(m, r, f)[0] < 0.05
    assert np.abs(r.place[:, 2, 3]).max() < 0.6                             # the frame does not go down with it


def test_a_turn_on_the_spot_runs_left_and_right_against_each_other():
    n = 501
    for sign in (1.0, -1.0):
        way = np.zeros((n, 2)), sign * np.linspace(0, 2 * np.pi, n)
        m, r, _g = go(lambda x, y: y / 8, way=way)
        assert touch(m, r, lambda x, y: y / 8)[0] < 0.03
        for i, s in enumerate(m.sets):
            for j, t in enumerate(s.tracks):
                assert r.run[i][-1, j] == pytest.approx(-sign * 2 * np.pi * t.y, rel=0.02), (i, j)   # each its own way


def test_backwards_and_standing_still():
    m, r, _g = go(flat, way=straight(10.0, sign=-1.0))
    assert all(np.allclose(q[-1], -10.0, atol=1e-9) for q in r.run)
    way = np.repeat([[4.3, 0.7]], 50, 0), np.full(50, 0.3)
    m, r, _g = go(beach, way=way)
    assert np.ptp(r.tilt, axis=0).max() == 0.0 and np.ptp(r.place, axis=0).max() == 0.0
    assert all(np.abs(q).max() == 0.0 for q in r.run)
    # a stop on the way: nothing moves while it stands
    x = np.concatenate([np.linspace(0, 6, 200), np.full(80, 6.0), np.linspace(6, 12, 200)])
    m, r, _g = go(beach, way=(np.stack([x, 0 * x], 1), 0 * x))
    assert np.ptp(r.tilt[200:279], axis=0).max() < 1e-9 and np.ptp(r.place[200:279], axis=0).max() < 1e-9


def test_a_bend_gives_each_track_its_own_way():
    a = np.linspace(0, np.pi / 2, 400)
    way = np.stack([20 * np.sin(a), 20 - 20 * np.cos(a)], 1), a
    m, r, _g = go(flat, way=way)
    for i, s in enumerate(m.sets):
        for j, t in enumerate(s.tracks):
            assert r.run[i][-1, j] == pytest.approx((20 - t.y) * np.pi / 2, abs=0.02)


def test_the_frame_stays_level_on_its_cylinders():
    f = lambda x, y: beach(x, y, 0.0) + 0.2 * np.clip((x - 6) / 4, 0, 1) * (y > 0)  # noqa: E731
    m = four(level=True, stroke=0.5)
    for s in m.sets:
        s.side = math.radians(12.0)
    m, r, _g = go(f, m)
    assert np.abs(r.place[:, :3, 2] - [0, 0, 1]).max() < 1e-12
    sunk, high = touch(m, r, f)
    assert np.abs(r.slide).max() > 0.08 and sunk < 0.03 and high < 0.04     # (two stiff tracks on one beam: one hangs a little)
    m, r, _g = go(lambda x, y: x / 6 + 0 * y, four(level=True, stroke=0.2))     # more than the cylinders can
    assert any(e[0] in ("slide", "air") for e in r.ends)


def test_a_set_at_the_end_of_its_tilt_is_named():
    m = four()
    for s in m.sets:
        s.up = s.down = math.radians(4.0)
    m, r, _g = go(lambda x, y: np.clip((x - 8) / 3, 0, 1.0), m)
    got = [e for e in r.ends if e[0] == "tilt"]
    assert got and np.degrees(np.abs(r.tilt)).max() <= 4.0 + 1e-9
    m.sets[0].side = 0.0
    m, r, _g = go(beach, m)
    assert np.abs(r.side[:, 0]).max() == 0.0 and np.abs(r.side[:, 1]).max() > 0.0


def test_three_tracks_a_far_pivot_two_sets_and_tracks_in_line():
    for m in (four((0.8, 0.0, -0.8)), four(pivot=(0.7, 0.0, 0.8)),
              four(at=((0, 2.5), (0, -2.5))),
              T.Machine([T.Set((x, y, .8), [T.Track(y, .3, shape(x + d, 1.4)) for d in (1.1, -1.1)])
                         for x in (4, -4) for y in (2, -2)])):
        m, r, _g = go(beach, m)
        sunk, high = touch(m, r, beach)
        assert sunk < 0.03 and high < 0.06, (len(m.sets), sunk, high)


def test_the_same_whatever_way_it_heads():
    """Turned with its ground by any angle, the machine does the same."""
    xy, head = straight(12.0)
    one = go(beach, way=(xy, head))[1]
    a = 0.7
    c, s = math.cos(a), math.sin(a)
    two = go(lambda x, y: beach(c * x + s * y, -s * x + c * y), way=(xy @ np.array([[c, s], [-s, c]]), head + a))[1]
    assert np.abs(one.tilt - two.tilt).max() < math.radians(0.6)
    assert np.abs(one.place[:, 2, 3] - two.place[:, 2, 3]).max() < 0.01


# ---------------------------------------------------------------------------------------------------------------- the text

def test_the_underside_is_the_lower_outline_and_a_block_gets_a_nose():
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    ring = np.stack([np.where(np.cos(a) > 0, 1.0, -1.0) + 0.3 * np.cos(a), 0.3 + 0.3 * np.sin(a)], 1)
    got = np.array(S.underside(ring))
    assert got[0][0] == pytest.approx(-1.3, abs=0.01) and got[-1][0] == pytest.approx(1.3, abs=0.01)
    assert got[:, 1].min() == pytest.approx(0.0, abs=2e-3) and (np.diff(got[:, 0]) > 0).all() and len(got) <= 40
    block = np.array(S.underside([(-1, 0), (1, 0), (1, .5), (-1, .5)], nose=True))
    assert block[0][1] > 0.1 and block[:, 0].min() == -1.0 and np.sum(block[:, 1] < 1e-9) == 2
    assert S.underside([(0, 0)]) == [] and S.track("x", np.zeros((0, 3))) is None


def test_which_tracks_make_a_set():
    boxes = [(x - 1, x + 1, y + d - .2, y + d + .2) for x in (4, -4) for y in (3, -3) for d in (.6, -.6)]
    assert sorted(map(sorted, S.by_place(boxes))) == [[0, 1], [2, 3], [4, 5], [6, 7]]
    assert sorted(map(sorted, S.by_place(boxes[::2]))) == [[0], [1], [2], [3]]              # four alike: four sets
    ups = [[f"T{i}", f"S{i // 2}"] for i in range(8)]
    assert [i for _a, i in S.group(ups, ["FRAME"], boxes)] == [[0, 1], [2, 3], [4, 5], [6, 7]]
    ups = [[f"T{i}", f"S{i // 2}", "RUNNING GEAR"] for i in range(8)]                       # one sub-assembly holds all
    assert [i for _a, i in S.group(ups, ["FRAME"], boxes)] == [[0, 1], [2, 3], [4, 5], [6, 7]]
    assert [sorted(i) for _a, i in S.group([[] for _ in boxes], [], boxes)] == [[0, 1], [2, 3], [4, 5], [6, 7]]


def test_names_say_where_a_set_is():
    assert S.place_words([(4, 3), (4, -3), (-4, 3), (-4, -3)]) == ["Front left", "Front right", "Rear left", "Rear right"]
    assert S.place_words([(4, 0), (-4, 2), (-4, -2)]) == ["Front middle", "Rear left", "Rear right"]
    assert S.place_words([(0, 2), (0, -2)]) == ["Left", "Right"]


def _spec(**k):
    ss = [{"name": n, "parts": [n], "pivot": [x, y, .8], "from": "pin", "tilt": S.TILT, "side": S.SIDE,
           "tracks": [{"name": "t", "key": "", "parts": [n], "y": y, "half": .3, "shape": [list(p) for p in shape(x)]}]}
          for n, x, y in (("A", 3, 2), ("B", 3, -2), ("C", -3, 0))]
    return {**S.empty(), "frame": [float(v) for v in np.eye(4).ravel()], "sets": ss, **k}


def test_the_check_says_what_is_wrong():
    assert S.problems(_spec()) == [] and S.check(_spec()) == []
    one = _spec()
    one["sets"] = one["sets"][:1]
    assert any(n.bad for n in S.check(one))
    far = _spec()
    far["sets"][0]["pivot"][0] += 1.1
    assert [n.set for n in S.check(far)] == [0] and "before the middle" in S.check(far)[0].text
    twice = _spec()
    twice["sets"][1]["parts"] = ["A"]
    assert any(n.bad and "'A'" in n.text for n in S.check(twice))
    held = _spec(held="C")
    assert any(n.bad and "frame part" in n.text for n in S.check(held))
    for broken in ({"sets": 3}, {**_spec(), "frame": [1, 2]}, {**_spec(), "sets": [{"name": "x"}]}, {**_spec(), "format": 99}):
        assert S.problems(broken)


def test_what_a_build_says():
    sp = _spec()
    m = S.machine(sp)
    xy, head = straight(20.0)
    r = T.ride(m, xy, head, T.Raster(lambda p, z: np.where(p[:, 1] > 1, np.clip((p[:, 0] - 8) * .6, 0, 1.2), 0.0)), 0 * head)
    said = S.words(sp, r, 11, 25.0)
    assert any(t.startswith("'A' is at the end of its") and "frame" in t for t in said), said
    assert "A " in S.left_over(sp, r) and "mm" in S.left_over(sp, r)
    assert S.left_over(sp, T.ride(m, xy, head, T.Raster(lambda p, z: 0 * z), 0 * head)) == \
        "Every pivot stays where it is on the frame"
