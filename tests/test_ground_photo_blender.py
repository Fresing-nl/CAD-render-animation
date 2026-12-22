"""Task 0632 (from prep 0632's prototype): a picker material on a terrain slot, in Blender (bpy module) – the slot group is the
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
    """The node group that draws a slot's look (task 0800: in the mixing group, or in the material of that ground alone)."""
    from fresing_render.blender import ground_looks as BG
    assert look_id in BG.slot_groups(mat_terrain)
    return next((g for g in bpy.data.node_groups if g.get("fr_ground_look") == look_id and g.users), None)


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
    colour = [n for n in src_imgs if n.image.colorspace_settings.name != "Non-Color"]
    assert len(colour) == 1
    assert len(imgs) == len(src_imgs) + 1                                # only the colour picture gets its twin (Q2)
    assert {n.image for n in imgs} == {n.image for n in src_imgs}        # the same pictures, not copies
    assert all(n.projection == "BOX" for n in imgs)
    assert ng["fr_ground_size"] == pytest.approx(2.0)
    sw = MT().slot_colour(sc, 1)
    assert 0.05 < sw[0] < 0.5 and sw[2] < sw[0]                          # a brown, from the colour picture
    # the group gives the ground's numbers, not a shader: they are mixed by height (task 0800)
    out = next(n for n in ng.nodes if n.bl_idname == "NodeGroupOutput")
    assert all(out.inputs[n].is_linked for n in ("Color", "Roughness", "Height", "Normal"))


