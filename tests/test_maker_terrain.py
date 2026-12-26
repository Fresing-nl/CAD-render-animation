"""Task 0627b P1: the terrain in the scene (blender/maker_terrain.py) – tiles written in place, no seams on tile
borders, the project kept small (save -> reopen the same terrain, a failed save leaves no empty tile), undo read back
from the tiles, the machine's pad following a moved model, the slots' material, Grow, and the walks that must leave the
tiles out (clash check, Structure, parts, the web 3D page, another background, a model update). Blender as a Python
module (it keeps no undo stack: the undo read-back is checked by writing the tiles back by hand, as undo does; the
worker's real-app test does a real Ctrl+Z).

    ~/venv/bin/python -m pytest -q tests/test_maker_terrain.py
"""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402

HERE = os.path.join(os.path.dirname(__file__), "data")
CRANE_A = os.path.join(HERE, "test_crane_a.step")
CRANE_B = os.path.join(HERE, "test_crane_b.step")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    MT().register()
    yield
    MT().unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def _scene():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    panel_cache.drop()
    return bpy.context.scene


def _model(sc, at=(0.0, 0.0, 0.0), size=(4.0, 2.0, 3.0), name="Machine"):
    """A model the way the app knows one: a root empty (``fr_root``) with a mesh part under it."""
    from fresing_render.blender import build, panel_cache
    root = bpy.data.objects.new(name, None)
    root[build.PROP_ROOT] = True
    root[build.PROP_NAME] = name
    root.location = at
    sc.collection.objects.link(root)
    me = bpy.data.meshes.new(name + " body")
    sx, sy, sz = size
    v = [(x, y, z) for z in (0.0, sz) for y in (-sy / 2, sy / 2) for x in (-sx / 2, sx / 2)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    part = bpy.data.objects.new(name + " body", me)
    part[build.PROP_KIND] = "part"
    part[build.PROP_NAME] = name + " body"
    part.parent = root
    sc.collection.objects.link(part)
    bpy.context.view_layer.update()
    panel_cache.drop()
    return root, part


def _tile_bytes(sc) -> dict:
    """{(tx, ty): bytes of positions + every fr_ attribute + custom_normal} – to compare tiles exactly."""
    out = {}
    for ob in MT().tiles(sc):
        me = ob.data
        n = len(me.vertices)
        parts = [ob.name.encode(), str(tuple(ob.location)).encode(), str(n).encode()]
        if n:
            for a in sorted(me.attributes, key=lambda a: a.name):
                if a.name.startswith("fr_") or a.name in ("position", "custom_normal"):
                    k = {"FLOAT": 1, "FLOAT_VECTOR": 3, "FLOAT_COLOR": 4}[a.data_type]
                    arr = np.empty(n * k, np.float32)
                    a.data.foreach_get({"FLOAT": "value", "FLOAT_VECTOR": "vector", "FLOAT_COLOR": "color"}
                                       [a.data_type], arr)
                    parts.append(a.name.encode() + arr.tobytes())
        out[tuple(ob[MT().TAG])] = b"|".join(parts)
    return out


def _attr(me, name, k=1):
    a = me.attributes[name]
    arr = np.empty(len(me.vertices) * k, np.float32)
    a.data.foreach_get("color" if a.data_type == "FLOAT_COLOR" else "vector" if k == 3 else "value", arr)
    return arr


def _site(sc, size=120.0):
    t = MT().make(sc, size, size, 0.5)
    t.hills(amp=4.0, scale=30.0, seed=7, keep_flat=10.0)
    t.paint_dab(1, 10.0, 12.0, 8.0)
    t.paint_dab(2, -20.0, -15.0, 12.0)
    t.paint_dab(5, 30.0, -25.0, 6.0, amount=0.6)
    MT().update(sc)
    return t


# ---------------------------------------------------------------------------------------------------- tiles

def test_make_tiles_in_their_own_collection_tagged_and_unselectable():
    sc = _scene()
    t = MT().make(sc, 100.0, 60.0, 0.5)
    coll = MT().collection(sc)
    assert coll is not None and coll.name in sc.collection.children
    assert coll.get(MT().COLL_TAG) == sc.name
    tl = MT().tiles(sc)
    assert len(tl) == len(t.tile_ids()) == 4 * 2
    for ob in tl:
        tx, ty = ob[MT().TAG]
        assert ob.name == MT().tile_name(tx, ty)
        assert ob.hide_select and MT().is_tile(ob)
        assert ob.get("fr_env") is None and ob.get("fr_kind") is None
        assert tuple(ob.location) == pytest.approx((tx * 32.0, ty * 32.0, 0.0))
        assert len(ob.data.vertices) == (T.TILE + 1) ** 2 and len(ob.data.polygons) == T.TILE ** 2
        assert ob.data.materials[0].name.startswith(MT().MAT)
        for name in ("custom_normal", "fr_tb", "fr_tw0", "fr_tw1", "fr_tp0", "fr_tp1"):
            assert name in ob.data.attributes
    assert MT().current(sc) is t
    assert MT().summary(sc) == "128 × 64 m · 0.5 m"
    assert MT().pad_settings(sc) == {}             # no model: no pad
    # Make again replaces it (one collection, one terrain)
    MT().make(sc, 40.0, 40.0, 1.0)
    assert sum(1 for c in sc.collection.children if c.get(MT().COLL_TAG) is not None) == 1
    assert len(MT().tiles(sc)) == 4 and MT().current(sc).step == 1.0
    assert not [c for c in bpy.data.collections if c.get(MT().COLL_TAG) is not None and c.users == 0]


def test_a_dab_writes_its_tiles_in_place():
    sc = _scene()
    t = MT().make(sc, 100.0, 100.0, 0.5)
    obs = {tuple(ob[MT().TAG]): (ob.as_pointer(), ob.data.as_pointer()) for ob in MT().tiles(sc)}
    before = _tile_bytes(sc)
    n_obj, n_me = len(bpy.data.objects), len(bpy.data.meshes)
    seen = []
    MT().AFTER_UPDATE.append(lambda scene, ids: seen.append(list(ids)))
    try:
        assert t.dab("raise", 1.0, 1.0, 6.0, 0.8)           # on the corner of four tiles
        assert MT().update(sc) == len(seen[0]) >= 4
        assert MT().update(sc) == 0                          # nothing dirty any more
    finally:
        MT().AFTER_UPDATE.pop()
    after = _tile_bytes(sc)
    assert {tuple(ob[MT().TAG]): (ob.as_pointer(), ob.data.as_pointer()) for ob in MT().tiles(sc)} == obs
    assert (len(bpy.data.objects), len(bpy.data.meshes)) == (n_obj, n_me)
    changed = {k for k in before if before[k] != after[k]}
    assert changed == set(map(tuple, seen[0]))
    assert {(0, 0), (-1, 0), (0, -1), (-1, -1)} <= changed
    # the drawn heights are the core's
    ob = next(o for o in MT().tiles(sc) if tuple(o[MT().TAG]) == (0, 0))
    z = _attr(ob.data, "position", 3).reshape(-1, 3)[:, 2]
    assert np.array_equal(z, t.tile_arrays(0, 0)["co"][:, 2])
    assert z.max() > 0.5


def test_neighbour_tiles_have_the_same_border_bit_for_bit():
    sc = _scene()
    _site(sc, 70.0)
    tl = {tuple(ob[MT().TAG]): ob for ob in MT().tiles(sc)}
    n = T.TILE + 1
    pairs = 0
    for (tx, ty), ob in tl.items():
        right = tl.get((tx + 1, ty))
        up = tl.get((tx, ty + 1))
        a_n = _attr(ob.data, "custom_normal", 3).reshape(n, n, 3)
        a_z = _attr(ob.data, "position", 3).reshape(n, n, 3)[..., 2]
        a_w = _attr(ob.data, "fr_tw0", 4).reshape(n, n, 4)
        if right is not None:
            b_n = _attr(right.data, "custom_normal", 3).reshape(n, n, 3)
            b_z = _attr(right.data, "position", 3).reshape(n, n, 3)[..., 2]
            b_w = _attr(right.data, "fr_tw0", 4).reshape(n, n, 4)
            assert np.array_equal(a_n[:, -1], b_n[:, 0])
            assert np.array_equal(a_z[:, -1], b_z[:, 0])
            assert np.array_equal(a_w[:, -1], b_w[:, 0])
            pairs += 1
        if up is not None:
            b_n = _attr(up.data, "custom_normal", 3).reshape(n, n, 3)
            assert np.array_equal(a_n[-1], b_n[0])
            pairs += 1
    assert pairs >= 4
    # and the border really is not flat (the hills reach it), so the check means something
    assert float(np.ptp(MT().current(sc).h)) > 1.0


def test_grow_adds_tiles_and_keeps_the_old_ones():
    sc = _scene()
    t = _site(sc, 60.0)
    old = {tuple(ob[MT().TAG]): ob.as_pointer() for ob in MT().tiles(sc)}
    h = t.height(np.array([5.0]), np.array([5.0]))
    assert MT().grow(sc, 10.0) == 4 * 4 - 2 * 2           # one ring of tiles round 2 x 2
    t2 = MT().current(sc)
    assert t2.tiles == (-2, -2, 2, 2)
    now = {tuple(ob[MT().TAG]): ob.as_pointer() for ob in MT().tiles(sc)}
    assert {k: now[k] for k in old} == old
    assert len(now) == 16 and all(MT()._full(ob) for ob in MT().tiles(sc))
    assert t2.height(np.array([5.0]), np.array([5.0])) == pytest.approx(h)
    assert MT().grow(sc, 0.0) == 0


def test_remove_takes_tiles_meshes_and_collection():
    sc = _scene()
    MT().make(sc, 60.0, 60.0, 1.0)
    assert MT().remove(sc)
    assert MT().collection(sc) is None and MT().current(sc) is None and MT().tiles(sc) == []
    assert not [m for m in bpy.data.meshes if m.name.startswith(MT().PREFIX)]
    assert not [o for o in bpy.data.objects if MT().is_tile(o)]
    assert bpy.data.materials.get(MT().MAT) is None
    assert not MT().remove(sc)
    assert MT().summary(sc) == "" and MT().update(sc) == 0


# ---------------------------------------------------------------------------------------------------- the pad

def test_the_pad_lies_under_the_model_and_follows_it_by_fit_pad():
    sc = _scene()
    root, _part = _model(sc, at=(10.0, -4.0, 0.0), size=(6.0, 3.0, 2.0))
    t = MT().make(sc, 100.0, 100.0, 0.5)
    pad = MT().pad_settings(sc)
    assert pad["rect"] == pytest.approx((7.0, -5.5, 13.0, -2.5), abs=1e-5)
    assert pad["margin"] == 2.0 and pad["slope"] == 6.0
    # centred on the model
    x0, y0, x1, y1 = t.rect
    assert abs((x0 + x1) / 2 - 10.0) <= 32.0 and abs((y0 + y1) / 2 + 4.0) <= 32.0
    t.hills(amp=5.0, scale=20.0, seed=2, keep_flat=0.0)       # hills everywhere: the pad still wins
    MT().update(sc)
    xs, ys = np.meshgrid(np.linspace(6.0, 14.0, 9), np.linspace(-6.0, -2.0, 5))
    assert np.abs(t.height(xs, ys)).max() < 1e-6            # the machine stands level at z = 0
    assert not MT().pad_off(sc)
    # the model moves (Place the machine moves roots only): the tab says so; Fit the pad puts it under again
    root.location = (25.0, 3.0, 0.0)
    bpy.context.view_layer.update()
    assert MT().pad_off(sc)
    assert MT().fit_pad(sc)
    assert MT().pad_settings(sc)["rect"] == pytest.approx((22.0, 1.5, 28.0, 4.5), abs=1e-5)
    assert not MT().pad_off(sc)
    xs, ys = np.meshgrid(np.linspace(21.0, 29.0, 9), np.linspace(1.0, 5.0, 5))
    assert np.abs(MT().current(sc).height(xs, ys)).max() < 1e-6
    # the old place shows the user's hills again
    assert np.abs(MT().current(sc).height(np.array([10.0]), np.array([-4.0]))).max() > 0.01
    # a turned model: the pad covers its turned box
    root.rotation_euler = (0.0, 0.0, 0.5)
    bpy.context.view_layer.update()
    assert MT().pad_off(sc)
    assert MT().fit_pad(sc) and not MT().pad_off(sc)
    # a second model: not measured yet -> off
    _model(sc, at=(-20.0, -20.0, 0.0), name="Second")
    assert MT().pad_off(sc)
    assert MT().fit_pad(sc) and not MT().pad_off(sc)
    assert MT().pad_settings(sc)["rect"][0] == pytest.approx(-22.0, abs=1e-4)


def test_set_pad_all_or_nothing_and_writes_its_tiles():
    sc = _scene()
    _model(sc)
    MT().make(sc, 60.0, 60.0, 0.5)
    MT().hills(sc, amp=4.0, scale=20.0, seed=1, keep_flat=0.0)
    before = _tile_bytes(sc)
    assert MT().set_pad(sc, margin=4.0, slope=3.0)
    assert MT().pad_settings(sc)["margin"] == 4.0 and MT().pad_settings(sc)["slope"] == 3.0
    assert _tile_bytes(sc) != before                    # the pad's new shape is written into its tiles
    assert float(np.abs(MT().current(sc).height(np.array([5.5]), np.array([0.0]))).max()) < 1e-6   # 2 + 3.5 m out
    with pytest.raises(T.TerrainError):
        MT().set_pad(sc, margin=-1.0, slope=1.0)
    assert MT().pad_settings(sc)["margin"] == 4.0 and MT().pad_settings(sc)["slope"] == 3.0
    # the props read and write through these (FRMakerOutdoor's get / set)
    od = sc.fresing.maker.outdoor
    assert od.pad_margin == 4.0
    od.pad_slope = 9.0
    assert MT().pad_settings(sc)["slope"] == 9.0
    # without a pad / a terrain nothing happens
    sc2 = _scene()
    assert not MT().set_pad(sc2, margin=1.0) and not MT().fit_pad(sc2) and not MT().pad_off(sc2)
    MT().make(sc2, 40.0, 40.0, 1.0)
    assert not MT().set_pad(sc2, margin=1.0) and not MT().fit_pad(sc2) and not MT().pad_off(sc2)


# ---------------------------------------------------------------------------------------------------- slots

def test_set_kind_and_set_look_change_the_material():
    from fresing_render.blender import ground_looks as BG
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    mat = MT().tiles(sc)[0].data.materials[0]
    assert BG.slot_groups(mat)[3] == "ground:asphalt"
    assert MT().slot_kind(sc, 3) == "asphalt"
    seen = []
    MT().AFTER_UPDATE.append(lambda scene, ids: seen.append(len(ids)))
    try:
        assert MT().set_kind(sc, 3, "snow")
    finally:
        MT().AFTER_UPDATE.pop()
    assert seen == [len(MT().tiles(sc))]                   # the Map view redraws (its colours follow the kind)
    assert MT().slot_kind(sc, 3) == "snow"
    assert MT().tiles(sc)[0].data.materials[0] == mat      # the same material, made again in place
    assert BG.slot_groups(mat)[3] == "ground:snow"
    assert MT().set_look(sc, 2, "ground:rock")
    assert BG.slot_groups(mat)[2] == "ground:rock" and MT().slot_kind(sc, 2) == "sand"
    assert MT().slot_colour(sc, 2) == pytest.approx(BG.G.swatch("ground:rock"))
    # the props' get / set
    od = sc.fresing.maker.outdoor
    od.slot = 6
    assert od.slot_kind == "mud"
    od.slot_kind = "gravel"
    assert MT().slot_kind(sc, 6) == "gravel" and BG.slot_groups(mat)[6] == "ground:gravel"
    # kept in the settings (undo and save bring it back)
    MT().forget()
    assert MT().slot_kind(sc, 6) == "gravel" and MT().current(sc).slots[2].look == "ground:rock"
    # no terrain: the default slots
    sc2 = _scene()
    assert MT().slot_kind(sc2, 4) == "concrete" and not MT().set_kind(sc2, 4, "mud")


def test_the_weather_wraps_the_terrain_and_stays_after_a_new_kind():
    """Task 0627b (the worker): rain and snow show on the terrain – its material joins "FR weather", porous like soil,
    and keeps it when a new ground kind makes the tree again."""
    from fresing_render.blender import weather_look as WL
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    mat = MT().tiles(sc)[0].data.materials[0]
    assert mat.get(WL.TERRAIN_MAT) and WL.porous(mat) > 0.5
    assert not WL.is_wrapped(mat)                           # the weather is off: the tree as made
    sc[WL.WET] = 0.6
    WL.apply(sc, True)
    assert mat in WL.target_materials(sc) and WL.is_wrapped(mat)
    assert MT().set_kind(sc, 3, "snow")
    assert WL.is_wrapped(mat)                               # made again in place, wrapped again
    WL.apply(sc, False)
    assert not WL.is_wrapped(mat)


def test_hills_keep_the_machine_flat():
    sc = _scene()
    _model(sc, at=(5.0, 5.0, 0.0))
    MT().make(sc, 120.0, 120.0, 0.5)
    assert MT().hills(sc, amp=6.0, scale=30.0, seed=4, keep_flat=15.0) > 0
    t = MT().current(sc)
    assert float(np.abs(t.h).max()) > 1.0
    assert float(np.abs(t.height(np.array([5.0, 12.0]), np.array([5.0, 5.0]))).max()) < 1e-6


def test_set_up_test_twice_gives_the_same_check():
    sc = _scene()
    _model(sc, at=(2.0, 1.0, 0.0))
    MT().set_up_test(sc)
    a = MT().check_test(sc)
    MT().set_up_test(sc)
    b = MT().check_test(sc)
    assert a == b
    assert a[0] == MT().current(sc).points == 257 * 257
    assert a[1] == 0                                       # the machine's middle on its pad
    assert a[3] != 0                                       # the raise stroke
    assert all(s > 0 for s in a[4:7])                      # grass, gravel, sand painted
    assert sum(a[4:]) == pytest.approx(a[0], abs=0.1)
    assert len(MT().tiles(sc)) == 16 and len([c for c in bpy.data.collections
                                               if c.get(MT().COLL_TAG) is not None]) == 1


# ---------------------------------------------------------------------------------------------------- saving

def _file_terrain(t):
    return t.base.copy(), t.paint.copy(), t.to_data()[0]


def test_save_reopen_gives_the_same_terrain_and_a_small_file(tmp_path):
    sc = _scene()
    _model(sc)
    t = _site(sc, 120.0)
    t.channel("trees")
    t.channel_dab("trees", 20.0, 20.0, 8.0, 0.7)
    MT().update(sc)
    base, paint, meta = _file_terrain(t)
    trees = t.channels["trees"].copy()
    path = str(tmp_path / "terrain.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    small = os.path.getsize(path)
    # the scene in memory is as it was (full tiles, no store)
    assert all(MT()._full(ob) for ob in MT().tiles(sc))
    assert MT().STORE not in MT().collection(sc)
    # the same project without the handlers: the tiles' meshes go into the file
    MT().unregister()
    try:
        big_path = str(tmp_path / "terrain_meshes.blend")
        bpy.ops.wm.save_as_mainfile(filepath=big_path, copy=True)
        big = os.path.getsize(big_path)
    finally:
        MT().register()
    assert small < big / 3, (small, big)
    # the file holds the tiles empty (and the store)
    import shutil
    look = str(tmp_path / "look.blend")
    shutil.copy(path, look)
    with bpy.data.libraries.load(look, link=True) as (src, dst):
        dst.meshes = [m for m in src.meshes if m.startswith(MT().PREFIX)]
    counts = [len(m.vertices) for m in dst.meshes]
    assert counts and set(counts) == {0}
    for lib in list(bpy.data.libraries):
        bpy.data.libraries.remove(lib)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    t2 = MT().current(sc)
    assert t2 is not None and t2 is not t
    assert np.array_equal(t2.base, base)                  # heights bit for bit
    assert np.abs(t2.paint - paint).max() <= 1.0 / 255 + 1e-7
    assert np.abs(t2.channels["trees"] - trees).max() <= 1.0 / 255 + 1e-7
    assert t2.to_data()[0] == meta
    assert all(MT()._full(ob) for ob in MT().tiles(sc))
    assert MT().STORE not in MT().collection(sc)
    # the tiles drawn from it are the core's
    ob = MT().tiles(sc)[5]
    arr = t2.tile_arrays(*tuple(ob[MT().TAG]))
    assert np.array_equal(_attr(ob.data, "position", 3).reshape(-1, 3), arr["co"])
    assert np.array_equal(_attr(ob.data, "custom_normal", 3).reshape(-1, 3), arr["normal"])


def test_save_pre_and_post_leave_the_scene_as_it_was():
    sc = _scene()
    _site(sc, 70.0)
    before = _tile_bytes(sc)
    keys = set(MT().collection(sc).keys())
    MT().save_pre()
    coll = MT().collection(sc)
    assert isinstance(coll.get(MT().STORE), str) and coll[MT().STORE].startswith(T.STORE_MARK)
    assert all(len(ob.data.vertices) == 0 for ob in MT().tiles(sc))
    assert all(len(ob.data.materials) == MT().MATS for ob in MT().tiles(sc))
    MT().save_post()
    assert _tile_bytes(sc) == before
    assert set(MT().collection(sc).keys()) == keys
    assert not MT()._EMPTIED


def test_a_failed_save_leaves_no_empty_tile():
    sc = _scene()
    _site(sc, 70.0)
    before = _tile_bytes(sc)
    MT().save_pre()                                         # the save fails: no save_post
    assert all(len(ob.data.vertices) == 0 for ob in MT().tiles(sc))
    assert MT().refill_empty() is None                      # the safety timer (one shot)
    assert _tile_bytes(sc) == before
    assert MT().STORE not in MT().collection(sc)
    # also when the kept terrain was dropped meanwhile (an undo before the timer ran): read from the store
    base = MT().current(sc).base.copy()
    MT().save_pre()
    MT().forget()
    MT().refill_empty()
    assert all(MT()._full(ob) for ob in MT().tiles(sc))
    assert np.array_equal(MT().current(sc).base, base)        # (the paint within 1/255: it came from the store)


def test_a_newer_project_is_never_written(monkeypatch):
    from fresing_render.blender import compat
    sc = _scene()
    _site(sc, 40.0)
    before = _tile_bytes(sc)
    monkeypatch.setattr(compat, "blocked", lambda scene=None: "made by a newer app")
    MT().save_pre()
    assert MT().STORE not in MT().collection(sc)
    assert _tile_bytes(sc) == before


def test_load_of_a_file_with_full_tiles_reads_the_tiles(tmp_path):
    """Blender's own autosave writes memory as it is (no save_pre): the tiles are full, the store absent – the work is
    read from the tiles (newer than any store)."""
    sc = _scene()
    t = _site(sc, 70.0)
    base = t.base.copy()
    MT().unregister()
    try:
        path = str(tmp_path / "auto.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
    finally:
        MT().register()
    bpy.ops.wm.open_mainfile(filepath=path)
    t2 = MT().current(bpy.context.scene)
    assert np.array_equal(t2.base, base)


def test_undo_reads_the_work_back_from_the_tiles():
    """What undo does, by hand: the tiles' meshes and the collection's settings go back to an earlier step, then
    ``undo_post`` runs; the next ``current`` reads the terrain from them."""
    sc = _scene()
    t = _site(sc, 70.0)
    base0, paint0 = t.base.copy(), t.paint.copy()
    saved = {}
    for ob in MT().tiles(sc):
        me = ob.data
        saved[ob.name] = {a.name: _attr(me, a.name, {"FLOAT": 1, "FLOAT_VECTOR": 3, "FLOAT_COLOR": 4}[a.data_type])
                          for a in me.attributes if a.name.startswith("fr_") or a.name in ("position",
                                                                                         "custom_normal")}
    meta0 = MT().collection(sc)[MT().META]
    # a stroke and a slot change after the "undo step"
    t.dab("raise", 0.0, 0.0, 10.0, 2.0)
    t.paint_dab(3, 5.0, 5.0, 6.0)
    MT().update(sc)
    MT().set_kind(sc, 4, "mud")
    assert not np.array_equal(MT().current(sc).base, base0)
    # Ctrl+Z: Blender puts the meshes and the collection's property back
    for ob in MT().tiles(sc):
        for name, arr in saved[ob.name].items():
            a = ob.data.attributes[name]
            a.data.foreach_set("color" if a.data_type == "FLOAT_COLOR" else
                               "vector" if a.data_type == "FLOAT_VECTOR" else "value", arr)
    MT().collection(sc)[MT().META] = meta0
    MT().undo_post()
    t2 = MT().current(sc)
    assert t2 is not t
    assert np.array_equal(t2.base, base0)
    assert np.abs(t2.paint - paint0).max() < 1e-6
    assert MT().slot_kind(sc, 4) == "concrete"
    assert t2.take_dirty() == []
    # redo runs the same
    MT().redo_post()
    assert MT().current(sc) is not t2


# ------------------------------------------------------------------------------------------ left out of the walks

def test_the_walks_leave_the_tiles_out():
    from fresing_render.blender import build, clash, logic, panel_cache, web3d
    sc = _scene()
    _root, part = _model(sc)
    MT().make(sc, 60.0, 60.0, 1.0)
    panel_cache.drop()
    tiles = {ob.name for ob in MT().tiles(sc)}
    assert tiles
    assert {ob.name for ob in build.iter_parts(sc)} == {part.name}
    assert not tiles & {ob.name for ob in clash.objects(sc)}
    tree = logic.Tree(sc)
    assert not tiles & {o.name for kids in tree.kids.values() for o in kids}
    assert not tiles & set(tree.kids)
    assert [r.name for r in build.model_roots(sc)] == [_root.name]
    assert panel_cache.part_count(sc) == 1
    parts, marks = web3d.objects(sc)
    assert not tiles & {o.name for o in parts + marks}
    assert not tiles & {o.name for o in web3d.appearing(sc, parts)}
    mn, mx = build.world_bounds(list(build.iter_parts(sc)))
    assert float(mx[0] - mn[0]) == pytest.approx(4.0)       # the model's size is the model's, not the ground's


def test_another_background_never_removes_the_terrain():
    from fresing_render.blender import surroundings
    sc = _scene()
    _model(sc)
    MT().make(sc, 60.0, 60.0, 1.0)
    n = len(MT().tiles(sc))
    surroundings.clear(sc)
    assert len(MT().tiles(sc)) == n and MT().current(sc) is not None


def test_a_model_update_keeps_the_terrain(tmp_path):
    from fresing_render.blender import build
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    addon_utils.enable("cycles", default_set=True)
    MT().forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    from fresing_render.blender import panel_cache
    panel_cache.drop()
    t = MT().make(sc, 60.0, 60.0, 0.5)
    t.paint_dab(2, 15.0, 15.0, 5.0)
    MT().update(sc)
    before = _tile_bytes(sc)
    root = build.model_roots(sc)[0]
    res = bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name)
    assert res == {"FINISHED"}
    assert _tile_bytes(sc) == before
    assert MT().current(sc) is not None
    tiles = {ob.name for ob in MT().tiles(sc)}
    assert not tiles & {ob.name for ob in build.iter_parts(sc)}


def test_problem_says_why_a_store_cannot_be_read():
    sc = _scene()
    assert MT().problem(sc) == ""
    MT().make(sc, 40.0, 40.0, 0.5)
    assert MT().problem(sc) == ""
    coll = MT().collection(sc)
    for ob in MT().tiles(sc):
        ob.data.clear_geometry()
    coll[MT().STORE] = "FRT9:" + "x" * 50
    MT().forget()
    assert MT().current(sc) is None
    said = MT().problem(sc)
    assert said.startswith("The terrain in this project could not be read") and "newer" in said
    # a new terrain clears it
    MT().make(sc, 40.0, 40.0, 0.5)
    assert MT().problem(sc) == "" and MT().current(sc) is not None


def test_the_levels_agree_on_every_tile_border_and_a_neighbour_follows():
    """Task 0800: a dab beside a tile's border reaches over it: both tiles have the same numbers on the shared line."""
    sc = _scene()
    t = MT().make(sc, 64.0, 32.0, 0.5)
    ts = {tuple(ob[MT().TAG]): ob for ob in MT().tiles(sc)}
    n = T.TILE + 1

    def lv(ob):
        out = []
        for name in MT().LEVELS:
            a = np.zeros(n * n * 4, np.float32)
            ob.data.attributes[name].data.foreach_get("color", a)
            out.append(a.reshape(n, n, 4))
        return np.concatenate(out, axis=2)
    before = {k: lv(ob) for k, ob in ts.items()}
    x0 = min(ob.location.x for ob in ts.values()) + T.TILE * 0.5           # the first border along x
    for y in range(-12, 13, 3):                                            # (the border wanders: here and there it does)
        t.paint_dab(2, x0 - 2.4, y, 2.0, amount=1.0)
    MT().update(sc)
    after = {k: lv(ob) for k, ob in ts.items()}
    changed = {k for k in ts if not np.array_equal(before[k], after[k])}
    assert {k[0] for k in changed} == {-1, 0}                              # the neighbour's levels followed
    for (i, j), a in after.items():
        if (i + 1, j) in after:
            assert np.array_equal(a[:, -1], after[(i + 1, j)][:, 0])
        if (i, j + 1) in after:
            assert np.array_equal(a[-1, :], after[(i, j + 1)][0, :])


def test_the_solid_view_cuts_only_the_border_and_never_the_render():
    """Task 0800: the view's finer border is a modifier the render leaves out."""
    from fresing_render.blender import ground_view as GV
    sc = _scene()
    t = MT().make(sc, 32.0, 32.0, 0.5)
    t.paint_dab(2, 0.0, 0.0, 4.0, amount=1.0)
    MT().update(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    cut = 0
    for ob in MT().tiles(sc):
        m = ob.modifiers[GV.MOD]
        assert m.show_viewport and not m.show_render and ob.modifiers[0] == m
        idx = np.zeros(len(ob.data.polygons), np.int32)
        ob.data.polygons.foreach_get("material_index", idx)
        mixed = int((idx < T.SLOTS).sum())
        assert len(ob.evaluated_get(dg).data.polygons) == len(idx) + mixed * (4 ** GV.CUTS - 1)
        cut += mixed
    assert 0 < cut < 0.35 * 64 * 64
