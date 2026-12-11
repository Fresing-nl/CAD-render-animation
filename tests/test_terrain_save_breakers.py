"""Task 0627b, the independent tester: tries to break the terrain's save / undo / reopen paths
(``blender/maker_terrain.py``: the store on the collection, ``save_pre`` / ``save_post`` / the safety timer,
``load_post``, ``undo_post`` / ``redo_post`` and the kept core per scene). Written from the brief and TERRAIN-API §6 by
someone who did not write the code. Tests marked ``xfail(strict=True)`` are faults found: they pass once fixed.

Blender as a Python module; the real undo / redo runs in a real Blender in the background
(``tests/terrain_undo_child.py``), skipped where there is none.

    ~/venv/bin/python -m pytest -q tests/test_terrain_save_breakers.py
"""

from __future__ import annotations

import os
import re
import subprocess

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))
PAINT_TOL = 1.0 / 255 + 1e-6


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


def OPS():
    from fresing_render.blender import ops_maker_terrain
    return ops_maker_terrain


def _scene():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    panel_cache.drop()
    return bpy.context.scene


def _model(sc, at=(0.0, 0.0, 0.0), size=(4.0, 2.0, 3.0), name="Machine"):
    """A model the way the app knows one: a root empty with a mesh part under it."""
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


def _stroke(sc, pts, brush="RAISE", **kw):
    kw.setdefault("strength", 1.0)
    kw.setdefault("radius", 4.0)
    return OPS().brush_stroke(sc, pts, brush=brush, **kw)


def _snap(sc):
    """What must come back after a save: base, paint, channels, settings, pad."""
    t = MT().current(sc)
    return {"base": t.base.copy(), "paint": t.paint.copy(),
            "chan": {k: v.copy() for k, v in t.channels.items()},
            "meta": t.to_data()[0], "pad": MT().pad_settings(sc)}


def _same(sc, want, exact_paint=False):
    got = _snap(sc)
    assert np.array_equal(got["base"], want["base"]), np.abs(got["base"] - want["base"]).max()
    d = np.abs(got["paint"] - want["paint"]).max()
    assert d == 0 if exact_paint else d <= PAINT_TOL, d
    assert set(got["chan"]) == set(want["chan"])
    for k in want["chan"]:
        assert np.abs(got["chan"][k] - want["chan"][k]).max() <= PAINT_TOL
    assert got["meta"] == want["meta"]
    assert got["pad"] == want["pad"]
    assert all(MT()._full(ob) for ob in MT().tiles(sc))
    assert MT().STORE not in MT().collection(sc)


def _reopen(path):
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    return bpy.context.scene


def _work(sc):
    """A terrain with every kind of change the Outdoor tab can make."""
    _model(sc)
    MT().make(sc, 60.0, 60.0, 0.5)
    MT().hills(sc, amp=3.0, scale=20.0, seed=4, keep_flat=6.0)
    _stroke(sc, [(10.0, 10.0), (16.0, 12.0)], brush="RAISE")
    _stroke(sc, [(-12.0, -8.0), (-6.0, -8.0)], brush="PAINT", target=2)
    _stroke(sc, [(-14.0, 6.0), (-10.0, 10.0)], brush="PAINT", target=5, strength=0.4)
    MT().grow(sc, 10.0)
    _stroke(sc, [(38.0, 0.0), (40.0, 4.0)], brush="LOWER")     # on a grown tile
    MT().set_kind(sc, 4, "mud")
    MT().set_look(sc, 3, MT().current(sc).slots[5].look)
    t = MT().current(sc)
    t.channel("trees")
    t.channel_dab("trees", 5.0, -5.0, 6.0, 0.6)
    MT().update(sc)
    MT().set_pad(sc, margin=3.5, slope=4.0)
    return t


# ---------------------------------------------------------------------------------------------------- save / reopen

def test_save_reopen_after_every_kind_of_change(tmp_path):
    sc = _scene()
    _work(sc)
    sc.fresing.maker.outdoor.slot = 4
    want = _snap(sc)
    sc = _reopen(str(tmp_path / "all.blend"))
    _same(sc, want)
    o = sc.fresing.maker.outdoor
    assert abs(o.pad_margin - 3.5) < 1e-6 and abs(o.pad_slope - 4.0) < 1e-6
    assert o.slot == 4 and o.slot_kind == "mud"


