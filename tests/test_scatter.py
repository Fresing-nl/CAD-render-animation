"""Task 0628a: plants and rocks scattered on the terrain – ``core/scatter.py``, ``core/plant_shapes.py`` and the
terrain's exact paint store. Pure Python.

The golden list (``tests/data/scatter_golden.json``) pins the plants of one small project: a change that moves a plant
fails. Rewrite it ON PURPOSE only (every user's plants move): ``~/venv/bin/python tests/test_scatter.py --write``."""

import base64
import json
import os
import sys
import zlib

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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


# ---------------------------------------------------------------------------------------------- task 0628a

GOLDEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "scatter_golden.json")
PLAIN_KINDS = [k for k, v in S.KINDS.items() if not v.dense]


def _plain_site():
    """A small project made with plain IEEE arithmetic only (no noise, no trig): its plants must be the same bits on
    any PC. Heights a smooth polynomial, paint and channels set directly."""
    t = T.Terrain.new(60.0, 60.0, 0.5)
    X, Y = t.grid(t._all())
    t.base[...] = (0.02 * X + 0.0004 * X * Y - 0.0006 * Y * Y + 0.000002 * X * X * X).astype(np.float32)
    g = np.clip((X + 10.0) / 20.0, 0.0, 1.0)                  # grass in the west, gravel in the east
    t.paint[...] = 0.0
    t.paint[0] = (1.0 - g).astype(np.float32)
    t.paint[1] = g.astype(np.float32)
    t.add_stamp(T.Pad(rect=(-4.0, -3.0, 4.0, 3.0), z=0.0, id="pad"))
    t.refresh_all()
    sc = S.Scatter()
    for n, kind in enumerate(PLAIN_KINDS):
        ly = sc.add(t, S.Layer(f"g{n}", kind, seed=7 + n))
        cx = -24.0 + 12.0 * n
        r2 = (X - cx) * (X - cx) + (Y - 6.0 * n + 12.0) * (Y - 6.0 * n + 12.0)
        t.channels[ly.channel][...] = T.snap_channel(np.clip(1.4 - r2 / 200.0, 0.0, 1.0))
    t.touch()
    t.take_dirty()
    sc.update(t)
    return t, sc


def _golden_of(sc):
    out = {}
    for ly in sc.layers:
        p = sc.layer_points(ly.id)
        out[ly.id] = {"kind": ly.kind, "count": int(len(p["x"])),
                      "xyv": [[float(a), float(b), int(v)] for a, b, v in zip(p["x"], p["y"], p["var"])],
                      "z_yaw_scale": [[round(float(a), 6), round(float(b), 6), round(float(c), 6)]
                                      for a, b, c in zip(p["z"], p["yaw"], p["scale"])]}
    return out


def test_the_golden_plants_have_not_moved():
    """A fixed small project's plants, stored once: a change of the hash, the cells, a kind's table or the order of
    the sums that decide a plant fails here (every saved project's plants would move)."""
    with open(GOLDEN, encoding="utf-8") as f:
        want = json.load(f)
    got = _golden_of(_plain_site()[1])
    assert sorted(got) == sorted(want)
    for lid, w in want.items():
        g = got[lid]
        assert g["kind"] == w["kind"] and g["count"] == w["count"], lid
        assert w["count"] >= 5, f"{lid}: the golden project should hold some of every kind"
        assert g["xyv"] == w["xyv"], f"{lid}: plants moved"
        assert np.allclose(np.array(g["z_yaw_scale"]), np.array(w["z_yaw_scale"]), atol=2e-6), lid


def test_every_kind_comes_back_the_same_from_the_project_store():
    t, sc = _plain_site()
    t2 = T.from_store(T.store_text(t))
    assert np.array_equal(t2.paint, t.paint) and np.array_equal(t2.shares, t.shares)
    for k in t.channels:
        assert np.array_equal(t2.channels[k], t.channels[k]), k
    s2 = S.Scatter.from_data(json.loads(json.dumps(sc.to_data())))
    assert s2.to_data() == sc.to_data()
    s2.update(t2)
    for ly in sc.layers:
        a, b = sc.layer_points(ly.id), s2.layer_points(ly.id)
        assert len(a["x"]) > 0, ly.kind
        assert all(np.array_equal(a[k], b[k]) for k in a), ly.kind


