"""1006i – what an Outdoor change costs the following pictures. Count the work, never seconds."""

import subprocess
import sys
from collections import Counter
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pytest
from PIL import Image

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import (build, ground_looks, maker_scatter, maker_site as site, maker_terrain as terrain,  # noqa: E402
                                     maker_workshop as workshop, panel_cache, tree, workspaces, world)
from fresing_render.core import workshop as W, workshop_site as S  # noqa: E402

POINTS = [(-17, -31), (21, -31), (21, -20), (-17, -20)]


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def ground():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    terrain.forget()
    site.forget()
    panel_cache.drop()
    sc.fresing.background = "SKY"
    world.apply(sc, sc.fresing)
    terrain.set_up_test(sc)
    return sc


def blocks():
    return {(x.session_uid, x.name) for x in bpy.data.all_ids}


@pytest.mark.parametrize("populated", [False, True])
def test_no_machine_rows_made_or_replaced_for_a_yard(populated, monkeypatch):
    sc = ground()
    root = bpy.data.objects.new("Model", None)
    root[build.PROP_ROOT] = True
    sc.collection.objects.link(root)
    mesh = bpy.data.meshes.new("Shared")
    for i in range(100):
        part = bpy.data.objects.new(f"Part {i}", mesh)
        part[build.PROP_KIND] = "part"
        part.parent = root
        sc.collection.objects.link(part)
    panel_cache.drop()
    if populated:
        tree.rebuild(sc)
        assert len(sc.fresing.tree) == 101
    calls = []
    count = tree.count_models

    def counted(scene):
        calls.append(scene.name)
        return count(scene)

    monkeypatch.setattr(tree, "count_models", counted)
    rows = [r.as_pointer() for r in sc.fresing.tree]
    y = site.draw_yard(sc, POINTS)
    site.remove_yard(sc, y)
    assert rows == [r.as_pointer() for r in sc.fresing.tree]
    assert not calls


def test_twenty_yards_same_data_same_ground_same_picture(tmp_path):
    sc = ground()
    cam = bpy.data.cameras.new("Wide")
    cam.lens = 25
    cam.clip_end = 1000
    sc.camera = bpy.data.objects.new("Wide", cam)
    sc.collection.objects.link(sc.camera)
    sc.camera.location = (24, -67, 52)
    sc.camera.rotation_euler = (-sc.camera.location).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    r.resolution_x, r.resolution_y, r.resolution_percentage = 96, 54, 100
    r.image_settings.file_format = "PNG"
    r.filepath = str(tmp_path / "view.png")

    def picture():
        bpy.ops.render.render(write_still=True)
        with Image.open(r.filepath) as im:
            return im.convert("RGB").tobytes()

    t = terrain.current(sc)
    before = picture()
    have = blocks()
    h, shares = t.h.copy(), t.shares.copy()
    slots = ground_looks.used(t)
    for i in range(20):
        y = site.draw_yard(sc, POINTS)
        if i == 0:
            paved = picture()
            assert paved != before
        site.remove_yard(sc, y)
        assert blocks() == have
        assert not workshop.has_workshop(sc)
        assert np.array_equal(t.h, h) and np.array_equal(t.shares, shares)
        assert ground_looks.used(t) == slots
    assert picture() == before


def test_two_yards_and_an_edited_or_shared_look():
    sc = ground()
    old = bpy.data.materials.new("Unrelated")
    first = site.draw_yard(sc, POINTS)
    second = site.draw_yard(sc, [(x, y + 50) for x, y in POINTS])
    ob = workshop.objects(sc)["yard " + first]
    mat = ob.data.materials[ob.data.polygons[0].material_index]
    site.remove_yard(sc, first)
    assert mat.users and len(site.yards(sc)) == 1
    mat.node_tree.nodes.new("ShaderNodeValue")
    name = mat.name
    site.remove_yard(sc, second)
    assert bpy.data.materials[name] == mat and bpy.data.materials[old.name] == old
    y = site.draw_yard(sc, POINTS, "concrete")
    ob = workshop.objects(sc)["yard " + y]
    concrete = ob.data.materials[ob.data.polygons[0].material_index]
    mesh = bpy.data.meshes.new("User")
    mesh.materials.append(concrete)
    site.remove_yard(sc, y)
    assert mesh.materials[0] == concrete


def test_workshop_and_its_lamp_go_together():
    sc = ground()
    have = Counter((x.id_type, x.name) for x in bpy.data.all_ids)
    workshop.new_from(sc, W.rectangle(12, 12))
    assert workshop.lamp_object(sc) is not None
    workshop.remove(sc)
    assert Counter((x.id_type, x.name) for x in bpy.data.all_ids) == have


@pytest.mark.parametrize("edit", ["none", "selection", "rotation", "custom"])
def test_client_view_keeps_only_real_edits_to_the_lamp(edit):
    from fresing_render.blender import lock

    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    if edit == "none":
        workspaces.switch(sc, "Client view")  # the background makes the lamp while locked
    try:
        lamp = workshop._lamp_light().objects[0]
        if edit == "selection":
            lamp.hide_select = True
        if edit == "rotation":
            lamp.lock_rotation[1] = True
        if edit == "custom":
            lamp["note"] = "Keep this light"
        if edit != "none":
            workspaces.switch(sc, "Client view")
        bpy.context.view_layer.update()
        assert lock.MARK in lamp and lamp.hide_select and all(lamp.lock_rotation)
        workshop._release_light()
        if edit == "none":
            assert workshop.LAMP_LIGHT not in bpy.data.collections
        else:
            assert bpy.data.collections[workshop.LAMP_LIGHT].objects[0] == lamp
            assert lock.MARK in lamp and all(lamp.lock_location)
    finally:
        workspaces.switch(sc, "Full access")
    if edit == "selection":
        assert lamp.hide_select
    if edit == "rotation":
        assert tuple(lamp.lock_rotation) == (False, True, False)
    if edit == "custom":
        assert lamp["note"] == "Keep this light"


