"""The chain that gives with the ground (task 0922a): core/track_chain.py, the finer ground and the machine without pivots of
core/track_ride.py. No Blender."""
import math

import numpy as np
import pytest

from fresing_render.core import chain_make as C
from fresing_render.core import track_chain as K
from fresing_render.core import track_ride as T
from tests.track_ride_kit import straight

L, R = 3.0, 0.4


def made(pitch=0.17, drive=0, turn=1.0):
    """(core.chain_make.Made, Chain) of a track 3 m between its wheels, the underside of its shoes at z = 0."""
    m = C.solve(C.Spec(what=C.TRACK, width=0.5, pitch=pitch), [(-L / 2, 0), (L / 2, 0)], [R, R], 0.4)
    small = [(q[2], q[3]) for q in C.statics(m) if q[1] < 0]
    ch = K.of_loop(m.loop, m.links, [[turn, 0, 0], [0, 1, 0]], m.out, small, small, drive)
    return m, ch


def looks(ch, h, n):
    """(x0, heights (n, G)) of the ground ``h(x)`` over the line the chain lies on as drawn."""
    a, b = sorted((ch.at(ch.low[0])[0], ch.at(ch.low[1])[0]))
    x = np.arange(a - 0.4, b + 0.4, K.FINE)
    low = ch.at(0.5 * (ch.low[0] + ch.low[1]))[1] - ch.out
    H = h(x) if callable(h) else h
    return x, low, low + np.broadcast_to(H, (n, len(x)))


def lengths(P):
    return np.linalg.norm(np.roll(P, -1, 1) - P, axis=2)


@pytest.mark.parametrize("pitch", [0.1, 0.17, 0.2])
@pytest.mark.parametrize("drive", [0, 1])
@pytest.mark.parametrize("turn", [1.0, -1.0])
def test_a_shoe_over_a_stone_lifts_and_the_chain_keeps_its_length(pitch, drive, turn):
    m, ch = made(pitch, drive, turn)
    n = 160
    way = np.linspace(0.0, 1.1, n)
    for high in (0.02, 0.05):
        x, low, G = looks(ch, 0.0, n)
        at = (0.55 - way[:, None]) * turn                                # a stone with sloping sides goes past between the wheels
        G = G + high * np.clip((0.1 - np.abs(x - at)) / 0.05, 0.0, 1.0)
        P = K.solve(ch, way, x[0], K.FINE, G)
        assert np.abs(lengths(P) - ch.pitch).max() < 1e-3                # pins together within 1 mm
        assert np.linalg.norm(P - np.roll(P, 1, 0), axis=2)[1:].max() < 0.03           # no pin jumps
        d = P[..., 1] - ch.drawn(way)[..., 1]
        run = (P[..., 1] < ch.at(ch.low[0])[1] + 0.1) & (np.abs(P[..., 0]) < L / 2 - 0.3)
        up = np.where(run, d, 0.0).max(1)
        assert 0.012 < up.max() < K.MOST_GIVE                            # it gives, but only what the chain's slack lets it
        assert np.where(run, d, 0.0).min() > -0.05


def test_the_upper_run_gives_back_what_the_stone_takes():
    m, ch = made()
    x, low, G = looks(ch, 0.0, 2)
    G = G.copy()
    G[1] += 0.03 * (np.abs(x - ch.rollers[5:7].mean()) < 0.06)
    P = K.solve(ch, [0.05, 0.05], x[0], K.FINE, G)
    top = P[..., 1] > 0.2
    sag = [float((ch.drawn([0.05])[0, t, 1] - P[k, t, 1]).max()) for k, t in enumerate(top)]
    assert 0.01 < sag[1] < sag[0] < 0.10


def test_even_ground_leaves_the_lower_run_as_drawn():
    m, ch = made()
    x, low, G = looks(ch, 0.0, 40)
    way = np.linspace(0, 0.5, 40)
    P, D = K.solve(ch, way, x[0], K.FINE, G), ch.drawn(way)
    low_run = (D[..., 1] < 0) & (np.abs(D[..., 0]) < L / 2 - 0.2)
    assert np.abs((P - D)[low_run][:, 1]).max() < 1e-3
    assert K.flat(ch, G, x[0], K.FINE).all()


def test_in_the_air_it_hangs_and_stays_whole():
    m, ch = made()
    P = K.solve(ch, np.linspace(0, 0.4, 30))
    assert np.abs(lengths(P) - ch.pitch).max() < 1e-3
    assert 0.02 < (ch.drawn([0.0])[0, :, 1].min() - P[0, :, 1].min()) < 0.2


