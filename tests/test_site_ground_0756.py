"""Study 0756 part B (prototype, never merged): one test per proposed rule of ``core/site_ground.py``."""
import numpy as np
import pytest

from fresing_render.core import site_ground as G
from fresing_render.core import terrain as T
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S


def slope_site(slope, size=(10, 9), eaves=3.0, at=(0.0, 0.0), extent=80, step=0.5):
    t = T.Terrain.new(extent, extent, step)
    ny, nx = t.shape
    Y = t.origin[1] + np.arange(ny) * t.step
    t.base[:] = (slope / 100 * Y)[:, None]
    t.refresh_all()
    w, d = size
    ws = W.rectangle(w, d, eaves, "pitched", 20, name="X")
    b = S.buildings(ws)[0]
    S.move_building(ws, b, at[0] - w / 2, at[1] - d / 2)
    return t, ws, S.buildings(ws)[0]


def build(t, ws, b, method="auto"):
    p = G.choose(t, b, method=method, ws=ws)
    S.set_level(ws, b, p.level)
    S.sync(t, ws)
    G.apply(t, ws, methods={S.buildings(ws)[0].id: method})
    return p, S.buildings(ws)[0]


@pytest.mark.parametrize("size,eaves,kind", [((4, 3), 2.4, "shed"), ((10, 9), 3.0, "house"), ((20, 15), 3.0, "hall"),
                                             ((12, 10), 8.0, "hall")])
def test_kind_from_size_and_eaves(size, eaves, kind):
    _t, ws, b = slope_site(0, size, eaves)
    assert G.kind_of(b, ws) == kind


@pytest.mark.parametrize("size,eaves,slope,method", [
    ((10, 9), 3.0, 2, "pad"), ((10, 9), 3.0, 5, "stepped"), ((10, 12), 3.0, 25, "cellar"),
    ((4, 3), 2.4, 5, "pad"), ((4, 3), 2.4, 25, "posts"), ((30, 20), 7.0, 20, "pad")])
def test_the_automatic_choice(size, eaves, slope, method):
    t, ws, b = slope_site(slope, size, eaves)
    assert G.choose(t, b, ws=ws).method == method


@pytest.mark.parametrize("method", G.METHODS)
@pytest.mark.parametrize("slope", [0, 5, 30])
def test_never_refused_every_method_on_every_slope(method, slope):
    t, ws, b = slope_site(slope)
    p, b = build(t, ws, b, method)
    assert np.isfinite(p.level) and p.words
    assert np.all(np.isfinite(t.h))


def test_a_typing_slip_in_the_method_is_said():
    t, ws, b = slope_site(5)
    with pytest.raises(S.SiteError):
        G.choose(t, b, method="stilts")


def test_stepped_only_cuts_and_the_floor_is_on_the_high_side():
    t, ws, b = slope_site(10)
    p, b = build(t, ws, b, "stepped")
    _P, z = G.outline_ground(t, b)
    assert p.level == pytest.approx(float(z.max()) + S.STEP_DOWN, abs=0.02)
    gx, gy = np.meshgrid(np.arange(-20, 20, 0.5), np.arange(-20, 20, 0.5))
    far = np.ones_like(gx, bool)
    for a in S.aprons(b):
        far &= S._under_apron(a.as_tuple(), gx, gy)[1] == 0
    assert np.all((t.height(gx, gy) <= 0.10 * gy + 1e-6)[far])     # never filled, but under its aprons


def test_posts_leave_the_ground_as_it_was():
    t, ws, b = slope_site(25, (4, 3), 2.4)
    before = t.h.copy()
    p, b = build(t, ws, b, "posts")
    assert p.method == "posts"
    assert np.array_equal(t.h, before)
    ps = G.posts(t, b, b.level)
    assert len(ps) >= 4 and all(z0 < z1 for _x, _y, z0, z1 in ps)


