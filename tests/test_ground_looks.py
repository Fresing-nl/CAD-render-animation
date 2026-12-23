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
    import os
    for lid in G.IDS:
        lk = G.look(lid)
        assert set(lk) == {"id", "swatch", "roughness", "tile", "relief", "worn", "damp", "bare", "upright"}
        for c in (lk["swatch"], lk["worn"], lk["damp"]):
            assert len(c) == 3 and all(0.0 <= v <= 2.0 for v in c)
        assert 0.0 <= lk["roughness"] <= 1.0
        assert lk["tile"] >= 2.0 and 0.0 < lk["relief"] < 0.3
        assert G.name(lid) == T.KINDS[G.kind_of(lid)].words
        assert G.swatch(lid) == tuple(lk["swatch"])
        for what in ("", "relief", "far"):
            assert os.path.isfile(G.picture(lid, what)), (lid, what)
    assert G.name("ground:asphalt") == "Asphalt"


def test_the_apps_pictures_stay_small():
    import os
    assert sum(e.stat().st_size for e in os.scandir(G.TILES)) < 15e6
    assert [e.name for e in os.scandir(G.TILES) if e.name.split("_")[0].split(".")[0] not in T.KINDS]          \
        == ["fine.webp"]
    assert os.path.isfile(G.fine_picture()) and set(T.KINDS) <= set(G.FINE)


def test_the_short_grass_is_low_thin_blades():
    from fresing_render.core import ground_pieces as GP
    V, F, up = GP.shape("turf", 0)
    assert len(V) == len(up) and F.max() == len(V) - 1 and up.min() == 0.0 and up.max() == 1.0
    assert V[:, 2].min() >= 0.0 and 0.15 < V[:, 2].max() < 0.5 and np.hypot(V[:, 0], V[:, 1]).max() < 1.0
    assert (V[up == 0.0][:, 2] == 0.0).all() and not np.array_equal(V, GP.shape("turf", 1)[0])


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
        ("Normal", "NodeSocketVector"), ("Far Color", "NodeSocketColor"), ("Far Height", "NodeSocketFloat")]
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


def test_a_far_picture_does_not_repeat_inside(bpy_mod):
    """It is ``FAR_TILES`` tiles long: laid from turned pieces, so its parts are not each other's copies."""
    im = bpy_mod.data.images.load(G.picture("ground:grass", "far"))
    n, one = G.FAR_PIXELS, G.FAR_PIXELS // G.FAR_TILES
    assert tuple(im.size) == (n, n)
    px = np.empty(n * n * 4, np.float32)
    im.pixels.foreach_get(px)
    a = px.reshape(n, n, 4)[..., 1]
    bpy_mod.data.images.remove(im)
    for k in range(1, G.FAR_TILES):
        for axis in (0, 1):
            assert abs(np.corrcoef(a.ravel(), np.roll(a, k * one, axis).ravel())[0, 1]) < 0.15


def _count(tree, idname):
    return sum(n.bl_idname == idname for n in tree.nodes)


def test_material_mixes_the_painted_slots_a_shader_each_and_one_far_away(bpy_mod):
    from fresing_render.blender import ground_looks as BG
    t = T.Terrain.new(32, 32, 0.5)
    t.paint_dab(2, 0.0, 0.0, 4.0, amount=1.0)                       # sand in the grass
    mat = BG.material(t)
    nodes = mat.node_tree.nodes
    assert BG.slot_groups(mat) == list(G.IDS)
    # far away: one plain shader; near by: one per painted ground, so a ground that does not show is not worked out
    # … and light on its way to something else: its plain colour
    assert _count(mat.node_tree, "ShaderNodeBsdfDiffuse") == 2 and _count(mat.node_tree, "ShaderNodeBsdfPrincipled") == 0
    mix = BG.mixer(mat)
    assert len(nodes) < 9                                           # (a project holds eight of these: small)
    assert sum(BG.NEAR_KEY in n.node_tree for n in mix.nodes if n.bl_idname == "ShaderNodeGroup") == 2
    choose = [n.inputs[0].links[0].from_node for n in mix.nodes if n.bl_idname == "ShaderNodeMixShader"]
    assert [n.operation for n in choose] == ["GREATER_THAN"]        # one or the other at each sample, never both
    attrs = {n.attribute_name for n in mix.nodes if n.bl_idname == "ShaderNodeAttribute"}
    assert attrs == {"fr_tz0"}                                      # the levels, not the plants' shares
    assert all(n.attribute_type == "GEOMETRY" for n in mix.nodes if n.bl_idname == "ShaderNodeAttribute")

    def read(ng):
        return {G.IDS.index(n.node_tree[BG.LOOK_TAG]) for n in ng.nodes if n.bl_idname == "ShaderNodeGroup"
                and BG.LOOK_TAG in n.node_tree}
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
    assert BG.mixer(one) is None and _count(one.node_tree, "ShaderNodeGroup") == 3          # its look, near, distance
    # a ground nobody painted has no face: only a colour
    none = BG.material(t, None, alone=6)
    assert BG.slot_groups(none) == BG.slot_groups(one) and _count(none.node_tree, "ShaderNodeGroup") == 0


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


