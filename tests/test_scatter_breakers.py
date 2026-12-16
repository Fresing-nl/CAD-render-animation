"""Task 0628a: the independent tester's attempts to break ``core/scatter.py``, ``core/plant_shapes.py`` and the terrain's
changes for it (``keep(reach)``, ``snap_channel``, ``drop_channel``, the "FRT2:" store). Written from the design
(``tasks/0628_prep/DESIGN.md``), not from the code's own tests. Pure Python, no Blender."""

import base64
import json
import os
import sys
import time
import zlib

import numpy as np
import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.core import plant_shapes as P
from fresing_render.core import scatter as S
from fresing_render.core import terrain as T

FLOATS = ("x", "y", "z", "yaw", "scale", "nx", "ny", "nz")


def _same_points(a, b):
    return len(a["x"]) == len(b["x"]) and all(np.array_equal(a[k], b[k]) for k in S._KEYS)


def _fresh_equal(sc, t):
    """The live scatter's points equal a fresh one made from its saved layers: the design's 'nothing stale' rule."""
    fresh = S.Scatter.from_data(json.loads(json.dumps(sc.to_data())))
    fresh.update(t)
    bad = []
    for ly in sc.layers:
        a, b = sc.layer_points(ly.id), fresh.layer_points(ly.id)
        if not _same_points(a, b):
            bad.append((ly.id, len(a["x"]), len(b["x"])))
    return bad


def _finite(p):
    return all(np.isfinite(p[k]).all() for k in FLOATS)


def _thin_pad_site():
    """A pad with no margin / slope / paint: its stamp bounds are its rect, so the terrain marks only those tiles dirty
    when it moves – the plants kept off by a large reach must be found by the scatter's own stamp tracking."""
    t = T.Terrain.new(256, 256)
    t.add_stamp(T.Pad(rect=(-6.0, -4.0, 6.0, 4.0), id="pad", margin=0.0, slope=0.0, paint_margin=0.0, slot=-1))
    sc = S.Scatter()
    for lid, kind, size in (("l1", "broadleaf", (1.0, 3.0)), ("l2", "bush", None)):
        sc.add(t, S.Layer(lid, kind, size=size))
        t.channel_dab("s_" + lid, 0.0, 0.0, 200.0, 1.0)
    t.take_dirty()
    sc.update(t)
    return t, sc


# ------------------------------------------------------------------------------------------------ stamps and reach


def test_a_moved_pad_then_dirty_tiles_gives_the_fresh_plants():
    t, sc = _thin_pad_site()
    t.move_stamp("pad", rect=(40.0, 40.0, 50.0, 50.0))
    sc.update(t, t.take_dirty())
    assert _fresh_equal(sc, t) == []


def test_a_removed_pad_then_dirty_tiles_gives_the_fresh_plants():
    t, sc = _thin_pad_site()
    t.remove_stamp("pad")
    sc.update(t, t.take_dirty())
    assert _fresh_equal(sc, t) == []


def test_a_moved_pad_then_a_layer_change_still_clears_the_other_layers():
    """Was a fault, fixed in 0628a: ``Scatter.change`` (and ``update(only=…)``) runs ``_stamp_tiles``, which forgets the stamp's move for
    every layer – the other layers' plants near the moved pad, outside the tiles the terrain marked, stay stale."""
    t, sc = _thin_pad_site()
    t.move_stamp("pad", rect=(40.0, 40.0, 50.0, 50.0))
    sc.change(t, "l2", seed=5)
    sc.update(t, t.take_dirty())
    assert _fresh_equal(sc, t) == []


def test_a_moved_pad_then_adding_a_layer_on_an_old_channel_still_clears_the_others():
    """FAULT (same cause): adding a layer whose channel is already on the terrain (painted before, e.g. undo) marks no
    tile dirty, and its ``update(only=…)`` swallows the stamp's move for the other layers."""
    t, sc = _thin_pad_site()
    t.channel_dab("s_l3", 0.0, 0.0, 50.0, 1.0)
    t.take_dirty()
    t.move_stamp("pad", rect=(40.0, 40.0, 50.0, 50.0))
    sc.add(t, S.Layer("l3", "boulder"))
    sc.update(t, t.take_dirty())
    assert _fresh_equal(sc, t) == []


