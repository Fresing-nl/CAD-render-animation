"""Halls, task 0637: the floor that is worked on (Floor: Used / Clean) and the warehouse's racks as copies.

Without Blender: the ids a floor is made of, where the wear goes (``core/floor_wear``), the racks' masters and copies.
In Blender: the setting builds the hall again with the right materials, the floor reads its hall from its own
object, a used floor shows wear in a picture, the rack copies share their meshes.
"""

import os

import pytest

from fresing_render.core import floor_wear as W
from fresing_render.core import surroundings as S

HERE = os.path.dirname(__file__)
STEP = os.path.join(HERE, "data", "test_machine.step")
SIZE = (6.4, 2.4, 2.0)


# ---------------------------------------------------------------------------
# without Blender
# ---------------------------------------------------------------------------


def _mats(lay, role="floor"):
    return {sh.mat for sh in lay.parts.get(role, [])}


def test_the_clean_ids_are_kept_and_a_used_floor_has_its_own():
    """Never rename or remove a floor id: projects and the assets pack name them."""
    assert set(S.HALL_FLOORS.values()) == {"floor_epoxy", "floor_epoxy_green", "floor_concrete"}
    assert W.USED == {"floor_epoxy": "floor_worn", "floor_epoxy_green": "floor_worn_green",
                      "floor_concrete": "floor_worn_concrete", "line_yellow": "line_yellow_worn"}
    assert {v: k for k, v in W.USED.items()} == W.CLEAN
    for kind in S.HALL_KINDS:
        clean = S.HALL_FLOORS[kind]
        assert S.hall_floor(kind) == S.hall_floor(kind, "CLEAN") == clean
        assert S.hall_floor(kind, "USED") == W.USED[clean]
        plain = S.build(kind, SIZE, "DETAILED")                  # the standard of the layout itself: as before
        assert plain.floor == "CLEAN" and clean in _mats(plain) and "line_yellow" in _mats(plain)
        assert not _mats(plain) & set(W.CLEAN)
        used = S.build(kind, SIZE, "DETAILED", floor="USED")
        assert used.floor == "USED" and W.USED[clean] in _mats(used) and "line_yellow_worn" in _mats(used)
        assert clean not in _mats(used) and "line_yellow" not in _mats(used)
        # nothing but the floor's ids differs: the same hall
        a = [(type(s).__name__, W.CLEAN.get(s.mat, s.mat), S.footprint(s)) for s in used.all_shapes()]
        b = [(type(s).__name__, s.mat, S.footprint(s)) for s in plain.all_shapes()]
        assert a == b
        assert [(m.key, m.first, m.count) for m in used.modules] == [(m.key, m.first, m.count) for m in plain.modules]
    assert S.build("FACTORY", SIZE, floor="nonsense").floor == "CLEAN"


def test_the_wear_follows_the_hall():
    """Most in the door's mouth and on the lanes round the machine, some at the machine, least in a corner."""
    lay = S.build("FACTORY", SIZE, "DETAILED")
    hall = W.hall_of(lay)
    hx, hy, _ = lay.hall
    kx, ky, _ = lay.keepout
    assert (hall.hx, hall.hy, hall.kx, hall.ky) == (hx, hy, kx, ky)
    assert W.hall_of(S.build("QUAY", SIZE)) is None
    door = W.traffic(-hx + 1.0, hall.door_y, hall)
    ring = W.traffic(0.0, ky + W.LANE, hall)
    other = W.traffic(0.0, -(ky + W.LANE), hall)
    corner = W.traffic(hx - 0.6, hy - 0.6, hall)
    under = W.traffic(0.0, 0.0, hall)
    assert door > 0.7 and ring > 0.5 and abs(ring - other) < 1e-9
    assert corner < 0.15 and under == pytest.approx(W.AMOUNTS["work"], abs=0.05)   # people work at the machine
    assert door >= ring > under > 3 * corner
    for x in range(-int(hx), int(hx) + 1, 3):
        for y in range(-int(hy), int(hy) + 1, 3):
            assert 0.0 <= W.traffic(x, y, hall) <= 1.0 + 1e-9
            assert 0.0 <= W.stains(x, y, hall) <= 1.0 + 1e-9
    # a floor without a hall (what task 0621 may call): lanes every PITCH metres along the given direction
    assert W.traffic(3.0, W.PITCH / 2) > 0.5 > W.traffic(3.0, 0.0)
    assert abs(W.traffic(3.0, W.PITCH / 2) - W.traffic(-40.0, 1.5 * W.PITCH)) < 1e-9
    assert abs(W.traffic(W.PITCH / 2, 3.0, angle=3.14159265 / 2) - W.traffic(3.0, W.PITCH / 2)) < 1e-6
    # stains: along the long walls (benches, machines) and at the machine, few in the open floor
    assert W.stains(0.0, hy - 0.6, hall) > W.stains(0.0, 0.0, hall) > 3 * W.stains(hx - 4.0, 0.0, hall)