def test_a_deep_pad_gets_a_wider_bank():
    t, ws, b = slope_site(20, (30, 20), 7.0)
    p = G.choose(t, b, ws=ws)
    assert p.method == "pad" and p.bank >= G.BANK * 1.9


def test_the_skirt_reaches_the_ground():
    t, ws, b = slope_site(10)
    p, b = build(t, ws, b, "stepped")
    V, Q = G.skirt(t, b, b.level)
    assert len(Q) > 0
    bottom = V[1::2]
    assert np.all(bottom[:, 2] <= t.height(bottom[:, 0], bottom[:, 1]) - 0.09)


def test_a_building_at_the_terrains_edge():
    t, ws, b = slope_site(10, at=(38.0, 0.0), extent=80)       # half of it outside the area
    p, b = build(t, ws, b)
    assert np.all(np.isfinite(t.h)) and p.words


# ---- B4: neighbours

def two_houses(gap=3.0, slope=10):
    t = T.Terrain.new(80, 80, 0.5)
    ny, nx = t.shape
    Y = t.origin[1] + np.arange(ny) * t.step
    t.base[:] = (slope / 100 * Y)[:, None]
    t.refresh_all()
    ws = W.rectangle(10, 9, 3.0, "pitched", 20, name="A")
    a = S.buildings(ws)[0]
    S.move_building(ws, a, -5, -9 - gap / 2)
    S.set_level(ws, S.buildings(ws)[0], S.fit_level(t, S.buildings(ws)[0]).level)
    rid = S.add_building(ws, "store", at=(0.0, 9 / 2 + gap / 2 + 4))
    bs = S.buildings(ws)
    for b in bs:
        S.set_level(ws, b, S.fit_level(t, b).level)
    S.sync(t, ws)
    return t, ws


def test_neighbours_today_the_later_bank_runs_over_the_first_margin():
    t, ws = two_houses()
    bs = S.buildings(ws)
    assert abs(bs[0].level - bs[1].level) > 0.5
    assert max(G.margin_error(t, b) for b in bs) > 0.05


def test_neighbours_flat_ground_wins_banks_share():
    t, ws = two_houses()
    G.share_banks(t)
    for b in S.buildings(ws):
        assert G.margin_error(t, b) < 0.01


def test_shared_stamp_survives_store_and_back():
    t, ws = two_houses()
    st = G.share_banks(t)
    t2 = T.from_store(T.store_text(t))
    assert t2.stamp(st.id).to_data() == st.to_data()
    assert np.allclose(t2.h, t.h)


# ---- B5: a door that must reach a road

def test_door_link_ramp_steps_longer():
    assert G.door_link("roller", 0.0, 0.3, 6.0).how == "ramp"
    assert G.door_link("roller", 0.0, 0.01, 6.0).how == "level"
    s = G.door_link("door", 0.0, -0.9, 3.0)
    assert s.how == "steps" and s.steps == 6
    lg = G.door_link("sectional", 0.0, 1.5, 6.0)
    assert lg.how == "longer" and lg.length == pytest.approx(15.0) and "bends" in lg.words


# ---- B6: the ground changed afterwards

def test_the_ground_changed_the_building_stays_and_says_so():
    t, ws, b = slope_site(2)
    p, b = build(t, ws, b, "pad")
    flat = b.level - S.STEP_DOWN
    assert G.refit_hint(t, b) is None
    for x in range(-12, 13, 3):
        t.dab("raise", float(x), 0.0, 9.0, 1.2)
    assert G.margin_error(t, b) < 0.01                                   # its flat ground stayed
    assert float(t.height(0.0, 0.0)) == pytest.approx(flat, abs=0.01)
    hint = G.refit_hint(t, b)
    assert hint and "higher" in hint


# ---- B5: what it stands on is said, never refused

