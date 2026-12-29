"""Task 0874: core/wading.py – machines in the sea (no Blender)."""
from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import moving_water as MW
from fresing_render.core import sea as S
from fresing_render.core import shore as Q
from fresing_render.core import surf as U
from fresing_render.core import terrain as T
from fresing_render.core import wading as A
from fresing_render.core import water as W

BOX = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6],
                [3, 0, 4], [3, 4, 7]])


def box(lo, hi, name="leg"):
    (a, b, c), (d, e, f) = lo, hi
    return MW.Thing(np.array([[a, b, c], [d, b, c], [d, e, c], [a, e, c], [a, b, f], [d, b, f], [d, e, f], [a, e, f]], float), BOX,
                    name)


def at(x, y, z=0.0):
    M = np.eye(4)
    M[:3, 3] = x, y, z
    return M


@pytest.fixture(scope="module")
def coast():
    """A straight beach 1 : 25 with its waterline at x = 0, land to the east; a North Sea runs onto it."""
    t = T.Terrain.new(256, 128, step=1.0)
    ny, nx = t.shape
    X, _Y = np.meshgrid(t.origin[0] + np.arange(nx) * t.step, t.origin[1] + np.arange(ny) * t.step)
    t.base[:] = np.clip(X / 25.0, -8.0, 4.0)
    t.refresh_all()
    hs, tp, gamma = S.wind_sea(5.0)
    spec = S.Spec(hs=hs, tp=tp, gamma=gamma, wind_bft=5.0, toward=0.0)
    m = Q.make(t, 0.0, spec)
    d = S.drawn(spec)
    return t, W.shore(t, 0.0, spec), A.Waves(d, 0.0, (U.pack(m), d.rows))


def test_the_sea_is_one_of_the_waters(coast):
    t, shore, _w = coast
    b = A.body_of(t, shore)
    w = A.Waters(None, b)
    assert w.body("sea") is b and w.bodies == [b] and w.body("river 1") is None
    assert b.kind == "sea" and b.wet.any() and A.body_of(t, None) is None


def test_nothing_in_it_is_the_sea_itself(coast):
    t, shore, waves = coast
    p = A.lay(t, shore, waves, (-30, -10, 10, 10), 0.25, fps=25)
    for _ in range(30):
        p.frame([])
    pic = p.picture()
    assert not pic["z"].any() and not pic["foam"].any() and p.awake is False
    # held awake: it follows the waves by itself (they rise and fall by far more than what is left over)
    worst, seen = 0.0, 0.0
    for _ in range(75):
        p.awake, p.empty = True, 0
        was = p.app.copy()
        p.frame([])
        deep = p.h0 > 0.4
        worst, seen = max(worst, float(np.abs(p.h - p.h0)[deep].max())), max(seen, float(np.abs(p.app - was)[deep].max()))
    assert np.isfinite(p.h).all() and worst < 0.12, worst


def test_a_leg_in_the_surf_moves_the_water_and_the_border_stays(coast):
    t, shore, waves = coast
    p = A.lay(t, shore, waves, (-34, -8, -14, 8), 0.2, fps=25)
    leg = box((-.5, -.5, -3), (.5, .5, 3))
    f = MW.Film(p, [leg], {k: [at(-24, 0)] for k in range(1, 76)})
    top, foam = 0.0, 0.0
    for k in range(1, 76):
        pic = f.at(k)
        z = pic["z"]
        assert np.isfinite(z).all() and not z[0].any() and not z[-1].any() and not z[:, 0].any() and not z[:, -1].any()
        top, foam = max(top, float(np.abs(z).max())), max(foam, float(pic["foam"].max()))
    assert 0.03 < top < 1.5 and foam > 0.15, (top, foam)


def test_a_jump_gives_what_playing_gives(coast):
    t, shore, waves = coast
    leg = box((-.4, -.4, -3), (.4, .4, 3))
    path = {k: [at(-20 + 0.04 * k, 0)] for k in range(1, 41)}

    def film():
        return MW.Film(A.lay(t, shore, waves, (-26, -6, -12, 6), 0.25, fps=25), [leg], path)
    a, b = film(), film()
    for k in range(1, 41):
        last = a.at(k)
    jump = b.at(40)
    assert np.array_equal(last["z"], jump["z"]) and np.array_equal(last["foam"], jump["foam"])
    one = a.at(12)["z"].copy()
    a.at(33)
    assert np.array_equal(a.at(12)["z"], one)


