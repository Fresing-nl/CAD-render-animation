"""A hydraulic track tensioner (task 0922c), the rule: the sliding wheel of core/track_chain.py, a set's tensioner in
core/track_sets.py, the cylinder a made track draws in core/chain_make.py. No Blender."""

SECS = 21      # until a run has recorded it (task 1022)
import dataclasses

import numpy as np
import pytest

from fresing_render.core import chain_make as C
from fresing_render.core import track_chain as K
from fresing_render.core import track_ride as T
from fresing_render.core import track_sets as S
from tests.test_track_chain import L, lengths, looks, made
from tests.track_ride_kit import straight

SPLIT_FROM = "test_track_chain"


def tense(stroke=0.1, push=0.2, drive=0, turn=1.0, pitch=0.17, rollers=(-1.0, 0.0, 1.0)):
    """A track with its rollers 1 m apart, one of its end wheels on a cylinder."""
    m, _ch = made(pitch, drive, turn)
    low = min(q[3] for q in C.statics(m) if q[1] < 0)
    small = [(x, low) for x in rollers] + [(0.0, -low)]
    ch = K.of_loop(m.loop, m.links, [[turn, 0, 0], [0, 1, 0]], m.out, small, small, drive)
    return dataclasses.replace(ch, stroke=stroke, push=push)


def over(ch, way, high=0.25, wide=0.1, at=0.8, turn=1.0):
    """The ground of a stone that goes past under the track as far as its shoes can give; the machine stays where it is."""
    x, low, G = looks(ch, 0.0, len(way))
    G = G + high * np.clip((2 * wide - np.abs(x - (at - way[:, None]) * turn)) / wide, 0.0, 1.0)
    return x, low, np.maximum(np.minimum(G, low + ch.give(x)), low)


def slid(ch, way, x, G):
    return K.eased(np.concatenate([[0.0], np.cumsum(np.abs(np.diff(way)))]), K.tension(ch, way, x[0], K.FINE, G), ch.stroke)


@pytest.mark.parametrize("drive,turn", [(0, 1.0), (1, 1.0), (0, -1.0), (1, -1.0)])
@pytest.mark.parametrize("push", [0.0, 1.0])
def test_over_a_stone_the_wheel_gives_way_and_comes_back(drive, turn, push):
    ch = tense(push=push, drive=drive, turn=turn)
    way = np.linspace(-1.2, 3.0, 420)
    x, low, G = over(ch, way, turn=turn)
    u = slid(ch, way, x, G)
    assert u[0] == 0.0 and u[-1] == 0.0                                  # before and after the stone the cylinder has it out
    assert (0.03 if push == 0.0 else 0.008) < u.max() <= ch.stroke
    assert np.abs(np.diff(u)).max() < 0.5 * 0.01                         # smoothly: under half as fast as the chain runs
    P = K.solve(ch, way, x[0], K.FINE, G, slide=u)
    assert np.abs(lengths(P) - ch.pitch).max() < 1e-3                    # pins together within 1 mm, the chain as long as before
    assert np.linalg.norm(np.diff(P, axis=0), axis=2).max() < 0.065      # nothing jumps
    # the shoes stand on the stone, not in it
    low_run = P[..., 1] < 0
    H = np.array([np.interp(P[i, :, 0], x, G[i], left=-9, right=-9) for i in range(len(P))])
    assert np.where(low_run, H - (P[..., 1] - ch.out), -1.0).max() < 0.012
    # the links on the sliding wheel lie on it where it stands now, and the drive's as drawn
    far = ch.at(0.5 * (ch.low[1] + ch.top[0]))
    c = np.array([far[0] - np.sign(far[0]) * ch.wheel, 0.0]) + u[:, None] * ch.inward
    d = np.linalg.norm(P - c[:, None], axis=2)
    assert (d.min(1) > ch.wheel - 0.02).all() and (np.sort(d, 1)[:, 2] < ch.wheel + 0.02).all()


def test_on_even_ground_the_cylinder_holds_it_out_and_the_upper_run_in_its_bow():
    ch, plain = tense(), tense(stroke=0.0)
    way = np.linspace(0.0, 1.0, 120)
    x, _low, G = looks(ch, 0.0, 120)
    assert slid(ch, way, x, G).max() == 0.0
    A, B = K.solve(ch, way, x[0], K.FINE, G, slide=np.zeros(120)), K.solve(plain, way, x[0], K.FINE, G)
    assert np.abs(A - B).max() < 2e-3


def test_without_stroke_it_is_as_without_a_tensioner():
    ch, plain = tense(stroke=0.0, push=0.0), tense(stroke=0.0, push=1.0)
    way = np.linspace(0.0, 1.6, 100)
    x, _low, G = over(plain, way)
    assert np.array_equal(ch.give(x), plain.give(x)) and ch.spare == ch.slack
    assert K.tension(ch, way, x[0], K.FINE, G).max() == 0.0
    assert np.array_equal(K.solve(ch, way, x[0], K.FINE, G, slide=np.full(100, 0.05)), K.solve(plain, way, x[0], K.FINE, G))


