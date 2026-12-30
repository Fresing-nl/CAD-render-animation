"""Run in the project bpy venv, outside a user session."""
import bpy
import pytest
from PIL import Image

from one_piece import combine, eligible
from report import delta
from trial import grid


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def world_faces(parts):
    return [tuple(tuple(ob.matrix_world @ ob.data.vertices[i].co) for i in p.vertices)
            for ob in parts for p in ob.data.polygons]


def test_work_and_winding():
    scene = bpy.context.scene
    col, parts = grid(scene, 2000)
    # The unlisted part stands for a named read by a step, camera or simulation.
    other, protected = grid(scene, 1)
    before = world_faces(parts)
    assert combine(col, parts) == 2000
    bpy.context.view_layer.update()
    assert len(col.objects) == 20
    assert len(other.objects) == 1 and other.objects[0] == protected[0]
    assert world_faces(col.objects) == before
    assert sum(len(o.data.vertices) for o in col.objects) == 16000


def test_reject():
    col, obs = grid(bpy.context.scene, 102)
    for i, ob in enumerate(obs[:50]):
        ob.data = obs[50].data
    assert obs[50].data.users == 100
    assert combine(col, obs[:100]) == 0
    ob = obs[-1]
    assert eligible(ob)
    for key in ("hide_render", "is_holdout", "is_shadow_catcher", "hide_viewport"):
        setattr(ob, key, True)
        assert not eligible(ob)
        setattr(ob, key, False)
    ob.visible_shadow = False
    assert not eligible(ob)
    ob.visible_shadow = True
    ob.parent = obs[0]
    assert not eligible(ob)
    ob.parent = None
    ob.constraints.new("COPY_LOCATION")
    assert not eligible(ob)
    ob.constraints.clear()
    ob.modifiers.new("Cut", "BOOLEAN")
    assert not eligible(ob)
    ob.modifiers.clear()
    ob.data.materials.append(bpy.data.materials.new("Look"))
    assert not eligible(ob)
    ob.data.materials.clear()
    ob.keyframe_insert(data_path="location", frame=20)
    assert not eligible(ob)
    ob.animation_data_clear()
    assert eligible(ob)
    ob.shape_key_add(name="Basis")
    assert not eligible(ob)


def test_one_point(tmp_path):
    a, b = tmp_path / "before.png", tmp_path / "after.png"
    img = Image.new("RGBA", (96, 54))
    img.save(a)
    assert delta(a, a) == (0, 0)
    img.putpixel((95, 53), (0, 0, 0, 1))
    img.save(b)
    assert delta(a, b) == (1, 1)


def test_whole_collection_only():
    scene = bpy.context.scene
    col, parts = grid(scene, 200)
    before = world_faces(parts)
    with pytest.raises(ValueError):
        combine(col, parts[:100], swap=True)
    assert len(scene.objects) == 200
    assert combine(col, parts, swap=True) == 200
    bpy.context.view_layer.update()
    assert len(scene.objects) == 2 and len(col.objects) == 200
    assert world_faces(scene.objects) == before


def test_stale_list_and_unsupported_transforms():
    scene = bpy.context.scene
    col, parts = grid(scene, 100)
    other, outside = grid(scene, 1)
    with pytest.raises(ValueError):
        combine(col, parts + outside)
    with pytest.raises(ValueError):
        combine(col, parts + parts)
    parts[0].rotation_euler.z = .1
    parts[1].scale.x = -1
    parts[2].delta_location.y = 5
    bpy.context.view_layer.update()
    assert not any(eligible(ob) for ob in parts[:3])
    with pytest.raises(ValueError):
        combine(col, parts, swap=True)
    assert len(scene.objects) == 101