@pytest.mark.parametrize("step", T.STEPS)
def test_nothing_stands_within_a_pads_keep_zone_plus_reach(step):
    t = T.Terrain.new(200, 200, step=step, centre=(37.0, -91.0))
    rect = (20.0, -100.0, 40.0, -80.0)
    t.add_stamp(T.Pad(rect=rect, id="pad", margin=0.0, slope=0.0))
    sc = S.Scatter()
    for lid, kind, size in (("a", "broadleaf", (19.0, 20.0)), ("b", "stones", (0.01, 0.02)),
                            ("c", "bush", (5.0, 20.0)), ("d", "boulder", None)):
        sc.add(t, S.Layer(lid, kind, size=size))
        t.channel_dab("s_" + lid, 37.0, -91.0, 150.0, 1.0)
    sc.update(t)
    total = 0
    for ly in sc.layers:
        p = sc.layer_points(ly.id)
        d = T._rect_dist(p["x"], p["y"], rect)
        assert not (d < 0.5 + ly.reach).any(), ly.id
        total += len(d)
    assert total > 100


def test_pad_keep_is_zero_on_the_reach_and_one_past_it():
    pad = T.Pad(rect=(0.0, 0.0, 10.0, 10.0))
    for r in (0.0, 0.3, 4.0, 80.0):
        x = np.array([5.0, 10.0 + 0.49 + r, 10.0 + 0.5 + r, 10.0 + 1.5 + r, 10.0 + 9 + r])
        k = pad.keep(x, np.full(5, 5.0), r)
        assert k[0] == 0 and k[1] == 0 and k[2] < 1e-12 and k[3] == 1 and k[4] == 1
    # a negative reach is no reach
    assert pad.keep(np.array([11.0]), np.array([5.0]), -5.0)[0] == pad.keep(np.array([11.0]), np.array([5.0]), 0.0)[0]
    t = T.Terrain.new(64, 64)
    t.add_stamp(T.Pad(rect=(0.0, 0.0, 10.0, 10.0), id="a"))
    t.add_stamp(T.Bump(id="b"))
    k = t.keep(np.array([5.0, 30.0]), np.array([5.0, 30.0]), 2.0)
    assert k[0] == 0 and k[1] == 1


def test_the_built_in_shapes_stay_within_their_kinds_reach():
    """Was a fault, fixed in 0628a: a kind's ``reach`` is what keeps its crown off a pad (and the culling margin), but the app's own
    broadleaf crown is 5.8–7.1 m round its trunk at scale 1 (reach 4.0) and a conifer's 3.2–4.2 m (reach 2.5) – more
    than the reach + the keep zone's 0.5 m: such a crown still hangs over the machine's pad (and the culling margin is
    too small). The detailed bush is 1.25–1.3 m (reach 1.0), inside the slack."""
    over = []
    for kid, kind in S.KINDS.items():
        if kind.dense:
            continue
        for v in range(kind.variants):
            for lod in P.LODS:
                V = P.shape(kid, v, lod).verts()
                r = float(np.hypot(V[:, 0], V[:, 1]).max())
                if r > kind.reach + 0.5:       # half a metre's slack: the keep zone's own 0.5 m
                    over.append((kid, v, lod, round(r, 2), kind.reach))
    assert over == []


# ------------------------------------------------------------------------------------------------ tiles and seams


@pytest.mark.parametrize("step,centre", [(0.25, (-13.0, 7.0)), (0.5, (101.0, -77.0)), (1.0, (-300.0, -300.0)),
                                         (2.0, (1000.0, 50.0))])