def test_the_same_way_back_gives_the_same_chain():
    ch = tense()
    there = np.linspace(-0.4, 1.5, 200)
    way = np.concatenate([there, np.full(20, there[-1]), there[::-1]])
    x, _low, G = over(ch, way)
    u = slid(ch, way, x, G)
    P = K.solve(ch, way, x[0], K.FINE, G, slide=u)
    assert np.abs(u - u[::-1]).max() < 1e-9 and np.abs(P - P[::-1]).max() < 1e-9
    assert np.ptp(u[200:220]) < 1e-9                                      # standing still it stands still


@pytest.mark.parametrize("pitch,stroke", [(0.17, 0.1), (0.17, 0.3), (0.13, 0.12), (0.13, 0.3)])
def test_no_ground_is_too_wild_with_a_tensioner_too(pitch, stroke):
    """A track that hangs free over a pit, half over an edge, on a slope, on a stone with nothing beside it: the chain never opens
    (it tore by 12 – 53 cm: the run hung too deep in the first round, and no pin found the wheel any more)."""
    ch = tense(stroke=stroke, push=0.0, pitch=pitch)
    rng = np.random.default_rng(3)
    n = 60
    way = rng.uniform(-3, 3, n)
    x, low, flat = looks(ch, 0.0, n)
    at = rng.uniform(-1.5, 1.5, (n, 1))
    pit, give = np.full(flat.shape, K.AIR), low + ch.give(x)
    grounds = {"nothing": pit, "an edge": np.where(x < at, flat, pit),
               "a slope": np.minimum(flat + rng.uniform(-0.3, 0.3, (n, 1)) * x, give),
               "a stone": np.minimum(np.where(np.abs(x - at) < 0.15, low + 0.3, flat - rng.uniform(0, 1, (n, 1))), give)}
    for name, G in grounds.items():
        u = K.tension(ch, way, x[0], K.FINE, G)
        P = K.solve(ch, way, x[0], K.FINE, G, slide=u)
        assert np.isfinite(P).all() and np.abs(lengths(P) - ch.pitch).max() < 1e-3, name


def test_the_stroke_used_up():
    """More stone than the cylinder has way: the wheel stops at its end, the upper run gives the rest, the links hold."""
    ch = tense(stroke=0.012, push=0.0)
    way = np.linspace(-0.4, 1.6, 200)
    x, low, _G = over(ch, way)
    G = np.maximum(low + 0.2 * np.clip((0.25 - np.abs(x - (0.8 - way[:, None]))) / 0.1, 0, 1), low)      # (as if the frame did not rise)
    u = slid(ch, way, x, G)
    assert u.max() == pytest.approx(ch.stroke)
    P = K.solve(ch, way, x[0], K.FINE, G, slide=u)
    assert np.isfinite(P).all() and np.abs(lengths(P) - ch.pitch).max() < 1e-3


def test_softer_gives_more_and_a_longer_stroke_lets_the_shoes_higher():
    x = np.linspace(-L / 2, L / 2, 200)
    g = [tense(push=p).give(x).max() for p in (0.0, 0.5, 1.0)]
    assert g[0] > g[1] > g[2] > tense(stroke=0.0).give(x).max()
    assert tense(stroke=0.02).give(x).max() < tense(stroke=0.1).give(x).max()
    ch = tense()
    assert np.abs(ch.give(np.array([-1.0, 0.0, 1.0]))).max() < 1e-9       # under a roller nothing gives


def test_the_wheel_stops_before_the_roller():
    ch = tense(rollers=(-1.0, 0.0, 1.0))
    r = 0.09
    u = ch.room(r)
    # the roller lies on the lower run beside the wheel: both rounds on one line
    assert 0.0 < u and np.hypot(0.5 * L - u - 1.0, ch.wheel - r) > ch.wheel + r - 0.02
    assert tense(rollers=(-1.0, 0.0, 1.3)).room(r) == 0.0


def ride(ch, f, m0=None, length=7.0):
    shape = [(x, z) for x, z in ((-1.93, 0.42), (-1.8, 0.16), (-1.5, 0.0), (1.5, 0.0), (1.8, 0.16), (1.93, 0.42))]
    m = T.Machine([T.Set((0.0, y, 0.4), [T.Track(y, 0.25, shape, "t", chain=c)], 0.0, 0.0, 0.0)
                   for y, c in ((1.0, ch), (-1.0, m0 or ch))], False, 0.0, True)
    xy, head = straight(length, 0.5)
    g = T.Raster(lambda p, z: np.asarray(f(p[:, 0], p[:, 1]), float) + 0.0 * p[:, 0],
                 small=np.array([[3.3, 0.7, 3.8, 1.3], [3.3, -1.3, 3.8, -0.7]]))
    return m, T.ride(m, xy, head, g, z0=0.0 * xy[:, 0]), g


def stone(x, y, both=False):
    y = np.abs(y) if both else y
    return 0.20 * np.clip((0.22 - np.maximum(np.abs(x - 3.55), np.abs(y - 1.0))) / 0.08, 0.0, 1.0)


