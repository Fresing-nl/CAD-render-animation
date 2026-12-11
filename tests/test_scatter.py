"""Prep 0628 (prototype): plants and rocks scattered on the terrain – ``core/scatter.py``. Pure Python."""

import numpy as np
import pytest

from fresing_render.core import scatter as S
from fresing_render.core import terrain as T


def _site(seed=1):
    t = T.Terrain.new(128, 128)
    t.add_stamp(T.Pad(rect=(-6.0, -4.0, 6.0, 4.0), id="pad"))
    t.hills(amp=4.0, scale=50.0, keep_flat=15.0)
    t.paint_dab(3, 30.0, 30.0, 12.0)                    # asphalt: nothing grows
    t.paint_dab(1, -30.0, 30.0, 14.0)                   # gravel: rocks like it, trees do not
    sc = S.Scatter()
    for lid, kind in (("l1", "broadleaf"), ("l2", "bush"), ("l3", "boulder")):
        sc.add(t, S.Layer(lid, kind, seed=seed))
        st = T.Stroke(lambda x, y, p, n="s_" + lid: t.channel_dab(n, x, y, 20.0, 1.0), 10.0)
        for x in range(-60, 61, 5):
            st.to(float(x), 0.0)
            st.to(float(x), 0.0)
        t.channel_dab("s_" + lid, 0.0, 30.0, 40.0, 1.0)
    t.take_dirty()
    sc.update(t)
    return t, sc


def _key(p):
    return sorted(zip(np.round(p["x"], 9), np.round(p["y"], 9)))


def test_the_same_project_gives_the_same_plants():
    t1, s1 = _site()
    t2, s2 = _site()
    for ly in s1.layers:
        a, b = s1.layer_points(ly.id), s2.layer_points(ly.id)
        assert len(a["x"]) > 0
        for k in a:
            assert np.array_equal(a[k], b[k]), k


def test_a_rect_gives_the_points_of_the_whole_that_lie_in_it():
    t, sc = _site()
    ly = sc.layer("l2")
    whole = S.points(t, ly)
    x0, y0, x1, y1 = t.rect
    xm, ym = 3.3, -7.7
    parts = S.join([S.points(t, ly, r) for r in ((x0, y0, xm, ym), (xm, y0, x1, ym), (x0, ym, xm, y1),
                                                  (xm, ym, x1, y1))])
    assert len(parts["x"]) == len(whole["x"]) and _key(parts) == _key(whole)


def test_a_dab_moves_only_the_plants_of_its_tiles():
    t, sc = _site()
    before = {k: dict(v) for k, v in sc.tiles["l1"].items()}
    t.channel_dab("s_l1", 50.0, -50.0, 6.0, erase=True)
    dirty = t.take_dirty()
    assert 1 <= len(dirty) <= 4
    sc.update(t, dirty)
    for tid, p in sc.tiles["l1"].items():
        if tid not in dirty:
            assert p is before[tid] or np.array_equal(p["x"], before[tid]["x"])
    fresh = S.Scatter(layers=sc.layers)
    fresh.update(t)
    assert _key(fresh.layer_points("l1")) == _key(sc.layer_points("l1"))


def test_nothing_grows_on_the_pad_or_asphalt_and_trees_keep_off_gravel():
    t, sc = _site()
    for lid in ("l1", "l2", "l3"):
        p = sc.layer_points(lid)
        k = S.KINDS[sc.layer(lid).kind]
        clear = 0.5 + k.reach * k.size[1]           # within the crown's reach of the machine's box: nothing at all
        dx = np.maximum(np.abs(p["x"]) - 6.0, 0.0)
        dy = np.maximum(np.abs(p["y"]) - 4.0, 0.0)
        near_pad = np.hypot(dx, dy) < clear
        assert not near_pad.any(), lid
        asphalt = np.hypot(p["x"] - 30.0, p["y"] - 30.0) < 6.0
        assert not asphalt.any(), lid
    trees = sc.layer_points("l1")
    assert not (np.hypot(trees["x"] + 30.0, trees["y"] - 30.0) < 6.0).any()
    rocks = sc.layer_points("l3")
    assert (np.hypot(rocks["x"] + 30.0, rocks["y"] - 30.0) < 8.0).any()


def test_candidates_keep_their_distance_and_full_paint_gives_the_full_density():
    k = S.KINDS["bush"]
    c = S.candidates(k, 1, (0.0, 0.0, 116.0, 116.0))
    n = len(c["x"])
    assert n == round(116.0 / k.cell) ** 2
    d = np.hypot(c["x"][:, None] - c["x"][None, :], c["y"][:, None] - c["y"][None, :])
    np.fill_diagonal(d, np.inf)
    assert d.min() >= (1.0 - S.JITTER) * k.cell - 1e-9


def test_steep_ground_has_no_trees():
    t = T.Terrain.new(64, 64)
    t.dab("raise", 0.0, 0.0, 30.0, 25.0, hardness=0.0)          # a steep hill
    sc = S.Scatter()
    sc.add(t, S.Layer("l1", "broadleaf"))
    t.channels["s_l1"][:] = 1.0
    t.touch()
    sc.update(t)
    p = sc.layer_points("l1")
    nz = t.normal(p["x"], p["y"])[..., 2]
    assert len(nz) and nz.min() >= S.KINDS["broadleaf"].up_min


def test_plants_come_back_the_same_after_the_terrain_is_saved_and_opened():
    """The store keeps paint exactly and channels on their 1/255 grid (the channel brush snaps): a reopened project
    has the very same plants. (With paint saved as bytes a few plants on painted edges came and went.)"""
    t, sc = _site()
    t2 = T.from_store(T.store_text(t))
    s2 = S.Scatter.from_data(sc.to_data())
    s2.update(t2)
    for ly in sc.layers:
        a, b = sc.layer_points(ly.id), s2.layer_points(ly.id)
        assert len(a["x"]) == len(b["x"]) and all(np.array_equal(a[k], b[k]) for k in a), ly.id


def test_layers_refuse_wrong_settings_in_words():
    with pytest.raises(S.ScatterError, match="kind"):
        S.Layer("l1", "palm")
    with pytest.raises(S.ScatterError, match="density"):
        S.Layer("l1", "bush", density=2.0)
    with pytest.raises(S.ScatterError, match="id"):
        S.Layer("Trees!", "bush")
    t = T.Terrain.new(32, 32)
    sc = S.Scatter()
    for i in range(S.MAX_LAYERS):
        sc.add(t, S.Layer(sc.new_id(), "bush"))
    with pytest.raises(S.ScatterError, match="at most"):
        sc.add(t, S.Layer("l99", "bush"))


def test_grass_is_never_points():
    t = T.Terrain.new(32, 32)
    sc = S.Scatter()
    sc.add(t, S.Layer("g", "grass"))
    t.channels["s_g"][:] = 1.0
    sc.update(t)
    assert sc.count("g") == 0