@pytest.mark.parametrize("placed", (False, True))
def test_levels_do_not_depend_on_the_window(placed):
    rng = np.random.default_rng(4)
    s = rng.random((T.SLOTS, 70, 90)).astype(np.float32)
    s /= s.sum(axis=0)
    Y, X = np.mgrid[0:70, 0:90] * 0.5 - 20.0
    at = lambda *win: (X[win], Y[win]) if placed else None          # noqa: E731
    whole = G.levels(s, (slice(0, 70), slice(0, 90)), KINDS, 0.5, at(slice(0, 70), slice(0, 90)))
    for win in ((slice(0, 33), slice(0, 33)), (slice(32, 65), slice(32, 65)), (slice(32, 70), slice(64, 90))):
        assert np.array_equal(G.levels(s, win, KINDS, 0.5, at(*win)), whole[(slice(None), *win)])


def test_every_point_of_a_border_has_a_ground():
    """The noise once pushed grass and sand back at the same point: a black spot. Three grounds on 400 x 400 points, in
    pairs and together, and each tile alone gives the same."""
    n = 400
    Y, X = np.mgrid[0:n, 0:n] * 0.5
    whole = (slice(0, n), slice(0, n))
    rng = np.random.default_rng(3)
    for kinds in ((0, 2), (0, 1, 2), (5, 6), (3, 2, 0)):
        s = np.zeros((T.SLOTS, n, n), np.float32)
        s[kinds[0]] = 1.0
        for j in range(60):                                         # round patches with a soft rim
            k = kinds[1 + j % (len(kinds) - 1)]
            cx, cy, r = rng.uniform(0, 200), rng.uniform(0, 200), rng.uniform(3, 14)
            a = np.clip((r - np.hypot(X - cx, Y - cy)) / 2.0, 0.0, 1.0)
            s *= 1.0 - a
            s[k] += a
        lv = G.levels(s, whole, KINDS, 0.5, (X, Y))
        assert lv.max(axis=0).min() >= 0.499, kinds
        part = (slice(60, 190), slice(130, 260))
        assert np.array_equal(G.levels(s, part, KINDS, 0.5, (X[part], Y[part])), lv[:, part[0], part[1]])
        tone = G.tints(lv, KINDS, G.vary(X, Y))
        assert tone[..., :3].min() > 0.4


def test_made_ground_keeps_its_painted_edge_and_loose_ground_lies_over_it():
    Y, X = np.mgrid[0:80, 0:80] * 0.5
    whole = (slice(0, 80), slice(0, 80))
    for other in (0, 4, 5):                                         # beside grass, concrete, rock: as painted
        s = _half(a=3, b=other)
        assert np.array_equal(G.levels(s, whole, KINDS, 0.5, (X, Y))[3], s[3]), KINDS[other]
    s = _half(a=3, b=2)                                             # beside sand: the sand drifts over it, not in a line
    lv = G.levels(s, whole, KINDS, 0.5, (X, Y))
    n = G.reach_points(0.5)
    assert (lv[3][:, :40 - n] == 1.0).all() and (lv[3][:, 40 + n:] == 0.0).all()
    assert (lv[3] < 0.5).argmax(axis=1).std() > 0.5
    part = G.levels(s, (slice(20, 60), slice(30, 50)), KINDS, 0.5, (X[20:60, 30:50], Y[20:60, 30:50]))
    assert np.array_equal(part, lv[:, 20:60, 30:50])                # (each tile works out the same)
    kinds = ["asphalt", "sand"]
    at = lambda a, b, order=0.5: G.shown(G.heights((a, b), (0.5, order), kinds), kinds)      # noqa: E731
    assert at(1.0, 0.0) == [1.0, 0.0] and at(0.0, 1.0) == [0.0, 1.0]
    lies = [at(1.0, b, 1.0)[1] for b in (0.05, 0.4, 0.8, 0.95)]     # its heaps and last grains (order 1)
    assert lies == sorted(lies) and lies[0] == 0.0 and lies[-1] == 1.0
    assert at(1.0, 0.4, 0.0)[1] == 0.0                              # … and between them the asphalt shows