@pytest.mark.parametrize("detail", ["SIMPLE", "DETAILED"])
@pytest.mark.parametrize("size", [(1.0, 0.6, 0.18), SIZE, (25.0, 8.0, 14.0)])
def test_racks_are_copies_of_a_few_bays(detail, size):
    lay = S.build("WAREHOUSE", size, detail)
    bays = [c for c in lay.copies if c.key != S.RACK_END]
    ends = [c for c in lay.copies if c.key == S.RACK_END]
    assert len(bays) >= 4 and ends
    keys = {c.key for c in bays}
    assert 3 <= len(keys) <= S.RACK_VARIANTS[detail == "DETAILED"] == len(lay.masters) - 1
    assert len({str(lay.masters[k]) for k in keys}) == len(keys)            # every variant has its own goods
    contents = lay.parts["contents"]
    seen = set()
    for c in lay.copies:
        assert c.role == "contents" and c.count == len(lay.masters[c.key])
        assert contents[c.first:c.first + c.count] == S.place(lay.masters[c.key], c.x, c.y, c.z)   # moved, not turned
        assert not seen & set(range(c.first, c.first + c.count))
        seen |= set(range(c.first, c.first + c.count))
        for sh in contents[c.first:c.first + c.count]:
            assert not S.overlaps_keepout(sh, lay.keepout) and not S.blocks_view(sh, lay), (c, sh)
    # rows: no bay like the one before it, and every bay has a frame on both sides
    rows: dict = {}
    for c in bays:
        rows.setdefault(round(c.y, 3), []).append(c)
    for y, row in rows.items():
        row.sort(key=lambda c: c.x)
        frames = {round(c.x - S.RACK_BAY / 2, 3) for c in row} | {round(c.x, 3) for c in ends if round(c.y, 3) == y}
        for a, b in zip(row, row[1:]):
            if abs(b.x - a.x - S.RACK_BAY) < 1e-6:
                assert a.key != b.key, (y, a.x)
        for c in row:
            assert round(c.x + S.RACK_BAY / 2, 3) in frames, (y, c.x)


