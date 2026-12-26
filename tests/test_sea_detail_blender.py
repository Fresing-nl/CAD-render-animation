"""The finer sea in a project (task 0404, ``blender/sea_detail.py`` and the sea's build in ``surroundings.py``) –
Blender as a Python module, a small bake level (64 x 64, a 1 s loop) so the bake takes a second.

What is checked: without a bake the sea is built exactly as Low (an old project, a project on a PC without the
bake); Make bakes into the cache folder and builds only the sea again; the project then holds no image data (the
bake stays in the cache folder) and a reopened project finds it; a bake whose sea changed is not used (the sea draws
as Low until it is made again); Delete; the sea's motion needs no Python (scripts off) and the waves' nodes draw
the tile's height exactly as ``core.sea_detail.sample`` reads it.
"""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_sea_change                                                 # noqa: E402
from test_sea_cutaway import _apply, _env, addon, scene  # noqa: E402,F401
from fresing_render.blender import ops_import, sea_detail, sea_settings, surroundings  # noqa: E402
from fresing_render.core import sea_detail as D  # noqa: E402


@pytest.fixture()
def cache(tmp_path, monkeypatch):
    monkeypatch.setattr(ops_import, "_ROOT_OVERRIDE", [str(tmp_path / "cache")])
    monkeypatch.setitem(D.LEVELS, "MEDIUM", D.Level("MEDIUM", 64, 1.0, "ZIP", 0.06, 2.0))
    return tmp_path


def _north_sea(scene, chop=None):
    s = scene.fresing
    s.env_detail = "DETAILED"
    s.sea_moving = True
    s.sea_foam = True
    sea_settings.apply_type(scene, "NORTH_SEA")
    if chop is not None:
        s.sea.chop = chop
    s.sea.quality = "MEDIUM"
    _apply(scene)


def _sea():
    return _env("sea")[0]


def _structure(nt):
    was = test_sea_change._value
    test_sea_change._value = lambda v: v if isinstance(v, str) else was(v)       # (GN: attribute names)
    try:
        return test_sea_change._structure(nt)
    finally:
        test_sea_change._value = was


def _trees():
    sea = _sea()
    return {"water": _structure(sea.data.materials[0].node_tree),
            "waves": _structure(sea.modifiers["Waves"].node_group)}


def test_without_a_bake_the_sea_is_built_as_low(cache, scene):
    _north_sea(scene)
    assert sea_detail.status(scene)[0] == "missing"
    assert "fine" not in _sea().data.materials[0].name
    medium = _trees()
    scene.fresing.sea.quality = "LOW"
    _apply(scene)
    assert sea_detail.status(scene)[0] == "low"
    assert _trees() == medium                               # Medium without its bake = Low, node for node
    assert not scene.fresing.sea.bake_project               # nothing made, nothing named
    assert not os.path.exists(sea_detail.cache_dir())


