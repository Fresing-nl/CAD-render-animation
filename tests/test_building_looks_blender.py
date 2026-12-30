"""Task 1018b: the looks for buildings in Blender (blender/building_looks.py) – every look builds new and run down, one
material per key and age, nothing depends on where a house stands or which mesh it is joined to, two numbers give two
houses, the room behind a pane moves with the eye and its lamp burns by the clock.

    ~/venv/bin/python -m pytest -q tests/test_building_looks_blender.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import house_look_model as M  # noqa: E402

from fresing_render.blender import building_looks as L  # noqa: E402
from fresing_render.blender import weather_look  # noqa: E402
from fresing_render.core import building_looks as BL  # noqa: E402


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_homefile(use_empty=True)
    yield


@pytest.mark.parametrize("age", ["new", "rundown"])
def test_every_look_builds(age):
    assert {lk.recipe for lk in BL.LOOKS} == set(L.RECIPES)
    for lk in BL.LOOKS:
        m = L.material(lk.fits[0], lk.id, age)
        nodes = m.node_tree.nodes
        out = [n for n in nodes if n.bl_idname == "ShaderNodeOutputMaterial"]
        assert out and out[0].inputs["Surface"].is_linked, lk.id
        assert not [n for n in nodes if n.bl_idname in ("ShaderNodeTexImage", "ShaderNodeObjectInfo")], lk.id
        for n in nodes:                                        # only the UVs and the number: a town's tiles may be joined
            if n.bl_idname == "ShaderNodeTexCoord":
                assert not n.outputs["Object"].is_linked and not n.outputs["Generated"].is_linked, lk.id
        assert nodes.get(L.GATE_NODE) is not None, lk.id
        assert weather_look.porous(m) == pytest.approx(lk.porous)
        assert L.material(lk.fits[0], lk.id, age) is m           # … and only once
        if lk.recipe in L.LIT_RECIPES:
            assert (getattr(m.cycles, "emission_sampling", None) or m.emission_sampling) == "NONE"


def _picture(cam, look, size=(72, 48), samples=24, lens=35.0, exposure=0.0):
    import mathutils
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.seed = samples, False, 3
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "Raw"
    sc.view_settings.exposure = exposure
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
    ob = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(ob)
    ob.data.lens = lens
    ob.location = cam
    ob.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(cam)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = ob
    path = str(Path(bpy.app.tempdir) / "look.exr")
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path, check_existing=False)
    px = np.array(im.pixels[:], np.float32).reshape(size[1], size[0], 4)[..., :3]
    bpy.data.images.remove(im)
    return px


def test_a_house_looks_the_same_wherever_it_stands_and_two_numbers_differ():
    a = M.sample("a", "wall", "limewash", number=0.31, age="old")
    here = _picture((1.5, -3, 1), (1.5, 0, 1))
    a.location = (500.0, 0, 0)
    there = _picture((501.5, -3, 1), (501.5, 0, 1))
    same = np.abs(here - there).mean()                             # the renderer's own noise and rounding
    assert same < 0.005
    a.hide_render = True
    M.sample("b", "wall", "limewash", number=0.62, age="old")
    assert np.abs(here - _picture((1.5, -3, 1), (1.5, 0, 1))).mean() > max(4 * same, 0.01)


def test_the_room_moves_with_the_eye():
    """The same spot of the pane shows another part of the room from the side: a picture painted on the pane would not."""
    M.sample("p", "glass", "glass_shop", size=(3.0, 2.0), number=0.4)
    L.set_hour(bpy.context.scene, 11)                              # an open shop, its lamps on
    a = _picture((0.3, -4, 1.4), (1.5, 0, 1.4), (48, 32), lens=60)
    b = _picture((2.7, -4, 1.4), (1.5, 0, 1.4), (48, 32), lens=60)
    a, b = a[8:24, 14:34], b[8:24, 14:34]
    assert np.abs(a - b).mean() > 0.15 * a.mean()


def test_lamps_burn_by_the_clock():
    for i in range(12):
        M.sample(f"p{i}", "glass", "glass_home", at=(i % 4 * 1.2, 0, i // 4 * 1.2), size=(1.0, 1.0), number=(i + .5) / 12)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("dark")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    sc["fr_wx_sun_el"] = -30.0

    def lit(hour):
        L.set_hour(sc, hour)
        px = _picture((2.3, -6, 1.7), (2.3, 0, 1.7), (64, 48), 8, 40).max(-1)
        return float((px > 0.02).mean())

    evening, night = lit(20), lit(3)
    assert evening > 0.12 and night < evening / 3
    assert tuple(round(x, 3) for x in sc[BL.LIT]) == tuple(round(x, 3) for x in BL.lit(3, -30))


def test_a_house_wears_few_materials_and_carries_what_the_looks_read():
    a = M.house("h1", number=0.2)
    n = len(bpy.data.materials)
    b = M.house("h2", (12, 0, 0), number=0.7)
    assert len(bpy.data.materials) == n <= 12                     # the second house brings none
    for me in (a.data, b.data):
        assert not me.validate()
        for name, dom in ((BL.HOUSE, "FACE"), (BL.WINDOW, "FACE"), (BL.DRIP, "CORNER"), (BL.PANE, "CORNER")):
            at = me.attributes[name]
            assert at.domain == dom and at.data_type == "FLOAT_VECTOR"
    v = np.empty(len(b.data.polygons) * 3, np.float32)
    b.data.attributes[BL.HOUSE].data.foreach_get("vector", v)
    assert np.allclose(v[::3], 0.7)
    L.put(b.data, (0.5, 3.0, 0.0))                                  # written again in place
    b.data.attributes[BL.HOUSE].data.foreach_get("vector", v)
    assert np.allclose(v[::3], 0.5)


def test_a_look_stays_light():
    """Every noise and cell pattern of a look is 2D: a third axis cost rubble stone a third more render time."""
    from fresing_render.blender import building_looks as L
    from fresing_render.core import building_looks as BL
    for lk in BL.LOOKS:
        for n in L.material(lk.fits[0], lk.id, "old").node_tree.nodes:
            if n.type == "TEX_VORONOI":
                assert n.voronoi_dimensions == "2D", lk.id
            elif n.type == "TEX_NOISE":
                assert n.noise_dimensions in ("1D", "2D"), (lk.id, n.name)


# 1018n · Close copies, including the actual Cycles surface colours.
@pytest.mark.parametrize("word", ["brick", "brick_english", "brick_flemish", "stone_rubble",
                                  "stone_ashlar", "boards_up", "boards_lying", "render_rough", "render_smooth", "limewash", "sill_stone"])
def test_close_surface(word):
    look = BL.LOOK[word]
    args = look.fits[0], word, "old"
    before = L.material(*args)
    count = len(before.node_tree.nodes)
    after = L.material(*args, close=True)
    assert after != before and L.material(*args, close=True) == after
    assert L.material(*args) == before and len(before.node_tree.nodes) == count
    assert after["fr_house_key"] == before["fr_house_key"]
    assert after["fr_porous"] == look.porous
    assert len(after.node_tree.nodes) > count
    assert after.node_tree.nodes.get(L.GATE_NODE)
    assert not any(n.type in {"TEX_IMAGE", "OBJECT_INFO"} for n in after.node_tree.nodes)


def test_real_ends_and_edges_are_local_and_only_on_close_copy():
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    me = ob.data
    for v in me.vertices:
        v.co.y *= 0.08
        v.co.z *= 0.12
    me.update()
    me.materials.append(L.material("frame", "frame_timber green", "old"))
    cloth = bpy.data.materials.new("FR building cloth striped blue")
    me.materials.append(cloth)
    me.materials.append(bpy.data.materials.new("Leave this alone"))
    L.put(me, (0.32, 99, 0.19))
    close = me.copy()
    L.close_mesh(close)
    assert BL.SECTION not in me.attributes and BL.LOCAL not in me.attributes
    assert close.materials[0]["fr_house_age"] == "old"
    assert close.materials[1] == L.material("cloth", "striped blue", close=True)
    assert close.materials[2] == me.materials[2]
    first = list(close.materials)
    L.close_mesh(close)
    assert first == list(close.materials)
    for f in close.polygons:
        w, h, end = close.attributes[BL.SECTION].data[f.index].vector
        assert bool(end) == (abs(f.normal.x) > .9)
        coords = np.array([close.attributes[BL.LOCAL].data[i].vector[:] for i in f.loop_indices])
        assert np.allclose(coords.min(0)[:2], 0)
        assert np.allclose(coords.max(0)[:2], [w, h])
    assert np.array_equal([v.co[:] for v in close.vertices], [v.co[:] for v in me.vertices])
    assert not close.validate()


def test_close_recipes_share_by_age_and_colour():
    for lk in (*BL.LOOKS, BL.CANVAS):
        if lk.recipe not in BL.CLOSE_RECIPES:
            assert L.material(lk.fits[0], lk.id) == L.material(lk.fits[0], lk.id, close=True)
            continue
        mat = L.material(lk.fits[0], lk.id, "old", close=True)
        assert mat["fr_house_close"]
        assert mat.node_tree.nodes.get(L.GATE_NODE)
        assert all(n.noise_dimensions == "2D" for n in mat.node_tree.nodes if n.type == "TEX_NOISE")
    assert L.material("cloth", "striped red", close=True) != L.material("cloth", "red", close=True)
    assert L.material("cloth", "red", close=True) == L.material("cloth", "#a63a30", close=True)


def _colour_sample(tmp_path, field, choice, age, columns, width, height, pitch, pixels):
    """Render the actual camera colour into an EXR without lighting or denoising hiding a repeat."""
    mat = L.material(field, choice, age, close=True)
    tree = mat.node_tree
    gate = tree.nodes[L.GATE_NODE]
    surface = gate.inputs[2].links[0].from_node
    colour = surface.inputs["Base Color"].links[0].from_socket
    emission = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(colour, emission.inputs["Color"])
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    tree.links.new(emission.outputs[0], out.inputs[0])
    verts, faces, coords = [], [], []
    for i in range(columns):
        faces.append(tuple(range(len(verts), len(verts) + 4)))
        for x, y in ((0, 0), (width, 0), (width, height), (0, height)):
            verts.append((x + i * width, 0, y))
            coords.extend((x + i * pitch, y))
    sc = bpy.context.scene
    me = bpy.data.meshes.new("samples")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    me.uv_layers.new().uv.foreach_set("vector", np.array(coords, np.float32))
    L.put(me, (.31, 4, .45))
    L.close_mesh(me, age)
    sc.collection.objects.link(bpy.data.objects.new("samples", me))
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    sc.collection.objects.link(cam)
    cam.location = (columns * width / 2, -1, height / 2)
    cam.rotation_euler.x = np.pi / 2
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(columns * width, height)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.render.resolution_x = columns * pixels
    sc.render.resolution_y = round(height / width * pixels)
    sc.render.resolution_percentage = 100
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.render.filter_size = 0.01
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.filepath = str(tmp_path / "surface.exr")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath, check_existing=False)
    return np.array(im.pixels[:]).reshape(im.size[1], columns, pixels, 4)[..., :3]


def test_no_identical_brick_patch_over_twenty_metres(tmp_path):
    pitch = BL.LOOK["brick"].numbers["brick"] + BL.LOOK["brick"].numbers["joint"]
    samples = _colour_sample(tmp_path, "wall", "brick", "old", 92, .04, .05, pitch, 16)
    patches = samples.transpose(1, 0, 2, 3).reshape(92, -1)
    assert 91 * pitch > 20
    assert np.isfinite(patches).all() and patches.std() > .01
    assert np.unique(patches.round(3), axis=0).shape[0] == 92


def test_old_paint_breaks_at_the_actual_sides(tmp_path):
    pixels = _colour_sample(tmp_path, "frame", "frame_timber white", "old", 1, .16, .32, 0., 160)
    grey = pixels[105:-5, 0].mean(axis=-1)
    # 1 mm pixels. Compare above the wet foot, excluding the outside antialiasing pixel.
    assert grey[:, 1:4].mean() < grey[:, 40:120].mean() - .02
    assert grey[:, -4:-1].mean() < grey[:, 40:120].mean() - .02


def test_same_shutter_different_slats(tmp_path):
    # A single placed shutter has many slats with the very same UVs and piece number.
    pixels = _colour_sample(tmp_path, "frame", "frame_timber green", "old", 12, .12, .048, 0., 120)
    edges = pixels[1:5].transpose(1, 0, 2, 3).reshape(12, -1)
    assert np.unique(edges.round(2), axis=0).shape[0] >= 7


def test_member_calculation_skips_triangles_and_other_materials():
    me = bpy.data.meshes.new("rail and wall")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (1, 0, .1), (0, 0, .1),
                    (2, 0, 0), (2, 0, .1), (0, 0, .2)],
                   [], [(3, 2, 6), (0, 1, 2, 3), (1, 4, 5, 2)])
    me.materials.append(bpy.data.materials.new("wall"))
    me.materials.append(L.material("frame", "frame_timber green", "old"))
    me.polygons.foreach_set("material_index", np.array([1, 1, 0], np.int32))
    L.close_mesh(me)
    sections = np.empty((3, 3), np.float32)
    me.attributes[BL.SECTION].data.foreach_get("vector", sections.ravel())
    assert np.allclose(sections, [[0, 0, 0], [1, .1, 0], [0, 0, 0]])
    assert np.allclose(me.attributes[BL.LOCAL].data[5].vector, [1, .1, 1])
