"""Task 0628b: plants and rocks in Blender (blender/maker_scatter.py) – layers with their objects, points rewritten only
where a dab changed them, the same plants after save + open and after an undo's read-back, the project kept small,
culling to the camera, the view shapes, grass made near the camera without shimmer, a picker prop scattered with its
``fr_lib`` stamp (the travel check lists it; its grey box and Leave out are put back), refusals in words, a project
without plants.

    ~/venv/bin/python -m pytest -q tests/test_maker_scatter.py
"""

from __future__ import annotations

import json
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import scatter as S  # noqa: E402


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


def MS():
    from fresing_render.blender import maker_scatter
    return maker_scatter


def _scene():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    MS().forget()
    panel_cache.drop()
    return bpy.context.scene


def _site(sc, size=120.0):
    return MT().make(sc, size, size, 0.5)


def _camera(sc, at=(0.0, -70.0, 8.0), rot=(80.0, 0.0, 0.0)):
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.location = at
    cam.rotation_euler = tuple(math.radians(v) for v in rot)
    return cam


def _instances(sc) -> dict:
    """{layer id: [(source object's name, x, y, z)]} of the plants as drawn now (the 3D view's depsgraph)."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    out = {}
    for d in dg.object_instances:
        if d.is_instance and d.parent is not None and MS().is_plants(d.parent.original):
            t = d.matrix_world.translation
            out.setdefault(d.parent.original[MS().TAG], []).append((d.instance_object.original.name, t.x, t.y, t.z))
    return out


def _points(sc, lid):
    return {k: v.copy() for k, v in MS().layer_points(sc, lid).items()}


def _same(a, b):
    return len(a["x"]) == len(b["x"]) and all(np.array_equal(a[k], b[k]) for k in a)


def _mesh_points(ob):
    co = np.zeros(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


# ------------------------------------------------------------------------------------------------ layers


def test_a_layer_has_its_object_its_channel_and_its_settings_saved_as_json():
    sc = _scene()
    t = _site(sc)
    ly = MS().add_layer(sc, "broadleaf")
    coll = MS().collection(sc)
    assert coll is not None and coll.name == "FR plants"
    data = json.loads(coll[MS().COLL_TAG])
    assert data["format"] == S.FORMAT and data["layers"][0]["kind"] == "broadleaf"
    ob = MS().layer_object(sc, ly.id)
    assert ob.name == "FR plants Broadleaf trees" and ob.hide_select and ob.get("fr_kind") is None
    assert ob.modifiers[0].name == MS().MOD and ob.modifiers[0].node_group.name == MS().GROUP
    assert ly.channel in t.channels and len(ob.data.vertices) == 0          # nothing painted: nothing grows
    MS().paint(sc, ly.id, 10.0, 10.0, 20.0)
    assert MS().count(sc, ly.id) > 3 and len(ob.data.vertices) == MS().count(sc, ly.id)
    assert {a.name for a in ob.data.attributes} >= {"fr_yaw", "fr_scale", "fr_var", "fr_up"}
    tile = MT().tiles(sc)[0]
    assert ("fr_tc_" + ly.channel) in tile.data.attributes                  # grass reads the channel from the tiles


def test_remove_takes_the_painting_the_object_and_its_mesh():
    sc = _scene()
    t = _site(sc)
    a = MS().add_layer(sc, "bush")
    b = MS().add_layer(sc, "boulder")
    MS().paint(sc, a.id, 0.0, 0.0, 15.0)
    MS().paint(sc, b.id, 0.0, 0.0, 15.0)
    keep = _points(sc, b.id)
    me = MS().layer_object(sc, a.id).data.name
    assert MS().remove_layer(sc, a.id)
    assert a.channel not in t.channels and MS().layer_object(sc, a.id) is None and me not in bpy.data.meshes
    assert [ly.id for ly in MS().layers(sc)] == [b.id] and _same(keep, _points(sc, b.id))
    assert not MS().remove_layer(sc, a.id)
    assert [d["id"] for d in json.loads(MS().collection(sc)[MS().COLL_TAG])["layers"]] == [b.id]


def test_refusals_in_words_and_nothing_changes():
    sc = _scene()
    with pytest.raises(S.ScatterError, match="terrain"):
        MS().add_layer(sc, "bush")                                          # no ground yet
    _site(sc)
    with pytest.raises(S.ScatterError):
        MS().add_layer(sc, "palm")
    ly = MS().add_layer(sc, "bush")
    with pytest.raises(S.ScatterError):
        MS().change_layer(sc, ly.id, density=2.0)
    with pytest.raises(S.ScatterError, match="Grass"):
        MS().change_layer(sc, ly.id, kind="grass")
    assert MS().layers(sc)[0].density == 1.0
    for k in range(S.MAX_LAYERS - 1):
        MS().add_layer(sc, "stones")
    with pytest.raises(S.ScatterError, match="at most"):
        MS().add_layer(sc, "stones")


def test_change_shuffle_and_size_rewrite_the_layer():
    sc = _scene()
    _site(sc)
    ly = MS().add_layer(sc, "bush")
    MS().paint(sc, ly.id, 0.0, 0.0, 20.0)
    before = _points(sc, ly.id)
    assert MS().change_layer(sc, ly.id, seed=7)
    after = _points(sc, ly.id)
    assert not _same(before, after) and len(_mesh_points(MS().layer_object(sc, ly.id))) == len(after["x"])
    MS().change_layer(sc, ly.id, size=(2.0, 3.0), name="Big bushes")
    p = _points(sc, ly.id)
    assert p["scale"].min() >= 2.0 and MS().layer_object(sc, ly.id).name == "FR plants Big bushes"
    MS().change_layer(sc, ly.id, density=0.0)
    assert MS().count(sc, ly.id) == 0 and len(MS().layer_object(sc, ly.id).data.vertices) == 0


def test_a_dab_changes_only_its_tiles_points_and_only_its_layer_is_written():
    sc = _scene()
    t = _site(sc)
    a = MS().add_layer(sc, "stones")
    b = MS().add_layer(sc, "bush")
    MS().paint(sc, a.id, 0.0, 0.0, 60.0)
    MS().paint(sc, b.id, 0.0, 0.0, 60.0)
    before_a, before_b = _points(sc, a.id), _points(sc, b.id)
    k = int(np.argmin(np.hypot(before_a["x"] - 20.0, before_a["y"] - 20.0)))
    ex, ey = float(before_a["x"][k]), float(before_a["y"][k])
    written = []
    real = MS().write
    MS().write = lambda scene, lid: written.append(lid) or real(scene, lid)
    try:
        MS().paint(sc, a.id, ex, ey, 3.0, erase=True)
    finally:
        MS().write = real
    assert written == [a.id]
    after = _points(sc, a.id)
    gone = [(x, y) for x, y in zip(before_a["x"], before_a["y"])
            if not np.any((after["x"] == x) & (after["y"] == y))]
    assert gone and all(math.hypot(x - ex, y - ey) < 3.0 for x, y in gone)
    assert len(after["x"]) == len(before_a["x"]) - len(gone)               # nothing else moved, nothing came
    assert _same(before_b, _points(sc, b.id))
    assert MS().TIMES["core"] < 0.5


# ------------------------------------------------------------------------------------------------ save, open, undo


def test_same_plants_after_save_and_open_and_the_saved_points_are_empty(tmp_path):
    sc = _scene()
    MT().set_up_test(sc)
    ids = MS().set_up_test(sc)
    before = {lid: _points(sc, lid) for lid in ids.values()}
    assert sum(len(p["x"]) for p in before.values()) > 50
    shapes = {me.name: len(me.vertices) for me in MS()._shape_meshes()}
    assert len(shapes) >= 18 and all(shapes.values())          # task 0628b: the app's own shapes, tagged
    MS().save_pre()
    assert all(len(ob.data.vertices) == 0 for ob in MS().layer_objects(sc).values())   # what a file holds
    assert all(len(me.vertices) == 0 for me in MS()._shape_meshes())                  # ... the shapes too
    MS().save_post()
    assert all(len(ob.data.vertices) == len(before[lid]["x"]) for lid, ob in MS().layer_objects(sc).items())
    assert {me.name: len(me.vertices) for me in MS()._shape_meshes()} == shapes
    path = str(tmp_path / "plants.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert all(len(ob.data.vertices) == len(before[lid]["x"]) for lid, ob in MS().layer_objects(sc).items())
    assert os.path.getsize(path) < 1.2e6                        # (the test project's bound, tests/test_compat_projects)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert {me.name: len(me.vertices) for me in MS()._shape_meshes()} == shapes          # made again at open
    assert all(me.materials and all(me.materials) for me in MS()._shape_meshes())
    obs = MS().layer_objects(sc)
    for lid, p in before.items():
        assert _same(p, _points(sc, lid)), lid
        if not S.KINDS[MS().live(sc).layer(lid).kind].dense:
            assert np.array_equal(_mesh_points(obs[lid]), np.stack([p["x"], p["y"], p["z"]], 1).astype(np.float32))


def test_a_project_with_plants_stays_small(tmp_path):
    sc = _scene()
    t = _site(sc, 200.0)
    ly = MS().add_layer(sc, "stones")
    MS().paint(sc, ly.id, 0.0, 0.0, 120.0)
    assert MS().count(sc, ly.id) > 3000
    path = str(tmp_path / "small.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    with_plants = os.path.getsize(path)
    ob = MS().layer_object(sc, ly.id)
    n = len(ob.data.vertices)
    MS().save_pre()
    MS().save_post()
    assert len(ob.data.vertices) == n
    # what the points would cost if they were saved: 7 numbers a point
    assert with_plants < 40e6 and n * 28 > 0.08e6
    bpy.ops.wm.open_mainfile(filepath=path)
    assert MS().count(bpy.context.scene, ly.id) == n


def test_undo_reads_the_plants_back_from_the_terrain():
    """Undo replaces the terrain's meshes: the next read works the plants out again (as ``undo_post`` leaves it)."""
    sc = _scene()
    _site(sc)
    ly = MS().add_layer(sc, "bush")
    MS().paint(sc, ly.id, 5.0, 5.0, 20.0)
    before = _points(sc, ly.id)
    ob = MS().layer_object(sc, ly.id)
    ob.data.clear_geometry()                       # as a stale undo step could leave it
    MT().undo_post()
    MS().undo_post()
    assert MT().current(sc) is not None            # the read calls the hook: worked out and written again
    assert _same(before, _points(sc, ly.id)) and len(ob.data.vertices) == len(before["x"])


