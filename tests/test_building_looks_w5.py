"""1018w5 • exercise the close copy, including the transparent path used by furnished rooms."""

SECS = 25      # until a run has recorded it (task 1022)
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import buildings as B, building_looks as L
from fresing_render.core import building_looks as BL
from fresing_render.core.building_pieces import Mesh, Pack, WHAT


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_homefile(use_empty=True)


def sheet(m, kind, look, depth=0):
    m.tag = WHAT[kind]
    m.face([(0, depth, 0), (1, depth, 0), (1, depth, 1), (0, depth, 1)], look)


def test_shop_glass_stays_clear_and_the_second_sheet_stays_clean():
    m = Mesh()
    for y in (.02, 0):
        sheet(m, "glass", ("panel", "glass"), y)
    sheet(m, "box", ("glass", "glass_home"), .58)
    sheet(m, "rail", ("panel", "glass"), -.5)
    me = B.mesh("shop", Pack.of(m), .37, "old")
    original = me.copy()
    L.close_mesh(me, "old")
    front = me.materials[me.polygons[1].material_index]
    assert front.get("fr_house_close") and front != original.materials[0]
    assert me.materials[me.polygons[0].material_index] == original.materials[0]
    assert me.materials[me.polygons[2].material_index].name.endswith(" interior")
    assert me.materials[me.polygons[3].material_index] != front
    nodes = front.node_tree.nodes
    assert any(n.type == 'BSDF_TRANSPARENT' and n.inputs['Color'].is_linked for n in nodes)
    assert not any(n.type == 'BSDF_PRINCIPLED' for n in nodes)
    assert np.allclose(me.attributes[BL.SECTION].data[1].vector[:2], [1, 1])
    first = list(me.materials)
    L.close_mesh(me, "old")
    assert first == list(me.materials)
    assert not me.validate()


def test_surface_variation_follows_number_and_stays_off_the_sill():
    m = Mesh()
    for i, key in enumerate(("brick", "render_smooth", "limewash", "render_rough", "concrete", "sill_stone")):
        sheet(m, "wall", (BL.LOOK[key].fits[0], key), i)
    sheet(m, "ledge", ("sill", "sill_stone"), 6)
    sheet(m, "frame", ("frame", "frame_plastic"), 7)
    pack = Pack.of(m)
    copies = []
    for seed in (.37, .98, .37):
        me = B.mesh("test", pack, seed, "old")
        L.close_mesh(me, "old")
        copies.append([me.materials[f.material_index] for f in me.polygons])
    a, b, c = copies
    assert a == c
    assert all(x != y for x, y in zip(a[:6], b[:6]))
    assert a[6] == b[6] and a[6].name.endswith(" sill")
    assert a[7].get("fr_house_close")
    assert any(n.type == 'BUMP' for n in a[7].node_tree.nodes)


def test_bowed_glass_is_one_light_with_a_continuous_film():
    m = Mesh()
    m.tag = WHAT["glass"]
    corners = [(0, 0, 0), (1, 0, 0), (1, 0, .8), (0, 0, .8)]
    for i in [3, 1, 0, 2]:
        m.face([corners[i-1], corners[i], (.5, .002, .4)], ("panel", "glass"), smooth=True)
    me = B.mesh("old light", m.pack(), .37, "old")
    points = [v.co[:] for v in me.vertices]
    L.close_mesh(me, "old")
    for f in me.polygons:
        assert np.allclose(me.attributes[BL.SECTION].data[f.index].vector[:2], (1, .8))
        for i in f.loop_indices:
            x, _, z = points[me.loops[i].vertex_index]
            assert np.allclose(me.attributes[BL.LOCAL].data[i].vector[:2], (x, z))
    assert len({a.value for a in me.attributes[BL.MEMBER].data}) == 1
    assert points == [v.co[:] for v in me.vertices]