def test_ground_is_never_metal(tmp_path):
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    src = _picker_material(sc, str(tmp_path))
    bsdf = next(n for n in src.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    img = next(n for n in src.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage")
    src.node_tree.links.new(img.outputs["Alpha"], bsdf.inputs["Metallic"])     # an ARM-like metal map
    MT().set_look(sc, 2, KEY)
    ng = _slot_group(MT().tiles(sc)[0].data.materials[0], KEY)
    assert not any(n.bl_idname.startswith("ShaderNodeBsdf") for n in ng.nodes)
    mat = MT().tiles(sc)[0].data.materials[0]
    from fresing_render.blender import ground_looks as GL
    trees = [mat.node_tree, *(n.node_tree for tree in (mat.node_tree, GL.mixer(mat)) for n in tree.nodes
                              if n.bl_idname == "ShaderNodeGroup")]
    kinds = {n.bl_idname for tree in trees for n in tree.nodes if n.bl_idname.startswith("ShaderNodeBsdf")}
    assert kinds == {"ShaderNodeBsdfDiffuse", "ShaderNodeBsdfAnisotropic"}       # matt, and a film of water: no metal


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
    assert outs == ["Color", "Roughness", "Height", "Normal", "Far Color", "Far Height"]
    go = next(n for n in stand.nodes if n.bl_idname == "NodeGroupOutput")
    assert tuple(go.inputs["Color"].default_value) == pytest.approx(tuple(TC.GREY))
    assert go.inputs["Normal"].is_linked                                  # (a normal of 0 would draw black)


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


def _entry():
    from fresing_render.core import material_files as F
    return F.Entry(key=KEY, name="Gravel path, a long name that goes on and on beyond the swatch", source="project",
                   badge="This project", blend_material="FRM Forest ground 01")


def test_set_photo_takes_the_name_keeps_the_kind_and_app_look_gives_both_back(tmp_path):
    from fresing_render.blender import material_picker as MP
    from fresing_render.core import ground_photo as GP
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    _picker_material(sc, str(tmp_path))
    assert MT().set_photo(sc, 0, _entry())
    s = MT().current(sc).slots[0]
    assert s.kind == "grass" and s.look == KEY and s.name.startswith("Gravel path") and len(s.name) <= GP.NAME_MAX
    info = MT().look_info(sc, 0)
    assert info["photo"] and info["offer"] == "gravel" and info["problem"] == ""
    assert KEY in MP.used_by_project(sc)                   # "Take off this project's list" keeps the copy
    assert MT().app_look(sc, 0)
    s = MT().current(sc).slots[0]
    assert (s.look, s.name, s.kind) == ("ground:grass", "Grass", "grass")
    assert not MT().look_info(sc, 0)["photo"]


def test_a_part_look_is_refused_for_a_ground(tmp_path):
    from fresing_render.core import material_files as F
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    with pytest.raises(ValueError, match="ground photo"):
        MT().set_photo(sc, 0, F.builtin_entries()[0])
    assert MT().current(sc).slots[0].look == "ground:grass"


def test_the_assets_window_target_gives_the_swatch_its_photo(tmp_path):
    from fresing_render.blender import ground_photo as GPB
    from fresing_render.blender import ui_material_picker as UI
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    e = GPB.make_test_texture(str(tmp_path))
    assert e.ok and e.is_blend, e.problems
    st = UI.state(bpy.context)
    st.target = "terrain:3"
    try:
        assert UI.ground_target(bpy.context) == 3
        assert bpy.ops.fresing.mat_use(key=e.key) == {"FINISHED"}
    finally:
        st.target = ""
    s = MT().current(sc).slots[3]
    assert s.look == e.key and s.name == GPB.TEST_NAME
    mat = MT().tiles(sc)[0].data.materials[0]
    ng = _slot_group(mat, e.key)
    assert ng is not None and ng["fr_ground_size"] == pytest.approx(2.0)
    assert MT().look_info(sc, 3)["note"] == ""            # 2 m: a ground's size, no line
    # the window opened by 3 Looks (no target) forgets the swatch
    st.target = "terrain:3"
    bpy.ops.fresing.materials(tab="MATERIALS")
    assert st.target == ""


def _wave_texture(sc, size_m: float):
    """A made-up colour picture that wraps without a seam of its own: 0.3 + 0.15 sin(2πu) + 0.15 sin(2πv)."""
    from fresing_render.core import libraries as LB
    n = 64
    u = (np.arange(n) + 0.5) / n
    v = 0.3 + 0.15 * np.sin(2 * np.pi * u)[None, :] + 0.15 * np.sin(2 * np.pi * u)[:, None]
    img = bpy.data.images.new("wave_diff", n, n)
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = v[..., None]
    img.pixels.foreach_set(px.reshape(-1))
    img.pack()
    mat = bpy.data.materials.new("FRM Wave")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(nd for nd in nt.nodes if nd.bl_idname == "ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sc_node = nt.nodes.new("ShaderNodeVectorMath")
    sc_node.operation = "SCALE"
    sc_node.inputs["Scale"].default_value = 1.0 / size_m
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tc.outputs["Object"], sc_node.inputs[0])            # object coordinates, as a part's material has
    nt.links.new(sc_node.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat["fr_texture"] = {"size_m": size_m, "maps": "colour"}
    mat.use_fake_user = True
    LB.stamp(mat, SIDE)
    pm = sc.fresing.project_materials.add()
    pm.name, pm.title, pm.blend_mat = KEY, "Wave", mat.name
    return mat


def test_no_step_at_a_tile_border_nor_at_the_pictures_repeat_line():
    """Rendered top-down at 1 cm a pixel round a corner where four tiles meet: the column and row means change
    smoothly (measured: steps ≤ 0.002 here; object coordinates gave a step of 0.033). A picture 1.7 m across does
    not fit a tile a whole number of times, so object coordinates would jump at the border."""
    import math
    sc = _scene()
    MT().make(sc, 60.0, 60.0, 0.5)
    _wave_texture(sc, 1.7)
    assert MT().set_look(sc, 0, KEY)
    xs = sorted({round(ob.location.x, 4) for ob in MT().tiles(sc)})
    ys = sorted({round(ob.location.y, 4) for ob in MT().tiles(sc)})
    assert len(xs) > 1 and len(ys) > 1
    xb, yb = xs[1], ys[1]                                    # a corner where four tiles meet
    assert min(abs(xb - 1.7 * k) for k in range(-40, 40)) < 0.86     # a repeat line within the picture too
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type, cam.data.ortho_scale = "ORTHO", 2.0
    cam.location = (xb, yb, 20.0)
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 8, False, "CPU"
    r.resolution_x = r.resolution_y = 200
    r.resolution_percentage = 100
    bpy.ops.render.render()
    res = bpy.data.images["Render Result"]
    path = os.path.join(bpy.app.tempdir, "seam_0632.png")
    res.save_render(filepath=path)
    img = bpy.data.images.load(path)
    px = np.array(img.pixels[:], np.float32).reshape(200, 200, 4)[..., :3].mean(axis=2)
    for means in (px.mean(axis=0), px.mean(axis=1)):
        d = np.abs(np.diff(means))
        assert means.max() - means.min() > 0.05, "the picture is not drawn"
        assert d.max() < 0.01, f"a step of {d.max():.3f} (smooth: {np.median(d):.4f})"
    assert math.isfinite(float(px.mean()))
