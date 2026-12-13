"""Task 0627b P1: the app's ground looks – the plain settings (core/ground_looks.py, no Blender) and their node groups
and the terrain's mixing material (blender/ground_looks.py, Blender as a Python module).

    ~/venv/bin/python -m pytest -q tests/test_ground_looks.py
"""

from __future__ import annotations

import pytest

from fresing_render.core import ground_looks as G
from fresing_render.core import terrain as T


# ------------------------------------------------------------------------------------------------ core (no Blender)

def test_one_look_per_kind_in_the_kinds_order():
    assert G.IDS == tuple("ground:" + k for k in T.KINDS)
    assert len(G.IDS) == T.SLOTS
    # a new terrain's slots name exactly these looks, slot by slot
    assert [s.look for s in T.default_slots()] == list(G.IDS)


def test_a_look_has_its_settings():
    for lid in G.IDS:
        lk = G.look(lid)
        assert set(lk) == {"id", "a", "b", "roughness", "scale", "bump", "pattern"}
        assert lk["pattern"] in G.PATTERNS
        for c in (lk["a"], lk["b"]):
            assert len(c) == 3 and all(0.0 <= v <= 1.0 for v in c)
        assert 0.0 <= lk["roughness"] <= 1.0
        assert lk["scale"] > 0 and lk["bump"] >= 0
        assert G.name(lid) == T.KINDS[G.kind_of(lid)].words
        sw = G.swatch(lid)
        assert len(sw) == 3 and all(min(a, b) <= s <= max(a, b) for s, a, b in zip(sw, lk["a"], lk["b"]))
    assert G.look("ground:gravel")["pattern"] == "voronoi"
    assert G.name("ground:asphalt") == "Asphalt"


def test_a_look_is_a_copy_and_keys_differ():
    lk = G.look("ground:grass")
    lk["roughness"] = 0.0
    assert G.look("ground:grass")["roughness"] != 0.0
    assert len({G.key(i) for i in G.IDS}) == len(G.IDS)


def test_unknown_looks_are_refused_in_words():
    assert not G.known("picker:oak-floor")
    with pytest.raises(ValueError, match="not one of the app's ground looks"):
        G.look("picker:oak-floor")
    with pytest.raises(ValueError, match="no ground kind"):
        G.for_kind("lava")
    assert G.for_kind("snow") == "ground:snow"


# ------------------------------------------------------------------------------------------------ Blender

@pytest.fixture(scope="module")
def bpy_mod():
    bpy = pytest.importorskip("bpy")
    bpy.ops.wm.read_homefile(use_empty=True)
    return bpy


def test_group_has_one_bsdf_output_and_is_reused(bpy_mod):
    from fresing_render.blender import ground_looks as BG
    bpy = bpy_mod
    ng = BG.group("ground:rock")
    outs = [i for i in ng.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "OUTPUT"]
    assert [(i.name, i.socket_type) for i in outs] == [("BSDF", "NodeSocketShader")]
    assert not [i for i in ng.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"]
    # the pattern reads the world position (tiles are objects of their own: object coordinates would seam)
    assert any(n.bl_idname == "ShaderNodeNewGeometry" for n in ng.nodes)
    assert not any(n.bl_idname == "ShaderNodeTexCoord" for n in ng.nodes)
    n = len(bpy.data.node_groups)
    assert BG.group("ground:rock") == ng and len(bpy.data.node_groups) == n
    # a group whose numbers are out of date is made again in place
    ng[BG.KEY] = "old"
    ng.nodes.clear()
    assert BG.group("ground:rock") == ng and len(ng.nodes) > 3
    with pytest.raises(ValueError):
        BG.group("picker:oak-floor")
    assert BG.app_look("picker:oak-floor", "mud") == "ground:mud"


def test_material_mixes_eight_slots_by_the_tiles_shares(bpy_mod):
    from fresing_render.blender import ground_looks as BG
    t = T.Terrain.new(32, 32, 0.5)
    mat = BG.material(t)
    nodes = mat.node_tree.nodes
    assert BG.slot_groups(mat) == list(G.IDS)
    attrs = sorted(n.attribute_name for n in nodes if n.bl_idname == "ShaderNodeAttribute")
    assert attrs == ["fr_tw0", "fr_tw1"]
    assert all(n.attribute_type == "GEOMETRY" for n in nodes if n.bl_idname == "ShaderNodeAttribute")
    assert sum(n.bl_idname == "ShaderNodeMixShader" for n in nodes) == T.SLOTS - 1
    out = next(n for n in nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    surf = out.inputs["Surface"].links[0].from_node
    assert surf.bl_idname == "ShaderNodeMixShader"
    # the last mix's factor is w7 / (w0 + … + w7), a clamped division
    div = surf.inputs["Fac"].links[0].from_node
    assert div.operation == "DIVIDE" and div.use_clamp
    # nothing changed: the same tree (no rebuild); a slot's look changed: rebuilt in place
    before = len(nodes)
    assert BG.material(t, mat) == mat and len(mat.node_tree.nodes) == before
    t.set_slot(3, look="ground:snow")
    assert BG.material(t, mat) == mat
    assert BG.slot_groups(mat)[3] == "ground:snow"
    # a picker look of 0632 is drawn with its kind's app look until 0632 builds it
    t.set_slot(5, look="picker:wet-rock")
    BG.material(t, mat)
    assert BG.slot_groups(mat)[5] == "ground:rock"
    # one slot only (the render-cost measurement)
    one = BG.material(t, None, slots=1)
    assert BG.slot_groups(one) == ["ground:grass"]
    assert not any(n.bl_idname == "ShaderNodeMixShader" for n in one.node_tree.nodes)
