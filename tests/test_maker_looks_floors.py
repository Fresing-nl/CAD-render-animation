"""Task 0621e: the maker's floors in Blender (``blender/maker_looks_floors.py`` + 0637's ``blender/floor_looks.py``) –
one look, not two: the maker's floor IS 0637's used floor, its traffic read from the workshop's wear map (a packed
picture made again at every build); the halls' floors are node for node what they were; the shader reads the map where
``core/floor_wear.WearMap.at`` says; New · Used · Old differ; markings build; a moved door moves its lane; the map
survives a save. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_looks_floors.py
"""

from __future__ import annotations

import hashlib
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import floor_wear as F  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402

#: the node trees of 0637's three used hall floors and their line (``floor_looks.KEYS``) as 0.2.475 made them
HALLS_SIGNATURE = (2217, "d1e203134e4a0a9bddc1496cb742a7fa91f918fb678665a005119104d9450271")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    _ML().hook()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


def _ML():
    from fresing_render.blender import maker_looks
    return maker_looks


def _MF():
    from fresing_render.blender import maker_looks_floors
    return maker_looks_floors


def _FL():
    from fresing_render.blender import floor_looks
    return floor_looks


def _scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    _MW().forget()
    return bpy.context.scene


def _pixels(img) -> np.ndarray:
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(img.size[1], img.size[0], 4)


def _val(v):
    try:
        return tuple(round(x, 6) for x in v)
    except TypeError:
        return round(v, 6) if isinstance(v, float) else v


def test_the_halls_floors_are_node_for_node_what_they_were():
    """0637's halls must look the same after this task: their materials' node trees (every node, setting, value and
    link) hash as they did in 0.2.475."""
    from fresing_render.blender import surroundings as S
    FL = _FL()
    out = []
    for key in FL.KEYS:
        m = bpy.data.materials.new("sig " + key)
        m.use_nodes = True
        FL.make(S._NT(m), key)
        nt = m.node_tree
        idx = {n.name: i for i, n in enumerate(nt.nodes)}
        for n in nt.nodes:
            props = [(p.identifier, str(getattr(n, p.identifier))) for p in n.bl_rna.properties
                     if p.type == "ENUM" or p.identifier in ("use_clamp",)]
            ins = [(s.identifier, _val(s.default_value)) for s in n.inputs
                   if hasattr(s, "default_value") and not s.is_linked]
            out.append((key, n.bl_idname, props, ins))
        for lk in nt.links:
            out.append((key, idx[lk.from_node.name], lk.from_socket.identifier, idx[lk.to_node.name],
                        lk.to_socket.identifier))
        bpy.data.materials.remove(m)
    assert (len(out), hashlib.sha256(repr(out).encode()).hexdigest()) == HALLS_SIGNATURE


def _floor_material(ob):
    me = ob.data
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    for m in (me.materials[i] for i in sorted(set(mi.tolist()))):
        if m is not None and str(m.get("fr_ws_key", "")).split(":")[0] in ("concrete", "epoxy", "epoxy_green"):
            yield m


def test_a_workshop_floor_is_0637s_used_floor_on_the_workshops_wear_map():
    sc = _scene()
    MW, MF, FL = _MW(), _MF(), _FL()
    MW.new_from(sc, W.example())
    ws = MW.get(sc)
    want = F.wear_map(ws, seed=MF.SEED)
    img = bpy.data.images[FL.WEAR_IMAGE]
    h, w = want.px.shape[:2]
    assert tuple(img.size) == (FL.MAP_PX, FL.MAP_PX)          # task 0725: one picture of a fixed size
    assert np.allclose(_pixels(img)[:h, :w], want.px, atol=1.0 / 255 + 1e-6)
    floors = MF.floor_objects(sc)
    assert {ob[MW.TAG] for ob in floors} == {"floor hall", "floor shop"}
    for ob in floors:
        assert tuple(ob[FL.ATTR_MAP_A]) == pytest.approx((want.x0, want.y0, 0.0))
        assert tuple(ob[FL.ATTR_MAP_B]) == pytest.approx((FL.MAP_PX * want.cell, FL.MAP_PX * want.cell, 0.0))
        mats = list(_floor_material(ob))
        assert len(mats) == 1, [m.name for m in ob.data.materials]
        nodes = mats[0].node_tree.nodes
        assert any(n.bl_idname == "ShaderNodeTexImage" and n.image == img for n in nodes)
        # 0637's function: its saw-cut joints' ping-pong, its tyre marks' sine, its Bump on the grit
        kinds = {n.bl_idname for n in nodes}
        assert {"ShaderNodeBump", "ShaderNodeTexVoronoi", "ShaderNodeTexWhiteNoise"} <= kinds
        assert any(n.bl_idname == "ShaderNodeMath" and n.operation == "PINGPONG" for n in nodes)
    assert MF.TIMES["map"] < 0.5