def test_tiles_add_up_to_the_whole_area_and_never_share_a_plant(step, centre):
    s = T.TILE * step
    t = T.Terrain.new(2.5 * s, 2.2 * s, step=step, centre=centre)
    t.hills(amp=3.0, scale=40.0, keep_flat=0.0)
    sc = S.Scatter()
    for lid, kind in (("a", "stones"), ("b", "boulder"), ("c", "conifer")):
        sc.add(t, S.Layer(lid, kind))
        x0, y0, x1, y1 = t.rect
        t.channel_dab("s_" + lid, (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0), 1.0)
    sc.update(t)
    assert any(tx < 0 for tx, _ in t.tile_ids()) or any(ty < 0 for _, ty in t.tile_ids()) or centre[0] > 0
    for ly in sc.layers:
        whole = S.points(t, ly)
        tiles = sc.layer_points(ly.id)
        assert len(whole["x"]) > 0
        key_w = sorted(zip(whole["x"].tolist(), whole["y"].tolist()))
        key_t = sorted(zip(tiles["x"].tolist(), tiles["y"].tolist()))
        assert key_w == key_t, ly.id
        assert len(set(key_t)) == len(key_t)
        assert _finite(tiles)


def test_a_rect_cut_exactly_through_candidates_keeps_each_once():
    kind = S.KINDS["stones"]
    whole = S.candidates(kind, 7, (-20.0, -20.0, 20.0, 20.0))
    xs = whole["x"][::17]
    ys = whole["y"][::13]
    for xm, ym in zip(xs, ys):
        parts = [S.candidates(kind, 7, r) for r in ((-20.0, -20.0, xm, ym), (xm, -20.0, 20.0, ym),
                                                    (-20.0, ym, xm, 20.0), (xm, ym, 20.0, 20.0))]
        n = sum(len(p["x"]) for p in parts)
        assert n == len(whole["x"])
        joined = sorted(zip(np.concatenate([p["x"] for p in parts]).tolist(),
                            np.concatenate([p["y"] for p in parts]).tolist()))
        assert joined == sorted(zip(whole["x"].tolist(), whole["y"].tolist()))


def test_odd_rects_give_no_candidates_not_errors():
    kind = S.KINDS["bush"]
    assert len(S.candidates(kind, 1, (10.0, 10.0, 0.0, 0.0))["x"]) == 0         # reversed
    assert len(S.candidates(kind, 1, (5.0, 5.0, 5.0, 5.0))["x"]) == 0           # zero size
    far = S.candidates(kind, 1, (1e12, 1e12, 1e12 + 29, 1e12 + 29))
    assert 50 < len(far["x"]) < 200 and np.isfinite(far["x"]).all()
    t = T.Terrain.new(64, 64)
    ly = S.Layer("a", "bush")
    assert len(S.points(t, ly, (1e6, 1e6, 2e6, 2e6))["x"]) == 0                # outside the area
    inf = float("inf")
    assert len(S.points(t, ly, (-inf, -inf, inf, inf))["x"]) == 0


def test_a_rect_that_is_not_numbers_is_refused_in_words():
    """Was a fault, fixed in 0628a (small): ``points`` / ``candidates`` with NaN, infinity or a word in the rect raise a bare ValueError /
    OverflowError instead of a refusal in words."""
    kind = S.KINDS["bush"]
    t = T.Terrain.new(64, 64)
    ly = S.Layer("a", "bush")
    for rect in ((float("nan"), 0.0, 1.0, 1.0), (0.0, 0.0, float("inf"), 1.0), ("a", 0.0, 1.0, 1.0)):
        with pytest.raises((S.ScatterError, T.TerrainError)):
            S.candidates(kind, 1, rect)
    with pytest.raises((S.ScatterError, T.TerrainError)):
        S.points(t, ly, (float("nan"), 0.0, 1.0, 1.0))


def test_the_hash_takes_the_extreme_cells():
    h = S.cell_hash(np.array([2 ** 63 - 1, -2 ** 63, 0, -1]), np.array([-2 ** 63, 2 ** 63 - 1, -1, 0]), 2 ** 31 - 1, 255)
    assert h.dtype == np.uint64 and len(set(h.tolist())) == 4
    assert S.cell_hash(-1, 0, 0, 0)[()] != S.cell_hash(0, -1, 0, 0)[()]
    assert S.cell_hash([3, 4], [5, 6], 1, 1).tolist() == [S.cell_hash(3, 5, 1, 1)[()], S.cell_hash(4, 6, 1, 1)[()]]


