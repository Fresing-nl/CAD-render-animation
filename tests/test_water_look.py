"""Task 1035i: a picked water on a lake, a pond, a river and the sea – its material, its two small pictures, what copies it,
and that nothing at all changes until one is picked. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_water_look.py
"""

from __future__ import annotations

SECS = 75      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import water as W  # noqa: E402
from fresing_render.core import water_kinds as K  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    MT().register()
    MW().register()
    yield
    MW().unregister()
    MT().unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def MW():
    from fresing_render.blender import maker_water
    return maker_water


def L():
    from fresing_render.blender import water_look
    return water_look


def _site():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    MW().forget()
    panel_cache.drop()
    sc = bpy.context.scene
    MT().set_up_test(sc)
    return sc, MW().set_up_test(sc)


def look(sc, bid):
    return MW().objects(sc)[bid].data.materials[0]


def about(mat):
    nt = mat.node_tree
    vals = [round(v, 5) for n in nt.nodes for i in n.inputs if hasattr(i, "default_value")
            for v in (i.default_value if hasattr(i.default_value, "__len__") and not isinstance(i.default_value, str)
                      else [i.default_value]) if isinstance(v, (int, float))]
    return [n.bl_idname for n in nt.nodes], len(nt.links), vals


def outs(mat):
    return [n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial"]


def feeds(sock) -> set:
    """Every node a socket is fed by."""
    todo, seen = [ln.from_node for ln in sock.links], set()
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n)
            todo += [ln.from_node for i in n.inputs for ln in i.links]
    return seen


def test_nothing_changes_until_one_is_picked_and_back_again():
    sc, t = _site()
    was, data = about(look(sc, "lake 1")), t.to_data()[0]
    assert all("look" not in s for s in data["stamps"])                         # not one word more in a project
    assert L().TAG not in look(sc, "lake 1")
    MW().move(sc, "lake 1", look=K.pick("ALPINE").text())
    mat = look(sc, "lake 1")
    assert mat[L().TAG] and len(outs(mat)) == 2
    assert tuple(mat["fr_deep"]) == pytest.approx(K.pick("ALPINE").optics().deep)
    assert L().TAG not in look(sc, "pond 1")                                    # only the one that was picked
    MW().move(sc, "lake 1", look="")
    assert about(look(sc, "lake 1")) == was
    assert MT().current(sc).to_data()[0]["stamps"] == data["stamps"]


def test_a_picked_water_is_kept_with_the_terrain():
    from fresing_render.core import terrain as T
    sc, t = _site()
    text = K.pick("PEAT", 1.5, K.Cover(leaves=0.2)).text()
    MW().move(sc, "pond 1", look=text)
    again = T.Terrain.from_data(*MT().current(sc).to_data())
    assert again.stamp("pond 1").look == text and K.read(text).clear == 1.5


def test_the_same_material_stays_while_nothing_of_the_water_changes():
    sc, t = _site()
    MW().move(sc, "lake 1", look=K.pick("CANAL").text())
    first = look(sc, "lake 1")
    MW().refresh(sc)
    assert look(sc, "lake 1") == first
    MW().move(sc, "lake 1", look=K.pick("CANAL", 2.0).text())
    assert look(sc, "lake 1")[L().TAG] != "" and tuple(look(sc, "lake 1")["fr_deep"]) != pytest.approx(
        K.pick("CANAL").optics().deep)


