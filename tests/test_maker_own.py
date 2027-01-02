"""Use the real registered controls, disk shelf, sight distance and Workshop."""
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import ops_own_opening as ui, maker_blocks as blocks, maker_workshop as mw
from fresing_render.core import block_body, own_opening as own, workshop as W
from tests.test_maker_blocks import register, scene


def front(scene):
    data = blocks.recipe(scene, [block_body.box(0, 0, 9, 6, 6.5)])
    data.update(kind="row", style="nl_today")
    ob, _ = blocks.build(scene, data)
    slot = next(s for s in ob["fr_slots"].splitlines() if s.startswith("0.0.1/") and s.count("/") == 3)
    blocks.choose(scene, ob, "0.0.1", slot)
    return ob, slot


def test_shelf_reopen_and_one_bay(scene, monkeypatch, tmp_path):
    monkeypatch.setattr(ui, "shelf", lambda: tmp_path)
    bpy.ops.mesh.primitive_cube_add()
    src = bpy.context.object
    src.scale = (-.6, .05, .72)
    bpy.context.view_layer.update()
    mk = scene.fresing.maker
    mk.fitting_source = src.name
    mk.fitting_name = "Wîndow / 我的"
    op = bpy.ops.fresing.own_opening
    assert op(action="read") == {"FINISHED"}
    assert "1.20" in mk.fitting_info and "100 mm" in mk.fitting_info
    assert op(action="save") == {"FINISHED"}
    path, = tmp_path.glob("*.json")
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    ob, slot = front(scene)
    assert op(action="load", item=path.stem) == {"FINISHED"}
    assert op(action="fit") == {"FINISHED"}
    assert blocks.read(ob)["fittings"]["one:"+slot]["window"]["name"] == "Wîndow / 我的"
    path.unlink()
    path = str(tmp_path / "test.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    ob = blocks.picked(scene)
    data = blocks.read(ob)
    data["blocks"] = block_body.pull(data["blocks"], "0.0", 1)
    blocks.build(scene, data, ob, require=("one:"+slot, "window"))
    assert any("panel_colour" in m.name for m in ob.data.materials)


def test_real_camera_removes_detail(scene):
    ob, slot = front(scene)
    ui.block_fit(scene, own.sample())
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera

    def count(distance):
        camera.location = (4, -distance, 3)
        bpy.context.view_layer.update()
        return len(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
    near = count(5)
    assert near == len(ob.data.polygons)
    assert count(100) < near
    assert count(5) == near
    ui.block_fit(scene, None, clear=True)
    assert not ob.modifiers and not blocks.read(ob)["fittings"]


def test_workshop_window(scene):
    ws = W.rectangle(12, 8, 6, doors=False)
    o = ws.add_opening("wAB", 6, "window")
    mw.new_from(scene, ws)
    scene.fresing.maker.pick = "opening "+o.id
    ui.apply_part(scene, own.sample(), True, False)
    assert mw.get(scene).opening(o.id).width == pytest.approx(1.36)
    name = "opening "+o.id+" frame"
    assert mw.objects(scene)[name].modifiers
    mw.build(scene)
    assert mw.objects(scene)[name].modifiers
    ui.apply_part(scene, None, True, True)
    assert mw.get(scene).opening(o.id).width == o.width
    assert not mw.objects(scene)[name].modifiers