def test_a_tile_list_of_the_wrong_shape_is_refused_in_words():
    """Was a fault, fixed in 0628a (small): ``Scatter.update(t, tiles)`` with tiles that are not (tx, ty) pairs raises a bare TypeError."""
    t = T.Terrain.new(64, 64)
    sc = S.Scatter()
    sc.add(t, S.Layer("a", "bush"))
    assert sc.update(t, [(99, 99)]) == set()           # a tile off the area: nothing, no error
    for bad in ([1, 2], [(0, 0, 0)]):
        with pytest.raises((S.ScatterError, T.TerrainError)):
            sc.update(t, bad)


# ------------------------------------------------------------------------------------------------ dabs, grow, store


@pytest.mark.parametrize("step", T.STEPS)
def test_random_dabs_on_tile_borders_leave_nothing_stale(step):
    rng = np.random.default_rng(int(step * 100))
    s = T.TILE * step
    t = T.Terrain.new(3 * s, 3 * s, step=step, centre=(s * 0.7, -s * 1.3))
    sc = S.Scatter()
    for lid, kind in (("a", "boulder"), ("c", "conifer"), ("d", "bush")):
        sc.add(t, S.Layer(lid, kind))
    x0, y0, x1, y1 = t.rect
    for lid in "acd":
        t.channel_dab("s_" + lid, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, 1.0)
    t.take_dirty()
    sc.update(t)
    for _ in range(10):
        b = rng.choice(["raise", "lower", "smooth", "paint", "chan", "erase"])
        x = np.floor(rng.uniform(x0, x1) / s) * s + rng.choice([0.0, step * 0.5, -step, step])
        y = np.floor(rng.uniform(y0, y1) / s) * s + rng.choice([0.0, step * 0.5, -step, step])
        r = float(rng.uniform(step, 4 * step))
        if b in ("raise", "lower"):
            t.dab(b, x, y, r, amount=float(rng.uniform(1, 8)), hardness=1.0)
        elif b == "smooth":
            t.dab(b, x, y, r, amount=1.0)
        elif b == "paint":
            t.paint_dab(int(rng.integers(0, 8)), x, y, r)
        elif b == "chan":
            t.channel_dab("s_" + rng.choice(list("acd")), x, y, r, float(rng.uniform(0, 1)))
        else:
            t.channel_dab("s_" + rng.choice(list("acd")), x, y, r, erase=True)
        sc.update(t, t.take_dirty())
    assert _fresh_equal(sc, t) == []


def test_a_grown_area_and_its_store_give_the_same_plants():
    t = T.Terrain.new(64, 64, step=1.0)
    t.dab("raise", 31.0, 10.0, 20.0, amount=8.0)
    sc = S.Scatter()
    sc.add(t, S.Layer("a", "conifer"))
    sc.add(t, S.Layer("b", "stones"))
    t.channel_dab("s_a", 0.0, 0.0, 60.0, 1.0)
    t.channel_dab("s_b", 0.0, 0.0, 60.0, 1.0)
    sc.update(t, t.take_dirty())
    t.grow((-3, -1, 3, 2))
    sc.update(t, t.take_dirty())
    assert _fresh_equal(sc, t) == []
    t.channel_dab("s_b", 64.0, 0.0, 30.0, 0.37)
    sc.update(t, t.take_dirty())
    assert _fresh_equal(sc, t) == []
    t2 = T.from_store(T.store_text(t))
    s2 = S.Scatter.from_data(json.loads(json.dumps(sc.to_data())))
    s2.update(t2)
    for lid in "ab":
        assert _same_points(sc.layer_points(lid), s2.layer_points(lid))