def test_a_jump_to_a_picture_in_which_the_ground_was_dug(coast):
    """The bed changes at every picture, as a digging tool makes it: a kept picture shows what was played, and going on from
    it gives the same water."""
    t, shore, waves = coast

    def film():
        p = A.lay(t, shore, waves, (-26, -6, -12, 6), 0.25, fps=25)

        def dug(f):
            b = p.b_ref.copy()
            n = min(int(f), p.ny - 8)
            b[4:4 + n, p.nx // 2 - 2:p.nx // 2 + 2] -= 0.6
            return b
        return MW.Film(p, [], {f: [] for f in range(1, 25)}, settle=0.2, ground=dug)
    one = film()
    want = {f: np.array(one.at(f)["z"]) for f in (9, 16, 24)}
    for f in (16, 9, 24):
        assert np.array_equal(np.array(one.at(f)["z"]), want[f])
    two = film()
    assert np.array_equal(np.array(two.at(24)["z"]), want[24])
    assert np.array_equal(np.array(two.at(9)["z"]), want[9])


def test_a_trench_below_the_sea_fills(coast):
    t, shore, waves = coast
    p = A.lay(t, shore, waves, (-14, -6, 6, 6), 0.25, fps=25)
    bed = p.b0.copy()
    bed[20:28, 8:40] -= 1.0                                        # from the water up the beach
    p.start([])
    for k in range(100):
        p.frame([(box((-.2, -.2, -.2), (.2, .2, 1)), at(-10, 4))], bed=bed)
    dug = np.zeros_like(bed, bool)
    dug[21:27, 10:38] = True
    dug &= bed < -0.3
    assert dug.any() and np.median(p.h[dug]) > 0.25


def test_wet_up_to_the_water_and_slowly_dry():
    n = 400
    P = np.repeat(np.eye(4)[None], n, 0)
    P[:, 2, 3] = np.concatenate([np.linspace(1.5, 0.0, 100), np.zeros(100), np.linspace(0, 3.0, 100), np.full(100, 3.0)])

    def wet(P, level):
        high, _way, film = A.wet_paths(P[:, None], [(-1, -1, -1)], [(1, 1, 1)], np.full((len(P), 1), level), 0.04)
        return high[:, 0], film[:, 0]
    high, film = wet(P, 0.0)
    assert film[0] == 0.0 and high[0] <= -1.0
    assert film[199] == 1.0 and abs(high[199] - A.EDGE) < 1e-6
    assert 0.5 < film[-1] < 1.0 and -1.0 < high[-1] < high[199], "out of the water: still wet, less every second"
    P[5] = np.nan
    assert np.isfinite(np.concatenate(wet(P, 0.0))).all()
    assert wet(P, np.nan)[1].max() == 0.0, "no water there: never wet"
    # upside down: wet at the end that points down
    F_ = np.repeat(np.diag([1.0, -1, -1, 1])[None], 50, 0)
    high, _film = wet(F_, -0.5)
    assert high[-1] < 0


def turned(z, a=0.0):
    M = np.eye(4)
    M[1:3, 1:3] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    M[2, 3] = z
    return M


def wet_at(got, k, p):
    """Is the place ``p`` of the only part marked wet in picture ``k``?"""
    high, way, film = got
    return film[k, 0] > 0.05 and way[k, 0] @ np.asarray(p, float) <= high[k, 0]


def test_the_wet_mark_turns_with_the_part():
    """0874's review: dipped, lifted clear and rolled over, the dipped side dried at once and the other one was wet."""
    P = [turned(0.0)] * 5 + [turned(3.0)] * 3 + [turned(3.0, a) for a in np.linspace(0, math.pi, 10)] + [turned(3.0, math.pi)] * 5
    got = A.wet_paths(np.array(P)[:, None], [(-1, -1, -1)], [(1, 1, 1)], np.full((len(P), 1), -0.5), 0.1)
    assert got[2][-1, 0] > 0.95
    for k in range(4, len(P)):
        assert wet_at(got, k, (0, 0, -1)) and not wet_at(got, k, (0, 0, 1)), k
    # in again with the other side down: wet all over soon, and after a while up to the water only
    P += [turned(0.0, math.pi)] * 8000
    got = A.wet_paths(np.array(P)[:, None], [(-1, -1, -1)], [(1, 1, 1)], np.full((len(P), 1), -0.5), 0.1)
    assert wet_at(got, 60, (0, 0, -0.9)) and wet_at(got, 60, (0, 0, 1))
    assert not wet_at(got, -1, (0, 0, -1)) and wet_at(got, -1, (0, 0, 0.5)) and abs(got[0][-1, 0] + 0.44) < 0.02


def test_a_mark_never_jumps_and_never_leaves_the_water_line_dry():
    """Parts that rock, roll and bob: what is under water is wet (a side that just went in within GROWS seconds)."""
    rng = np.random.default_rng(5)
    n, dt = 600, 0.1
    t = np.arange(n) * dt
    lo, hi = np.array([[-2.0, -0.5, -0.3]]), np.array([[1.0, 0.5, 0.9]])
    C = np.array([[(lo, hi)[a][0, 0], (lo, hi)[b][0, 1], (lo, hi)[c][0, 2]] for a in (0, 1) for b in (0, 1) for c in (0, 1)])
    for rolls in (0.1, 0.35, 12.0):
        a = rolls * np.sin(0.3 * t + rng.uniform(0, 6)) * (1 if rolls < 1 else t / t[-1])
        P = np.array([turned(z, q) for z, q in zip(0.6 * np.sin(0.7 * t), a)])
        high, way, film = A.wet_paths(P[:, None], lo, hi, np.zeros((n, 1)), dt)
        assert np.abs(np.linalg.norm(way, axis=2) - 1).max() < 1e-9 and np.isfinite(high).all()
        if rolls < 0.2:
            world = np.einsum("nij,cj->nci", P[:, :3, :3], C)[..., 2] + P[:, 2, 3][:, None]
            assert ((C @ way[:, 0].T).T[world < 0] <= np.repeat(high, 8, 1)[world < 0] + 1e-6).all(), rolls
            assert film[-1, 0] > 0.9


def test_a_short_dip_is_found_and_the_first_contact_stays():
    """0874's review: a triangular dip of 5 m between two of the 24 looks gave "no wave reaches it"; a deck that goes under
    later lost the place where a wave first touched it."""
    hs, tp, gamma = S.wind_sea(4.0)
    waves = A.Waves(S.drawn(S.Spec(hs=hs, tp=tp, gamma=gamma, wind_bft=4.0)), 0.0)
    x = np.arange(0.0, 115.01, 0.5)
    deck = [(a, b, 6.4) for a in (-1, 0, 1) for b in (-1, 0, 1)]

    def way(ground):
        P = np.repeat(np.eye(4)[None], len(x), 0)
        P[:, 0, 3], P[:, 2, 3] = x, ground(x, 0)
        return A.how_deep(P, deck, ground, waves, minutes=1)
    d = way(lambda x, y: -5.4 - 0.85 * np.clip(1 - np.abs(np.asarray(x) - 52.5) / 2.5, 0, 1))
    assert d.touch == 51.0 and abs(d.room - 0.15) < 1e-6
    d = way(lambda x, y: -0.08 * np.asarray(x))
    assert d.room < 0 and 50 < d.touch < 80
    assert "under water" in A.deep_words(d) and f"a wave reaches the deck after {d.touch:.0f} m" in A.deep_words(d)


def test_all_moments_at_once_are_the_moments_one_by_one():
    waves = A.Waves(S.drawn(S.Spec(hs=1.0, tp=6.0, gamma=3.3, wind_bft=4.0)), 2.0)
    x, y, t = np.linspace(0, 50, 40), np.linspace(3, -9, 40), np.arange(0, 20, 0.45)
    one = np.max([waves.at(x, y, q, np.full(40, -8.0))[0] for q in t], 0)
    assert np.abs(waves.highest(x, y, t, np.full(40, -8.0)) - one).max() < 1e-9


@pytest.mark.parametrize("deep", (2.0, 6.0, 10.0))
def test_how_deep(deep):
    hs, tp, gamma = S.wind_sea(4.0)
    waves = A.Waves(S.drawn(S.Spec(hs=hs, tp=tp, gamma=gamma, wind_bft=4.0)), 1.0)
    x = np.linspace(0, 100, 200)
    ground = lambda x, y: 1.0 + 1.0 - (deep + 1.0) * np.clip(np.asarray(x) / 80.0, 0, 1)      # noqa: E731
    P = np.repeat(np.eye(4)[None], 200, 0)
    P[:, 0, 3], P[:, 2, 3] = x, ground(x, 0)
    deck = [(a, b, 6.4) for a in (-3, 3) for b in (-2, 2)]
    d = A.how_deep(P, deck, ground, waves, minutes=2)
    assert abs(d.water - deep) < 0.01 and abs(d.room - (6.4 - deep)) < 0.01
    text = A.deep_words(d)
    assert f"{deep:.1f} m" in text
    if deep == 2.0:
        assert d.touch is None and "no wave" in text
    if deep == 6.0:
        assert d.touch is not None and 50 < d.touch < 100 and "a wave reaches the deck" in text
    if deep == 10.0:
        assert d.room < 0 and "under water" in text
    assert A.how_deep(P[:2], deck, ground, waves).water == 0.0


def test_where_a_wave_first_reaches_the_deck():
    """The place is looked for between the stops too: as near as looking at every place of the way."""
    hs, tp, gamma = S.wind_sea(6.0)
    waves = A.Waves(S.drawn(S.Spec(hs=hs, tp=tp, gamma=gamma, wind_bft=6.0)), 0.0)
    n = 211
    x = np.linspace(0, 105, n)
    ground = lambda x, y: 0.5 - 0.04 * np.asarray(x)      # noqa: E731
    P = np.repeat(np.eye(4)[None], n, 0)
    P[:, 0, 3], P[:, 2, 3] = x, ground(x, 0)
    deck = np.array([(a, b, 4.5) for a in (-3, 3) for b in (-2, 2)], float)
    d = A.how_deep(P, deck, ground, waves, minutes=1)
    every = A.how_deep(P, deck, ground, waves, minutes=1, stops=n)
    assert d.touch is not None and every.touch <= d.touch < every.touch + 1.0, (d.touch, every.touch)


def test_broken_numbers_are_said_or_left_out():
    P = np.repeat(np.eye(4)[None, None], 5, 0)
    P[2, 0, 2, 3] = np.nan
    high, _way, film = A.wet_paths(P, [[-1, -1, -1]], [[1, 1, 1]], np.zeros((5, 1)), 0.2, dries=0.0)
    assert np.isfinite(high).all() and film[-1, 0] == 1.0
    Q = np.repeat(np.eye(4)[None], 4, 0)
    Q[1, 1, 3] = np.nan
    waves = A.Waves(S.drawn(S.Spec(hs=0.5, tp=5.0, gamma=3.3, wind_bft=3.0)), 0.0)
    assert A.how_deep(Q, [(0, 0, 3.0)], lambda x, y: -1.0 + 0 * np.asarray(x), waves, minutes=0.1).water == 1.0
    assert A.deep_words(A.Deep(3.0, -0.2, None, 0.0, 0.0)) == "Deepest water 3.0 m · the deck goes 0.2 m under water"


def test_a_hollow_the_sea_does_not_reach(coast):
    t, _sh, _waves = coast
    one = T.Terrain.new(128, 128, step=1.0)
    ny, nx = one.shape
    X, Y = np.meshgrid(one.origin[0] + np.arange(nx) * one.step, one.origin[1] + np.arange(ny) * one.step)
    one.base[:] = np.clip(X / 10.0, -4.0, 2.0) - 4.0 * np.exp(-((X - 35) ** 2 + Y ** 2) / 60.0)
    one.refresh_all()
    sh = W.shore(one, 0.0, S.Spec(hs=0.5, tp=5.0, gamma=3.3, wind_bft=3.0))
    assert sh.dry_below.any()
    assert A.raised(one, sh)[sh.dry_below].min() > 0.0 and A.raised(one, sh)[sh.sea].max() <= 0.0


def test_the_open_sea_without_a_coast():
    waves = A.Waves(S.drawn(S.Spec(hs=1.0, tp=6.0, gamma=3.3, wind_bft=4.0)), 2.0)
    x = np.linspace(0, 50, 40)
    z, u, v = waves.at(x, x, 3.0, np.full(40, -8.0))
    assert np.abs(z - waves.sea.height(x, x, 3.0)).max() < 0.06, "the long waves are the drawn ones"
    assert np.hypot(u, v).max() < 2.5 and math.isfinite(float(u.sum()))
    still = A.Waves(waves.sea, 2.0, moving=False)
    assert np.array_equal(still.at(x, x, 0.0, -8 + 0 * x)[0], still.at(x, x, 9.0, -8 + 0 * x)[0])


def test_the_sea_counts_from_its_own_place():
    """The sea is drawn from the machine's middle: at a place in the world the machine meets the wave that is drawn there."""
    d = S.drawn(S.Spec(hs=1.0, tp=6.0, gamma=3.3, wind_bft=4.0))
    x, y, bed = np.linspace(-20, 20, 50), np.linspace(5, 30, 50), np.full(50, -8.0)
    here, there = A.Waves(d, 0.0), A.Waves(d, 0.0, place=(4.0, 1.5))
    for a, b in zip(there.at(x + 4.0, y + 1.5, 3.0, bed), here.at(x, y, 3.0, bed)):
        assert np.allclose(a, b)
    assert here.key() != there.key()


@pytest.mark.parametrize("bft", (3.0, 6.0, 9.0))
def test_the_wash_never_comes_higher_than_the_strip_that_is_asked(coast, bft):
    """Task 0963: only ground a wave can reach is asked – so nowhere may one come higher than ``Waves.wash`` says."""
    t = coast[0]
    hs, tp, gamma = S.wind_sea(bft)
    spec = S.Spec(hs=hs, tp=tp, gamma=gamma, wind_bft=bft, toward=0.0)
    d = S.drawn(spec)
    waves = A.Waves(d, 0.0, (U.pack(Q.make(t, 0.0, spec)), d.rows))
    rng = np.random.default_rng(int(bft))
    x, y = rng.uniform(0.0, 60.0, 1500), rng.uniform(-50, 50, 1500)
    bed = np.asarray(t.height(x, y), float)
    x, y, bed = x[bed > 0], y[bed > 0], bed[bed > 0]
    high = waves.highest(x, y, np.arange(0.0, 90.0, 0.45), bed)
    wet = high > bed
    assert wet.any() and (bed[wet] < waves.wash(x, y)[wet]).all() and (high[wet] <= waves.wash(x, y)[wet]).all()


def test_the_wash_counts_for_the_deck_as_looking_at_every_moment_does(coast):
    """Task 0963 (0959a 5): a low deck over the sand above the still water. Every height of the deck, along the beach."""
    t, _shore, waves = coast
    ground = lambda x, y: np.asarray(t.height(x, y), float)      # noqa: E731
    times, seen = np.arange(0.0, 60.0, 0.45), set()
    for x in np.arange(0.5, 14.0, 1.5):
        for up in (0.0, 0.05, 0.1, 0.3):
            P = np.eye(4)[None].copy()
            P[0, :3, 3] = x, 3.0, ground([x], [3.0])[0]
            deck = np.array([(a, b, up) for a in (-0.1, 0, 0.1) for b in (-0.2, 0, 0.2)])
            Q_ = deck + P[0, :3, 3]
            bed = ground(Q_[:, 0], Q_[:, 1])
            high = waves.highest(Q_[:, 0], Q_[:, 1], times, bed)
            plain = bool(((high > bed) & (high >= Q_[:, 2])).any())
            assert (A.how_deep(P, deck, ground, waves, minutes=1).touch is not None) == plain, (x, up)
            seen.add(plain)
    assert seen == {True, False}