def test_make_bakes_into_the_cache_and_builds_only_the_sea(cache, scene):
    _north_sea(scene)
    seabed = _env("seabed")[0].name
    assert bpy.ops.fresing.sea_fine_make() == {"FINISHED"}
    st, words = sea_detail.status(scene)
    assert st == "made" and "MB" in words
    p, path = sea_detail.in_use(scene)
    assert path.startswith(sea_detail.cache_dir()) and os.path.isfile(os.path.join(path, D.INFO))
    assert len([f for f in os.listdir(path) if f.endswith(".exr")]) == 2 * p.frames
    mat = _sea().data.materials[0]
    assert mat.name.endswith(p.key) and json.loads(mat["fr_fine"])["key"] == p.key
    assert _sea().modifiers["Waves"].node_group.name.endswith("fine " + p.key)
    assert json.loads(surroundings.root_object()["fr_key"])["fine"] == p.key
    assert _env("seabed")[0].name == seabed                 # (the sea's own objects only)
    imgs = [im for im in bpy.data.images if im.get(surroundings.TAG) == "sea_fine"]
    assert len(imgs) == 2 and all(im.source == "SEQUENCE" and im.colorspace_settings.is_data for im in imgs)
    texs = [n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"]
    assert len(texs) == 2
    for n in texs:                                          # frame f shows file ((f - 1) mod N) + 1: no driver
        u = n.image_user
        assert (u.frame_start, u.frame_duration, u.use_cyclic, u.use_auto_refresh) == (1, p.frames, True, True)


def test_the_project_keeps_no_image_data_and_finds_its_bake_again(cache, scene):
    _north_sea(scene)
    bpy.ops.fresing.sea_fine_make()
    key = sea_detail.key(scene)
    path = str(cache / "fine.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert os.path.getsize(path) < 20e6
    assert not any(im.packed_file for im in bpy.data.images)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sea_detail.key(sc) == key
    assert _sea().data.materials[0].name.endswith(key)
    # on a PC without the bake (another cache folder): the sea is drawn as Low when the project opens
    ops_import._ROOT_OVERRIDE[:] = [str(cache / "elsewhere")]
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sea_detail.status(sc)[0] == "missing"
    assert "fine" not in _sea().data.materials[0].name
    assert "fine" not in json.loads(surroundings.root_object()["fr_key"])


def test_a_bake_of_another_sea_is_not_used(cache, scene):
    _north_sea(scene)
    bpy.ops.fresing.sea_fine_make()
    made = sea_detail.key(scene)
    scene.fresing.sea.hs = scene.fresing.sea.hs * 1.3      # the sea changed: its bake is stale
    _apply(scene)
    assert sea_detail.status(scene)[0] == "missing" and sea_detail.key(scene) == ""
    assert "fine" not in _sea().data.materials[0].name
    scene.fresing.sea.hs = scene.fresing.sea.hs / 1.3      # back: the bake fits again
    _apply(scene)
    assert sea_detail.key(scene) == made
    scene.fresing.sea.foam_fade = 7.0                      # the foam's fade is baked in
    _apply(scene)
    assert sea_detail.key(scene) == ""
    scene.render.fps = 30                                   # and the frame rate
    scene.fresing.sea.foam_fade = 4.0
    _apply(scene)
    assert sea_detail.key(scene) == ""


def test_delete_frees_the_cache_and_draws_low(cache, scene):
    _north_sea(scene)
    bpy.ops.fresing.sea_fine_make()
    assert sea_detail.project_size(scene) > 0
    assert bpy.ops.fresing.sea_fine_delete() == {"FINISHED"}
    assert sea_detail.project_size(scene) == 0
    assert sea_detail.status(scene)[0] == "missing"
    assert "fine" not in _sea().data.materials[0].name


def test_the_fine_sea_moves_without_python(cache, scene):
    _north_sea(scene)
    bpy.ops.fresing.sea_fine_make()
    sea = _sea()
    users = [sea.data.materials[0], sea.data.materials[0].node_tree, sea.modifiers["Waves"].node_group]
    for idb in users:
        for fc in (idb.animation_data.drivers if idb.animation_data else []):
            assert fc.driver.type in ("AVERAGE", "SUM", "MIN", "MAX") or fc.driver.is_simple_expression, \
                (idb.name, fc.data_path, fc.driver.expression)


def test_the_waves_draw_the_tiles_height_as_core_reads_it(cache, scene):
    _north_sea(scene, chop=0.0)                            # (no push: each point stays at its rest place)
    sea = _sea()
    dg = bpy.context.evaluated_depsgraph_get()

    def heights(frame):
        scene.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        me = sea.evaluated_get(dg).data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        return co.reshape(-1, 3)

    low = {f: heights(f) for f in (3, 20)}
    bpy.ops.fresing.sea_fine_make()
    sea = _sea()
    p, path = sea_detail.in_use(scene)
    lam_cut = 2 * np.pi / p.k_from
    for f in (3, 20):
        fine = heights(f)
        assert fine.shape == low[f].shape
        near = np.hypot(low[f][:, 0], low[f][:, 1]) < surroundings.FINE_GEOMETRY[0] * lam_cut
        assert near.sum() > 100
        assert np.allclose(fine[near, :2], low[f][near, :2], atol=1e-4)
        im = bpy.data.images.load(os.path.join(path, D.FILE.format(tile=0, frame=f)), check_existing=False)
        px = np.array(im.pixels[:], np.float32).reshape(p.n, p.n, 4)
        bpy.data.images.remove(im)
        want = D.sample(px[..., 2], p.sizes[0], low[f][near, 0], low[f][near, 1])
        got = fine[near, 2] - low[f][near, 2]
        assert np.abs(want).max() > 0.01
        assert np.allclose(got, want, atol=2e-3), np.abs(got - want).max()
    del dg
