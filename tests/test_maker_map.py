"""Task 0627b (P3): the terrain's Map view – the kept picture, only a stroke's tiles made again, the view state, the
register / unregister pair and nothing added to bpy.data. Blender as a Python module (no graphics context)."""

from __future__ import annotations

import sys
import types

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture
def M(monkeypatch):
    """maker_map with a stand-in maker_terrain whose ``current`` gives the test's terrain."""
    from fresing_render.blender import maker_map
    stand = sys.modules.get("fresing_render.blender.maker_terrain")
    fake = types.ModuleType("fresing_render.blender.maker_terrain")
    fake.T = None
    fake.AFTER_UPDATE = []
    fake.current = lambda scene: fake.T
    monkeypatch.setitem(sys.modules, "fresing_render.blender.maker_terrain", fake)
    import fresing_render.blender as pkg
    monkeypatch.setattr(pkg, "maker_terrain", fake, raising=False)
    maker_map.forget()
    maker_map.fake = fake
    yield maker_map
    maker_map.forget()


def _scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    return bpy.context.scene


def test_dab_refresh_equals_full(M):
    sc = _scene()
    t = M.fake.T = T.Terrain.new(40, 40, 1.0)
    M.refresh(sc)
    t.take_dirty()
    t.dab("raise", 3.0, 2.0, 6.0, 1.5)
    tiles = t.take_dirty()
    assert tiles
    M.refresh(sc, tiles)
    assert np.array_equal(M.picture(sc), T.map_picture(t))
    assert M.picture(sc).dtype == np.uint8 and M.picture(sc).shape == (*t.shape, 4)


def test_other_size_makes_picture_again(M):
    sc = _scene()
    M.fake.T = T.Terrain.new(40, 40, 1.0)
    M.refresh(sc)
    t2 = M.fake.T = T.Terrain.new(80, 60, 1.0)
    M.refresh(sc, [(0, 0)])
    assert M.picture(sc).shape[:2] == tuple(t2.shape)
    assert np.array_equal(M.picture(sc), T.map_picture(t2))


def test_view_round_trip(M):
    sc = _scene()
    M.fake.T = T.Terrain.new(40, 40, 1.0)
    assert M.view(sc) == "3D" and not M.is_on(sc)
    M.set_view(sc, "MAP")
    assert M.view(sc) == "MAP" and M.is_on(sc) and M.picture(sc) is not None
    why = M.set_view(sc, "CAMERA")
    assert M.view(sc) == "3D" and why and not M.is_on(sc)
    M.set_view(sc, "3D")
    M.show(sc, True)
    assert M.is_on(sc)
    M.show(sc, False)
    assert not M.is_on(sc)
    with pytest.raises(ValueError):
        M.set_view(sc, "SIDE")


def test_camera_view_with_a_camera(M):
    sc = _scene()
    sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    assert M.set_view(sc, "CAMERA") == ""
    assert M.view(sc) == "CAMERA"


def test_register_twice_and_hooks(M):
    M.register()
    M.register()
    assert M.fake.AFTER_UPDATE.count(M._hook) == 1
    M.unregister()
    M.unregister()
    assert M._hook not in M.fake.AFTER_UPDATE
    M.register()
    M.unregister()


def test_nothing_in_bpy_data(M):
    sc = _scene()
    M.fake.T = T.Terrain.new(40, 40, 1.0)
    before = (len(bpy.data.images), len(bpy.data.textures), len(bpy.data.objects))
    M.set_view(sc, "MAP")
    M.refresh(sc, [(0, 0)])
    M.set_view(sc, "3D")
    assert (len(bpy.data.images), len(bpy.data.textures), len(bpy.data.objects)) == before
