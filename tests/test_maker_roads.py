"""Task 0629b: the roads in the scene (blender/maker_roads.py) – one ribbon per ribbon road, tagged, unselectable, its
markings from UVs and attributes (no picture, no driver), the ground faces under it hidden and none missing (also at a
T-junction's mouth), the ribbons emptied at a save and written again (save, open, refill), undo read back, the hook from
the terrain's writes, and the walks that must leave them out (clash check, Place the machine, Structure and the
sorting, the travel check). Blender as a Python module (no undo stack: undo is done by hand here, as Blender does it;
``tests/roads_undo_child.py`` does a real Ctrl+Z in a real Blender).

    ~/venv/bin/python -m pytest -q tests/test_maker_roads.py
"""

from __future__ import annotations

import os
import re
import subprocess

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import roads as R  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def MR():
    from fresing_render.blender import maker_roads
    return maker_roads


def _scene():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    MR().forget()
    panel_cache.drop()
    return bpy.context.scene


def _roads(sc):
    MT().set_up_test(sc)
    MR().set_up_test(sc)
    return MT().current(sc)


def _shapes(sc) -> dict:
    out = {}
    for ob in MR().ribbons(sc):
        me = ob.data
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        out[str(ob[MR().TAG])] = co.tobytes() + str(tuple(ob.location)).encode()
    return out


def _hidden(sc) -> dict:
    out = {}
    for ob in MT().tiles(sc):
        a = ob.data.attributes.get(MR().HIDE)
        if a is None or not len(ob.data.polygons):
            continue
        v = np.zeros(len(ob.data.polygons), bool)
        a.data.foreach_get("value", v)
        out[ob.name] = v.tobytes()
    return out


# ---------------------------------------------------------------------------------------------------- ribbons

def test_one_ribbon_per_road_tagged_unselectable_in_its_collection():
    sc = _scene()
    _roads(sc)
    coll = MR().collection(sc)
    assert coll is not None and coll.get(MR().COLL_TAG)
    assert coll.name in {c.name for c in MT().collection(sc).children}
    obs = MR().ribbons(sc)
    assert sorted(str(ob[MR().TAG]) for ob in obs) == ["Country road", "Side street", "Street"]
    for ob in obs:
        assert ob.hide_select
        assert MR().is_ribbon(ob)
        assert ob.get("fr_kind") is None and ob.get("fr_env") is None
        assert len(ob.data.polygons) > 50
        assert [m.name for m in ob.data.materials] == list(MR().MAT_NAMES)
        assert ob.animation_data is None or not ob.animation_data.drivers
        assert ob.data.uv_layers.get("UVMap") is not None
        a = ob.data.attributes.get(MR().MARK)
        assert a is not None and a.domain == "POINT"
        assert ob[MR().HALF] == pytest.approx(MT().current(sc).stamp(ob[MR().TAG]).half)
    style = {str(ob[MR().TAG]): ob[MR().STYLE] for ob in obs}
    assert style == {"Street": MR().STYLES["centre"], "Side street": MR().STYLES["centre"],
                     "Country road": MR().STYLES[R.KINDS["road"].markings]}


def test_markings_need_no_picture_and_no_driver():
    sc = _scene()
    _roads(sc)
    for name in MR().MAT_NAMES:
        mt = bpy.data.materials[name]
        kinds = {n.bl_idname for n in mt.node_tree.nodes}
        assert "ShaderNodeTexImage" not in kinds
        assert mt.animation_data is None or not mt.animation_data.drivers
    asphalt = bpy.data.materials[MR().MAT_NAMES[0]]
    names = {n.attribute_name for n in asphalt.node_tree.nodes if n.bl_idname == "ShaderNodeAttribute"}
    assert {MR().STYLE, MR().HALF, MR().MARK} <= names


