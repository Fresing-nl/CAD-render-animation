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
