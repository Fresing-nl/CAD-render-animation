"""Task 0862e: hulls in moving water without Blender (``core/moving_water_hulls.py``): what a hull displaces, her bow wave and her wake,
a harbour basin that loses no water, the window that goes along with her, and the border to the app's open sea."""

from __future__ import annotations

SECS = 209      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

from fresing_render.core import moving_water as MW
from fresing_render.core import moving_water_hulls as H
from fresing_render.core.moving_water import F, Film, Patch

from test_moving_water import at, box, flat


def barge(long=24.0, beam=6.0, draught=1.1, rail=1.0, deck=True):
    return H.Hull(*box(long, beam, -draught, rail, deck=deck), rail, "barge")


def basin(nx, ny, dx, deep, quay=None, cls=Patch, **kw):
    """A closed basin with walls all round; ``quay``: cells from the edge that are land."""
    bed = np.full((ny, nx), -deep, F)
    k = 2 if quay is None else quay
    bed[:k], bed[-k:], bed[:, :k], bed[:, -k:] = 1.5, 1.5, 1.5, 1.5
    return cls(0, 0, dx, bed, np.zeros((ny, nx), F), closed=True, **kw)


def sail(p, h, path, spray=True):
    p.start([(h, path[0])])
    for M in path[1:]:
        p.frame([(h, M)], spray=spray)
    return p


def way(v, seconds, x0, y, soft=2.0):
    """Pictures of a hull that gets going in ``soft`` seconds and then sails at ``v``."""
    t = np.arange(int(seconds * 24)) / 24
    return [at(x, y) for x in x0 + np.where(t < soft, v * t * t / (2 * soft), v * (t - soft / 2))]


# ---- what she displaces ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("deck", (True, False))
def test_a_hull_displaces_her_whole_body_with_or_without_a_deck(deck):
    p = basin(100, 60, 0.5, 4.0)
    p.start([(barge(deck=deck), at(25, 15, turn=0.4))])
    assert float(p.T.sum()) * p.dx ** 2 == pytest.approx(24 * 6 * 1.1, rel=0.06)


def test_no_water_is_drawn_in_her_hold():
    p = basin(100, 60, 0.5, 4.0)
    p.start([(barge(deck=False), at(25, 15))])
    pic = p.picture()
    H.sink(p, pic)
    assert pic["z"][30, 50] < -1.0 and abs(pic["z"][10, 10]) < 1e-3


# ---- the wave before her, the wake behind her --------------------------------------------------------------------------

@pytest.mark.parametrize("level", [-5.0, 0.0, 5.0])
def test_the_sea_is_under_her_hold_whatever_its_level(level):
    """Found in reading 1026p: the sea's picture counts from the sea as it is drawn, and was cut at a height in the world."""
    from fresing_render.core import sea as S, terrain as T, wading as A, water as W
    t = T.Terrain.new(96, 64, step=1.0)
    ny, nx = t.shape
    X = np.meshgrid(t.origin[0] + np.arange(nx) * t.step, t.origin[1] + np.arange(ny) * t.step)[0]
    t.base[:] = level + np.clip((X - 30.0) / 8.0, -4.0, 2.0)
    t.refresh_all()
    spec = S.Spec(hs=0.6, tp=4.0, gamma=3.3, wind_bft=3.0, toward=0.0)
    p = A.lay(t, W.shore(t, level, spec), A.Waves(S.drawn(spec), level), (-40, -10, 10, 10), 0.25, fps=25)
    h = barge(deck=False)
    M = np.eye(4)
    M[:3, 3] = -15.0, 0.0, level
    heights = []
    p.start([(h, M)])
    for _ in range(25):
        p.frame([(h, M)])
        pic = p.picture()
        H.sink(p, pic)
        j, i = int((0 - p.y0) / p.dx), int((-15.0 - p.x0) / p.dx)
        q = slice(j - 6, j + 7), slice(i - 20, i + 21)
        sea = p._corners(p.drawn)
        heights.append(float(sea[q].mean()) - level)
        seen = sea[q] + pic["z"][q] - level
        assert seen.max() < -1.0 and seen.min() > -2.2                     # (under the floor of her hold, and no pit down to the bed)
    assert max(heights) - min(heights) > 0.1                               # (a wave went through)


@pytest.mark.parametrize("v", (1.0, 2.0, 3.0))
def test_the_wave_before_her_bow_is_no_higher_than_her_speed_makes_it(v):
    dx, long = 0.5, 24.0
    p = flat(int((60 + 12 * v) / dx), 80, dx, 4.0)
    h, high = barge(long), []
    path = way(v, 10, 20, 20.0)
    p.start([(h, path[0])])
    for k, M in enumerate(path[1:]):
        p.frame([(h, M)])
        if k > 120:
            i = int((M[0, 3] + long / 2) / dx)
            high.append(float((p.surface() - p.s0)[34:46, i + 1:i + 8].max()))
    top = v * v / (2 * MW.G)
    print(f"bow wave at {v} m/s: {np.mean(high):.3f} m, at most {np.max(high):.3f}; v2/2g {top:.3f}")
    assert 0.1 * top < np.mean(high) < 1.3 * top