def test_last_plant_layer():
    sc = ground()
    have = blocks()
    layers = maker_scatter.set_up_test(sc)
    for lid in layers.values():
        assert maker_scatter.remove_layer(sc, lid)
    assert blocks() == have


def test_remove_undo_redo_and_remove_again():
    # Keep the undo stack and all handlers isolated from other bpy tests.
    result = subprocess.run([sys.executable, str(Path(__file__).resolve())], cwd=Path(__file__).resolve().parents[1],
                            capture_output=True, text=True, timeout=180)
    assert result.returncode == 0 and "undo passed" in result.stdout, (result.stdout + result.stderr)[-3000:]


def undo():
    fresing_render.register()
    sc = ground()
    before = blocks()
    bpy.ops.ed.undo_push(message="Terrain")
    y = site.draw_yard(sc, POINTS)
    bpy.ops.ed.undo_push(message="Draw yard")
    paved = blocks()
    h = terrain.current(sc).h.copy()
    text = sc.fresing.maker.workshop
    for again in range(2):
        if again:
            bpy.ops.ed.undo()
        assert bpy.ops.fresing.site_remove("EXEC_DEFAULT", True) == {"FINISHED"}
        assert blocks() == before
        bpy.ops.ed.undo()
        sc = bpy.context.scene
        assert sc.fresing.maker.workshop == text and blocks() == paved
        assert site.picked(sc)[1]["id"] == y
        assert np.array_equal(terrain.current(sc).h, h)
        assert workshop.objects(sc)["yard " + y].data.materials[0] is not None
        bpy.ops.ed.redo()
        assert blocks() == before and not site.yards(bpy.context.scene)
    print("undo passed", flush=True)


def test_painted_asphalt_stays_and_an_empty_workshop_is_not_a_blank_plan():
    sc = ground()
    t = terrain.current(sc)
    slot = S.SURFACES["asphalt"]
    t.paint_dab(slot, 20, 20, 5)
    terrain.update(sc)
    workshop.new_from(sc, W.Workshop(name="My layout", nodes={"A": (1., 2.)}))
    have = blocks()
    y = site.draw_yard(sc, POINTS)
    site.remove_yard(sc, y)
    assert workshop.get(sc).nodes == {"A": (1., 2.)}
    assert slot in ground_looks.used(t) and blocks() == have


def test_a_copy_and_an_edited_light_are_kept():
    sc = ground()
    workshop.new_from(sc, W.rectangle(12, 12))
    ob = next(iter(workshop.objects(sc).values()))
    copy = ob.copy()
    workshop.collection(sc).objects.link(copy)
    light = bpy.data.collections[workshop.LAMP_LIGHT].objects[0].data
    light.energy += 123
    workshop.remove(sc)
    assert copy.name in sc.objects and copy.data and workshop.TAG not in copy
    assert bpy.data.collections[workshop.LAMP_LIGHT].objects[0].data == light


def test_terrain_looks_go_unless_still_in_use():
    sc = ground()
    ng = next(g for g in bpy.data.node_groups if ground_looks.LOOK_TAG in g)
    m = bpy.data.materials.new("My surface")
    node = m.node_tree.nodes.new("ShaderNodeGroup")
    node.node_tree = ng
    terrain.remove(sc)
    assert node.node_tree == ng
    assert [g for g in bpy.data.node_groups if ground_looks.LOOK_TAG in g] == [ng]


def test_other_links_and_hand_edits_survive_removal():
    sc = ground()
    y = site.draw_yard(sc, POINTS)
    ob = workshop.objects(sc)["yard " + y]
    sc.collection.objects.link(ob)
    extra = bpy.data.objects.new("Own", None)
    workshop.collection(sc).objects.link(extra)
    site.remove_yard(sc, y)
    assert extra.name in sc.objects
    assert ob.name in sc.collection.objects and ob.data.materials[0]

    y = site.draw_yard(sc, POINTS, "concrete")
    mat = workshop.objects(sc)["yard " + y].data.materials[0]
    mat.use_fake_user = True
    site.remove_yard(sc, y)
    assert mat.use_fake_user


def test_a_workshop_linked_from_another_scene_stays():
    sc = ground()
    y = site.draw_yard(sc, POINTS)
    second = bpy.data.scenes.new("Second")
    coll = workshop.collection(sc)
    second.collection.children.link(coll)
    ob = workshop.objects(sc)["yard " + y]
    site.remove_yard(sc, y)
    assert coll.name in second.collection.children and ob.name in second.objects
    assert coll.name not in sc.collection.children and not workshop.has_workshop(sc)


def test_keep_a_preexisting_empty_workshop_and_clear_each_surface():
    sc = ground()
    workshop.new_from(sc, W.Workshop(name="Workshop"))
    before = blocks()
    y = site.draw_yard(sc, POINTS)
    site.set_surface(sc, y, "concrete")
    site.set_surface(sc, y, "gravel")
    site.remove_yard(sc, y)
    assert workshop.has_workshop(sc)
    assert blocks() == before


if __name__ == "__main__":
    undo()