def test_sand_thins_out_to_a_dusting_and_a_tuft_does_not():
    """How much shows, the further another ground stands over it: sand less and less, quickly and then slowly."""
    reach = G.soft("sand")
    dust = [G.shown([0.0, up], ["sand", "rock"])[0] for up in np.linspace(0.0, reach, 7)]
    assert dust == sorted(dust, reverse=True) and dust[0] > 0.95 and dust[-1] < 0.02
    assert dust[0] - dust[1] > 3 * (dust[4] - dust[5]) and 0.02 < dust[4] < 0.2
    assert G.shown([0.0, 0.01], ["grass", "gravel"]) == [0.0, 1.0]
    assert G.shown([0.01, 0.0], ["rock", "grass"]) == [1.0, 0.0]


def test_the_border_wanders_and_ground_far_from_it_is_left_alone():
    s = _half(n=240)
    Y, X = np.mgrid[0:240, 0:240] * 0.5
    lv = G.levels(s, (slice(0, 240), slice(0, 240)), KINDS, 0.5, (X, Y))
    n = G.reach_points(0.5)
    assert G.alone(lv)[:, :120 - n].all() and G.alone(lv)[:, 120 + n:].all()
    line = (lv[2] > lv[0]).argmax(axis=1) * 0.5                     # where sand takes over, row by row
    assert np.ptp(line) > 1.5 and line.std() > 0.3
    wide = ((lv[2] > 0) & (lv[2] < 1)).sum(axis=1) * 0.5            # how wide the border is there
    assert wide.min() < 0.7 * wide.max()


def test_a_painted_path_is_not_broken():
    s = np.zeros((T.SLOTS, 80, 240), np.float32)
    s[0], s[0, 38:42], s[2, 38:42] = 1.0, 0.0, 1.0                  # sand, 2 m wide, through the grass
    Y, X = np.mgrid[0:80, 0:240] * 0.5
    for at in (0.0, 300.0, 700.0):
        lv = G.levels(s, (slice(0, 80), slice(0, 240)), KINDS, 0.5, (X + at, Y))
        assert (lv[2] > lv[0]).any(axis=0).all()


def test_tints_are_each_grounds_own_and_plain_where_nothing_is_worn():
    level = np.zeros((T.SLOTS, 3), np.float32)
    level[0, 0] = level[2, 1] = level[0, 2] = 1.0
    places = np.array([[1, 0, 0.5, 0], [0, 1, 0.5, 0], [0, 0, 0.1, 0]], np.float32)
    tt = G.tints(level, KINDS, places)
    assert np.allclose(tt[0, :3], G.look("ground:grass")["worn"]) and np.allclose(tt[1, :3], G.look("ground:sand")["damp"])
    assert np.allclose(tt[2], (1, 1, 1, 0)) and abs(tt[0, 3] - 0.5) < 1e-6


def test_a_ground_at_level_0_or_1_is_never_touched():
    rng = np.random.default_rng(1)
    for _ in range(300):
        kinds = [str(k) for k in rng.choice(KINDS, 3, replace=False)]
        assert G.shown(G.heights((0.0, 1.0, 0.0), rng.random(3), kinds), kinds) == [0.0, 1.0, 0.0], kinds


def test_stones_stand_out_of_the_sand():
    kinds = ["sand", "rock"]
    low = G.shown(G.heights((0.5, 0.5), (0.5, 0.05), kinds), kinds)
    high = G.shown(G.heights((0.5, 0.5), (0.5, 0.95), kinds), kinds)
    assert low[0] > 0.9 and high[1] > 0.9


def test_vary_is_the_worlds_and_differs_from_place_to_place():
    Y, X = np.mgrid[0:120, 0:120] * 0.5
    v = G.vary(X, Y)
    assert v.shape == (120, 120, 4) and v.min() >= 0.0 and v.max() <= 1.0
    assert np.array_equal(v[30:60, 40:90], G.vary(X[30:60, 40:90], Y[30:60, 40:90]))
    assert (v.reshape(-1, 4).std(axis=0) > 0.08).all()