def _store_format_1(t):
    """A store as 0627a / 0627b wrote it (``FRT1:``: the paint as bytes)."""
    meta, arrays = t.to_data()
    head = json.dumps(meta, sort_keys=True, separators=(",", ":"), default=T._plain).encode("utf-8")
    n = t.points
    parts = [len(head).to_bytes(4, "little"), head, T._shuffle(arrays["base"]),
             T._shares_to_bytes(arrays["paint"].reshape(T.SLOTS, n)).tobytes()]
    for k in meta["channels"]:
        c = np.clip(arrays["c_" + k].reshape(-1).astype(np.float64), 0.0, 1.0)
        parts.append(np.floor(c * 255.0 + 0.5).astype(np.uint8).tobytes())
    return "FRT1:" + base64.b85encode(zlib.compress(b"".join(parts), 6)).decode("ascii")


def test_an_older_store_is_still_read_and_written_in_the_new_format():
    t, _ = _plain_site()
    old = _store_format_1(t)
    u = T.from_store(old)
    assert np.abs(u.paint - t.paint).max() <= 0.5 / 255 + 1e-6
    for k in t.channels:
        assert np.array_equal(u.channels[k], t.channels[k]), k
    assert T.store_text(u).startswith(T.STORE_MARK) and T.STORE_MARK == "FRT2:"
    assert np.array_equal(T.from_store(T.store_text(u)).paint, u.paint)
    with pytest.raises(T.TerrainError, match="damaged"):
        T.from_store("FRT1:" + T.store_text(t)[5:])                    # a new body under the old mark


def test_a_newer_scatter_or_damaged_data_is_refused_in_words():
    _, sc = _plain_site()
    d = sc.to_data()
    with pytest.raises(S.ScatterError, match="newer"):
        S.Scatter.from_data(dict(d, format=S.FORMAT + 1))
    bad = [None, [], {"format": "1"}, {"format": True}, {"layers": "x"}, {"layers": [1]},
           {"layers": [{"id": "a", "kind": "bush", "colour": 3}]},
           {"layers": [{"id": "a", "kind": "bush"}, {"id": "a", "kind": "rock"}]},
           {"layers": [{"id": "a", "kind": "bush"}, {"id": "a", "kind": "bush"}]},
           {"layers": [{"id": f"l{i}", "kind": "bush"} for i in range(S.MAX_LAYERS + 1)]}]
    for b in bad:
        with pytest.raises(S.ScatterError):
            S.Scatter.from_data(b)


def test_layers_refuse_more_wrong_settings_in_words():
    for kw, word in ((dict(id="é"), "id"), (dict(id="a" * 23), "id"), (dict(id=""), "id"), (dict(id=3), "id"),
                     (dict(density=float("nan")), "density"), (dict(density=True), "density"),
                     (dict(size=(2.0, 1.0)), "size"), (dict(size=(0.0, 1.0)), "size"), (dict(size=(1.0,)), "size"),
                     (dict(size=(1.0, 99.0)), "size"), (dict(size=(1.0, float("inf"))), "size"), (dict(size=3), "size"),
                     (dict(seed=-1), "seed"), (dict(seed=1.5), "seed"), (dict(seed=2 ** 31), "seed"),
                     (dict(source="kind:palm"), "source"), (dict(source="lib:"), "source"),
                     (dict(source="file:x"), "source"), (dict(name="x" * 65), "name"), (dict(kind=None), "kind")):
        args = dict(id="l1", kind="bush")
        args.update(kw)
        with pytest.raises(S.ScatterError, match=word):
            S.Layer(**args)
    ly = S.Layer("l1", "bush", size=[0.5, 2], source="lib:rocks/scan_1")
    assert ly.size == (0.5, 2.0) and ly.reach == S.KINDS["bush"].reach * 2.0 and ly.name == "Bushes"