def test_the_ground_taken_away_and_made_again():
    sc = _scene()
    _site(sc)
    ly = MS().add_layer(sc, "bush")
    MS().paint(sc, ly.id, 0.0, 0.0, 20.0)
    MT().remove(sc)
    ob = MS().layer_object(sc, ly.id)
    assert len(ob.data.vertices) == 0 and MS().problem(sc) and [x.id for x in MS().layers(sc)] == [ly.id]
    t = _site(sc)
    assert ly.channel in t.channels and MS().count(sc, ly.id) == 0          # the layer stays, its painting is gone
    MS().paint(sc, ly.id, 0.0, 0.0, 20.0)
    assert MS().count(sc, ly.id) > 0 and len(ob.data.vertices) == MS().count(sc, ly.id)


def test_damaged_or_newer_plants_are_refused_in_words_and_kept():
    sc = _scene()
    _site(sc)
    MS().add_layer(sc, "bush")
    coll = MS().collection(sc)
    coll[MS().COLL_TAG] = json.dumps({"format": S.FORMAT + 1, "layers": []})
    MS().forget()
    assert MS().live(sc) is None and "newer version" in MS().problem(sc)
    assert json.loads(coll[MS().COLL_TAG])["format"] == S.FORMAT + 1           # never written over
    coll[MS().COLL_TAG] = "{not json"
    assert "damaged" in MS().problem(sc)
    MS().save_pre()
    MS().save_post()