def test_under_says_road_water_plants():
    import sys
    sys.path.insert(0, "tests")
    from test_site_move_0756 import _b, _ground, _site
    t = _ground()
    ws = _site()
    S.sync(t, ws)
    store = _b(ws, "Store")
    assert G.under(t, store) == []
    for to, word in (((0.0, 23.0), "road"), ((55.0, -8.0), "pond"), ((-30.0, -20.0), "Plants")):
        S.move_building(ws, _b(ws, "Store"), *to)
        S.sync(t, ws)
        said = " ".join(G.under(t, _b(ws, "Store")))
        assert word in said, (to, said)
        S.move_building(ws, _b(ws, "Store"), -to[0], -to[1])
        S.sync(t, ws)


# ---- the breaker's findings (an independent agent), each a test that failed before its fix

def test_breaker_1_a_stepped_building_moves_and_comes_back():
    t, ws, b = slope_site(10)
    p = G.choose(t, b, method="stepped")
    S.set_level(ws, b, p.level)
    G.sync(t, ws, {b.id: "stepped"})
    before = t.h.copy()
    S.move_building(ws, S.buildings(ws)[0], 5, 0)
    G.sync(t, ws, {b.id: "stepped"})
    S.move_building(ws, S.buildings(ws)[0], -5, 0)
    G.sync(t, ws, {b.id: "stepped"})
    assert np.array_equal(before, t.h)


def test_breaker_2_choice_and_hint_do_not_read_their_own_pad_in_the_shared_stamp():
    t, ws = two_houses(slope=20)
    want = [G.choose(t, b).method for b in S.buildings(ws)]
    G.share_banks(t)
    assert [G.choose(t, b).method for b in S.buildings(ws)] == want
    assert want != ["pad", "pad"]


def test_breaker_4_one_building_in_the_shared_stamp_is_its_own_shape():
    t, ws, b = slope_site(10, (26, 20), 7.0)          # the hall has a 6 m roller-door apron (finding 3)
    S.set_level(ws, b, S.fit_level(t, b).level)
    S.sync(t, ws)
    alone = t.h.copy()
    rid = S.add_building(ws, "shed", at=(0.0, 35.0))
    S.sync(t, ws)
    G.share_banks(t)
    far = (np.arange(t.shape[0]) * t.step + t.origin[1]) < 25.0
    assert np.max(np.abs(t.h[far] - alone[far])) < 1e-6


def test_breaker_6_moving_after_share_banks_leaves_the_users_ground():
    t, ws = two_houses()
    G.sync(t, ws)
    S.move_building(ws, S.buildings(ws)[0], 30, 0)
    G.sync(t, ws)
    assert sum(1 for s in t.stamps if s.KIND in G.BUILDING_KINDS + ("bld_group",)) == 1
    t0 = T.Terrain.new(80, 80, 0.5)
    t0.base[:] = t.base
    t0.refresh_all()
    S.move_building(ws, S.buildings(ws)[0], 0, 0)
    G.sync(t0, ws)
    assert np.array_equal(t0.h, t.h)


def test_breaker_8_the_hint_is_quiet_right_after_a_build():
    for slope, method in ((10, "stepped"), (25, "cellar")):
        t, ws, b = slope_site(slope, (10, 12))
        p = G.choose(t, b, method=method)
        S.set_level(ws, b, p.level)
        G.sync(t, ws, {b.id: method})
        assert G.refit_hint(t, S.buildings(ws)[0], method) is None


def test_breaker_9_door_link_odd_numbers():
    for bad in ((0.0, float("nan"), 3.0), (0.0, float("inf"), 3.0), (0.0, 1e30, 3.0)):
        with pytest.raises(S.SiteError):
            G.door_link("door", *bad)
    assert G.door_link("roller", 0.0, 0.3, -6.0).how == "longer"
    assert "0.4 %" in G.door_link("door", 0.0, 0.04, 10.0).words


def test_breaker_10_typed_lengths_with_spaces():
    from fresing_render.core import site_move as M
    assert M.typed("1 m 20 cm", (1.0, 0.0))[0:2] == ("shift", pytest.approx(1.2))
    with pytest.raises(S.SiteError):
        M.typed("6", (float("inf"), 0.0))