def test_a_removed_layer_takes_its_channel_and_points_with_it():
    t, sc = _plain_site()
    ly = sc.layers[1]
    assert sc.count(ly.id) > 0 and ly.channel in t.channels
    t.take_dirty()
    assert sc.remove(t, ly.id)
    assert sc.layer(ly.id) is None and ly.id not in sc.tiles and ly.channel not in t.channels
    assert set(t.take_dirty()) == set(t.tile_ids())                     # every tile's mesh loses the attribute
    assert not sc.remove(t, ly.id) and not t.drop_channel(ly.channel)
    assert "c_" + ly.channel not in t.to_data()[1]
    again = sc.add(t, S.Layer(ly.id, ly.kind))                          # the id is free again, unpainted
    assert sc.count(again.id) == 0


def test_a_settings_change_works_the_layer_out_again_and_refuses_in_words():
    t, sc = _plain_site()
    lid = sc.layers[0].id
    before = sc.layer_points(lid)
    assert sc.change(t, lid, size=(2.0, 2.5))                           # same places, bigger: still "changed"
    after = sc.layer_points(lid)
    assert np.all(after["scale"] >= 2.0) and len(after["x"]) <= len(before["x"])
    assert sc.change(t, lid, seed=99)
    fresh = S.Scatter.from_data(sc.to_data())
    fresh.update(t)
    assert all(np.array_equal(fresh.layer_points(lid)[k], sc.layer_points(lid)[k]) for k in S.EMPTY)
    snapshot = sc.to_data()
    for kw in (dict(density=3.0), dict(id="x"), dict(colour="red"), dict(kind="palm")):
        with pytest.raises(S.ScatterError):
            sc.change(t, lid, **kw)
    assert sc.to_data() == snapshot
    with pytest.raises(S.ScatterError, match="no layer"):
        sc.change(t, "nope", density=0.5)
    assert sc.change(t, lid, kind="conifer")
    assert sc.layer(lid).source == "kind:conifer" and sc.layer(lid).name == "Broadleaf trees"
    assert not sc.change(t, lid, name="Pines")                         # a name moves no plant


def test_a_moved_pad_clears_plants_past_the_tiles_the_terrain_marks():
    """A tree's crown reaches past the pad's own tiles: moving the pad must clear (and free) plants there too – the
    same plants as working everything out from nothing."""
    t, sc = _plain_site()
    for x0 in (-14.0, 9.5, 20.0):
        t.move_stamp("pad", rect=(x0, -3.0, x0 + 8.0, 3.0))
        sc.update(t, t.take_dirty())
        fresh = S.Scatter.from_data(sc.to_data())
        fresh.update(t)
        for ly in sc.layers:
            a, b = fresh.layer_points(ly.id), sc.layer_points(ly.id)
            assert len(a["x"]) == len(b["x"]) and all(np.array_equal(a[k], b[k]) for k in a), (x0, ly.kind)
    t.remove_stamp("pad")
    sc.update(t, t.take_dirty())
    fresh = S.Scatter.from_data(sc.to_data())
    fresh.update(t)
    for ly in sc.layers:
        assert _key(fresh.layer_points(ly.id)) == _key(sc.layer_points(ly.id)), ly.kind


def test_the_channel_brush_keeps_its_values_on_the_store_grid():
    t = T.Terrain.new(32.0, 32.0)
    for x in np.linspace(-10.0, 10.0, 7):
        t.channel_dab("s_a", float(x), 0.3, 4.3, 0.37)
    t.channel_dab("s_a", 1.0, 1.0, 3.0, erase=True)
    a = t.channels["s_a"]
    assert np.array_equal(a, T.snap_channel(a)) and a.max() > 0.3