def test_the_nodes_work_out_the_plain_formula(bpy_mod):
    """``ground_looks.stand`` in nodes = ``core.ground_looks.heights``, at 400 random points with all eight kinds."""
    from fresing_render.blender import ground_looks as BG
    bpy = bpy_mod
    rng = np.random.default_rng(7)
    n = 400
    level, h = rng.random((n, 8)), rng.random((n, 8))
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
    base = G.bases(level.T, KINDS).T
    lv = [got(f"l{k}", base[:, k]) for k in range(8)]
    hh = [got(f"h{k}", h[:, k]) for k in range(8)]
    geo = b.new("NodeGroupInput").outputs[0]
    for k, s in enumerate(BG.stand(b, lv, hh, KINDS)):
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
    want = np.array([G.heights(level[i], h[i], KINDS) for i in range(n)])
    assert np.abs(have - want).max() < 2e-4


# ----------------------------------------------------------------------------------- the small things near the camera

def _site(bpy, *dabs):
    from fresing_render.blender import maker_terrain as MT
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    MT.remove(sc, put_back=False)
    MT.make(sc, 40.0, 40.0, 0.5)
    for slot, x, y, r in dabs:
        MT.current(sc).paint_dab(slot, x, y, r, amount=1.0)
    MT.update(sc)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return MT, sc, cam


def test_pieces_come_and_go_with_the_terrain(bpy_mod):
    from fresing_render.blender import ground_pieces as GP
    MT, sc, _cam = _site(bpy_mod)
    ob = GP.find(sc)
    assert ob is not None and ob.hide_select and len(ob.data.vertices) == 0        # all of it worked out, none saved
    assert GP.find(sc) not in MT.tiles(sc) and len([o for o in sc.objects if o.get(GP.TAG)]) == 1
    MT.make(sc, 30.0, 30.0, 0.5)
    assert len([o for o in sc.objects if o.get(GP.TAG)]) == 1
    MT.remove(sc, put_back=False)
    assert GP.find(sc) is None and not [o for o in bpy_mod.data.objects if o.get(GP.TAG)]
    assert not [ng.name for ng in bpy_mod.data.node_groups if ng.name.startswith(GP.OBJ)]


def test_pieces_are_made_for_a_render_and_gone_before_a_save_or_an_undo(bpy_mod, tmp_path):
    from fresing_render.blender import ground_pieces as GP
    _MT, sc, _cam = _site(bpy_mod, (2, 0.0, 0.0, 6.0))
    ob = GP.find(sc)
    ng = ob.modifiers[0].node_group
    assert len(ng.nodes) == 1                                       # painting makes none
    assert GP.ready(sc) and len(ng.nodes) > 100 and ob.modifiers[0].node_group == ng
    kept = ng.nodes[0]
    assert GP.ready(sc) and ng.nodes[0] == kept                     # the same grounds: the same nodes
    me = ob.evaluated_get(bpy_mod.context.evaluated_depsgraph_get()).data
    assert me is None or len(me.vertices) == 0                      # the view shows the plain ground
    GP.plain()
    assert len(ng.nodes) == 1 and GP.ready(sc) and len(ng.nodes) > 100
    for name in ("save_pre", "undo_pre", "redo_pre"):
        assert (name, GP.plain) in GP._HANDLERS
    # a render Blender starts itself makes nothing (made inside its start they stopped Blender)
    GP.plain()
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 32, 18, 100
    sc.cycles.device, sc.cycles.samples, r.filepath = "CPU", 1, str(tmp_path / "plain.png")
    bpy_mod.ops.render.render(write_still=True)
    assert len(ng.nodes) == 1


def test_only_a_copy_that_leaves_the_pc_holds_the_apps_pictures(bpy_mod):
    from fresing_render.blender import ground_looks as BG
    _site(bpy_mod, (2, 0.0, 0.0, 6.0))
    mine = [im for im in bpy_mod.data.images if im.get(BG.TILE)]
    assert mine and not any(im.packed_file for im in mine)
    paths = [im.filepath for im in mine]
    with BG.taken_along() as n:
        assert n > 0 and sum(im.packed_file is not None for im in mine) == n
    assert not any(im.packed_file for im in mine) and [im.filepath for im in mine] == paths