def test_growing_ground_never_makes_the_chain_jump():
    m, ch = made()
    n = 240
    x, low, G = looks(ch, 0.0, n)
    G = G + np.linspace(0, 0.06, n)[:, None] * np.exp(-((x - 0.1) / 0.1) ** 2)
    P = K.solve(ch, np.full(n, 0.03), x[0], K.FINE, G)
    assert np.linalg.norm(np.diff(P, axis=0), axis=2).max() < 0.004


def test_a_loop_without_two_runs_is_left_alone():
    t = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    assert K.of_points(np.stack([np.cos(t), np.sin(t)], 1), 2 * np.pi, 40, 2 * np.pi / 40, 0.05) is None
    assert K.of_points(np.zeros((100, 2)), 1.0, 20, 0.05, 0.05) is None


# ---------------------------------------------------------------------------------------- the finer ground

def field(f, small=None):
    seen = []

    def cast(p, z):
        seen.append(len(p))
        return np.asarray(f(p[:, 0], p[:, 1]), float) + 0.0 * p[:, 0]
    return T.Raster(cast, small=small), seen


def under(ch):
    """The underside of a track as the ride takes it, from its chain."""
    x = np.linspace(-L / 2 - R - 0.02, L / 2 + R + 0.02, 41)
    c = np.clip(np.abs(x) - L / 2, 0, None)
    return [(float(a), float(R + 0.02 - math.sqrt(max((R + 0.02) ** 2 - b ** 2, 0.0)))) for a, b in zip(x, c)]


def machine(two=True, chain=True):
    m, ch = made()
    lift = -(ch.at(0.5 * (ch.low[0] + ch.low[1]))[1] - ch.out)
    ch.points = ch.points + [0.0, lift]
    ys = (0.9, -0.9)
    return T.Machine([T.Set((0.0, y, 0.6), [T.Track(y, 0.25, under(ch), chain=ch if chain else None)], 0.0, 0.0, 0.0) for y in ys],
                     fixed=True, stroke=0.0)


def test_even_ground_is_not_read_finer():
    m = machine()
    g, seen = field(lambda x, y: 0.05 * x)
    xy, head = straight(4.0)
    r = T.ride(m, xy, head, g, z0=0.05 * xy[:, 0])
    p = T.profiles(m, r, g)
    assert not any(one[0].any() for s in p for one in s if one is not None)
    assert g.fine.casts == 0


def test_a_small_stone_between_two_looks_is_seen():
    """3 cm wide, 2 cm high, off the 10 cm nodes: only its box tells that something lies there."""
    def f(x, y):
        return 0.02 * ((np.abs(x - 1.95) < 0.045) & (np.abs(y - 0.95) < 0.045))
    m = machine()
    xy, head = straight(2.0)
    found = []
    for small in (None, [[1.9, 0.9, 2.0, 1.0]]):
        g, _ = field(f, small)
        r = T.ride(m, xy, head, g, z0=0.0 * xy[:, 0])
        rough, x0, H, step = T.profiles(m, r, g)[0][0]
        found.append(float(H.max()) if len(H) else 0.0)
    assert found[1] > 0.015 and step == T.FINE


# ---------------------------------------------------------------------------------------- without pivots

def go(f, length=6.0, speed=0.5, small=None, start=0.0):
    m = machine()
    g, _ = field(f, small)
    xy, head = straight(length, speed)
    xy = xy + [start, 0.0]
    return m, xy, T.ride(m, xy, head, g, z0=np.zeros(len(xy)))


def angles(r):
    return (np.degrees(np.arcsin(-r.place[:, 2, 0])), np.degrees(np.arcsin(r.place[:, 2, 1])))


def test_it_climbs_a_log_balances_and_tips_over_slowly():
    m, xy, r = go(lambda x, y: 0.2 * (np.abs(x - 3.0) < 0.12), 7.0, small=[[2.88, -9, 3.12, 9]])
    pitch, roll = angles(r)
    assert pitch.min() < -3.0 and pitch.max() > 3.0                      # up, and down on the other side
    assert np.abs(np.diff(pitch)).max() < 0.5                            # 25 pictures a second: never a jump
    assert np.abs(roll).max() < 0.3
    k = int(np.argmin(np.abs(xy[:, 0] - 3.0)))
    assert 0.12 < r.place[k:k + 30, 2, 3].max() < 0.24                   # it stands on the log