def arm(p, x, y, back, first):
    """The angle of one arm of the V behind a stem at ``x``, degrees."""
    s = np.abs(p.surface() - p.s0)
    out = [(first(s[int(y / p.dx) + 4:, int((x - d) / p.dx)]) + 4.5) * p.dx for d in back]
    return math.degrees(math.atan(np.polyfit(back, out, 1)[0]))


def test_the_v_behind_her_in_shallow_and_in_deep_water():
    U, h, dx = 3.0, 0.3, 0.1                                     # Froude 1.75: asin(1 / Fr) = 34.9 degrees
    p = flat(260, 170, dx, h)
    sail(p, H.Hull(*box(1.0, 0.5, -0.1, 1), 1.0), [at(4 + U * f / 24, 8.5) for f in range(105)])
    x = 4 + U * 104 / 24 + 0.5
    shallow = arm(p, x, 8.5, np.arange(4, 10.5, 0.5), lambda r: r.argmax())
    p = flat(240, 140, dx, 4.0)                                   # deep: Kelvin's 19.5 whatever her speed
    sail(p, H.Hull(*box(2.0, 0.5, -0.12, 1), 1.0), [at(4 + 2.0 * f / 24, 7) for f in range(24 * 7)])
    x = 4 + 2.0 * (24 * 7 - 1) / 24 + 1.0
    deep = arm(p, x, 7, np.arange(4, 12, 0.25), lambda r: np.nonzero(r > 0.35 * r.max())[0].max())
    print(f"wave angle: shallow {shallow:.1f} (book 34.9), deep {deep:.1f} (book 19.5)")
    assert shallow == pytest.approx(34.9, abs=4) and 14 < deep < 26


def test_little_water_under_her_keel_runs_faster_and_sinks():
    dx = 0.5
    got = []
    for deep in (1.6, 6.0):
        p = flat(140, 100, dx, deep)
        path = way(2.0, 12, 20, 25.0)
        sail(p, barge(), path)
        i, j = int(path[-1][0, 3] / dx), int((25 + 3 + 1.5) / dx)
        got.append((float((p.surface() - p.s0)[j, i - 8:i + 8].mean()), float(p.uc[j, i - 8:i + 8].mean())))
    (low, back), (low2, back2) = got
    assert low < low2 - 0.01 and back < back2 - 0.05             # (against her way)


# ---- a harbour ---------------------------------------------------------------------------------------------------------

def test_a_closed_basin_loses_no_water_in_a_minute():
    p = basin(100, 60, 0.5, 3.0)
    h = barge(16.0, 5.0)
    path = [at(25 + 8 * math.sin(t / 5), 15 + 2 * math.sin(t / 4), turn=0.6 * math.sin(t / 6)) for t in np.arange(60 * 24) / 24]
    p.start([(h, path[0])])
    V = p.water()
    for M in path[1:]:
        p.frame([(h, M)])
    print(f"basin: {(p.water() - V) / V * 1e6:.3f} millionths of its water in 60 s")
    assert abs(p.water() - V) < 2e-5 * V
    assert np.isfinite(p.h).all() and np.abs(p.surface()[p.h > 0.1]).max() < 1.0


def test_the_quay_sends_the_wave_back_and_the_far_side_stays_dry():
    """A quay of one cell, water on both sides of it: nothing runs through."""
    dx = 0.5
    bed = np.full((60, 100), -3.0, F)
    bed[40] = 1.5
    p = Patch(0, 0, dx, bed, np.zeros((60, 100), F), closed=True)
    sail(p, barge(), way(2.0, 10, 15, 14.0))
    s = p.surface()
    assert np.abs(s[41:]).max() < 2e-3 < 0.02 < np.abs(s[36:40]).max()


def test_a_hull_as_wide_as_the_canal_and_one_aground_stay_sound():
    for beam, draught, deep in ((9.0, 1.1, 3.0), (6.0, 2.0, 1.2)):
        p = basin(120, 22, 0.5, deep)
        sail(p, barge(20.0, beam, draught), way(1.5, 12, 15, 5.5))
        assert np.isfinite(p.h).all() and np.isfinite(p.u).all()
        assert np.abs(p.surface()[(p.h > 0.1) & (p.Tw < 0.02)]).max() < 1.5
        assert np.abs(p.u).max() < 12