def test_a_river_that_changes_reads_its_water_from_a_small_map():
    sc, t = _site()
    MW().move(sc, "river 1", look=K.pick("SPRING", stops=((0.0, "SPRING", 0.0), (1.0, "FLOOD", 0.0))).text())
    ims = [n.image for n in look(sc, "river 1").node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"]
    assert len(ims) == 2 and all(i.is_float and i.packed_file for i in ims)
    im = next(i for i in ims if i.name.endswith(" a"))
    a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)
    clear, brown = K.pick("SPRING").optics().deep, K.pick("FLOOD").optics().deep
    row = a[a.shape[0] // 2]
    assert row[0, :3] == pytest.approx(clear, abs=0.01) and row[-1, :3] == pytest.approx(brown, abs=0.01)
    assert float(np.abs(np.diff(row[:, :3], axis=0)).max()) < 0.12 * max(brown)              # nowhere a line


def test_a_change_of_the_river_changes_the_lake_it_runs_into():
    sc, t = _site()
    lake = t.stamp("lake 1")
    x, y = lake.seed
    MW().move(sc, "lake 1", look=K.pick("ALPINE").text())
    plain = look(sc, "lake 1")[L().TAG]
    r = W.River(points=((x - 26, y + 3), (x - 12, y + 1), (x, y)), levels=(lake.level + 0.5, lake.level + 0.2, lake.level),
                width=3.0, depth=0.5, into="lake 1", id="river 2", look=K.pick("FLOOD").text())
    MW().add(sc, r)
    met = look(sc, "lake 1")
    assert met[L().TAG] != plain
    assert any(n.bl_idname == "ShaderNodeTexImage" for n in met.node_tree.nodes)
    with_flood = met[L().TAG]
    MW().move(sc, "river 2", look=K.pick("PEAT").text())
    assert look(sc, "lake 1")[L().TAG] not in (plain, with_flood)


@pytest.mark.parametrize("on", K.COVERS)
def test_what_lies_on_the_water_is_in_both_engines_pictures(on):
    sc, t = _site()
    MW().move(sc, "pond 1", look=K.pick("CANAL", cover=K.Cover()).text())
    bare = {o.target: len(feeds(o.inputs["Surface"])) for o in outs(look(sc, "pond 1"))}
    assert set(bare) == {"ALL", "CYCLES"}
    assert look(sc, "pond 1").surface_render_method == "BLENDED"       # dithered, EEVEE shows the bed without the water's colour
    MW().move(sc, "pond 1", look=K.pick("CANAL", cover=K.Cover(**{on: 0.4})).text())
    more = {o.target: len(feeds(o.inputs["Surface"])) for o in outs(look(sc, "pond 1"))}
    assert all(more[k] > bare[k] for k in bare)


def test_moving_water_and_falls_wear_the_same_water():
    from fresing_render.blender import maker_falls_look, moving_water_look
    sc, t = _site()
    MW().move(sc, "river 1", look=K.pick("PEAT").text())
    river = look(sc, "river 1")
    a = moving_water_look.water(river, "a patch")
    assert len(outs(a)) == 2
    for o in outs(a):
        fed = feeds(o.inputs["Surface"])
        assert any(n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "fr_sc" for n in fed)     # its mud in both
        assert not any(n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "fr_depth" for n in fed)
    b = maker_falls_look.water(river, "k", "a fall")
    assert len(outs(b)) == 2
    for o in outs(b):
        assert any(n.bl_idname == "ShaderNodeAttribute" and n.attribute_name.startswith("fr_fall") for n in feeds(o.inputs["Surface"]))


def _sea(sc, **more):
    from fresing_render.blender import world
    s = sc.fresing
    s.env_detail, s.background = "DETAILED", "SEA"
    s.sea_moving = s.sea_foam = True
    for k, v in more.items():
        setattr(s, k, v)
    world.apply(sc, s)
    from fresing_render.blender import underwater
    return underwater.sea_object().data.materials[0]


@pytest.mark.parametrize("kind", ["CUSTOM", "NORTH_SEA"])
def test_the_sea_wears_it_too_and_takes_it_off_again(kind):
    from fresing_render.blender import sea_settings, underwater
    sc, t = _site()
    if kind != "CUSTOM":
        sea_settings.apply_type(sc, kind)
    was = about(_sea(sc))
    p = K.pick("LAGOON")
    L().set_sea(sc, p)
    mat = _sea(sc)
    assert mat[L().TAG] and len(outs(mat)) == 2
    assert any(n.bl_idname == "ShaderNodeRaycast" for n in mat.node_tree.nodes)
    assert sc.fresing.sea_clarity == pytest.approx(p.optics().secchi, rel=0.01)          # from inside as from above
    assert tuple(mat["fr_scatter"]) == pytest.approx(p.optics().glow)
    assert _sea(sc) == mat                                                       # built again: the same one
    node = underwater.attach(mat)
    assert node is not None
    underwater._switch(mat, True)
    assert mat.node_tree.get_output_node("CYCLES").name == underwater.OUT
    underwater._switch(mat, False)
    assert mat.node_tree.get_output_node("CYCLES").name == L().BENT
    L().set_sea(sc, K.pick("ESTUARY"))
    assert tuple(_sea(sc)["fr_deep"]) == pytest.approx(K.pick("ESTUARY").optics().deep)
    L().set_sea(sc, None)
    assert about(_sea(sc)) == was


def test_detailed_brook_passes_travel_time_to_the_cream_foam():
    from types import SimpleNamespace
    from fresing_render.blender import maker_world_parts
    from fresing_render.core import river_shape

    sc, _ = _site()
    MW().move(sc, "river 1", look=K.pick("PEAT").text())
    mat = look(sc, "river 1")
    mesh = river_shape.build("brook", [(0, 0), (12, 0)], [.1, 0], widths=2).meshes["water"]
    piece = SimpleNamespace(name="brook", vertices=mesh["V"], faces=mesh["F"], finishes="water",
                            attrs={k: v for k, v in mesh.items() if k.startswith("fr_")})
    me = maker_world_parts._mesh(piece, mat)
    try:
        assert me.attributes["fr_c"].data[-1].vector.y > 0
        nodes = mat.node_tree.nodes
        assert any(n.type == "ATTRIBUTE" and n.attribute_name == "fr_c" and n.outputs["Vector"].is_linked
                   for n in nodes)
        cream = K.KINDS["PEAT"].froth
        assert cream[0] > cream[1] > cream[2]
        assert any(n.type == "BSDF_PRINCIPLED" and tuple(n.inputs["Base Color"].default_value[:3])
                   == pytest.approx(cream) for n in nodes)
    finally:
        bpy.data.meshes.remove(me)


def test_mapped_sheet_uses_optical_depth_in_both_engines():
    from fresing_render.blender import maker_falls as player
    from fresing_render.core import river_shape

    sc, _ = _site()
    MW().move(sc, "river 1", look=K.pick("PEAT").text())
    river = MW().objects(sc)["river 1"]
    r = river_shape.build("fall", [(0, 0), (12, 0), (13, 0), (30, 0)], [9, 9, 0, 0],
                          widths=5, features=[dict(id="f", xy=(12, 0), tags={"waterway": "waterfall"})])
    ob = player._object(sc.collection, "trial", "water")
    try:
        player._write(ob.data, r.meshes["water"])
        player._look(ob, "water", river)
        mat = ob.active_material
        assert mat[player.look.RIVER_KEY].startswith("mapped ")
        assert len(outs(mat)) == 2
        for output in outs(mat):
            shaders = feeds(output.inputs["Surface"])
            filters = [feeds(n.inputs["Color"]) for n in shaders if n.type == "BSDF_TRANSPARENT"]
            assert any(any(n.type == "ATTRIBUTE" and n.attribute_name == "fr_depth" for n in nodes)
                       for nodes in filters)
        ob.data.attributes.remove(ob.data.attributes["fr_river_ring"])
        player._look(ob, "water", river)
        assert ob.active_material != mat
    finally:
        bpy.data.objects.remove(ob, do_unlink=True)


def test_mapped_curtain_tears_without_losing_entire_grid_cells():
    from fresing_render.blender import maker_falls as player
    from fresing_render.core import river_shape

    sc = bpy.context.scene
    r = river_shape.build("wide", [(0, 0), (12, 0), (13, 0), (70, 0)], [44, 44, 0, 0], widths=100,
                          features=[dict(id="f", xy=(12, 0), tags={"waterway": "waterfall",
                                                                  "waterfall": "curtain", "height": 44})])
    ob = player._object(sc.collection, "trial", "water")
    try:
        player._write(ob.data, r.meshes["water"])
        player._look(ob, "water", None)
        patterns = []
        for frame in (1, 9, 37):
            sc.frame_set(frame)
            me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            assert len(me.polygons) == len(ob.data.polygons)
            values = np.empty((len(me.vertices), 3), "f")
            me.attributes["fr_fall_a"].data.foreach_get("vector", values.ravel())
            assert values[:, 0].min() < -.3
            patterns.append(values[:, 0])
        assert not np.array_equal(patterns[0], patterns[-1])
    finally:
        bpy.data.objects.remove(ob, do_unlink=True)