@pytest.mark.parametrize("both", [False, True])
def test_the_machine_is_lifted_less_while_the_stone_is_between_two_rollers(both):
    f = lambda x, y: stone(x, y, both)
    lift = {}
    for name, ch in (("cylinder", tense(stroke=0.15, push=0.0)), ("none", tense(stroke=0.0))):
        ch = dataclasses.replace(ch)
        up = ch.at(0.5 * (ch.low[0] + ch.low[1]))[1] - ch.out
        ch.points = ch.points - [0.0, up]                                 # its shoes stand on z = 0
        _m, r, _g = ride(ch, f)
        lift[name] = r.place[:, 2, 3]
        assert np.abs(np.diff(lift[name], 2)).max() < 0.016               # it never snaps (2 cm of way per picture)
        assert abs(lift[name][-1]) < 2e-3
    mid = slice(len(lift["none"]) // 4, 3 * len(lift["none"]) // 4)
    assert lift["cylinder"][mid].mean() < lift["none"][mid].mean() - 0.004


# ---- the text of a machine ----

def spec_():
    t = {"name": "Track", "key": "k", "parts": ["a", "w", "r"], "y": 1.0, "half": 0.2, "shape": [[-1.0, 0.0], [1.0, 0.0]]}
    s = {"name": "Left", "parts": ["a", "w", "r"], "pivot": [0.0, 1.0, 0.5], "from": "middle", "tilt": 0.2, "side": 0.1, "tracks": [t]}
    return {**S.empty(), "sets": [s, {**s, "name": "Right", "parts": ["b"], "tracks": [{**t, "parts": ["b"], "y": -1.0}]}]}


def test_a_set_without_a_tensioner_says_so_and_an_old_text_is_fine():
    sp = spec_()
    assert not S.problems(sp) and not any(S.has_tens(s) for s in sp["sets"])
    assert S.tens_of(sp["sets"][0]) == {"on": False, "stroke": S.TENS_STROKE, "push": S.TENS_PUSH, "wheels": [], "rods": [], "barrels": []}
    sp["sets"][0]["tens"] = {"on": True, "stroke": 0.0}
    assert not S.has_tens(sp["sets"][0])
    sp["sets"][0]["tens"] = {"on": True, "stroke": "far"}
    assert S.problems(sp)


def test_a_tensioner_is_kept_when_the_sets_are_found_again_and_follows_a_new_model():
    old, new = spec_(), spec_()
    old["sets"][0]["tens"] = {**S.tens_of({}), "on": True, "stroke": 0.2, "wheels": ["w"], "rods": ["r", "gone"]}
    assert S.carry(new, old)["sets"][0]["tens"]["stroke"] == 0.2 and "tens" not in new["sets"][1]
    got = S.mapped(old, lambda k: None if k == "gone" else k + "2")
    assert got["sets"][0]["tens"]["wheels"] == ["w2"] and got["sets"][0]["tens"]["rods"] == ["r2"]
    assert old["sets"][0]["tens"]["rods"] == ["r", "gone"]


# ---- the cylinder the app draws ----

@pytest.mark.parametrize("swap", [False, True])
def test_a_made_track_draws_its_cylinder_and_leaves_room_for_the_idler(swap):
    m = C.solve_block(C.Spec(what=C.TRACK), 3.6, 0.85, 0.5, swap)
    plain = (len(C.shapes(m)), C.statics(m))
    m.tens = 0.12
    n = len(C.shapes_of_links(m))
    names = [s.name for s in C.shapes(m)]
    assert len(names) == plain[0] + 2 and names[n + 4:] == ["tensioner fork", "tensioner barrel"]
    row, moves = C.statics(m), C.slides(m)
    assert [q[0] for q, on in zip(row, moves) if on] == [n + 1, n + 4]                    # the idler and its fork, nothing else
    idler, rr = m.centres[1], C.roller_radius(m)
    for q in row:
        if q[0] == n + 2:                                                                 # with the wheel right in it meets no roller
            d = np.array(q[2:4]) - idler - 0.12 * np.sign(m.centres[0] - idler) * [1.0, 0.0]
            assert np.linalg.norm(d) > m.radii[1] - m.half + rr
    # the fork goes in without meeting the barrel's mouth, and its rod never leaves the barrel
    back, mouth, end = C.cylinder_places(m)
    r = m.radii[1] - m.half
    assert back + 0.2 * r + m.tens < mouth < end
    fork = np.array(C.shapes(m)[n + 4].v)
    way = np.sign(m.centres[0][0] - idler[0])
    assert (way * fork[:, 0]).max() > mouth + 0.02 and (way * fork[:, 0]).max() + m.tens < end + 0.5
    for s in C.shapes(m)[n + 3:]:                                                         # closed bodies
        _v, t, _k = s.triangles()
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
        assert (np.unique(e, axis=0, return_counts=True)[1] == 2).all()
    m.tens = 0.0
    assert (len(C.shapes(m)), C.statics(m)) == plain                                      # off: as before