def test_a_moored_hull_lets_the_water_come_to_rest():
    p = basin(100, 60, 0.5, 3.0)
    h = barge()
    sail(p, h, way(1.5, 6, 15, 10.0))
    here, V, first = at(22.5, 10.0), p.water(), []
    for k in range(24 * 90):
        p.frame([(h, here)])
        if k < 480 or k > 24 * 90 - 480:
            first.append(float(np.hypot(p.uc, p.vc).mean()))
    print(f"at rest: the water's mean speed {np.mean(first[:480]):.3f} m/s in the first 20 s, {np.mean(first[480:]):.3f} after 70 s")
    assert np.mean(first[480:]) < 0.35 * np.mean(first[:480]) and abs(p.water() - V) < 1e-5 * V


def test_a_hull_that_never_moved_leaves_the_water_still():
    p = basin(100, 60, 0.5, 3.0)
    p.start([(barge(), at(25, 10))])
    for _ in range(24):
        p.frame([(barge(), at(25, 10))])
    assert np.abs(p.surface()[p.Tw < 0.02][:200]).max() < 2e-3


# ---- the window that goes along -----------------------------------------------------------------------------------------

def test_the_window_goes_along_without_an_edge_and_is_the_same_after_a_jump():
    dx, h = 0.5, barge()
    path = dict(enumerate([[at(x, 20.0)] for x in 20 + np.arange(24 * 14) * 2.5 / 24]))

    def film():
        p = flat(240, 80, dx, 4.0, 0.4, 0.02)
        return Film(H.going(Patch)(p, (110, 60), 8.0), [h], path, settle=1), p

    f, p = film()
    origins, edge = set(), 0.0
    for k in range(0, 330, 30):
        pic = f.at(k)
        out = H.paste(f.patch, pic)
        j, i = f.patch.corners()
        origins.add(f.patch.o)
        d = np.abs(out["z"] - p._corners(p.app))
        away = np.ones_like(d, bool)
        away[j.start + 1:j.stop - 1, i.start + 1:i.stop - 1] = False
        edge = max(edge, float(d[away].max()))
    assert len(origins) > 4 and edge < 1e-5
    a = np.array(f.at(300)["z"])
    f.at(60)
    assert np.array_equal(f.at(300)["z"], a)
    assert np.array_equal(film()[0].at(300)["z"], a)


def test_a_ship_under_way_in_the_first_picture_has_her_wake_already():
    h, top = barge(), []
    for come in (H.coming([h], 24.0), None):
        p = flat(200, 60, 0.5, 4.0)
        f = Film(p, [h], {k: [at(60 + 2.0 * k / 24, 15)] for k in range(4)}, settle=6.0, come=come)
        f.at(0)
        x = 60 - 12 - 6                                             # behind her stern
        top.append(float(p.foam[24:36, int((x - 4) / 0.5):int((x + 4) / 0.5)].mean()))
    assert top[0] > 0.02 and top[1] < 0.2 * top[0]
    assert H.run_in([at(5, 5)] * 9, 50, 24.0) is None               # (she lies still: nothing to come from)


def test_cells_and_window_by_the_size_of_the_hull():
    for beam, dx in ((1.6, 0.1), (6.0, 0.25), (11.4, 0.5), (20.0, 1.0), (60.0, 1.0)):
        assert H.hull_cell(0.5, beam)[0] == pytest.approx(dx, rel=0.35), beam
    n = H.window_of(0.5, (100, 15), (1000, 200), 20.0, 90.0, 60_000)
    assert n[0] * n[1] <= 60_000 and n[0] * 0.5 > 140 and n[1] * 0.5 > 55
    assert H.window_of(0.1, (400, 60), (9000, 2000), 60.0, 400.0, 48_000) is None


# ---- harbour or open sea ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("length, draught, speed, depth, wall, moves", (
    (24, 1.1, 0.0, 3.0, 5.0, True), (24, 1.1, 1.4, 3.0, 500.0, True), (90, 6.0, 0.5, 40.0, 10.0, True),
    (90, 6.0, 0.5, 40.0, 900.0, False), (90, 6.0, 6.0, 12.0, 10.0, False), (90, 6.0, 0.0, 40.0, math.inf, True)))
def test_the_border_to_the_open_sea(length, draught, speed, depth, wall, moves):
    ok, why = H.harbour(H.Place(length, draught, speed, depth, wall))
    assert ok is moves and bool(why) is not moves


def test_only_the_hull_with_the_wake_hands_over_in_a_shared_window():
    patch = basin(100, 60, 0.5, 4)
    hull = barge()
    carrier = H.HarbourHull(hull, np.array([0, 0.35, 1, 0.35, 0]))
    moored = at(25, 22)
    patch.start([(carrier, at(25, 8)), (hull, moored)])
    initial = patch.Tw.copy()
    for i, local in enumerate((0.65, 0, 0.65, 1), 1):
        patch.frame([(carrier, at(25 + i * 0.5, 8)), (hull, moored)])
        assert patch.Tw[:30].sum() == pytest.approx(local * initial[:30].sum(), abs=0.01)
        np.testing.assert_array_equal(patch.Tw[30:], initial[30:])