def test_every_slot_kind_and_odd_paint_comes_back_exact_from_the_store():
    t = T.Terrain.new(96, 64, step=0.25, centre=(-40.0, 13.0))
    for k, kind in enumerate(sorted(T.KINDS)[:T.SLOTS]):
        t.set_slot(k, kind=kind)
    rng = np.random.default_rng(5)
    sc = S.Scatter()
    for lid, kind in (("a", "boulder"), ("b", "stones"), ("c", "bush")):
        sc.add(t, S.Layer(lid, kind, density=0.77, seed=int(rng.integers(0, 2 ** 31))))
    for _ in range(25):
        x, y = rng.uniform(-90, 10), rng.uniform(-20, 45)
        t.paint_dab(int(rng.integers(0, 8)), x, y, float(rng.uniform(0.3, 9)), amount=float(rng.uniform(0.1, 1)))
        t.channel_dab("s_" + rng.choice(list("abc")), x, y, float(rng.uniform(1, 20)), float(rng.uniform(0, 1)))
    sc.update(t)
    t2 = T.from_store(T.store_text(t))
    assert np.array_equal(t2.paint, t.paint) and all(np.array_equal(t2.channels[k], t.channels[k]) for k in t.channels)
    s2 = S.Scatter.from_data(json.loads(json.dumps(sc.to_data())))
    s2.update(t2)
    assert sum(sc.count(ly.id) for ly in sc.layers) > 0
    for ly in sc.layers:
        assert _same_points(sc.layer_points(ly.id), s2.layer_points(ly.id))


def _store_parts(t):
    txt = T.store_text(t)
    raw = zlib.decompress(base64.b85decode(txt[5:]))
    return raw, int.from_bytes(raw[:4], "little")


def _pack(raw, mark="FRT2:"):
    return mark + base64.b85encode(zlib.compress(bytes(raw))).decode("ascii")


def _put_f32(raw, plane_start, n, idx, value):
    b = np.array([value], "<f4").view(np.uint8)
    for k in range(4):
        raw[plane_start + k * n + idx] = b[k]


def test_damaged_frt2_stores_are_refused_in_words():
    t = T.Terrain.new(64, 64)
    t.channel_dab("s_a", 0.0, 0.0, 20.0, 0.7)
    raw, hl = _store_parts(t)
    n = t.points
    for bad in (_pack(raw[:-1]), _pack(raw + b"\0"), "FRT2:~~~~", "FRT02:" + T.store_text(t)[5:],
                "FRT1:" + T.store_text(t)[5:], _pack((10 ** 9).to_bytes(4, "little") + raw[4:]),
                _pack((2).to_bytes(4, "little") + b"[]" + raw[4 + hl:])):
        with pytest.raises(T.TerrainError):
            T.from_store(bad)
    r = bytearray(raw)
    _put_f32(r, 4 + hl + 4 * n, n, 0, np.nan)                  # NaN in the paint
    with pytest.raises(T.TerrainError):
        T.from_store(_pack(r))
    with pytest.raises(T.TerrainError, match="newer"):
        T.from_store("FRT3:abc")
    meta = json.loads(raw[4:4 + hl])
    meta["format"] = 99
    h = json.dumps(meta).encode()
    with pytest.raises(T.TerrainError, match="newer"):
        T.from_store(_pack(len(h).to_bytes(4, "little") + h + raw[4 + hl:]))


