"""Task 0627b P1: the app's ground looks – the plain settings (core/ground_looks.py, no Blender) and their node groups
and the terrain's mixing material (blender/ground_looks.py, Blender as a Python module).

    ~/venv/bin/python -m pytest -q tests/test_ground_looks.py
"""

from __future__ import annotations

import numpy as np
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


def test_group_gives_a_grounds_numbers_and_is_reused(bpy_mod):
    from fresing_render.blender import ground_looks as BG
    bpy = bpy_mod
    ng = BG.group("ground:rock")
    outs = [i for i in ng.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "OUTPUT"]
    assert [(i.name, i.socket_type) for i in outs] == [
        ("Color", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"), ("Height", "NodeSocketFloat"),
        ("Normal", "NodeSocketVector")]
    assert not any(n.bl_idname.startswith("ShaderNodeBsdf") for n in ng.nodes)      # the one Principled is the material's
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


def test_material_mixes_the_painted_slots_into_one_principled(bpy_mod):
    from fresing_render.blender import ground_looks as BG
    t = T.Terrain.new(32, 32, 0.5)
    t.paint_dab(2, 0.0, 0.0, 4.0, amount=1.0)                       # sand in the grass
    mat = BG.material(t)
    nodes = mat.node_tree.nodes
    assert BG.slot_groups(mat) == list(G.IDS)
    assert not any(n.bl_idname == "ShaderNodeMixShader" for n in nodes)
    assert sum(n.bl_idname == "ShaderNodeBsdfPrincipled" for n in nodes) == 1
    mix = BG.mixer(mat)
    attrs = sorted(n.attribute_name for n in mix.nodes if n.bl_idname == "ShaderNodeAttribute")
    assert attrs == ["fr_tz0", "fr_tz1"]                            # the levels, not the plants' shares
    assert all(n.attribute_type == "GEOMETRY" for n in mix.nodes if n.bl_idname == "ShaderNodeAttribute")

    def read(ng):
        gin = next(n for n in ng.nodes if n.bl_idname == "NodeGroupInput")
        return {int(o.name.split()[-1]) - 1 for o in gin.outputs if o.name.startswith("Color") and o.is_linked}
    assert read(mix) == {0, 2}                                      # only what is painted costs render time
    before = len(nodes)
    assert BG.material(t, mat) == mat and len(mat.node_tree.nodes) == before
    t.paint_dab(5, 5.0, 5.0, 2.0, amount=1.0)                       # one more ground: the same group mixes it too
    BG.used(t, t.whole())
    BG.material(t, mat)
    assert BG.mixer(mat) == mix and read(mix) == {0, 2, 5}
    t.set_slot(3, look="ground:snow")
    assert BG.material(t, mat) == mat
    assert BG.slot_groups(mat)[3] == "ground:snow"
    # a picker look that is not in the project is drawn with its kind's app look
    t.set_slot(5, look="picker:wet-rock")
    BG.material(t, mat)
    assert BG.slot_groups(mat)[5] == "ground:rock"
    # one ground alone: no mixing group at all
    one = BG.material(t, None, alone=2)
    assert BG.mixer(one) is None and sum(n.bl_idname == "ShaderNodeBsdfPrincipled" for n in one.node_tree.nodes) == 1


# ------------------------------------------------------------------------------- where two grounds meet (task 0800)

KINDS = list(T.KINDS)


def _half(n=80, a=0, b=2):
    """Shares of a ground ``a`` left and ``b`` right of the middle column."""
    s = np.zeros((T.SLOTS, n, n), np.float32)
    s[a, :, :n // 2], s[b, :, n // 2:] = 1.0, 1.0
    return s


def test_levels_reach_past_the_paint_and_leave_the_rest_alone():
    s = _half()
    was = s.copy()
    lv = G.levels(s, (slice(0, 80), slice(0, 80)), KINDS, 0.5)
    assert np.array_equal(s, was)                                   # the paint itself never changes
    n = G.reach_points(0.5)
    one = G.alone(lv)
    assert one[:, :40 - n].all() and one[:, 40 + n:].all()          # further than REACH: that ground alone
    assert not one[:, 39:41].any() and not one[:, 40 - n + 2:40 + n - 2].any()
    assert 1.0 <= 2 * G.REACH - 1.0 and (lv[2, 0, 36:40] > 0).all()  # sand shows 1-2 m past its painted line


def test_levels_do_not_depend_on_the_window():
    rng = np.random.default_rng(4)
    s = rng.random((T.SLOTS, 70, 90)).astype(np.float32)
    s /= s.sum(axis=0)
    whole = G.levels(s, (slice(0, 70), slice(0, 90)), KINDS, 0.5)
    for win in ((slice(0, 33), slice(0, 33)), (slice(32, 65), slice(32, 65)), (slice(32, 70), slice(64, 90))):
        assert np.array_equal(G.levels(s, win, KINDS, 0.5), whole[(slice(None), *win)])


def test_made_ground_keeps_its_painted_edge_and_loose_ground_lies_over_it():
    s = _half(a=3, b=2)                                             # asphalt | sand
    lv = G.levels(s, (slice(0, 80), slice(0, 80)), KINDS, 0.5)
    assert np.array_equal(lv[3], s[3])
    kinds = ["asphalt", "sand"]
    mid = (0.5, 0.5, 0.5)
    at = lambda a, b, noise=mid: G.shown(G.heights((a, b), (0.5, 0.5), noise, kinds))      # noqa: E731
    assert at(1.0, 0.0) == [1.0, 0.0] and at(0.0, 1.0) == [0.0, 1.0]
    assert at(1.0, 0.5)[1] > 0.7                                    # sand covers the painted line …
    assert at(1.0, 0.08)[1] < 0.35                                  # … and thins out
    both = [at(1.0, 0.25, (x, 1 - x, 1 - x))[1] for x in np.linspace(0.3, 0.7, 9)]
    assert min(both) < 0.2 and max(both) > 0.8                      # ragged, not a band
    grass = G.shown(G.heights((1.0, 0.45), (0.5, 0.9), (0.6, 0.6, 0.6), ["asphalt", "grass"]))
    assert grass == [1.0, 0.0]                                      # firm ground does not spill over it


def test_a_ground_at_level_0_or_1_is_never_touched():
    rng = np.random.default_rng(1)
    for _ in range(300):
        kinds = [str(k) for k in rng.choice(KINDS, 3, replace=False)]
        w = G.shown(G.heights((0.0, 1.0, 0.0), rng.random(3), rng.random(3), kinds))
        assert w == [0.0, 1.0, 0.0], kinds


def test_stones_stand_out_of_the_sand():
    kinds = ["sand", "rock"]
    low = G.shown(G.heights((0.5, 0.5), (0.5, 0.05), (0.5,) * 3, kinds))
    high = G.shown(G.heights((0.5, 0.5), (0.5, 0.95), (0.5,) * 3, kinds))
    assert low[0] > 0.9 and high[1] > 0.9


def test_the_nodes_work_out_the_plain_formula(bpy_mod):
    """``ground_looks.stand`` in nodes = ``core.ground_looks.heights``, at 400 random points with all eight kinds."""
    from fresing_render.blender import ground_looks as BG
    bpy = bpy_mod
    rng = np.random.default_rng(7)
    n = 400
    level, h, noise = rng.random((n, 8)), rng.random((n, 8)), rng.random((n, 3))
    level[:60] = np.round(level[:60])
    me = bpy.data.meshes.new("p")
    me.vertices.add(n)

    def put(name, v):
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))
    ng = bpy.data.node_groups.new("p", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    b = BG.Nodes(ng)

    def got(name, v):
        put(name, v)
        a = b.new("GeometryNodeInputNamedAttribute")
        a.data_type = "FLOAT"
        a.inputs["Name"].default_value = name
        return a.outputs["Attribute"]
    lv = [got(f"l{k}", level[:, k]) for k in range(8)]
    hh = [got(f"h{k}", h[:, k]) for k in range(8)]
    ch = [got(f"c{k}", noise[:, k] - 0.5) for k in range(3)]
    geo = b.new("NodeGroupInput").outputs[0]
    for k, s in enumerate(BG.stand(b, lv, hh, ch, list(enumerate(KINDS)))):
        st = b.new("GeometryNodeStoreNamedAttribute")
        st.data_type = "FLOAT"
        st.inputs["Name"].default_value = f"out{k}"
        ng.links.new(geo, st.inputs["Geometry"])
        ng.links.new(s, st.inputs["Value"])
        geo = st.outputs[0]
    ng.links.new(geo, b.new("NodeGroupOutput").inputs[0])
    ob = bpy.data.objects.new("p", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("p", "NODES").node_group = ng
    out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    have = np.zeros((n, 8), np.float32)
    for k in range(8):
        v = np.zeros(n, np.float32)
        out.attributes[f"out{k}"].data.foreach_get("value", v)
        have[:, k] = v
    want = np.array([G.heights(level[i], h[i], noise[i], KINDS) for i in range(n)])
    assert np.abs(have - want).max() < 2e-4
