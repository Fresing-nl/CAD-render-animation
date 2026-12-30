"""1018n — the fourth level shares recipes, never the material of a lower level."""
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import building_looks as L
from fresing_render.core import building_looks as BL


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_homefile(use_empty=True)


@pytest.mark.parametrize("word", ["brick", "brick_english", "brick_flemish", "stone_rubble",
                                  "stone_ashlar", "render_rough", "render_smooth", "limewash", "sill_stone"])
def test_close_surface(word):
    look = BL.LOOK[word]
    args = look.fits[0], word, "old"
    before = L.material(*args)
    count = len(before.node_tree.nodes)
    after = L.material(*args, close=True)
    assert after != before and L.material(*args, close=True) == after
    assert L.material(*args) == before and len(before.node_tree.nodes) == count
    assert after["fr_house_key"] == before["fr_house_key"]
    assert after["fr_porous"] == look.porous
    assert len(after.node_tree.nodes) > count
    assert after.node_tree.nodes.get(L.GATE_NODE)
    assert not any(n.type in {"TEX_IMAGE", "OBJECT_INFO"} for n in after.node_tree.nodes)


def test_real_ends_and_edges_are_local_and_only_on_close_copy():
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    me = ob.data
    for v in me.vertices:
        v.co.y *= 0.08
        v.co.z *= 0.12
    me.update()
    me.materials.append(L.material("frame", "frame_timber green", "old"))
    cloth = bpy.data.materials.new("FR building cloth striped blue")
    me.materials.append(cloth)
    me.materials.append(bpy.data.materials.new("Leave this alone"))
    L.put(me, (0.32, 99, 0.19))
    close = me.copy()
    L.close_mesh(close)
    assert BL.SECTION not in me.attributes and BL.LOCAL not in me.attributes
    assert close.materials[0]["fr_house_age"] == "old"
    assert close.materials[1] == L.material("cloth", "striped blue", close=True)
    assert close.materials[2] == me.materials[2]
    first = list(close.materials)
    L.close_mesh(close)
    assert first == list(close.materials)
    for f in close.polygons:
        w, h, end = close.attributes[BL.SECTION].data[f.index].vector
        assert bool(end) == (abs(f.normal.x) > .9)
        coords = np.array([close.attributes[BL.LOCAL].data[i].vector[:] for i in f.loop_indices])
        assert np.allclose(coords.min(0), 0)
        assert np.allclose(coords.max(0)[:2], [w, h])
    assert np.array_equal([v.co[:] for v in close.vertices], [v.co[:] for v in me.vertices])
    assert not close.validate()


def test_close_recipes_share_by_age_and_colour():
    for lk in (*BL.LOOKS, BL.CANVAS):
        if lk.recipe not in BL.CLOSE_RECIPES:
            assert L.material(lk.fits[0], lk.id) == L.material(lk.fits[0], lk.id, close=True)
            continue
        mat = L.material(lk.fits[0], lk.id, "old", close=True)
        assert mat["fr_house_close"]
        assert mat.node_tree.nodes.get(L.GATE_NODE)
        assert all(n.noise_dimensions == "2D" for n in mat.node_tree.nodes if n.type == "TEX_NOISE")
    assert L.material("cloth", "striped red", close=True) != L.material("cloth", "red", close=True)
    assert L.material("cloth", "red", close=True) == L.material("cloth", "#a63a30", close=True)