def test_a_store_with_a_broken_height_gives_no_nan_plant():
    """Was a fault, fixed in 0628a: the store refuses NaN in the paint but not in the heights; a NaN / inf height opens and gives plants with
    NaN z and NaN up directions (should be refused as damaged, or never give a NaN plant)."""
    t = T.Terrain.new(64, 64)
    sc = S.Scatter()
    sc.add(t, S.Layer("a", "stones"))
    t.channel_dab("s_a", 0.0, 0.0, 40.0, 1.0)
    raw, hl = _store_parts(t)
    r = bytearray(raw)
    n = t.points
    ny, nx = t.shape
    for i in range(nx):
        _put_f32(r, 4 + hl, n, (ny // 2) * nx + i, np.nan if i % 2 else np.inf)
    try:
        t2 = T.from_store(_pack(r))
    except T.TerrainError:
        return
    s2 = S.Scatter.from_data(sc.to_data())
    with np.errstate(all="ignore"):
        s2.update(t2)
    p = s2.layer_points("a")
    assert len(p["x"]) > 0 and _finite(p)


def test_a_store_with_paint_outside_0_to_1_is_refused():
    """Was a fault, fixed in 0628a (small): a store whose paint is -5 (or shares not adding to 1) opens as it is."""
    t = T.Terrain.new(64, 64)
    raw, hl = _store_parts(t)
    r = bytearray(raw)
    _put_f32(r, 4 + hl + 4 * t.points, t.points, 0, -5.0)
    with pytest.raises(T.TerrainError):
        T.from_store(_pack(r))


def test_huge_raises_never_give_a_nan_plant():
    """Was a fault, fixed in 0628a (terrain, edge): two raise dabs of 3e38 m overflow the float32 heights to inf; plants there get NaN z and
    normals. A dab's amount should be bounded (or heights kept finite)."""
    t = T.Terrain.new(64, 64)
    sc = S.Scatter()
    sc.add(t, S.Layer("a", "stones"))
    t.channel_dab("s_a", 0.0, 0.0, 30.0, 1.0)
    with np.errstate(all="ignore"):
        try:
            t.dab("raise", 0.0, 0.0, 5.0, amount=3e38)
            t.dab("raise", 0.0, 0.0, 5.0, amount=3e38)
        except T.TerrainError:
            return
        sc.update(t)
    assert _finite(sc.layer_points("a"))


def test_cliffs_and_area_edges_give_finite_plants():
    t = T.Terrain.new(64, 64, step=0.25)
    sc = S.Scatter()
    for lid, kind in (("a", "stones"), ("b", "boulder"), ("c", "bush")):
        sc.add(t, S.Layer(lid, kind))
        t.channel_dab("s_" + lid, 0.0, 0.0, 60.0, 1.0)
    t.dab("raise", 0.0, 0.0, 10.0, amount=1e6, hardness=1.0)
    t.dab("lower", 31.9, 31.9, 3.0, amount=5e5, hardness=1.0)
    t.dab("raise", -32.0, 0.0, 2.0, amount=1e4, hardness=1.0)
    sc.update(t)
    for ly in sc.layers:
        p = sc.layer_points(ly.id)
        assert len(p["x"]) > 0 and _finite(p)
        assert np.allclose(p["nx"] ** 2 + p["ny"] ** 2 + p["nz"] ** 2, 1.0)
    # the cliff's foot: no bush where the ground stands up
    p = sc.layer_points("c")
    assert (S.up_z(t, p["x"], p["y"]) >= S.KINDS["bush"].up_min).all()


# ------------------------------------------------------------------------------------------------ layers and settings


def _words(f):
    try:
        f()
    except (S.ScatterError, T.TerrainError):
        return True
    return False


def test_odd_layer_settings_are_refused_in_words_or_taken_cleanly():
    L = S.Layer
    for kw in (dict(id=5), dict(kind=["bush"]), dict(density=float("nan")), dict(density="0.5"), dict(density=True),
               dict(size="12"), dict(size={1.0, 2.0}), dict(size=(1, 2, 3)), dict(size=(2, 1)), dict(size=(0, 1)),
               dict(size=(1, 21)), dict(size=[True, 2]), dict(size=(x for x in (1.0, 2.0))), dict(seed=1.0),
               dict(seed=-1), dict(seed=True), dict(seed=2 ** 31), dict(seed=np.uint64(2 ** 63)), dict(source=None),
               dict(source="kind:tree"), dict(source="lib:"), dict(name=None), dict(name="x" * 65), dict(id="a" * 23),
               dict(id="é"), dict(id="ab\n"), dict(id="")):
        args = dict(id="a", kind="bush") | kw
        assert _words(lambda: L(**args)), kw
    ok = L("a", "bush", density=np.float32(0.5), size=np.array([1.0, 2.0]), seed=np.int64(3))
    assert type(ok.density) is float and ok.size == (1.0, 2.0) and type(ok.seed) is int
    json.dumps(ok.to_data())
    assert L("a" * 22, "bush").channel == "s_" + "a" * 22


def test_odd_changes_are_refused_in_words_and_change_nothing():
    t = T.Terrain.new(64, 64)
    sc = S.Scatter()
    sc.add(t, S.Layer("a", "bush"))
    t.channel_dab("s_a", 0.0, 0.0, 30.0, 1.0)
    sc.update(t, t.take_dirty())
    before = sc.layer_points("a")
    data = sc.to_data()
    for kw in (dict(size=(2, 1)), dict(colour=1), dict(kind=None), dict(id="b"), dict(density=2.0),
               dict(seed="1"), dict(source=5)):
        assert _words(lambda: sc.change(t, "a", **kw)), kw
    for lid in (None, ["a"], "zz"):
        assert _words(lambda: sc.change(t, lid, name="x"))
    assert sc.to_data() == data and _same_points(before, sc.layer_points("a"))
    assert sc.change(t, "a", seed=np.int32(4)) in (True, False)
    assert type(sc.layer("a").seed) is int
    assert sc.change(t, "a", kind="grass") is True and sc.count("a") == 0
    assert _words(lambda: sc.add(t, {"id": "b"}))
    assert sc.remove(t, None) is False and sc.remove(t, ["a"]) is False


def test_odd_saved_data_is_refused_in_words():
    F = S.Scatter.from_data
    bad = (None, [], {"format": "1", "layers": []}, {"format": 1.0, "layers": []}, {"format": True, "layers": []},
           {"format": 1, "layers": {}}, {"format": 1, "layers": None}, {"format": 1, "layers": [{"kind": "bush"}]},
           {"format": 1, "layers": [{"id": "a", "kind": "bush", "x": 1}]},
           {"format": 1, "layers": [{"id": "a", "kind": "bush", 1: 2}]},
           {"format": 1, "layers": [{"id": f"l{i}", "kind": "bush"} for i in range(9)]},
           {"format": 1, "layers": [{"id": "a", "kind": "bush"}, {"id": "a", "kind": "rock"}]},
           {"format": 1, "layers": [{"id": "a", "kind": "bush"}, {"id": "a", "kind": "bush"}]},
           {"format": 1, "layers": [{"id": "a", "kind": "bush", "size": [1, None]}]},
           {"format": 1, "layers": [{"id": "a", "kind": "bush", "size": [[1], [2]]}]},
           {"format": 1, "layers": [{"id": "a", "kind": "bush", "density": 10 ** 400}]},
           {"format": 1, "layers": [{"id": "a", "kind": "bush", "size": [1, 10 ** 400]}]},
           {"format": 1, "layers": ["a"]})
    for d in bad:
        assert _words(lambda: F(d)), d
    for d in ({"format": 2, "layers": []}, {"format": 10 ** 400, "layers": []}):
        with pytest.raises(S.ScatterError, match="newer"):
            F(d)
    assert F({"layers": []}).layers == [] and F({"format": 1}).layers == []


def test_eight_layers_and_a_removed_one_drops_its_channel_only():
    t = T.Terrain.new(64, 64)
    t.channel("r_road")
    sc = S.Scatter()
    for i in range(S.MAX_LAYERS):
        sc.add(t, S.Layer(sc.new_id(), list(S.KINDS)[i % len(S.KINDS)]))
        t.channel_dab(sc.layers[-1].channel, 0.0, 0.0, 30.0, 1.0)
    assert _words(lambda: sc.add(t, S.Layer("x", "bush")))
    sc.update(t, t.take_dirty())
    t.take_dirty()
    assert sc.remove(t, "l3") is True
    assert "s_l3" not in t.channels and "r_road" in t.channels and len(t.channels) == 8
    assert set(t.take_dirty()) == set(t.tile_ids())
    assert sc.layer_points("l3")["x"].size == 0 and sc.new_id() == "l3"
    assert t.drop_channel("s_l3") is False
    sc.add(t, S.Layer("l3", "boulder"))
    assert sc.count("l3") == 0                       # the old painting went with the old layer
    s2 = S.Scatter.from_data(json.loads(json.dumps(sc.to_data())))
    assert [ly.id for ly in s2.layers] == [ly.id for ly in sc.layers]


def test_an_empty_terrain_and_a_layer_before_its_channel_give_nothing():
    t = T.Terrain.new(64, 64)
    sc = S.Scatter()
    assert sc.update(t) == set()
    ly = S.Layer("a", "boulder")
    assert len(S.points(t, ly)["x"]) == 0           # no channel yet: density 0, no error
    assert S.density_at(t, ly, np.array([0.0]), np.array([0.0]))[0] == 0
    sc.add(t, ly)
    assert sc.count("a") == 0 and sc.layer_points("a")["var"].dtype == np.int32


def test_full_paint_with_density_one_gives_a_candidate_per_cell():
    t = T.Terrain.new(128, 128)
    sc = S.Scatter()
    sc.add(t, S.Layer("a", "boulder"))
    sc.add(t, S.Layer("b", "boulder", density=0.0))
    for lid in "ab":
        t.channels["s_" + lid][:] = 1.0              # written directly (on the 1/255 grid), then touch
    t.set_slot(0, kind="gravel")                     # gravel: boulders 1.0
    t.touch()
    sc.update(t)
    x0, y0, x1, y1 = t.rect
    n = (x1 - x0) * (y1 - y0) / S.KINDS["boulder"].cell ** 2
    assert abs(sc.count("a") - n) < 0.02 * n
    assert sc.count("b") == 0


def test_variants_are_in_range_and_scales_in_the_layers_sizes():
    t = T.Terrain.new(64, 64)
    sc = S.Scatter()
    sc.add(t, S.Layer("a", "stones", size=(20.0, 20.0)))
    sc.add(t, S.Layer("b", "boulder", size=(1e-6, 2e-6)))
    for lid in "ab":
        t.channel_dab("s_" + lid, 0.0, 0.0, 60.0, 1.0)
    sc.update(t)
    for ly in sc.layers:
        p = sc.layer_points(ly.id)
        assert len(p["x"]) > 0 and _finite(p)
        lo, hi = ly.sizes
        assert (p["scale"] >= lo).all() and (p["scale"] <= hi).all()
        assert (p["var"] >= 0).all() and (p["var"] < S.KINDS[ly.kind].variants).all()
        assert (p["yaw"] >= 0).all() and (p["yaw"] < 2 * np.pi).all()


def test_a_shape_of_a_variant_that_does_not_exist_is_refused():
    """Was a fault, fixed in 0628a (small): ``plant_shapes.shape`` takes variant -1, 99 or 1.5 silently (the design names 0 … variants-1)."""
    for v in (-1, 99, 1.5):
        with pytest.raises(ValueError):
            P.shape("bush", v, "LIGHT")


def test_every_shape_is_whole_and_the_same_twice():
    for kid, kind in S.KINDS.items():
        for lod in P.LODS:
            a, b = P.shape(kid, 1, lod), P.shape(kid, 1, lod)
            V = a.verts()
            assert np.isfinite(V).all() and np.array_equal(V, b.verts()) and a.f == b.f
            assert min(min(f) for f in a.f) >= 0 and max(max(f) for f in a.f) < len(V)
            assert len(a.m) == len(a.f)
            if lod == "VIEW":
                assert a.tris <= P.VIEW_MAX
    with pytest.raises(ValueError):
        P.shape("tree", 0, "LIGHT")
    with pytest.raises(ValueError):
        P.shape("bush", 0, "view")


# ------------------------------------------------------------------------------------------------ speed


def test_a_whole_260_m_site_is_worked_out_quickly():
    t = T.Terrain.new(260, 260)
    t.hills()
    sc = S.Scatter()
    for lid, kind in (("a", "broadleaf"), ("b", "conifer"), ("c", "bush"), ("d", "boulder"), ("e", "stones")):
        sc.add(t, S.Layer(lid, kind))
        t.channel_dab("s_" + lid, 0.0, 0.0, 200.0, 1.0)
    t.take_dirty()
    t0 = steady.start()                                  # task 0745b: processor time, on the yardstick
    sc.update(t)
    took = steady.since(t0)
    assert sum(sc.count(ly.id) for ly in sc.layers) > 10_000
    assert took < 1.5, took
    t0 = steady.start()
    t.channel_dab("s_e", 10.0, 10.0, 3.0, 0.0, erase=True)
    sc.update(t, t.take_dirty())
    took = steady.since(t0)
    assert took < 0.2, took