def test_fittings_mark_just_their_own_door_and_keep_the_plate_fixed():
    from fresing_render.core.building_pieces import STEP
    m = Mesh()
    for slot in (0, STEP):
        m.tag = slot + WHAT["door"]
        m.box(-.55, .4, 0, .04, 0, 2, ("frame", "frame_timber green"))
    m.tag = STEP + WHAT["handle"]
    m.box(-.02, .02, -.007, 0, .91, 1.112, ("frame", "frame_steel #a1834a"), skip="b")
    me = B.mesh("doors", m.pack(), .37, "old")
    tags = [a.value for a in me.attributes[B.SLOT].data]
    L.close_mesh(me, "old")
    assert [a.value for a in me.attributes[B.SLOT].data] == tags
    for f, tag in zip(me.polygons, tags):
        end = me.attributes[BL.SECTION].data[f.index].vector[2]
        if tag == STEP + WHAT["door"]:
            assert end == -1
            for i in f.loop_indices:
                p = me.vertices[me.loops[i].vertex_index].co
                x, y, _ = me.attributes[BL.LOCAL].data[i].vector
                assert np.allclose([abs(x), y], [abs(p.x), p.z-1.048])
        else:
            assert end >= 0


def test_a_replacement_stops_at_a_leaf_gap():
    m = Mesh()
    m.tag = WHAT["shutter"]
    m.one = .12
    for x in (0., .9):
        m.box(x, x+.43, .1, .15, .4, 1.8, ("frame", "frame_timber green"))
    me = B.mesh("shutters", m.pack(), .37, "old")
    L.close_mesh(me, "old")
    for f in me.polygons:
        assert (me.attributes[BL.SECTION].data[f.index].vector[2] >= 2) == (f.center.x < .5)


def test_sewn_patch_spans_the_fold_and_follows_the_unrolled_map():
    m = Mesh()
    m.tag = WHAT["awning"]
    for a in (0, .5):
        uv = [(a, 0), (a+.5, 0), (a+.5, .6), (a, .6)]
        m.face([(x, v, v/4) for x, v in uv], ("cloth", "striped blue"), uv)
    me = B.mesh("slope", m.pack(), .37, "old")
    L.close_mesh(me, "old")
    for f in me.polygons:
        assert np.allclose(me.attributes[BL.SECTION].data[f.index].vector[:2], [1, .6])
        for i in f.loop_indices:
            x, y, z = me.attributes[BL.LOCAL].data[i].vector
            assert np.allclose([x, y], me.uv_layers.active.uv[i].vector)
            assert z == pytest.approx(0 if x == .5 else 1)


def test_tail_tracks_the_pipe_and_avoids_other_metal():
    m = Mesh()
    m.tag = WHAT["downpipe"]
    zinc = ("gutter", "gutter zinc")
    m.tube([(.2, 0, 1), (.2, 0, .84), (.2, .2, .6), (.2, .2, 0)], .04, zinc, n=12)
    sheet(m, "rail", zinc, .1)
    sheet(m, "tiles", ("ridge", "tiles_pan #98553c"))
    me = B.mesh("outlet", m.pack(), .37, "old")
    L.close_mesh(me, "old")
    rail, tiles = list(me.polygons)[-2:]
    assert me.materials[tiles.material_index].name.endswith(" close tile")
    local = me.attributes[BL.LOCAL].data
    assert all(local[i].vector[2] == 0 for i in rail.loop_indices)
    for i in tiles.loop_indices:
        p = me.vertices[me.loops[i].vertex_index].co
        x, y, valid = local[i].vector
        if p.z == 1:
            assert np.allclose([abs(x), y, valid], [abs(p.x-.2), 0, 1])


def test_tool_marks_do_not_depend_on_the_colour_or_an_age():
    for key, finish in [("brick", "struck"), ("render_smooth", "trowelled")]:
        assert BL.finish(key, .58) == finish
        assert BL.finish(key, 0) == ""
        for tone, age in [("white", "old"), ("red", "new")]:
            m = Mesh()
            sheet(m, "wall", ("wall", f"{key} {tone}"))
            me = B.mesh("wall", m.pack(), .58, age)
            L.close_mesh(me, age)
            assert me.materials[0].name.endswith(" close " + finish)
            assert BL.LOCAL not in me.attributes


def test_shared_graph_keeps_each_tint_and_separates_different_work():
    def group(field, choice, age="old", surface=""):
        mat = L.material(field, choice, age, close=True, surface=surface)
        node, = [n for n in mat.node_tree.nodes if n.type == 'GROUP']
        assert np.allclose(node.inputs["Tint"].default_value, mat.diffuse_color)
        return node.node_tree

    a = group("frame", "frame_timber green")
    assert a == group("frame", "frame_timber white")
    assert a != group("frame", "frame_timber green", "new")
    cut = group("sill", "sill_stone #f8eed3", surface="tooled")
    assert cut == group("sill", "sill_stone #c2b9a3", surface="tooled")
    assert cut != group("sill", "sill_stone #c2b9a3", surface="block")