def test_racks_leave_out_the_bays_in_the_way_and_are_the_same_every_time():
    lay = S.build("WAREHOUSE", SIZE, "DETAILED")
    hx = lay.hall[0]
    per_row = int((2 * hx - 4.0) // S.RACK_BAY)
    rows: dict = {}
    for c in lay.copies:
        if c.key != S.RACK_END:
            rows[round(c.y, 3)] = rows.get(round(c.y, 3), 0) + 1
    assert max(rows.values()) == per_row                         # a row behind the machine is whole
    assert min(rows.values()) < per_row                          # one on the camera's side has bays left out
    again = S.build("WAREHOUSE", SIZE, "DETAILED")
    assert [(c.key, c.x, c.y, c.first) for c in lay.copies] == [(c.key, c.x, c.y, c.first) for c in again.copies]
    assert str(lay.masters) == str(again.masters)
    for kind in ("FACTORY", "CNC", "ASSEMBLY", "QUAY", "DECK"):
        assert not S.build(kind, SIZE, "DETAILED").copies


# ---------------------------------------------------------------------------
# in Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import floor_looks, surroundings  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    s = sc.fresing
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = 64, 36
    s.use_gpu = False
    return sc


def _floor(sc):
    obs = [ob for ob in surroundings._objects(sc) if ob[surroundings.TAG] == "floor"]
    assert len(obs) == 1
    return obs[0]


def _names(ob):
    return {m.name for m in ob.data.materials}


@pytest.mark.parametrize("kind", S.HALL_KINDS)
def test_the_floor_setting_builds_the_hall_with_its_floor(scene, kind):
    s = scene.fresing
    assert s.env_floor == "USED"                                  # the standard
    assert [it.identifier for it in s.bl_rna.properties["env_floor"].enum_items] == ["USED", "CLEAN"]
    s.background = kind
    clean = S.HALL_FLOORS[kind]
    floor = _floor(scene)
    assert {f"FR_env {W.USED[clean]}", "FR_env line_yellow_worn"} <= _names(floor)
    assert not {f"FR_env {clean}", "FR_env line_yellow"} & _names(floor)
    # the floor's material reads its hall from the floor object: one material for every hall size
    lay = S.build(kind, tuple(float(b - a) for a, b in zip(surroundings.root_object()["fr_min"],
                                                           surroundings.root_object()["fr_max"])), s.env_detail)
    hx, hy, _ = lay.hall
    kx, ky, _ = lay.keepout
    a, b, c = (tuple(floor[k]) for k in (floor_looks.ATTR_A, floor_looks.ATTR_B, floor_looks.ATTR_C))
    assert a[:2] == pytest.approx((hx, hy), abs=1e-4) and b[:2] == pytest.approx((kx, ky), abs=1e-4)
    assert c == pytest.approx(floor_looks.seed_start(floor_looks.HALL_SEEDS[kind]), abs=1e-4)
    was = floor.as_pointer()
    s.env_floor = "CLEAN"                                         # a real change: built again
    floor = _floor(scene)
    assert {f"FR_env {clean}", "FR_env line_yellow"} <= _names(floor)
    assert not {m for m in _names(floor) if "worn" in m}
    s.env_floor = "USED"
    assert f"FR_env {W.USED[clean]}" in _names(_floor(scene))
    first = _floor(scene).as_pointer()
    surroundings.ensure(scene, s)                                 # nothing changed: nothing built
    assert _floor(scene).as_pointer() == first and was is not None


def test_the_floor_materials_keep_their_ids_and_version():
    """A project never changes its look by itself: the clean ids build as before, the version is not raised."""
    assert surroundings.MAT_VERSION == 5
    for key in ("floor_epoxy", "floor_epoxy_green", "floor_concrete", "line_yellow"):
        mat = surroundings.material(key)
        assert mat.name == f"FR_env {key}" and mat.get("fr_env_version") == 5
        assert not [n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeAttribute"
                    and n.attribute_name.startswith("fr_fl_")], key
    for key in floor_looks.KEYS:
        mat = surroundings.material(key)
        assert mat.name == f"FR_env {key}" and key in surroundings.NEVER_IN_THE_WAY
        names = {n.attribute_name for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeAttribute"}
        assert {floor_looks.ATTR_A, floor_looks.ATTR_B, floor_looks.ATTR_C} <= names, key
        # light that only bounces takes the plain floor: the look costs the picture's own rays only
        assert [n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeLightPath"], key
        assert surroundings.material(key) == mat                  # kept, not made again


def _top_view(scene, path, x, y, width=6.0):
    """A small picture straight down at (x, y) of the hall's floor, ``width`` m wide."""
    from mathutils import Matrix
    from fresing_render.blender import render
    cam_data = bpy.data.cameras.new("top")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = width
    cam = bpy.data.objects.new("top", cam_data)
    scene.collection.objects.link(cam)
    root = surroundings.root_object()
    cam.matrix_world = Matrix.Translation((root.location.x + x, root.location.y + y, root.location.z + 3.0))
    scene.camera = cam
    render.render_still(scene, scene.fresing, "draft", filepath=path)
    img = bpy.data.images.load(path)
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    bpy.data.objects.remove(cam)
    return px.reshape(-1, 4)[:, :3]


def test_a_used_floor_shows_its_wear_in_the_picture(scene, tmp_path):
    """The door's mouth of the factory hall from straight above: a used floor has dark and light there (paint worn
    through, marks, stains), a clean one is one colour; neither is pink (a material that failed)."""
    s = scene.fresing
    s.background = "FACTORY"
    lay_hall = W.hall_of(S.build("FACTORY", SIZE, s.env_detail))
    hx = float(_floor(scene)[floor_looks.ATTR_A][0])
    spot = (-hx + 3.5, lay_hall.door_y)
    used = _top_view(scene, str(tmp_path / "used.png"), *spot)
    s.env_floor = "CLEAN"
    clean = _top_view(scene, str(tmp_path / "clean.png"), *spot)
    for px in (used, clean):
        assert not np.any((px[:, 0] > 0.8) & (px[:, 1] < 0.3) & (px[:, 2] > 0.8)), "pink: a material failed"
    grey = lambda px: px.mean(axis=1)                            # noqa: E731
    assert grey(used).std() > 2.5 * grey(clean).std() and grey(used).std() > 0.03, (grey(used).std(), grey(clean).std())
    assert np.percentile(grey(used), 2) < np.percentile(grey(clean), 2) - 0.08     # worn through to the concrete


def test_the_nodes_follow_the_same_traffic_as_the_formula(scene, tmp_path):
    """``floor_looks.traffic_nodes`` is ``core/floor_wear.traffic`` (and ``stains``) as nodes: a floor that shows
    nothing but those two numbers, from straight above, compared pixel by pixel – what task 0621 relies on."""
    from mathutils import Matrix
    s = scene.fresing
    s.background = "FACTORY"
    floor = _floor(scene)
    hx, hy, door_w = (float(v) for v in floor[floor_looks.ATTR_A])
    kx, ky, door_y = (float(v) for v in floor[floor_looks.ATTR_B])
    hall = W.Hall(hx, hy, kx, ky, door_y, door_w)
    mat = bpy.data.materials.new("traffic only")
    mat.use_nodes = True
    t = surroundings._NT(mat)
    b = floor_looks._B(t)
    x, y, _ = b.xyz(t.node("ShaderNodeTexCoord").outputs["Object"])
    tr = floor_looks.traffic_nodes(b, x, y, floor_looks.hall_layout(t))
    em = t.node("ShaderNodeEmission")
    b.put(em.inputs["Color"], b.combine(tr["T"], tr["D"], 0.0))
    t.link(em.outputs[0], t.node("ShaderNodeOutputMaterial").inputs["Surface"])
    for i in range(len(floor.data.materials)):
        floor.data.materials[i] = mat
    for ob in surroundings._objects(scene):                       # only the floor in the picture
        ob.hide_render = ob != floor
    for ob in scene.objects:
        if ob.type == "MESH" and ob != floor:
            ob.hide_render = True
    cam_data = bpy.data.cameras.new("top")
    cam_data.type = "ORTHO"
    w_px, h_px = 96, 64
    cam_data.ortho_scale = 2 * hx
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("top", cam_data)
    scene.collection.objects.link(cam)
    root = surroundings.root_object()
    cam.matrix_world = Matrix.Translation((root.location.x, root.location.y, root.location.z + 30.0))
    scene.camera = cam
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.cycles.film_exposure = 1.0
    scene.cycles.pixel_filter_type = "BOX"
    r.resolution_x, r.resolution_y, r.resolution_percentage = w_px, h_px, 100
    r.image_settings.file_format = "OPEN_EXR"
    r.image_settings.color_depth = "32"
    r.filepath = str(tmp_path / "traffic.exr")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    px = np.empty(w_px * h_px * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h_px, w_px, 4)
    m_per_px = 2 * hx / w_px
    worst = 0.0
    seen = 0
    rng = np.random.default_rng(3)
    for _ in range(600):
        i, j = int(rng.integers(0, w_px)), int(rng.integers(0, h_px))
        # the middle of the pixel in the hall's coordinates (a pixel filter of one pixel: one sample, jittered
        # inside it – so only points whose surroundings are smooth are compared)
        fx, fy = (i + 0.5 - w_px / 2) * m_per_px, (j + 0.5 - h_px / 2) * m_per_px
        if abs(fy) > hy - 0.5:
            continue
        want = [(W.traffic(fx + dx, fy + dy, hall), W.stains(fx + dx, fy + dy, hall))
                for dx in (-m_per_px / 2, 0.0, m_per_px / 2) for dy in (-m_per_px / 2, 0.0, m_per_px / 2)]
        lo = [min(v[k] for v in want) for k in (0, 1)]
        hi = [max(v[k] for v in want) for k in (0, 1)]
        for k in (0, 1):
            got = float(px[j, i, k])
            worst = max(worst, lo[k] - got, got - hi[k])
        seen += 1
    assert seen > 400 and worst < 0.02, (seen, worst)
    assert float(px[..., 0].max()) > 0.9 and float(px[..., 0].min()) < 0.05          # the door's mouth, a corner


def test_rack_copies_share_their_meshes(scene):
    s = scene.fresing
    s.env_detail = "DETAILED"
    s.background = "WAREHOUSE"
    root = surroundings.root_object()
    size = tuple(float(b - a) for a, b in zip(root["fr_min"], root["fr_max"]))
    lay = S.build("WAREHOUSE", size, "DETAILED")
    racks = [ob for ob in surroundings._objects(scene) if ": rack " in ob.name]
    assert len(racks) == len(lay.copies) > 20
    meshes = {ob.data.name for ob in racks}
    assert len(meshes) == len({c.key for c in lay.copies}) <= S.RACK_VARIANTS[True] + 1
    assert max(ob.data.users for ob in racks) > 2                 # copies: one mesh, many objects
    stored = sum(len(m.loop_triangles) or len(m.polygons) for m in {ob.data for ob in racks})
    drawn = sum(len(ob.data.polygons) for ob in racks)
    assert drawn > 3 * sum(len(m.polygons) for m in {ob.data for ob in racks}) and stored > 0
    centre = (0.0, 0.0, s.floor_offset + size[2] / 2)
    by_place = {(round(c.x, 3), round(c.y, 3)): c for c in lay.copies}
    for ob in racks:
        assert ob[surroundings.TAG] == "contents" and ob.parent == root
        assert tuple(ob.rotation_euler) == (0.0, 0.0, 0.0) and tuple(ob.scale) == (1.0, 1.0, 1.0)
        c = by_place[(round(ob.location.x, 3), round(ob.location.y, 3))]
        assert c.key in ob.name and ob.data.name.endswith(c.key)
        # the cut-away's numbers in the copy's own coordinates
        assert tuple(ob["fr_cut_c"]) == pytest.approx(tuple(v - p for v, p in zip(centre, ob.location)), abs=1e-4)
        assert ob["fr_cut_r"] > 0
    # the other contents (pallets on the floor) are drawn once, without the racks' shapes
    rest = [ob for ob in surroundings._objects(scene) if ob[surroundings.TAG] == "contents" and ob not in racks]
    assert len(rest) == 1
    in_copies = sum(c.count for c in lay.copies)
    assert in_copies > 0.9 * len(lay.parts["contents"])
    # the same hall for the same settings; Simple has fewer bays and variants; nothing is left behind
    names = sorted((ob.name, tuple(round(v, 4) for v in ob.location)) for ob in racks)
    s.env_detail = "SIMPLE"
    simple = [ob for ob in surroundings._objects(scene) if ": rack " in ob.name]
    assert 0 < len(simple) < len(names)
    s.env_detail = "DETAILED"
    again = [ob for ob in surroundings._objects(scene) if ": rack " in ob.name]
    assert sorted((ob.name, tuple(round(v, 4) for v in ob.location)) for ob in again) == names
    s.background = "COLOR"
    assert not [m for m in bpy.data.meshes if m.users == 0 and m.name.startswith("FR ")]