def test_a_project_without_plants_opens_and_saves(tmp_path):
    sc = _scene()
    _site(sc)
    path = str(tmp_path / "ground.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert MS().collection(bpy.context.scene) is None and MS().problem(bpy.context.scene) == ""
    sc = _scene()
    path = str(tmp_path / "nothing.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert MS().layers(bpy.context.scene) == []


# ------------------------------------------------------------------------------------------------ drawing


def test_culled_to_the_camera_and_a_ring_kept_round_it():
    sc = _scene()
    _site(sc)
    ly = MS().add_layer(sc, "stones")
    MS().paint(sc, ly.id, 0.0, 0.0, 60.0)
    n = MS().count(sc, ly.id)
    assert len(_instances(sc)[ly.id]) == n                    # the 3D view: everything (no "Cull in view")
    MS().set_view(sc, cull_in_view=True)
    assert len(_instances(sc)[ly.id]) == n                    # no camera: nothing is culled
    _camera(sc, (0.0, -70.0, 8.0), (80.0, 0.0, 0.0))
    seen = len(_instances(sc).get(ly.id, []))
    assert 0 < seen < n
    _camera(sc, (0.0, -100.0, 8.0), (80.0, 0.0, 180.0))      # looking away from the ground, 40 m off it
    assert len(_instances(sc).get(ly.id, [])) == 0
    _camera(sc, (0.0, 0.0, 2.0), (80.0, 0.0, 180.0))          # standing on it, looking along -y
    near = _instances(sc)[ly.id]
    behind = [p for p in near if p[2] > 8.0]
    assert behind and all(math.hypot(p[1], p[2]) < MS().RING + 1 for p in behind)
    MS().set_view(sc, cull_in_view=False)
    assert len(_instances(sc)[ly.id]) == n


def test_the_view_shows_view_shapes_unless_full_plants_is_ticked():
    sc = _scene()
    _site(sc)
    ly = MS().add_layer(sc, "broadleaf")
    MS().paint(sc, ly.id, 0.0, 0.0, 30.0)
    names = {p[0] for p in _instances(sc)[ly.id]}
    assert names and all(" view " in n for n in names)
    MS().set_view(sc, full_in_view=True)
    assert MS().view_settings(sc) == {"cull_in_view": False, "full_in_view": True}
    names = {p[0] for p in _instances(sc)[ly.id]}
    assert names and all(" detailed " in n or " light " in n for n in names)
    from fresing_render.core import plant_shapes as P
    view = MS().kind_sources(sc, "broadleaf")[2]
    assert all(len(ob.data.polygons) <= P.VIEW_MAX for ob in view.objects)


def test_grass_near_the_camera_only_and_no_shimmer_when_the_camera_moves():
    sc = _scene()
    _site(sc, 200.0)
    ly = MS().add_layer(sc, "grass")
    assert S.KINDS["grass"].dense and len(MS().layer_object(sc, ly.id).data.vertices) == 0
    MS().paint(sc, ly.id, 0.0, 0.0, 100.0)
    _camera(sc, (0.0, -20.0, 1.7), (85.0, 0.0, 0.0))
    a = _instances(sc).get(ly.id, [])
    assert len(a) > 1000
    cam = sc.camera.matrix_world.translation
    assert max(math.dist((p[1], p[2]), (cam.x, cam.y)) for p in a) < MS().THIN_TO + 2
    _camera(sc, (0.05, -20.0, 1.7), (85.0, 0.0, 0.0))
    b = _instances(sc)[ly.id]
    pa = {(round(p[1], 4), round(p[2], 4)) for p in a}
    pb = {(round(p[1], 4), round(p[2], 4)) for p in b}
    assert len(pa & pb) >= 0.97 * min(len(pa), len(pb)), (len(pa), len(pb), len(pa & pb))
    _camera(sc, (0.0, -20.0, 1.7), (85.0, 0.0, 0.0))
    c = _instances(sc)[ly.id]
    assert sorted(a) == sorted(c)                              # back where it was: exactly the same clumps


# ------------------------------------------------------------------------------------------------ picker props


def _prop_item(tmp_path, pass_on=False, licence="Editorial"):
    """A library prop as the asset picker lists it: a .blend holding one 'rock scan' 2 x 1.5 x 1 m."""
    from fresing_render.core import asset_picker as AP
    from fresing_render.core import libraries as LB
    me = bpy.data.meshes.new("Scan")
    v = [(x, y, z) for x in (-1.0, 1.0) for y in (-0.75, 0.75) for z in (0.0, 1.0)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("Rock scan", me)
    path = str(tmp_path / "rock_scan.blend")
    bpy.data.libraries.write(path, {ob})
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    side = LB.sidecar("Rock scan", "prop", "address", licence=licence, pass_on=pass_on)
    return AP.Item(key="address:test/rock_scan", kind="prop", name="Rock scan", source="address",
                   source_label="Test library", licence=licence, file=path, sidecar=side)


def test_a_picker_prop_is_scattered_as_it_is_and_keeps_its_stamp(tmp_path):
    from fresing_render.blender import travel_check
    from fresing_render.core import libraries as LB
    sc = _scene()
    _site(sc)
    item = _prop_item(tmp_path)
    ly = MS().add_prop_layer(sc, item, kind="boulder")
    assert ly.source == "lib:address:test/rock_scan" and ly.name == "Rock scan"
    MS().paint(sc, ly.id, 0.0, 0.0, 25.0)
    n = MS().count(sc, ly.id)
    assert n > 5
    coll = MS().source_collection(sc, ly.id)
    assert coll is not None and LB.STAMP in coll and all(LB.STAMP in ob for ob in coll.objects)
    MS().set_view(sc, full_in_view=True)
    drawn = _instances(sc)[ly.id]
    assert len(drawn) == n and {p[0] for p in drawn} == {"Rock scan"}      # the stamped object itself renders
    MS().set_view(sc, full_in_view=False)
    view = _instances(sc)[ly.id]
    assert len(view) == n and all(p[0].startswith("FR view") for p in view)
    res = travel_check.check(sc, "project")
    assert {r.item.name for r in res.listed} >= {coll.name, "Rock scan"}     # 0512's question lists it
    # a second layer of the same prop uses the same collection (appended once)
    ly2 = MS().add_prop_layer(sc, item, kind="stones")
    assert MS().source_collection(sc, ly2.id) == coll


def test_grey_box_and_leave_out_of_a_scattered_prop_are_put_back(tmp_path):
    from fresing_render.blender import travel_check
    sc = _scene()
    _site(sc)
    ly = MS().add_prop_layer(sc, _prop_item(tmp_path), kind="boulder")
    MS().paint(sc, ly.id, 0.0, 0.0, 25.0)
    MS().set_view(sc, full_in_view=True)
    coll = MS().source_collection(sc, ly.id)
    n_obj = len(bpy.data.objects)
    a = travel_check.apply(sc, "project", "grey")
    mod = MS().layer_object(sc, ly.id).modifiers[MS().MOD]
    stand = MS().get_input(mod, "Detailed")
    assert stand != coll and stand.name.startswith(travel_check.STAND_IN)
    box = stand.objects[0]
    co = _mesh_points(box)
    assert np.allclose(co.max(0) - co.min(0), (2.0, 1.5, 1.0), atol=1e-4) and np.isclose(co[:, 2].min(), 0.0)
    drawn = _instances(sc)[ly.id]
    assert drawn and {p[0] for p in drawn} == {box.name}
    assert not [ob for ob in sc.objects if ob.name.startswith(travel_check.STAND_IN) and ob.parent is None
                and ob.users_collection and ob.users_collection[0] == sc.collection]     # no box at the origin
    a.restore()
    assert MS().get_input(mod, "Detailed") == coll and len(bpy.data.objects) == n_obj
    assert {p[0] for p in _instances(sc)[ly.id]} == {"Rock scan"}
    a = travel_check.apply(sc, "project", "leave")
    assert not _instances(sc).get(ly.id) and len(coll.objects) == 0          # nothing of the prop in the copy
    a.restore()
    assert len(coll.objects) == 1 and len(_instances(sc)[ly.id]) == MS().count(sc, ly.id)
    assert not any(c.name.startswith(travel_check.STAND_IN) for c in bpy.data.collections)


# ------------------------------------------------------------------------------------------------ the test area


def test_set_up_test_twice_gives_the_same_check():
    sc = _scene()
    MT().set_up_test(sc)
    MS().set_up_test(sc)
    a = MS().check_test(sc)
    text = MS().check_text(sc)
    sc = _scene()
    MT().set_up_test(sc)
    MS().set_up_test(sc)
    assert MS().check_test(sc) == a and len(a) == 8 and all(v > 0 for v in a[:5])
    assert "Broadleaf trees" in text and "Grass near the camera" in text


def _model(sc, size=(4.0, 2.0, 3.0), name="Machine"):
    """A model the way the app knows one: a root empty (``fr_root``) with a mesh part under it."""
    from fresing_render.blender import build, panel_cache
    root = bpy.data.objects.new(name, None)
    root[build.PROP_ROOT] = True
    root[build.PROP_NAME] = name
    sc.collection.objects.link(root)
    me = bpy.data.meshes.new(name + " body")
    sx, sy, sz = size
    v = [(x, y, z) for z in (0.0, sz) for y in (-sy / 2, sy / 2) for x in (-sx / 2, sx / 2)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    part = bpy.data.objects.new(name + " body", me)
    part[build.PROP_KIND] = "part"
    part[build.PROP_NAME] = name + " body"
    part.parent = root
    sc.collection.objects.link(part)
    bpy.context.view_layer.update()
    panel_cache.drop()
    return root, part


def test_the_walks_leave_the_plants_out():
    """Structure, the clash check, the model's size and the web 3D page never meet the plants (O8 = later)."""
    from fresing_render.blender import build, clash, logic, panel_cache, web3d
    sc = _scene()
    root, part = _model(sc)
    MT().make(sc, 60.0, 60.0, 1.0)
    for kind in ("bush", "boulder", "grass"):
        ly = MS().add_layer(sc, kind)
        MS().paint(sc, ly.id, 10.0, 10.0, 15.0)
    panel_cache.drop()
    plants = {ob.name for ob in MS().layer_objects(sc).values()}
    sources = {ob.name for c in bpy.data.collections if c.name.startswith("FR ") for ob in c.all_objects
               if not MT().is_tile(ob)}
    assert plants and sources
    out = plants | sources
    assert {ob.name for ob in build.iter_parts(sc)} == {part.name}
    assert not out & {ob.name for ob in clash.objects(sc)}
    tree = logic.Tree(sc)
    assert not out & {o.name for kids in tree.kids.values() for o in kids} and not out & set(tree.kids)
    assert [r.name for r in build.model_roots(sc)] == [root.name] and panel_cache.part_count(sc) == 1
    parts, marks = web3d.objects(sc)
    assert not out & {o.name for o in parts + marks}
    assert not out & {o.name for o in web3d.appearing(sc, parts)}
    mn, mx = build.world_bounds(list(build.iter_parts(sc)))
    assert float(mx[0] - mn[0]) == pytest.approx(4.0)
