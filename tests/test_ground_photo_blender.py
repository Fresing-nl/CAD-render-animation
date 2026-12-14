"""Prep 0632 (prototype): a picker material on a terrain slot, in Blender (bpy module) – the slot group is the
material's tree with the world position instead of object coordinates, the repeat breaker, the swatch, the fr_lib
stamp and the travel check's grey stand-in, a missing copy falling back to the kind's look, and save -> reopen.

    ~/venv/bin/python -m pytest -q tests/test_ground_photo_blender.py
"""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402

KEY = "own:lib0632test0000000000000"
SIDE = {"source": "polyhaven", "source_id": "forrest_ground_01", "name": "Forest ground 01", "licence": "CC0",
        "pass_on": "yes", "author": "test"}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    MT().register()
    yield
    MT().unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def _scene():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    panel_cache.drop()
    return bpy.context.scene


def _maps(folder) -> dict:
    """A small made-up texture (colour, roughness, height) as PNGs – what a download leaves in the cache."""
    rng = np.random.default_rng(3)
    out = {}
    for role, rgb in (("diff", (0.25, 0.18, 0.08)), ("rough", (0.8, 0.8, 0.8)), ("disp", (0.5, 0.5, 0.5))):
        img = bpy.data.images.new(f"t_{role}", 32, 32)
        px = np.ones((32, 32, 4), np.float32)
        px[..., :3] = np.clip(np.array(rgb) * (0.6 + 0.8 * rng.random((32, 32, 1))), 0, 1)
        img.pixels.foreach_set(px.reshape(-1))
        path = os.path.join(folder, f"ground_{role}_1k.png")
        img.filepath_raw, img.file_format = path, "PNG"
        img.save()
        bpy.data.images.remove(img)
        out[role] = path
    from fresing_render.core import texture_maps as TM
    return TM.recognise(list(out.values()))


def _picker_material(sc, folder):
    """The project's copy of a picker material, as 0273's ``remember`` leaves it (FRM, fake user, stamped)."""
    from fresing_render.blender import texture_material
    from fresing_render.core import libraries as LB
    mat = texture_material.build("FRM Forest ground 01", _maps(folder), 2.0)
    mat.use_fake_user = True
    LB.stamp(mat, SIDE)
    pm = sc.fresing.project_materials.add()
    pm.name, pm.title, pm.blend_mat = KEY, "Forest ground 01", mat.name
    return mat


def _slot_group(mat_terrain, look_id):
    for n in mat_terrain.node_tree.nodes:
        if n.bl_idname == "ShaderNodeGroup" and n.node_tree is not None and n.node_tree.get("fr_ground_look") == look_id:
            return n.node_tree
    return None


def test_a_slot_takes_the_picker_material_with_world_coordinates(tmp_path):
    from fresing_render.blender import ground_looks as BG
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    src = _picker_material(sc, str(tmp_path))
    assert MT().set_look(sc, 1, KEY)
    t = MT().current(sc)
    assert t.slots[1].look == KEY and t.slots[1].kind == "gravel"       # the kind stays
    mat = MT().tiles(sc)[0].data.materials[0]
    assert BG.slot_groups(mat)[1] == KEY
    ng = _slot_group(mat, KEY)
    kinds = [n.bl_idname for n in ng.nodes]
    assert "ShaderNodeTexCoord" not in kinds and "ShaderNodeOutputMaterial" not in kinds
    geo = next(n for n in ng.nodes if n.bl_idname == "ShaderNodeNewGeometry")
    assert geo.outputs["Position"].is_linked
    imgs = [n for n in ng.nodes if n.bl_idname == "ShaderNodeTexImage"]
    src_imgs = [n for n in src.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"]
    assert len(imgs) == 2 * len(src_imgs)                                # each picture and its turned twin
    assert {n.image for n in imgs} == {n.image for n in src_imgs}        # the same pictures, not copies
    assert all(n.projection == "BOX" for n in imgs)
    assert ng["fr_ground_size"] == pytest.approx(2.0)
    sw = MT().slot_colour(sc, 1)
    assert 0.05 < sw[0] < 0.5 and sw[2] < sw[0]                          # a brown, from the colour picture
    # the bsdf output is fed
    out = next(n for n in ng.nodes if n.bl_idname == "NodeGroupOutput")
    assert out.inputs["BSDF"].is_linked


def test_the_breaker_off_gives_one_look_up_per_picture(tmp_path):
    from fresing_render.blender import ground_photo as GPB
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    src = _picker_material(sc, str(tmp_path))
    GPB.BREAKER["on"] = False
    try:
        MT().set_look(sc, 2, KEY)
        ng = _slot_group(MT().tiles(sc)[0].data.materials[0], KEY)
        n_src = sum(n.bl_idname == "ShaderNodeTexImage" for n in src.node_tree.nodes)
        assert sum(n.bl_idname == "ShaderNodeTexImage" for n in ng.nodes) == n_src
    finally:
        GPB.BREAKER["on"] = True


def test_the_stamp_travels_as_one_row_and_its_stand_in_stays_grey_not_black(tmp_path):
    from fresing_render.blender import travel_check as TC
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    _picker_material(sc, str(tmp_path))
    MT().set_look(sc, 1, KEY)
    rows = [(a, k, idb.name) for a, k, idb, st in TC.stamped(sc)]
    groups = [r for r in rows if r[0] == "node_groups"]
    assert len(groups) == 1 and groups[0][2].startswith("FR ground photo")
    assert not [r for r in rows if r[0] == "materials"]                   # the FRM copy only has its fake user
    ng = bpy.data.node_groups[groups[0][2]]
    a = TC.Applied() if hasattr(TC, "Applied") else None
    stand = TC._stand_in(a, "node_group", ng)
    outs = [s.name for s in stand.interface.items_tree if getattr(s, "in_out", "") == "OUTPUT"]
    assert outs == ["BSDF"]
    go = next(n for n in stand.nodes if n.bl_idname == "NodeGroupOutput")
    assert go.inputs["BSDF"].is_linked


def test_a_missing_copy_draws_the_kinds_look_and_says_so(tmp_path):
    from fresing_render.blender import ground_looks as BG
    from fresing_render.blender import ground_photo as GPB
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    src = _picker_material(sc, str(tmp_path))
    MT().set_look(sc, 1, KEY)
    bpy.data.materials.remove(src)
    assert "no longer in this project" in GPB.problem(sc, KEY)
    MT().set_kind(sc, 1, "sand")                     # anything that makes the material again
    mat = MT().tiles(sc)[0].data.materials[0]
    assert BG.slot_groups(mat)[1] == "ground:sand"
    assert MT().current(sc).slots[1].look == KEY     # the choice is kept: a re-pick brings it back


def test_save_reopen_keeps_the_photo_slot(tmp_path):
    from fresing_render.blender import ground_looks as BG
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    _picker_material(sc, str(tmp_path))
    MT().set_look(sc, 1, KEY)
    path = str(tmp_path / "photo.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    for f in os.listdir(tmp_path):                   # the cache's pictures gone: the project holds them packed
        if f.endswith(".png"):
            os.remove(os.path.join(tmp_path, f))
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert MT().current(sc).slots[1].look == KEY
    mat = MT().tiles(sc)[0].data.materials[0]
    assert BG.slot_groups(mat)[1] == KEY
    ng = _slot_group(mat, KEY)
    assert all(n.image.packed_file is not None for n in ng.nodes if n.bl_idname == "ShaderNodeTexImage")