def test_a_moved_door_moves_its_lane():
    sc = _scene()
    MW, FL = _MW(), _FL()
    MW.new_from(sc, W.example())
    img = bpy.data.images[FL.WEAR_IMAGE]
    m0 = F.WearMap(_pixels(img).copy(), -1.0, -1.0, F.MAP_CELL)
    assert m0.at(9.0, 1.5)[0] > 0.8 and m0.at(16.0, 1.5)[0] < 0.2
    MW.set_opening(sc, "o1", at=16.0)                # the roller door in the hall's long wall, 7 m further
    m1 = F.WearMap(_pixels(bpy.data.images[FL.WEAR_IMAGE]).copy(), -1.0, -1.0, F.MAP_CELL)
    assert m1.at(16.0, 1.5)[0] > 0.8 and m1.at(9.0, 1.5)[0] < 0.2


def test_the_shader_reads_the_map_where_the_core_says():
    """A plane over the workshop shows the map's traffic as light (the map's own nodes, ``map_nodes``); rendered from
    straight above, every pixel's light is ``WearMap.at`` at that point."""
    sc = _scene()
    FL = _FL()
    ws = W.example()
    wm = F.wear_map(ws)
    me = bpy.data.meshes.new("plane")
    x0, y0 = 0.0, 0.0
    x1, y1 = 40.0, 22.0
    me.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="metres")
    uv.data.foreach_set("uv", [x0, y0, x1, y0, x1, y1, x0, y1])
    ob = bpy.data.objects.new("plane", me)
    sc.collection.objects.link(ob)
    FL.set_map(wm, [ob])
    mat = bpy.data.materials.new("map")
    mat.use_nodes = True
    from fresing_render.blender import surroundings as S
    t = S._NT(mat)
    tc = t.node("ShaderNodeTexCoord")
    got = FL.map_nodes(t, tc.outputs["UV"])
    em = t.node("ShaderNodeEmission", Strength=1.0)
    t.link(got["traffic"], em.inputs["Color"])
    out = t.node("ShaderNodeOutputMaterial")
    t.link(em.outputs[0], out.inputs["Surface"])
    me.materials.append(mat)
    cd = bpy.data.cameras.new("top")
    cd.type = "ORTHO"
    cd.ortho_scale = 40.0
    cam = bpy.data.objects.new("top", cd)
    cam.location = (20.0, 11.0, 30.0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 4
    sc.cycles.use_denoising = False
    r.resolution_x, r.resolution_y, r.resolution_percentage = 160, 88, 100
    r.filter_size = 0.01
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.display_settings.display_device = "sRGB"
    sc.world = None
    bpy.ops.render.render()
    res = bpy.data.images["Render Result"]
    path = os.path.join(bpy.app.tempdir or "/tmp", "fr_0621e_map.exr")
    res.file_format = "OPEN_EXR"
    sc.render.image_settings.file_format = "OPEN_EXR"
    res.save_render(path)
    pic = bpy.data.images.load(path)
    px = _pixels(pic)[..., 0]
    h, w = px.shape
    want = np.array([[wm.at(20.0 + (j + 0.5 - w / 2) * 40.0 / w, 11.0 + (i + 0.5 - h / 2) * 40.0 / w)[0]
                      for j in range(w)] for i in range(h)], np.float32)
    diff = np.abs(px - want)
    assert float(np.median(diff)) < 0.01 and float(np.percentile(diff, 95)) < 0.08, (
        float(np.median(diff)), float(np.percentile(diff, 95)))
    assert float(want.max()) > 0.9 and float(px.max()) > 0.9


def test_new_used_and_old_floors_differ_and_markings_build():
    _scene()
    ML, MF = _ML(), _MF()
    names = set()
    for age in ("new", "used", "old"):
        for floor in ("concrete", "epoxy", "epoxy_green"):
            m = ML.material(WL.resolve("floor", floor), age)
            names.add(m.name)
            assert m.node_tree.nodes and any(n.bl_idname == "ShaderNodeTexImage" for n in m.node_tree.nodes)
        for line in ("marking_yellow", "marking_white"):          # 0624 draws them: built straight from the look
            lk = WL.LOOK[line]
            m = ML.material(WL.Resolved("floor", lk, WL.colour_of("", lk), lk.id), age)
            assert any(n.bl_idname == "ShaderNodeBsdfTransparent" for n in m.node_tree.nodes), "worn through"
            assert not any(n.name == "FR gate" for n in m.node_tree.nodes)
    assert len(names) == 9
    wear = [MF._curve(MF.WEAR, ML.AGE[a]) for a in ("new", "used", "old")]
    dirt = [MF._curve(MF.DIRT, ML.AGE[a]) for a in ("new", "used", "old")]
    assert wear == sorted(wear) and dirt == sorted(dirt) and wear[0] < 0.5 < 1.0 <= wear[2]


def test_the_map_is_saved_with_the_project(tmp_path):
    sc = _scene()
    MW, FL = _MW(), _FL()
    MW.new_from(sc, W.example())
    before = _pixels(bpy.data.images[FL.WEAR_IMAGE]).copy()
    path = str(tmp_path / "workshop.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    img = bpy.data.images[FL.WEAR_IMAGE]
    assert img.packed_file is not None
    assert np.allclose(_pixels(img), before, atol=1.0 / 255 + 1e-6)


# ------------------------------------------------------------------- task 0725: the map in place, the machine, saving

def test_a_moved_corner_writes_the_same_picture_and_packs_nothing():
    """0669 G6: a corner move made a NEW picture whenever the floor's size changed (and packed it at every change) –
    Blender then rebuilt its relations (6.4 s at 100,000 parts). Now: one picture, written in place."""
    sc = _scene()
    MW, MF, FL = _MW(), _MF(), _FL()
    MW.new_from(sc, W.example())
    img = bpy.data.images[FL.WEAR_IMAGE]
    if img.packed_file is not None:
        img.unpack(method="REMOVE")
    n_images, made, writes = len(bpy.data.images), FL.MADE[0], FL.WRITES[0]
    for step in (1, 2):
        nid = sorted(MW.get(sc).nodes)[0]
        x, y = MW.get(sc).nodes[nid]
        MW.move_corner(sc, nid, x - 0.7, y - 0.3)
        assert bpy.data.images[FL.WEAR_IMAGE] == img and len(bpy.data.images) == n_images
        assert FL.MADE[0] == made, "a corner move made a new picture (or gave it another size)"
        assert FL.WRITES[0] == writes + step
        assert img.packed_file is None, "packed at a change, not at the save"
        want = F.wear_map(MW.get(sc), seed=MF.SEED)
        h, w = want.px.shape[:2]
        assert np.allclose(_pixels(img)[:h, :w], want.px, atol=1.0 / 255 + 1e-6)
        for ob in MF.floor_objects(sc):
            assert tuple(ob[FL.ATTR_MAP_A]) == pytest.approx((want.x0, want.y0, 0.0))


def test_a_copy_for_a_client_holds_the_map(tmp_path):
    sc = _scene()
    MW, FL = _MW(), _FL()
    MW.new_from(sc, W.example())
    nid = sorted(MW.get(sc).nodes)[0]
    x, y = MW.get(sc).nodes[nid]
    MW.move_corner(sc, nid, x - 0.5, y)
    before = _pixels(bpy.data.images[FL.WEAR_IMAGE]).copy()
    path = str(tmp_path / "copy.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    img = bpy.data.images[FL.WEAR_IMAGE]
    assert img.packed_file is not None
    assert np.allclose(_pixels(img), before, atol=1.0 / 255 + 1e-6)


def test_a_project_from_before_keeps_its_picture_until_the_first_change(tmp_path):
    """A project saved before 0725 has a picture as big as its floor: it opens as it was (the same look); the first
    change gives that same picture the fixed size – no new one."""
    sc = _scene()
    MW, MF, FL = _MW(), _MF(), _FL()
    MW.new_from(sc, W.example())
    old = F.wear_map(MW.get(sc), seed=MF.SEED)
    h, w = old.px.shape[:2]
    img = bpy.data.images[FL.WEAR_IMAGE]
    img.scale(w, h)                                         # as 0.2.529 left it
    img.pixels.foreach_set(old.px.ravel())
    img.pack()
    for ob in MF.floor_objects(sc):
        ob[FL.ATTR_MAP_A], ob[FL.ATTR_MAP_B] = (old.x0, old.y0, 0.0), (*old.size, 0.0)
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    img = bpy.data.images[FL.WEAR_IMAGE]
    assert tuple(img.size) == (w, h) and np.allclose(_pixels(img), old.px, atol=1.0 / 255 + 1e-6)
    MW.set_room(sc, MW.get(sc).rooms[0].id, eaves=MW.get(sc).rooms[0].eaves + 0.5)
    assert bpy.data.images[FL.WEAR_IMAGE] == img and tuple(img.size) == (FL.MAP_PX, FL.MAP_PX)
    assert np.allclose(_pixels(img)[:h, :w], old.px, atol=1.0 / 255 + 1e-6)


def test_after_an_undo_the_picture_shows_the_workshop_undo_brought_back():
    sc = _scene()
    MW, MF, FL = _MW(), _MF(), _FL()
    MW.new_from(sc, W.example())
    bpy.ops.ed.undo_push(message="built")
    bpy.ops.ed.undo_push(message="built")
    nid = sorted(MW.get(sc).nodes)[0]
    x, y = MW.get(sc).nodes[nid]
    MW.move_corner(sc, nid, x - 2.0, y - 2.0)
    bpy.ops.ed.undo_push(message="moved")
    moved = _pixels(bpy.data.images[FL.WEAR_IMAGE]).copy()
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    want = F.wear_map(MW.get(sc), seed=MF.SEED)
    h, w = want.px.shape[:2]
    img = bpy.data.images[FL.WEAR_IMAGE]
    assert MW.get(sc).nodes[nid] == pytest.approx((x, y))
    assert np.allclose(_pixels(img)[:h, :w], want.px, atol=1.0 / 255 + 1e-6)
    assert not np.allclose(_pixels(img), moved, atol=1.0 / 255 + 1e-6)
    for ob in MF.floor_objects(sc):
        assert tuple(ob[FL.ATTR_MAP_A]) == pytest.approx((want.x0, want.y0, 0.0))


def test_the_truck_lanes_keep_clear_of_the_machine_and_follow_it_once_placed():
    """0666 B 0621e-2: the truck aisle ran under the machine (traffic 0.66 there). Place the machine's click makes the
    map again once – with the machine's footprint."""
    import os
    from fresing_render.blender import panel_cache
    sc = _scene()
    MW, MF, FL = _MW(), _MF(), _FL()
    crane = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=crane, quality="draft") == {"FINISHED"}
    panel_cache.drop()
    MW.new_from(sc, W.example())
    x, y = 13.0, 11.0                                      # the hall's middle: on its aisle
    MW.place_machine(sc, x, y)
    bpy.context.view_layer.update()
    writes = FL.WRITES[0]
    MF.machine_moved(sc)
    assert FL.WRITES[0] == writes + 1
    feet = MF.footprints(sc)
    assert len(feet) == len(MW.machine_roots(sc)) >= 1
    xs = [p[0] for p in feet[0]]
    ys = [p[1] for p in feet[0]]
    assert min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys) and max(xs) - min(xs) > 1.0, feet
    img = bpy.data.images[FL.WEAR_IMAGE]
    ob = MF.floor_objects(sc)[0]
    m = F.WearMap(_pixels(img).copy(), ob[FL.ATTR_MAP_A][0], ob[FL.ATTR_MAP_A][1], F.MAP_CELL)
    under = max(m.at(px, py)[0] for px in np.linspace(min(xs), max(xs), 9) for py in np.linspace(min(ys), max(ys), 9))
    assert under < 0.1, under
    bare = F.wear_map(MW.get(sc), seed=MF.SEED)
    assert max(bare.at(px, py)[0] for px in np.linspace(min(xs), max(xs), 9)
               for py in np.linspace(min(ys), max(ys), 9)) > 0.5, "the test needs a machine on the aisle"
    # a change of the workshop keeps the machine's footprint (kept on the root; no new measuring)
    MW.set_room(sc, MW.get(sc).rooms[0].id, eaves=MW.get(sc).rooms[0].eaves + 0.5)
    m = F.WearMap(_pixels(img).copy(), ob[FL.ATTR_MAP_A][0], ob[FL.ATTR_MAP_A][1], F.MAP_CELL)
    assert m.at((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)[0] < 0.1