def test_uvs_are_offset_and_station_and_the_mouth_has_no_edge_line():
    sc = _scene()
    t = _roads(sc)
    ob = next(o for o in MR().ribbons(sc) if o[MR().TAG] == "Street")
    me = ob.data
    uv = np.zeros(len(me.loops) * 2, np.float32)
    me.uv_layers["UVMap"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    road = t.stamp("Street")
    assert uv[:, 0].min() == pytest.approx(-road.edge, abs=1e-4)
    assert uv[:, 0].max() == pytest.approx(road.edge, abs=1e-4)
    assert uv[:, 1].min() == pytest.approx(0.0, abs=1e-4)
    assert uv[:, 1].max() == pytest.approx(road.line().length, abs=1e-3)
    mark = np.zeros(len(me.vertices), np.float32)
    me.attributes[MR().MARK].data.foreach_get("value", mark)
    assert 0 < int((mark == 0).sum()) < len(mark) // 4          # the mouth only


def test_the_ground_under_a_ribbon_is_hidden_and_never_missing_nor_seen():
    sc = _scene()
    _roads(sc)
    assert MR().hidden_count(sc) > 3000
    for ob in MT().tiles(sc):
        if ob.data.attributes.get(MR().HIDE) is not None:
            mod = ob.modifiers.get(MR().HOLE_MOD)
            assert mod is not None and mod.node_group.name == MR().HOLE_GROUP
    assert MR().ground_missing(sc) == 0
    assert MR().ground_through(sc) < 0.0              # the ground stays under every ribbon, the mouth included


def test_a_skewed_mouth_keeps_the_main_carriageway_and_meets_it():
    """The side street joins at a slant: the main road's carriageway is its own up to its edge (no kerb or pavement of
    the side road sticks into it), and the side road's ribbon ends on that edge (no ground between them)."""
    sc = _scene()
    t = _roads(sc)
    main, side = t.stamp("Street"), t.stamp("Side street")
    end = side.line().xy[-1]
    sm = main.locate(np.array([end[0]]), np.array([end[1]]), far=1e9)[0][0]
    worst = 0.0
    for ds in np.linspace(-7.0, 7.0, 57):
        for oo in (-main.half + 0.05, -main.half + 0.3, -main.half + 1.0):
            P = main.place(np.array([sm + ds]), np.array([oo]))
            hz = t.height_fine(P[:, 0], P[:, 1])[0]
            worst = max(worst, abs(hz - main.section(np.array([sm + ds]), np.array([oo]))[0]))
    assert worst < 1e-3, worst
    m = R.mesh(side, R.roads(t), t)
    co = m["co"].reshape(-1, 3)
    last = co[-13:]       # the end row: one point per column (13)
    far = R.edge_in(side.ends[1], last[:, 0], last[:, 1])
    u = m["uv"][-13:, 0]
    carr = np.abs(u) <= side.half + 1e-6
    assert np.allclose(far[carr], R.JOIN_IN, atol=2e-3)         # the carriageway 5 cm inside the main road's edge
    assert np.allclose(far[~carr], -R.MITRE_OUT, atol=2e-3)     # kerb and pavement right at it


def test_painted_roads_get_no_ribbon_and_a_removed_road_loses_its_ribbon():
    sc = _scene()
    _roads(sc)
    MR().change(sc, "Country road", surface="paint")
    assert sorted(str(ob[MR().TAG]) for ob in MR().ribbons(sc)) == ["Side street", "Street"]
    MR().remove(sc, "Side street")
    assert [str(ob[MR().TAG]) for ob in MR().ribbons(sc)] == ["Street"]
    assert MR().ground_missing(sc) == 0
    assert "FR road Side street" not in bpy.data.objects


def test_a_drag_rewrites_only_what_it_touched_in_place():
    sc = _scene()
    t = _roads(sc)
    before = _shapes(sc)
    meshes = {str(ob[MR().TAG]): ob.data.name for ob in MR().ribbons(sc)}
    x, y = t.stamp("Country road").points[1]
    MR().drag_point(sc, "Country road", 1, (x, y + 2.0))
    after = _shapes(sc)
    assert after["Country road"] != before["Country road"]
    assert after["Street"] == before["Street"] and after["Side street"] == before["Side street"]
    assert {str(ob[MR().TAG]): ob.data.name for ob in MR().ribbons(sc)} == meshes   # the same datablocks
    assert MR().ground_missing(sc) == 0


def test_a_refusal_changes_nothing():
    sc = _scene()
    _roads(sc)
    before, hid = _shapes(sc), _hidden(sc)
    with pytest.raises(T.TerrainError):
        MR().join(sc, "Street", 0, "Street")
    assert _shapes(sc) == before and _hidden(sc) == hid


# ---------------------------------------------------------------------------------------------------- the hook

def test_the_hook_writes_holes_and_ribbons_when_the_terrain_fills_its_tiles():
    """``maker_terrain._sync_tiles`` / the refill call ``AFTER_UPDATE`` for the tiles they fill: emptied tiles and
    ribbons come back the same."""
    sc = _scene()
    _roads(sc)
    want, hid = _shapes(sc), _hidden(sc)
    assert MR().on_tiles in MT().AFTER_UPDATE
    MT().save_pre()
    MR().save_pre()
    assert all(MR()._empty(ob) for ob in MR().ribbons(sc))
    MT().forget()
    MR().forget()
    MT().refill_empty()
    assert _shapes(sc) == want
    assert _hidden(sc) == hid


def test_a_brush_stroke_over_a_road_redraws_its_ribbon_on_the_ground():
    sc = _scene()
    t = _roads(sc)
    road = t.stamp("Country road")
    x, y = road.line().at(np.array([60.0]))[0][0]
    before = _shapes(sc)
    t.paint_dab(2, x, y, 4.0)                          # paint only: the corridor does not move
    MT().update(sc)
    assert _shapes(sc)["Country road"] == before["Country road"]
    MR().pin(sc, "Country road", 1, float(road.levels[len(road.levels) // 2]) + 0.8)
    assert _shapes(sc)["Country road"] != before["Country road"]
    assert MR().ground_missing(sc) == 0


# ---------------------------------------------------------------------------------------------------- saving, undo

def test_save_empties_the_ribbons_and_writes_them_again(tmp_path):
    sc = _scene()
    _roads(sc)
    want, check = _shapes(sc), MR().check_test(sc)
    p = str(tmp_path / "roads.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    assert _shapes(bpy.context.scene) == want                       # save_post wrote them again
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    assert _shapes(sc) == want
    assert MR().check_test(sc) == check
    assert MR().ground_missing(sc) == 0


def test_the_saved_file_holds_empty_ribbons(tmp_path):
    sc = _scene()
    _roads(sc)
    p = str(tmp_path / "roads.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p, copy=True)
    with bpy.data.libraries.load(p, link=True) as (src, dst):
        dst.meshes = [n for n in src.meshes if n.startswith("FR road ")]
    sizes = {me.name: len(me.vertices) for me in dst.meshes}
    for me in dst.meshes:
        bpy.data.meshes.remove(me)
    for lib in list(bpy.data.libraries):
        bpy.data.libraries.remove(lib)
    assert len(sizes) == 3 and set(sizes.values()) == {0}


def test_undo_by_hand_reads_the_roads_back():
    """What undo does, by hand: the tiles, the ribbons and the collection's settings go back to an earlier step, then
    ``undo_post`` runs: the roads read back from the terrain's store, an emptied ribbon written again."""
    sc = _scene()
    t = _roads(sc)
    meta0 = MT().collection(sc)[MT().META]
    store0 = {k: MT().collection(sc)[k] for k in MT().collection(sc).keys() if k.startswith("fr_")}
    shapes0 = _shapes(sc)
    MR().drag_point(sc, "Side street", 0, tuple(np.add(t.stamp("Side street").points[0], (3.0, 0.0))))
    assert _shapes(sc) != shapes0
    for k, v in store0.items():
        MT().collection(sc)[k] = v
    MT().collection(sc)[MT().META] = meta0
    MT().forget()
    MR().forget()
    MT().refill_empty()
    t2 = MT().current(sc)
    assert t2.stamp("Side street").points == MT().current(sc).stamp("Side street").points
    # a ribbon that came back empty is written again
    ob = next(o for o in MR().ribbons(sc) if o[MR().TAG] == "Street")
    ob.data.clear_geometry()
    MT().undo_post()
    MR().undo_post()
    assert not MR()._empty(ob)


def test_real_undo_and_redo_in_a_real_blender(tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "roads_undo_child.py"),
                        "--", REPO, str(tmp_path)], capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+) ?(.*)$", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    assert len(checks) >= 14, out[-3000:]
    bad = [c for c in checks if c[1] != "ok"]
    assert done.group(1) == "0" and not bad, (bad, done.group(2), out[-3000:])


# ---------------------------------------------------------------------------------------------------- the walks

def test_the_walks_leave_the_ribbons_out():
    from fresing_render.blender import build, clash, logic, panel_cache, place, travel_check
    sc = _scene()
    root = bpy.data.objects.new("Machine", None)
    root[build.PROP_ROOT] = True
    root[build.PROP_NAME] = "Machine"
    sc.collection.objects.link(root)
    me = bpy.data.meshes.new("Machine body")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)])
    part = bpy.data.objects.new("Machine body", me)
    part[build.PROP_KIND] = "part"
    part[build.PROP_NAME] = "Machine body"
    part.parent = root
    sc.collection.objects.link(part)
    _roads(sc)
    panel_cache.drop()
    ribs = {ob.name for ob in MR().ribbons(sc)}
    assert len(ribs) == 3
    assert {ob.name for ob in build.iter_parts(sc)} == {part.name}
    assert not ribs & {ob.name for ob in clash.objects(sc)}
    tree = logic.Tree(sc)
    assert not ribs & {o.name for kids in tree.kids.values() for o in kids}
    assert not ribs & set(tree.kids)
    assert [r.name for r in build.model_roots(sc)] == [root.name]
    assert not ribs & {o.name for o in place._meshes(sc, root)}
    assert not {m.name for m in bpy.data.materials if m.name in MR().MAT_NAMES} & {
        getattr(i[2], "name", "") for i in travel_check.stamped(sc)}
    assert all(ob.get("fr_lib") is None for ob in bpy.data.objects if ob.name in ribs)
