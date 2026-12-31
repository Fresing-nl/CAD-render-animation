"""Task 0818a in Blender: a region picked shows its own plants from every version, only what is shown is made, nothing of
the shapes is saved; an older file keeps its places; the switch between the versions goes by the size in the picture.

    ~/venv/bin/python -m pytest -q tests/test_plants_regions_blender_0818.py
"""
from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import plant_regions as R
from fresing_render.core import plant_sets as PS
from fresing_render.core import scatter as S


@pytest.fixture(scope="module")
def blender():
    bpy = pytest.importorskip("bpy")
    import fresing_render
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield bpy
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture
def site(blender):
    from fresing_render.blender import maker_scatter as MS, maker_terrain as M, workspaces
    blender.ops.wm.read_homefile(use_empty=True)
    sc = blender.context.scene
    workspaces.use_all(sc)
    M.forget()
    MS.forget()
    M.make(sc, 160.0, 160.0, 1.0)
    return blender, sc, MS


def _meshes(MS):
    return sorted(me[MS.SHAPE_KEY] for me in MS._shape_meshes())


def _shown(bpy, sc, MS, lid):
    """[mesh key] of the instances Blender draws for a layer."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ob = MS.layer_object(sc, lid)
    return [i.instance_object.data.original.get(MS.SHAPE_KEY, "") for i in dg.object_instances
            if i.is_instance and i.parent and i.parent.original == ob]


def test_a_region_shows_its_own_plants_and_the_places_stay(site):
    bpy, sc, MS = site
    ly = MS.add_layer(sc, "broadleaf")
    MS.paint(sc, ly.id, 0.0, 0.0, 45.0)
    old = {k: v.copy() for k, v in MS.layer_points(sc, ly.id).items()}
    before = _meshes(MS)
    assert all(k.startswith("broadleaf:") for k in before) and "fr_region" not in sc.keys()
    assert MS.region(sc) == "" and MS.set_region(sc, "") is False
    assert MS.set_region(sc, "savanna") is True and MS.region(sc) == "savanna"
    got = _meshes(MS)
    assert {k.split(":")[0] for k in got} == {"umbrella_acacia", "marula", "baobab", "dead_tree"}      # the oaks are gone
    new = MS.layer_points(sc, ly.id)
    assert set(zip(new["x"], new["y"])) <= set(zip(old["x"], old["y"])) and len(new["x"]) > 0.9 * len(old["x"])
    m = MS.live(sc).mix_of(MS.live(sc).layers[0])
    mod = MS.layer_object(sc, ly.id).modifiers[MS.MOD]
    for n, lod in (("Detailed", "DETAILED"), ("Light", "LIGHT"), ("View", "VIEW"), ("Far shapes", "FAR")):
        col = MS.get_input(mod, n)
        assert [o.data[MS.SHAPE_KEY] for o in sorted(col.objects, key=lambda o: o.name)] == \
            [f"{p}:{lod}:{v}" for p, v in m.shapes]
    # each point shows the plant and shape its number says
    shown = _shown(bpy, sc, MS, ly.id)
    want = sorted("%s:VIEW:%d" % m.shapes[v] for v in new["var"])
    assert sorted(shown) == want
    with pytest.raises(S.ScatterError):
        MS.set_region(sc, "mars")
    assert MS.set_region(sc, "ice") and MS.count(sc, ly.id) == 0
    assert MS.set_region(sc, "") and all(np.array_equal(old[k], v) for k, v in MS.layer_points(sc, ly.id).items())
    assert _meshes(MS) == before


def test_two_layers_share_their_shapes_and_the_place_counts(site):
    _bpy, sc, MS = site
    MS_ids = [MS.add_layer(sc, "broadleaf").id for _ in range(2)]
    MS.set_region(sc, "tropic_coast")
    assert MS.change_layer(sc, MS_ids[0], place="wet") is not None
    mods = [MS.layer_object(sc, i).modifiers[MS.MOD] for i in MS_ids]
    assert {o.data[MS.SHAPE_KEY].split(":")[0] for o in MS.get_input(mods[0], "Detailed").objects} == {"red_mangrove"}
    MS.change_layer(sc, MS_ids[0], place="")
    assert MS.get_input(mods[0], "Detailed") == MS.get_input(mods[1], "Detailed")
    assert not [k for k in _meshes(MS) if k.startswith("red_mangrove")]
    keys = _meshes(MS)
    assert len(keys) == len(set(keys))
    MS.change_layer(sc, MS_ids[1], mix={"olive": 1.0, "oak": 1.0})
    assert {o.data[MS.SHAPE_KEY].split(":")[0] for o in MS.get_input(mods[1], "Light").objects} == {"olive", "oak"}


def test_the_region_is_saved_the_shapes_are_not(site, tmp_path):
    bpy, sc, MS = site
    ly, g = MS.add_layer(sc, "broadleaf").id, MS.add_layer(sc, "grass").id
    MS.paint(sc, ly, 0.0, 0.0, 30.0)
    MS.paint(sc, g, 0.0, 0.0, 30.0)
    MS.set_region(sc, "savanna")
    want = {k: v.copy() for k, v in MS.layer_points(sc, ly).items()}
    clumps = len(MS.get_input(MS.layer_object(sc, g).modifiers[MS.GRASS_MOD], "Clumps").objects)
    assert MS.get_input(MS.layer_object(sc, g).modifiers[MS.GRASS_MOD], "Shapes") == clumps
    path = tmp_path / "region.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    assert path.stat().st_size < 3_000_000
    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(str(path)) as (src, dst):
        dst.meshes = [n for n in src.meshes if n.startswith("umbrella_acacia")]
    assert dst.meshes and all(len(me.vertices) == 0 for me in dst.meshes)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc = bpy.context.scene
    assert MS.region(sc) == "savanna"
    assert all(np.array_equal(want[k], v) for k, v in MS.layer_points(sc, ly).items())
    assert all(len(me.vertices) for me in MS._shape_meshes())
    assert len(_shown(bpy, sc, MS, ly)) == len(want["x"])


def test_a_mix_that_changed_since_the_save_shows_the_right_plants(site, tmp_path, monkeypatch):
    """0818b and 0818c replace the mixes of today: a project saved before gets their shapes at its next open."""
    bpy, sc, MS = site
    ly = MS.add_layer(sc, "broadleaf").id
    MS.paint(sc, ly, 0.0, 0.0, 30.0)
    MS.set_region(sc, "temperate")
    path = str(tmp_path / "mix.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    new = {"temperate": {"broadleaf": {"": {"olive": 0.5, "weeping_willow": 0.5}}}}
    monkeypatch.setattr(PS, "mixes", lambda: new)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    m = MS.live(sc).mix_of(MS.live(sc).layers[0])
    want = sorted("%s:VIEW:%d" % m.shapes[v] for v in MS.layer_points(sc, ly)["var"])
    assert sorted(_shown(bpy, sc, MS, ly)) == want and want[0].startswith("olive")
    assert not [k for k in _meshes(MS) if k.startswith("oak")]
    assert MS.remove_layer(sc, ly) and _meshes(MS) == []


def _camera(bpy, sc, dist, lens=35.0):
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.lens = cam, lens
    cam.data.clip_end = 5000
    cam.location, cam.rotation_euler = (0.0, -dist, 6.0), (np.pi / 2, 0.0, 0.0)
    return cam


def test_the_version_goes_by_the_size_in_the_picture(site):
    """Near, light and far by distance – and by the lens, the picture's width and the plant's own height."""
    bpy, sc, MS = site
    ly = MS.add_layer(sc, "broadleaf").id
    MS.paint(sc, ly, 0.0, 0.0, 12.0)
    MS.set_view(sc, full_in_view=True)
    k = S.KINDS["broadleaf"]
    cam = _camera(bpy, sc, 5000.0)

    def lods(dist, lens=35.0, width=1280, height=720):
        cam.location.y, cam.data.lens = -dist, lens
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, height, 100
        MS.update_picture(sc)
        return {s.split(":")[1] for s in _shown(bpy, sc, MS, ly)}
    n, f = k.lod * MS.VIEW_LOD, k.far * MS.VIEW_LOD                  # (the 3D view with the full plants switches earlier)
    assert "DETAILED" in lods(0.5 * n)
    assert lods(f * 0.6) == {"LIGHT"} and lods(f * 1.6) == {"FAR"}
    assert lods(f * 1.6, lens=105.0) == {"LIGHT"}                     # a long lens brings it nearer
    assert lods(f * 1.6, width=3840, height=2160) == {"LIGHT"}        # a 4K picture shows more
    assert lods(f * 0.6, width=480, height=270) == {"FAR"}            # a small one less
    live = MS.live(sc)
    live.heights = lambda x, y: np.full(np.shape(x), 3.0)             # small trees are small in the picture
    MS.HEIGHTS.append(lambda _scene: live.heights)
    try:
        MS.paint(sc, ly, 0.0, 0.0, 12.0)
        assert lods(f * 0.6) == {"FAR"}
    finally:
        MS.HEIGHTS.clear()


def test_the_switches_near_light_far_do_not_show(blender, tmp_path):
    """Every plant near, light and far, rendered at the size at which the far version takes over: it fills as much of the
    picture and is as bright."""
    bpy = blender
    from fresing_render.blender import maker_scatter as MS
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.true_colours = False                 # (the limits below were measured in the colours before 0855a)
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "None"
    plants = [p for p in PS.plants().values() if p.kind != "grass"]
    cell, n = 64, len(plants)
    sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", 32, False
    sc.render.film_transparent = True
    sc.world = bpy.data.worlds.new("W")
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.9, 1.0)
    sun = bpy.data.objects.new("S", bpy.data.lights.new("S", "SUN"))
    sun.data.energy, sun.rotation_euler = 4.0, (0.85, 0.15, 0.5)
    sc.collection.objects.link(sun)
    for row, lod in enumerate(("FAR", "LIGHT", "DETAILED")):
        for c, p in enumerate(plants):
            k = S.KINDS[p.kind]
            high = MS.PICTURE * 35 / 36 * k.height / k.far                # points high at the switch
            ob = bpy.data.objects.new("P", MS.mesh_from("P", PS.shape(p.id, 0, lod)))
            ob.scale, ob.location = (high / p.height / cell,) * 3, (c + 0.5, 0.0, row + 0.08)
            sc.collection.objects.link(ob)
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.type, cam.data.ortho_scale = cam, "ORTHO", n
    cam.location, cam.rotation_euler = (n / 2, -50.0, 1.5), (np.pi / 2, 0.0, 0.0)
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = cell * n, cell * 3, 100
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    r.filepath = str(tmp_path / "switch.png")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath)
    px = np.zeros(len(im.pixels), np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(cell * 3, cell * n, 4)
    wrong = []
    for c, p in enumerate(plants):
        far, light, near = (px[row * cell:(row + 1) * cell, c * cell:(c + 1) * cell] for row in (0, 1, 2))
        for what, a, b in (("far", far, light), ("light", light, near)):
            full = a[..., 3].sum() / b[..., 3].sum()
            bright = [(q[..., :3] * q[..., 3:]).sum() / q[..., 3].sum() for q in (a, b)]
            if not (0.80 < full < 1.25 and 0.82 < bright[0] / bright[1] < 1.22):
                wrong.append(f"{p.id} {what}: fills {full:.2f} x, {bright[0] / bright[1]:.2f} x as bright")
    assert not wrong, wrong


def test_a_mirrored_plant_keeps_its_height(site):
    bpy, sc, MS = site
    ly = MS.add_layer(sc, "broadleaf").id
    MS.paint(sc, ly, 0.0, 0.0, 45.0)
    p = MS.layer_points(sc, ly)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ob = MS.layer_object(sc, ly)
    det, high = [], []
    for i in dg.object_instances:
        if i.is_instance and i.parent and i.parent.original == ob:
            M = np.array(i.matrix_world)[:3, :3]
            det.append(np.linalg.det(M))
            high.append(np.linalg.norm(M[:, 2]))
    assert np.allclose(sorted(high), sorted(p["scale"]), rtol=1e-4)
    assert (np.array(det) < 0).sum() == (p["wide"] < 0).sum() > 0.3 * len(det)


def test_every_region_can_be_picked(site):
    _bpy, sc, MS = site
    ids = [MS.add_layer(sc, k).id for k in ("broadleaf", "conifer", "bush", "grass", "stones")]
    for i in ids[:3]:
        MS.paint(sc, i, 0.0, 0.0, 15.0)
    for region in ("tropic_coast", "desert_america", "mediterranean", "ice", "rainforest"):
        MS.set_region(sc, region)
        assert region == "ice" or MS.count(sc, ids[0]) > 0
        assert region in R.REGIONS and MS.region(sc) == region
    MS.set_region(sc, "")
    assert {k.split(":")[0] for k in _meshes(MS)} == {"broadleaf", "conifer", "bush", "grass", "stones"}