def test_plants_never_get_a_nan_on_cliffs_and_edges():
    t = T.Terrain.new(40.0, 40.0, 0.25)
    X, Y = t.grid(t._all())
    t.base[...] = np.where(X > 2.0, 30.0, 0.0).astype(np.float32)      # a vertical step of 30 m
    t.refresh_all()
    sc = S.Scatter()
    for n, kind in enumerate(PLAIN_KINDS):
        ly = sc.add(t, S.Layer(f"c{n}", kind))
        t.channels[ly.channel][...] = 1.0
    sc.update(t)
    for ly in sc.layers:
        p = sc.layer_points(ly.id)
        assert len(p["x"]) > 0, ly.kind
        for k in S.EMPTY:
            assert np.isfinite(p[k]).all(), (ly.kind, k)
        n = np.sqrt(p["nx"] ** 2 + p["ny"] ** 2 + p["nz"] ** 2)
        assert np.allclose(n, 1.0) and (p["nz"] > 0).all()
        x0, y0, x1, y1 = t.rect
        assert ((p["x"] >= x0) & (p["x"] <= x1) & (p["y"] >= y0) & (p["y"] <= y1)).all()


def test_an_empty_terrain_and_a_layer_with_no_paint_give_no_plants():
    t = T.Terrain.new(32.0, 32.0)
    sc = S.Scatter()
    assert sc.update(t) == set() and sc.layer_points("x")["x"].size == 0
    for kind in S.KINDS:
        sc.add(t, S.Layer(sc.new_id(), kind))
    assert sc.update(t) == set()
    assert all(sc.count(ly.id) == 0 for ly in sc.layers)
    assert S.points(t, sc.layers[0], (500.0, 500.0, 600.0, 600.0))["x"].size == 0     # outside the area


def test_eight_layers_on_one_ground_never_share_a_place_by_chance():
    t = T.Terrain.new(64.0, 64.0)
    sc = S.Scatter()
    for i in range(S.MAX_LAYERS):
        ly = sc.add(t, S.Layer(sc.new_id(), "bush", seed=i, density=0.5))
        t.channels[ly.channel][...] = 1.0
    sc.update(t)
    seen = [set(zip(sc.layer_points(ly.id)["x"], sc.layer_points(ly.id)["y"])) for ly in sc.layers]
    for i in range(len(seen)):
        for j in range(i + 1, len(seen)):
            assert len(seen[i] & seen[j]) == 0
    assert len({len(s) for s in seen}) > 1                     # different seeds, different plants


def test_the_hash_is_the_same_numbers_for_negative_cells_and_any_order():
    I = np.array([-3, -1, 0, 2, 10 ** 9, -(10 ** 9)], np.int64)
    J = np.array([5, -7, 0, 0, -1, 3], np.int64)
    h = S.cell_hash(I, J, 3, 11)
    assert h.dtype == np.uint64 and len(set(h.tolist())) == len(h)
    for k in range(len(I)):
        assert S.cell_hash(I[k:k + 1], J[k:k + 1], 3, 11)[0] == h[k]
    assert not np.array_equal(S.cell_hash(I, J, 4, 11), h) and not np.array_equal(S.cell_hash(I, J, 3, 12), h)
    assert S.cell_hash(np.array([1]), np.array([2]), 1, 11)[0] == np.uint64(S.cell_hash(np.array([1]), np.array([2]), 1, 11)[0])
    u = S._u(h, 3)
    assert ((u >= 0) & (u < 1)).all()


def test_shapes_of_every_kind_and_version():
    from fresing_render.core import plant_shapes as PS
    for kind, k in S.KINDS.items():
        for var in range(k.variants):
            sizes = [PS.shape(kind, var, lod).tris for lod in PS.LODS]
            assert sizes[0] >= sizes[1] >= sizes[2] > 0, (kind, sizes)
            assert sizes[2] <= PS.VIEW_MAX, (kind, sizes)
            v = PS.shape(kind, var, "LIGHT").verts()
            assert np.isfinite(v).all() and v[:, 2].max() > 0.1 * k.height
        assert PS.shape(kind, 0).verts().tobytes() == PS.shape(kind, 0).verts().tobytes()
    with pytest.raises(ValueError):
        PS.shape("palm")
    with pytest.raises(ValueError):
        PS.shape("bush", 0, "HUGE")


if __name__ == "__main__" and "--write" in sys.argv:
    with open(GOLDEN, "w", encoding="utf-8") as f:
        json.dump(_golden_of(_plain_site()[1]), f, separators=(",", ":"))
        f.write("\n")
    print("wrote", GOLDEN)