def test_the_property_page_writes_survive_a_save(tmp_path):
    """The page's own fields (get / set into the core): pad margin and the slot's kind set through the properties."""
    sc = _scene()
    _model(sc)
    MT().make(sc, 40.0, 40.0, 0.5)
    o = sc.fresing.maker.outdoor
    o.pad_margin = 4.25
    o.slot = 6
    o.slot_kind = "snow"
    want = _snap(sc)
    sc = _reopen(str(tmp_path / "props.blend"))
    o = sc.fresing.maker.outdoor
    assert abs(o.pad_margin - 4.25) < 1e-6
    assert o.slot == 6 and o.slot_kind == "snow"
    _same(sc, want)


def test_fit_pad_after_a_move_survives_a_save(tmp_path):
    sc = _scene()
    root, _part = _model(sc)
    MT().make(sc, 60.0, 60.0, 0.5)
    root.location = (7.0, -3.0, 0.0)
    bpy.context.view_layer.update()
    assert MT().pad_off(sc)
    assert MT().fit_pad(sc)
    want = _snap(sc)
    sc = _reopen(str(tmp_path / "fit.blend"))
    _same(sc, want)
    assert not MT().pad_off(sc)


def test_save_twice_then_reopen_twice_does_not_drift(tmp_path):
    """The paint is stored as bytes: storing what was read back must give the same bytes (no drift per save)."""
    sc = _scene()
    _work(sc)
    want = _snap(sc)
    p = str(tmp_path / "twice.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.save_as_mainfile(filepath=p)
    _same(sc, want, exact_paint=True)                     # memory untouched by two saves
    sc = _reopen(p)
    first = _snap(sc)
    _same(sc, want)
    for _ in range(3):
        sc = _reopen(p)
    _same(sc, first, exact_paint=True)


def test_store_round_trip_is_idempotent_in_the_core():
    t = T.Terrain.new(40.0, 40.0, 0.5)
    rng = np.random.default_rng(1)
    for _ in range(40):
        t.paint_dab(int(rng.integers(0, T.SLOTS)), float(rng.uniform(-18, 18)), float(rng.uniform(-18, 18)),
                    float(rng.uniform(1, 8)), amount=float(rng.uniform(0.05, 1.0)))
    t1 = T.from_store(T.store_text(t))
    t2 = T.from_store(T.store_text(t1))
    assert np.array_equal(t1.paint, t2.paint)
    assert np.abs(t1.paint - t.paint).max() <= PAINT_TOL
    assert np.allclose(t1.paint.sum(0), 1.0, atol=1e-5)


def test_copy_save_leaves_the_open_project_whole_and_the_copy_light(tmp_path):
    sc = _scene()
    _work(sc)
    want = _snap(sc)
    p = str(tmp_path / "copy.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p, copy=True)
    _same(sc, want, exact_paint=True)
    assert not MT()._EMPTIED
    assert bpy.data.filepath != p
    MT().unregister()
    try:
        heavy = str(tmp_path / "heavy.blend")
        bpy.ops.wm.save_as_mainfile(filepath=heavy, copy=True)
    finally:
        MT().register()
    assert os.path.getsize(p) < os.path.getsize(heavy) / 2
    bpy.ops.wm.open_mainfile(filepath=p)
    _same(bpy.context.scene, want)


def test_save_with_the_kept_core_dropped(tmp_path):
    """An undo (or anything) dropped the kept terrain just before a save: the save reads it from the tiles."""
    sc = _scene()
    _work(sc)
    want = _snap(sc)
    MT().forget()
    sc = _reopen(str(tmp_path / "dropped.blend"))
    _same(sc, want)


def test_two_scenes_each_own_terrain_and_one_without(tmp_path):
    sc = _scene()
    sc.name = "A"
    MT().make(sc, 40.0, 40.0, 0.5)
    _stroke(sc, [(0.0, 0.0), (5.0, 0.0)])
    a = _snap(sc)
    sb = bpy.data.scenes.new("B")
    MT().make(sb, 30.0, 50.0, 1.0)
    _stroke(sb, [(0.0, 5.0), (0.0, 9.0)], brush="LOWER")
    _stroke(sb, [(2.0, 2.0), (6.0, 2.0)], brush="PAINT", target=3)
    b = _snap(sb)
    bpy.data.scenes.new("C")
    p = str(tmp_path / "three.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    _same(bpy.data.scenes["A"], a, exact_paint=True)
    _same(bpy.data.scenes["B"], b, exact_paint=True)
    bpy.ops.wm.open_mainfile(filepath=p)
    _same(bpy.data.scenes["A"], a)
    _same(bpy.data.scenes["B"], b)
    assert MT().collection(bpy.data.scenes["C"]) is None and MT().current(bpy.data.scenes["C"]) is None
    assert MT().collection(bpy.data.scenes["A"]) != MT().collection(bpy.data.scenes["B"])


def test_remove_then_save_leaves_nothing_behind(tmp_path):
    sc = _scene()
    _work(sc)
    p = str(tmp_path / "removed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    assert MT().remove(sc)
    sc = _reopen(p)
    assert MT().collection(sc) is None and MT().current(sc) is None
    assert not [m for m in bpy.data.meshes if m.name.startswith(MT().PREFIX)]
    assert not [o for o in bpy.data.objects if o.get(MT().TAG) is not None]
    assert not [c for c in bpy.data.collections if c.get(MT().STORE) is not None or c.get(MT().COLL_TAG)]
    assert MT().MAT not in bpy.data.materials


def test_remove_then_reopen_the_older_file_brings_it_back(tmp_path):
    sc = _scene()
    _work(sc)
    want = _snap(sc)
    p = str(tmp_path / "older.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    MT().remove(sc)
    MT().make(sc, 20.0, 20.0, 1.0)                        # another terrain in memory, never saved
    bpy.ops.wm.open_mainfile(filepath=p)
    _same(bpy.context.scene, want)


def test_a_failed_save_then_a_stroke_then_the_timer(tmp_path):
    sc = _scene()
    _work(sc)
    MT().save_pre()                                       # the save failed: no save_post
    _stroke(sc, [(0.0, -20.0), (6.0, -20.0)])             # the user paints on before the timer runs
    want = _snap(sc)
    MT().refill_empty()
    _same(sc, want, exact_paint=True)
    assert not MT()._EMPTIED
    sc = _reopen(str(tmp_path / "after_failed.blend"))
    _same(sc, want)


def test_save_pre_twice_without_save_post(tmp_path):
    """A second save while the first one's tiles are still empty (a backup right after a failed save)."""
    sc = _scene()
    _work(sc)
    want = _snap(sc)
    MT().save_pre()
    MT().forget()
    p = str(tmp_path / "second.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    _same(sc, want)
    bpy.ops.wm.open_mainfile(filepath=p)
    _same(bpy.context.scene, want)


def test_a_file_with_full_tiles_and_no_store_is_read_from_its_tiles(tmp_path):
    """Blender's autosave: memory as it is, no save_pre. Paint exact (from the tiles, not from bytes)."""
    sc = _scene()
    _work(sc)
    want = _snap(sc)
    MT().unregister()
    try:
        p = str(tmp_path / "autosave.blend")
        bpy.ops.wm.save_as_mainfile(filepath=p)
    finally:
        MT().register()
    bpy.ops.wm.open_mainfile(filepath=p)
    _same(bpy.context.scene, want, exact_paint=True)


def test_scene_renamed_between_save_and_reopen(tmp_path):
    sc = _scene()
    _work(sc)
    want = _snap(sc)
    p = str(tmp_path / "renamed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    sc.name = "Yard"
    _same(sc, want, exact_paint=True)
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    assert bpy.context.scene.name == "Yard"
    _same(bpy.context.scene, want)


@pytest.mark.xfail(strict=True, reason="FAULT 2: the kept core is keyed by the scene's NAME (maker_terrain._key): "
                                       "rename the scene, stroke, rename it back – the old core comes back and the "
                                       "stroke is lost from the save")
def test_scene_renamed_and_back_keeps_the_work(tmp_path):
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 0.5)
    MT().current(sc)
    sc.name = "Yard"
    _stroke(sc, [(0.0, 0.0), (6.0, 0.0)])
    want = _snap(sc)
    sc.name = "Scene"
    assert np.array_equal(MT().current(sc).base, want["base"])
    sc = _reopen(str(tmp_path / "back.blend"))
    assert np.array_equal(MT().current(sc).base, want["base"])


@pytest.mark.xfail(strict=True, reason="FAULT 1: a Linked copy of the scene shares the terrain's collection but "
                                       "gets a core of its own (cache per scene name); save_pre packs the FIRST "
                                       "scene's core and save_post refills the tiles from it – a stroke made in the "
                                       "copy is lost from the file and from the tiles")
def test_linked_scene_copy_keeps_a_stroke_made_in_the_copy(tmp_path):
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 0.5)
    MT().current(sc)
    bpy.ops.scene.new(type="LINK_COPY")
    sb = bpy.context.scene
    assert MT().collection(sb) == MT().collection(sc)
    _stroke(sb, [(0.0, 0.0), (4.0, 4.0)])
    want = MT().current(sb).base.copy()
    p = str(tmp_path / "linked.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    MT().forget()
    assert np.array_equal(MT().current(sb).base, want), "the tiles in memory lost the stroke at the save"
    bpy.ops.wm.open_mainfile(filepath=p)
    assert np.array_equal(MT().current(bpy.data.scenes["Scene"]).base, want), "the file lost the stroke"


def test_full_scene_copy_is_a_terrain_of_its_own(tmp_path):
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 0.5)
    a = _snap(sc)
    bpy.ops.scene.new(type="FULL_COPY")
    sb = bpy.context.scene
    assert MT().collection(sb) != MT().collection(sc)
    _stroke(sb, [(0.0, 0.0), (4.0, 4.0)])
    b = _snap(sb)
    MT().forget()
    _same(bpy.data.scenes["Scene"], a, exact_paint=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "full.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "full.blend"))
    _same(bpy.data.scenes["Scene"], a)
    _same(bpy.data.scenes["Scene.001"], b)


# ---------------------------------------------------------------------------------------------------- damaged / newer

def _file_with_store(tmp_path, text, name):
    """A project whose terrain collection holds ``text`` as its store and empty tiles (as a save leaves it)."""
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 0.5)
    _stroke(sc, [(0.0, 0.0), (4.0, 0.0)])
    MT().unregister()
    try:
        coll = MT().collection(sc)
        coll[MT().STORE] = text
        for ob in MT().tiles(sc):
            ob.data.clear_geometry()
        p = str(tmp_path / name)
        bpy.ops.wm.save_as_mainfile(filepath=p)
    finally:
        MT().register()
    return p


def _damaged(t):
    import base64
    import zlib
    s = T.store_text(t)
    raw = zlib.decompress(base64.b85decode(s[len(T.STORE_MARK):]))
    return T.STORE_MARK + base64.b85encode(zlib.compress(raw[:-1], 6)).decode("ascii")


@pytest.mark.parametrize("kind", ["truncated", "garbage", "short_body", "newer"])
def test_a_damaged_or_newer_store_is_refused_in_words_and_kept(tmp_path, capfd, kind):
    t = T.Terrain.new(40.0, 40.0, 0.5)
    good = T.store_text(t)
    text = {"truncated": good[:len(good) // 2], "garbage": T.STORE_MARK + "not a terrain at all",
            "short_body": _damaged(t), "newer": "FRT2:" + good[len(T.STORE_MARK):]}[kind]
    p = _file_with_store(tmp_path, text, f"{kind}.blend")
    capfd.readouterr()
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    out = capfd.readouterr()
    assert "Traceback" not in out.out + out.err, out.err[-2000:]
    MT().load_post()                                       # by hand: it must not raise
    assert MT().current(sc) is None
    said = capfd.readouterr().out
    assert "terrain" in said and ("damaged" in said or "newer" in said), said
    # nothing more is lost by saving it again: the store stays as it was
    bpy.ops.wm.save_as_mainfile(filepath=p)
    assert MT().collection(sc)[MT().STORE] == text
    bpy.ops.wm.open_mainfile(filepath=p)
    assert MT().collection(bpy.context.scene)[MT().STORE] == text


@pytest.mark.xfail(strict=True, reason="FAULT 4: a store that cannot be read is decoded again at EVERY current() "
                                       "(the page asks at each redraw: pad margin, slope, kind, summary …) – ~0.1 s "
                                       "a call on a 260 m site and one console line each time")
def test_an_unreadable_store_is_read_once(tmp_path, capfd):
    t = T.Terrain.new(260.0, 260.0, 0.5)
    p = _file_with_store(tmp_path, _damaged(t), "slow.blend")
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    capfd.readouterr()
    for _ in range(5):
        MT().current(sc)
    said = capfd.readouterr().out
    assert said.count("could not be read") <= 1, said


def test_a_newer_project_is_written_with_full_tiles_and_nothing_lost(tmp_path, monkeypatch):
    from fresing_render.blender import compat
    sc = _scene()
    _work(sc)
    want = _snap(sc)
    monkeypatch.setattr(compat, "blocked", lambda scene=None: "made by a newer app")
    p = str(tmp_path / "newer.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    assert MT().STORE not in MT().collection(sc)
    assert not MT()._EMPTIED
    _same(sc, want, exact_paint=True)
    monkeypatch.undo()
    bpy.ops.wm.open_mainfile(filepath=p)
    _same(bpy.context.scene, want, exact_paint=True)


# ---------------------------------------------------------------------------------------------------- undo read-back

def test_undo_read_back_of_another_state_by_hand():
    """Undo puts the tiles and the settings of an earlier step back: write a DIFFERENT terrain's arrays into the tiles
    (as undo would), run undo_post, and current() must be that terrain – not the one kept before."""
    sc = _scene()
    t = MT().make(sc, 40.0, 40.0, 0.5)
    other = T.Terrain.from_data(t.to_data()[0])
    other.hills(amp=5.0, scale=12.0, seed=9, keep_flat=0.0)
    other.paint_dab(3, 4.0, 4.0, 9.0)
    other.set_slot(2, kind="rock")
    other.channel("trees")
    other.channel_dab("trees", -5.0, 5.0, 6.0, 0.8)
    for ob in MT().tiles(sc):
        MT()._write(ob.data, other.tile_arrays(*tuple(ob[MT().TAG])))
    MT()._put_meta(MT().collection(sc), other)
    MT().undo_post()
    got = MT().current(sc)
    assert got is not t
    assert np.array_equal(got.base, other.base)
    assert np.abs(got.paint - other.paint).max() < 1e-6
    assert np.abs(got.channels["trees"] - other.channels["trees"]).max() < 1e-6
    assert MT().slot_kind(sc, 2) == "rock"
    MT().redo_post()
    assert np.array_equal(MT().current(sc).base, other.base)


@pytest.mark.xfail(strict=True, reason="FAULT 3: one tile object missing (deleted in the Outliner, or not in an "
                                       "undo step) makes _read drop ALL the work: the core comes back flat while the "
                                       "other tiles still show the hills, and the next save stores it flat "
                                       "(maker_terrain._read, the 'nothing kept of the work' fallback)")
def test_a_missing_tile_does_not_flatten_the_rest(tmp_path):
    sc = _scene()
    t = MT().make(sc, 70.0, 70.0, 0.5)
    t.hills(amp=4.0, scale=20.0, seed=3, keep_flat=0.0)
    MT().update(sc)
    want = t.base.copy()
    gone = MT().tiles(sc)[0]
    tx, ty = (int(v) for v in gone[MT().TAG])
    bpy.data.objects.remove(gone)
    MT().undo_post()
    got = MT().current(sc)
    i0, j0 = (ty - t.tiles[1]) * T.TILE, (tx - t.tiles[0]) * T.TILE
    keep = np.ones_like(want, bool)
    keep[i0:i0 + T.TILE + 1, j0:j0 + T.TILE + 1] = False
    assert np.array_equal(got.base[keep], want[keep]), "the other tiles' work was dropped"


# ---------------------------------------------------------------------------------------------------- size

def test_a_260_m_site_adds_at_most_3_mb_and_saves_fast(tmp_path):
    import time
    sc = _scene()
    empty = str(tmp_path / "empty.blend")
    bpy.ops.wm.save_as_mainfile(filepath=empty)
    t = MT().make(sc, 260.0, 260.0, 0.5)
    t.hills(amp=6.0, scale=40.0, seed=2, keep_flat=0.0)
    rng = np.random.default_rng(3)
    for _ in range(60):
        t.paint_dab(int(rng.integers(0, T.SLOTS)), float(rng.uniform(-120, 120)), float(rng.uniform(-120, 120)),
                    float(rng.uniform(3, 25)), amount=float(rng.uniform(0.2, 1.0)))
    MT().update(sc)
    want = _snap(sc)
    p = str(tmp_path / "site.blend")
    t0 = time.perf_counter()
    bpy.ops.wm.save_as_mainfile(filepath=p)
    took = time.perf_counter() - t0
    added = os.path.getsize(p) - os.path.getsize(empty)
    assert added <= 3.0e6, added
    assert took < 5.0, took
    bpy.ops.wm.open_mainfile(filepath=p)
    _same(bpy.context.scene, want)


# ---------------------------------------------------------------------------------------------------- real undo

def test_real_undo_and_redo_in_a_real_blender(tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "terrain_undo_child.py"),
                        "--", REPO, str(tmp_path)], capture_output=True, text=True, timeout=240)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+) (.*)$", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    assert len(checks) >= 17, out[-3000:]
    bad = [c for c in checks if c[1] != "ok"]
    assert done.group(1) == "0" and not bad, (bad, done.group(2), out[-3000:])
