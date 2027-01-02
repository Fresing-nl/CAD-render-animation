"""1046a Blender integration. Use the actual registered settings, meshes and site."""
import json

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import maker_blocks as M  # noqa: E402
from fresing_render.core import block_body as body  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def register():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    bpy.ops.wm.read_homefile(use_empty=True)
    if mine:
        fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    from fresing_render.blender import workspaces
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


def test_mesh_uses_world_shape_and_restores_source(scene):
    bpy.ops.mesh.primitive_cube_add(location=(11, 3, 3))
    src = bpy.context.object
    src.scale = (-5, 3, 3)
    bpy.context.view_layer.update()
    ob, notes = M.from_mesh(bpy.context, src)
    assert src.hide_get() and src.hide_render
    assert min(p[0] for p in M.read(ob)["blocks"][0]["v"]) == 6
    assert not notes
    assert bpy.ops.fresing.shape_building_remove() == {"FINISHED"}
    assert not src.hide_render and not src.hide_get()
    assert len(src.data.polygons) == 6


def test_map_outline_and_saved_recipe(scene, tmp_path):
    bid = M.site.add(scene, "store", 13, 5)
    b = M.site.building(scene, bid)
    ob, _ = M.from_map(scene, b)
    assert not M.site.buildings(scene)
    key = next(x.split("/")[0] for x in ob["fr_slots"].splitlines() if "/" in x)
    M.choose(scene, ob, key)
    assert bpy.ops.fresing.shape_building_finish(finish="blank") == {"FINISHED"}
    path = str(tmp_path / "house.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    ob = M.picked(scene)
    data = M.read(ob)
    assert data["edits"] == {key: "blank"}
    assert len(data["blocks"]) == 1
    assert ob.data.attributes[M.buildings.SLOT]


def test_two_wings_and_bad_mesh(scene):
    data = M.recipe(scene, [body.box(0, 0, 9, 8, 6), body.box(9, 0, 14, 8, 3)])
    ob, _ = M.build(scene, data)
    old = ob.data
    data["blocks"][0]["t"].pop()
    with pytest.raises(ValueError):
        M.build(scene, data, ob)
    assert ob.data == old and json.loads(ob[M.BODY]) != data


def test_map_keeps_ridge_and_protects_contents(scene):
    ws = M.site.W.rectangle(12, 8, 6, "pitched", pitch=30)
    M.maker_workshop.put(scene, ws)
    b = M.site.buildings(scene)[0]
    ws.markings.append(dict(points=[[3, 3], [4, 4]]))
    with pytest.raises(ValueError, match="empty"):
        M.from_map(scene, b)
    assert M.site.buildings(scene) and not M.picked(scene)
    ws.markings.clear()
    ob, _ = M.from_map(scene, b)
    pts = M.read(ob)["blocks"][0]["v"]
    assert max(p[2] for p in pts) == pytest.approx(6 + 4/3**.5)
    assert all(abs(p[1]-4) < 1.e-5 for p in pts if p[2] > 6.01)


def test_real_step_through_importer(scene, tmp_path):
    pytest.importorskip("OCP")
    from fresing_render.demo_model import geom as G
    from fresing_render.importer import step_reader
    from fresing_render.blender import build
    model = G.Asm("TEST.BLOCK")
    model.add(G.Part("Plain block", G.box(0, 0, 0, 12000, 8000, 6000), (.5, .5, .5)))
    path = str(tmp_path / "shape.step")
    cache = str(tmp_path / "cache")
    G.write_step(model, path)
    step_reader.read_step(path, cache, "draft", workers=0)
    build.build(cache)
    bpy.context.view_layer.update()
    src = next(o for o in scene.objects if o.type == "MESH")
    ob, notes = M.from_mesh(bpy.context, src)
    assert not notes
    assert max(p[2] for p in M.read(ob)["blocks"][0]["v"]) == pytest.approx(6)
    assert len(ob.data.polygons) > 100 and src.hide_get()
    M.remove(scene, ob)
    assert not src.hide_get()


def test_replacement_does_not_float_on_removed_pad(scene):
    from fresing_render.blender import maker_terrain
    maker_terrain.forget()
    M.site.forget()
    t = maker_terrain.make(scene, 60., 60., .5)
    bid = M.site.add(scene, "store", 0., 0.)
    M.site.set_level(scene, bid, 1.5)
    b = M.site.building(scene, bid)
    assert t.stamp(b.stamp_id)
    ob, _ = M.from_map(scene, b)
    assert t.stamp(b.stamp_id) is None
    assert ob.location.z == pytest.approx(0., abs=.01)