def test_a_stone_under_one_track_lifts_that_side():
    m, xy, r = go(lambda x, y: 0.3 * ((np.abs(x - 2.5) < 0.2) & (np.abs(y - 0.9) < 0.2)), 6.0, small=[[2.3, 0.7, 2.7, 1.1]])
    pitch, roll = angles(r)
    assert 4.0 < np.abs(roll).max() < 12.0 and np.abs(np.diff(roll)).max() < 0.5 and np.abs(np.diff(pitch)).max() < 0.5
    assert np.abs(r.place[-1, :3, :3] - np.eye(3)).max() < 1e-3 and abs(r.place[-1, 2, 3]) < 1e-3


def test_a_short_trench_is_bridged_and_the_track_hangs_over_it():
    f = lambda x, y: np.where(np.abs(x - 3.0) < 0.4, -1.0, 0.0)          # noqa: E731
    m, xy, r = go(f, 6.0)
    assert np.abs(r.place[:, 2, 3]).max() < 0.02 and np.abs(angles(r)[0]).max() < 0.5
    g, _ = field(f)
    rough, x0, H, step = T.profiles(m, r, g)[0][0]
    ch = m.sets[0].tracks[0].chain
    P = K.solve(ch, (xy[:, 0])[rough], x0, step, H)
    low = ch.at(0.5 * (ch.low[0] + ch.low[1]))[1]
    k = int(np.argmin(np.abs(xy[rough, 0] - 3.0)))
    assert 0.002 < low - P[k][P[k, :, 1] < low + 0.1][:, 1].min() < 0.08


def test_the_same_way_back_gives_the_same_places():
    f = lambda x, y: 0.15 * ((np.abs(x - 2.5) < 0.2) & (np.abs(y - 0.9) < 0.3))        # noqa: E731
    m = machine()
    xy, head = straight(5.0)
    both = np.concatenate([xy, xy[::-1]])
    g, _ = field(f, [[2.3, 0.6, 2.7, 1.2]])
    r = T.ride(m, both, np.zeros(len(both)), g, z0=np.zeros(len(both)))
    n = len(xy)
    there, back = r.place[:n, 2, 3], r.place[n:, 2, 3][::-1]
    assert np.abs(there - back).max() < 0.08                             # (it tips over at another place on the way back)
    assert np.abs(angles(r)[0][:-1] - angles(r)[0][1:]).max() < 0.6 and abs(back[0]) < 1e-3


def test_nothing_snaps_while_it_drives_over_things():
    """20 mm of way a picture: no pin, also none of the upper run, goes much farther than that."""
    for f, small in ((lambda x, y: 0.3 * ((np.abs(x - 2.5) < 0.2) & (np.abs(y - 0.9) < 0.2)), [[2.3, 0.7, 2.7, 1.1]]),
                     (lambda x, y: 0.15 * ((x - 3) * np.cos(0.5) + y * np.sin(0.5) > 0), None),
                     (lambda x, y: 0.05 * (np.abs(x - 3) < 0.1), [[2.9, -9, 3.1, 9]])):
        m, xy, r = go(f, 6.0)
        g, _ = field(f, small)
        for side, one in enumerate(T.profiles(m, r, g)):
            rough, x0, H, step = one[0]
            assert rough.any()
            P = K.solve(m.sets[side].tracks[0].chain, xy[rough, 0], x0, step, H)
            d = np.linalg.norm(np.diff(P, axis=0), axis=2)[np.diff(np.flatnonzero(rough)) == 1]
            assert d.max() < 0.035
            assert np.where(P[1:][np.diff(np.flatnonzero(rough)) == 1][..., 1] > 0.6, d, 0.0).max() < 0.028
            assert np.abs(lengths(P) - m.sets[side].tracks[0].chain.pitch).max() < 1e-3


@pytest.mark.parametrize("drive,turn", [(0, 1.0), (1, 1.0), (0, -1.0)])
def test_the_shoes_on_the_ground_stand_still_where_it_rises_under_a_wheel(drive, turn):
    """The lower run may not shuffle by some mm each time a shoe comes off the drive wheel."""
    m, ch = made(0.2, drive, turn)
    n = 60
    way = np.linspace(0.0, 0.4, n)
    ref = ch.drawn(way)
    for h in (lambda x: 0.03 * np.abs(x) - 0.02, lambda x: 0.04 * np.clip(np.abs(x) - 1.0, 0.0, 1.0)):
        x, low, G = looks(ch, h, n)
        P = K.solve(ch, way, x[0], K.FINE, G)
        run = (P[..., 1] < ch.at(ch.low[0])[1] + 0.06) & (np.abs(P[..., 0]) < L / 2 - 0.35)
        both = run[1:] & run[:-1]
        d = np.diff(P[..., 0] - ref[..., 0], axis=0)
        assert max(abs(float(np.median(q[b]))) for q, b in zip(d, both)) < 0.002
