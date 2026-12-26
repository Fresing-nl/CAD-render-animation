"""Surroundings and props for scale (task 0016).

The layouts are checked without Blender (sizes, nothing in the machine's space or in the
camera's view); the rest inside Blender: every surrounding builds and renders a small CPU frame,
the machine stands on the floor, saved scenes / templates / the background queue keep it.
"""

import math
import os
import random

import pytest
import queue_wait

from fresing_render.core import surroundings as S

HERE = os.path.dirname(__file__)
STEP = os.path.join(HERE, "data", "test_machine.step")


# ---------------------------------------------------------------------------
# layouts (pure Python)
# ---------------------------------------------------------------------------

SIZES = [(1.0, 0.6, 0.18), (6.4, 2.4, 2.0), (25.0, 8.0, 14.0)]


def test_stored_numbers_never_change():
    """The Background setting is stored in project files by number: old projects must keep theirs."""
    numbers = {k.id: k.number for k in S.KINDS}
    assert numbers["COLOR"] == 0 and numbers["HDRI"] == 1 and numbers["SKY"] == 2 and numbers["TRANSPARENT"] == 3
    assert len(set(numbers.values())) == len(numbers)
    ids = [it[0] for it in S.enum_items() if it]
    assert ids.count("") == 5                      # headings: studio, photo, offshore, workshop, showroom
    assert set(ids) - {""} == set(numbers)


@pytest.mark.parametrize("kind", S.BUILT)
@pytest.mark.parametrize("detail", ["SIMPLE", "DETAILED"])
@pytest.mark.parametrize("size", SIZES)
def test_layout_keeps_machine_space_and_view_free(kind, detail, size):
    lay = S.build(kind, size, detail)
    kx, ky, kh = lay.keepout
    assert kx > size[0] / 2 and ky > size[1] / 2 and kh > size[2]
    for role, shapes in lay.parts.items():
        for sh in shapes:
            if role not in ("floor", "backdrop"):          # (the stand's backdrop is a dome round everything)
                assert not S.overlaps_keepout(sh, lay.keepout), (role, sh)
            if role == "contents":
                assert not S.blocks_view(sh, lay), (role, sh)
    # floors are at z = 0 (top) and big enough for the machine and its space
    tops = [S.footprint(sh)[5] for sh in lay.parts.get("floor", []) if sh.mat not in ("line_yellow", "rail_steel")]
    if kind != "SEA":                              # the open sea's floor is the water itself
        assert tops and all(abs(t) < 1e-6 for t in tops), tops
    if kind in S.HALL_KINDS:
        hx, hy, hh = lay.hall
        assert hx > kx and hy > ky and hh > kh
    if kind in S.SEA_KINDS:
        assert lay.water_level is not None and lay.extent >= S.SEA_RADIUS
    else:
        assert lay.water_level is None


@pytest.mark.parametrize("kind", S.HALL_KINDS)
@pytest.mark.parametrize("detail", ["SIMPLE", "DETAILED"])
def test_hall_panels_face_inwards(kind, detail):
    """Walls, door, windows, roof and skylights are drawn on their inner side only: a camera inside
    sees them, a camera outside looks through them at the machine."""
    lay = S.build(kind, (6.4, 2.4, 2.0), detail)
    hx, hy, hh = lay.hall
    quads = [sh for role in ("shell", "lights") for sh in lay.parts.get(role, []) if isinstance(sh, S.Quad)]
    assert len(quads) >= 6
    for q in quads:
        c = [sum(p[i] for p in q.pts) / 4 for i in range(3)]
        to_inside = (0.0 - c[0], 0.0 - c[1], hh / 2 - c[2])
        n = S.quad_normal(q)
        assert sum(n[i] * to_inside[i] for i in range(3)) > 0, (q.mat, q.pts, n)


def test_detailed_has_more_than_simple():
    for kind in ("DECK", "QUAY", "FACTORY", "CNC", "ASSEMBLY", "WAREHOUSE"):
        n = {d: sum(1 for _ in S.build(kind, (6.4, 2.4, 2.0), d).all_shapes()) for d in ("SIMPLE", "DETAILED")}
        assert n["DETAILED"] > n["SIMPLE"], (kind, n)


def test_layouts_are_the_same_every_time():
    a = [(type(s).__name__, s.mat, S.footprint(s)) for s in S.build("WAREHOUSE", (5, 3, 3), "DETAILED").all_shapes()]
    b = [(type(s).__name__, s.mat, S.footprint(s)) for s in S.build("WAREHOUSE", (5, 3, 3), "DETAILED").all_shapes()]
    assert a == b


def test_halls_grow_with_the_machine():
    small = S.hall_size("ASSEMBLY", 2, 1, 1)
    big = S.hall_size("ASSEMBLY", 30, 10, 16)
    assert big[0] > small[0] and big[1] > small[1] and big[2] >= 16 + 2.5


def test_prop_sizes():
    w, d, h = S.prop_size("PERSON")          # 1.75 m and a helmet (task 0155)
    assert 1.75 < h < 1.85 and w < 0.7 and d < 0.4
    w, d, h = S.prop_size("CONTAINER")
    assert abs(w - 6.058) < 0.1 and abs(d - 2.438) < 0.05 and abs(h - 2.591) < 0.01
    w, d, h = S.prop_size("PALLET")
    assert abs(w - 1.2) < 0.01 and abs(d - 0.8) < 0.01 and h > S.PALLET_H
    w, d, h = S.prop_size("BARRIER")
    assert 1.9 < w < 2.1 and 0.9 < h < 1.1
    w, d, h = S.prop_size("IBC")
    assert abs(w - 1.2) < 0.02 and 1.0 <= d < 1.15 and 1.1 < h < 1.25
    w, d, h = S.prop_size("GAS_RACK")
    assert 1.0 < w < 1.2 and 1.4 < h < 1.6
    w, d, h = S.prop_size("TOOL_TROLLEY")
    assert 0.65 < w < 0.8 and 0.9 < h < 1.0


def test_props_line_up_beside_the_machine():
    machine = (-1.0, 1.0, -0.5, 0.5)
    sizes = [S.prop_size(k)[:2] for k in S.PROPS]
    boxes = []
    for i, (sx, sy) in enumerate(sizes):
        x, y = S.prop_spot(i, machine, sizes)
        boxes.append((x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2))
    for i, a in enumerate(boxes):
        assert a[0] > machine[1], "props stand beside the machine, not in it"
        for b in boxes[i + 1:]:
            assert a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2], "props must not overlap"


def test_place_turns_and_moves():
    box = S.Box("x", 1.0, 0.0, 0.0, 2.0, 1.0, 1.0)
    moved = S.place([box], 10.0, 0.0, 0.5, math.pi / 2)[0]
    assert abs(moved.x - 10.0) < 1e-9 and abs(moved.y - 1.0) < 1e-9 and moved.z == 0.5
    x0, x1, y0, y1, *_ = S.footprint(moved)
    assert abs((x1 - x0) - 1.0) < 1e-9 and abs((y1 - y0) - 2.0) < 1e-9


# ---------------------------------------------------------------------------
# inside Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic, render, states, surroundings, world  # noqa: E402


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


def _env_objects(sc, role=None):
    return [ob for ob in surroundings._objects(sc) if role is None or ob[surroundings.TAG] == role]


def _top_of(ob) -> float:
    mw = np.array(ob.matrix_world)
    bb = np.array([list(c) + [1.0] for c in ob.bound_box])
    return float((mw @ bb.T).T[:, 2].max())


def _pixels(path):
    img = bpy.data.images.load(path)
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    size = tuple(img.size)
    bpy.data.images.remove(img)
    return px.reshape(size[1], size[0], 4), size


@pytest.mark.parametrize("kind", S.BUILT)
def test_each_surrounding_builds_and_renders(scene, kind, tmp_path):
    from mathutils import Vector
    s = scene.fresing
    mn, mx = logic.cached_bounds(scene)
    for detail in ("SIMPLE", "DETAILED"):
        s.env_detail = detail
        s.background = kind
        objs = _env_objects(scene)
        assert objs, f"{kind} {detail}: nothing built"
        root = surroundings.root_object()
        assert root["fr_kind"] == kind
        # the machine stands on the floor, centred
        assert abs(root.location.z - mn[2]) < 1e-5
        assert abs(root.location.x - (mn[0] + mx[0]) / 2) < 1e-5
        floors = _env_objects(scene, "floor")
        if floors:
            # floor top under the machine (painted lines are 5 mm; the land beside the quay has hills)
            c = root.location
            hit = [floors[0].evaluated_get(bpy.context.evaluated_depsgraph_get()).ray_cast(
                floors[0].matrix_world.inverted() @ Vector((c.x + dx, c.y + dy, mn[2] + 1.0)), (0.0, 0.0, -1.0))
                for dx, dy in ((0.31, 0.17), (-0.4, 0.23), (0.05, -0.6))]
            assert all(ok and abs((floors[0].matrix_world @ p).z - mn[2]) < 0.006 for ok, p, _n, _i in hit), hit
        if kind in S.SEA_KINDS:
            sea = _env_objects(scene, "sea")[0]
            assert sea.data.materials[0].name.startswith(surroundings.MAT_PREFIX + "water")
            if detail == "DETAILED":
                assert sea.modifiers and sea.modifiers[0].type == "NODES"
            assert scene.camera.data.clip_end >= S.SEA_RADIUS, "the camera must see to the horizon"
        # no picture files needed: every image used is made in code or the studio light
        for img in bpy.data.images:
            assert img.filepath == "" or os.path.isfile(bpy.path.abspath(img.filepath)), img.name
        # the old floor is not shown under the surroundings
        floor = bpy.data.objects.get(world.FLOOR_NAME)
        assert floor is None or floor.hide_render
        path = str(tmp_path / f"{kind}_{detail}.png")
        render.render_still(scene, s, "draft", filepath=path)
        px, size = _pixels(path)
        assert size == (32, 18)                     # draft: half size
        assert px[:, :, :3].std() > 0.01, "the picture must not be one flat colour"
        assert px[:, :, 3].min() > 0.99, "surroundings fill the background"


def test_hall_cut_away_keeps_the_machine_in_view(scene, tmp_path):
    """Whatever stands between the camera and the machine in a hall is left out of the picture."""
    from mathutils import Vector
    s = scene.fresing
    s.background = "FACTORY"
    s.out_custom_w, s.out_custom_h = 24, 24
    root = surroundings.root_object()
    mn, mx = logic.cached_bounds(scene)
    centre = (mn + mx) / 2
    cam = scene.camera
    cam.location = (centre[0], centre[1] - 9.0, centre[2] + 3.0)  # in front of the machine, a little above
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector(centre.tolist()) - cam.location).to_track_quat("-Z", "Y")
    cam.data.lens = 400.0                                         # the 1 m test machine fills the picture

    def middle(name):
        path = str(tmp_path / f"{name}.png")
        render.render_still(scene, s, "preview", filepath=path)
        px, _ = _pixels(path)
        return px[10:14, 10:14, :3].mean(axis=(0, 1))

    free = middle("free")
    # a column halfway, in the hall's own material and object, with the hall's cut-away settings
    local = (centre[0] - root.location.x, centre[1] - 4.5 - root.location.y, 0.0)
    col = bpy.data.collections[surroundings.COLLECTION]
    ob = surroundings._shapes_object("test column", "structure",
                                     [S.Box("crane_yellow", local[0], local[1], 0.0, 1.2, 0.4, 6.0)], col, root)
    hall_ob = _env_objects(scene, "structure")[0]
    for k in ("fr_cut_c", "fr_cut_r"):
        ob[k] = hall_ob[k]
    ob.update_tag()
    cut = middle("cut")
    del ob["fr_cut_r"]                            # the same column without the cut-away
    ob.update_tag()
    blocked = middle("blocked")
    assert np.abs(blocked - free).max() > 0.08, (blocked, free)      # the column is really in the way
    assert np.abs(cut - free).max() < 0.04, (cut, free)


def test_rebuilt_only_when_settings_change(scene):
    s = scene.fresing
    s.background = "FACTORY"
    first = {ob.name: ob.as_pointer() for ob in _env_objects(scene)}
    world.apply(scene, s)                         # what a render or the queue does
    s.light_strength = 1.5
    s.exposure = 0.5
    assert {ob.name: ob.as_pointer() for ob in _env_objects(scene)} == first
    s.env_detail = "DETAILED"                     # a real change: rebuilt
    assert {ob.name: ob.as_pointer() for ob in _env_objects(scene)} != first
    s.background = "COLOR"                        # back to the studio: everything removed
    assert not _env_objects(scene)
    assert not [m for m in bpy.data.meshes if m.users == 0 and m.name.startswith("FR ")]


def test_floor_gap_and_put_on_floor_again(scene):
    s = scene.fresing
    s.background = "WAREHOUSE"
    mn, mx = logic.cached_bounds(scene)
    s.floor_offset = 0.25
    root = surroundings.root_object()
    assert abs(root.location.z - (mn[2] - 0.25)) < 1e-5
    s.floor_offset = 0.0
    # the machine is moved (another model revision would do this): the button follows it
    root_model = build.model_roots(scene)[0]
    root_model.location.z += 2.0
    bpy.context.view_layer.update()
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert abs(surroundings.root_object().location.z - (mn[2] + 2.0)) < 1e-4


def test_second_import_leaves_the_hall_in_place(scene):
    """Task 0043: a later import keeps the surroundings; Fit surroundings to the model lays them again."""
    s = scene.fresing
    s.background = "CNC_HALL" if "CNC_HALL" in S.KIND else "WAREHOUSE"
    root = surroundings.root_object()
    before = (tuple(root.location), tuple(root["fr_min"]), tuple(root["fr_max"]),
              {ob.name: tuple(ob.dimensions) for ob in _env_objects(scene)})
    assert not surroundings.misfit(scene)
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    assert len(build.model_roots(scene)) == 2
    surroundings.ensure(scene, s)
    root = surroundings.root_object()
    assert max(abs(a - b) for a, b in zip(root.location, before[0])) < 1e-4
    assert max(abs(a - b) for a, b in zip(root["fr_min"], before[1])) < 1e-4
    assert {ob.name: tuple(ob.dimensions) for ob in _env_objects(scene)} == before[3]
    # the new model sticks far out of the floor area: note shown, button fits again
    new_root = [r for r in build.model_roots(scene) if r.get("fr_stats") is not None][-1]
    new_root.location.x += 50.0
    bpy.context.view_layer.update()
    root["fr_models"] = "[]"
    surroundings._note_misfit(scene, root, surroundings.json.dumps(surroundings._models_key(scene)))
    assert surroundings.misfit(scene)
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert not surroundings.misfit(scene)
    assert surroundings.root_object()["fr_max"][0] > before[2][0] + 10


def test_floor_stays_when_parts_are_hidden(scene):
    """A saved scene that hides the machine's base must not lift the floor: the machine stands where it
    stands. Parts removed in clean-up (excluded) do not count."""
    s = scene.fresing
    s.background = "FACTORY"
    z0 = surroundings.root_object().location.z
    parts = sorted(build.iter_parts(scene), key=lambda ob: build.world_bounds([ob])[0][2])
    lowest = [ob for ob in parts if build.world_bounds([ob])[0][2] < z0 + 1e-4]
    for ob in lowest:
        logic.set_hidden(ob, True)
    s.bounds_valid = False
    assert logic.cached_bounds(scene)[0][2] > z0 + 1e-3, "test needs a part that alone sets the lowest point"
    s.env_detail = "DETAILED"                     # rebuilt with the base hidden
    assert abs(surroundings.root_object().location.z - z0) < 1e-5
    for ob in lowest:
        logic.set_hidden(ob, False)
    logic.exclude(lowest, True)                   # removed in clean-up: the floor follows the rest
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert surroundings.root_object().location.z > z0 + 1e-3


def test_saved_scene_and_template_keep_the_surroundings(scene, tmp_path):
    from fresing_render.blender.ops_main import _template_from_scene, apply_template
    from fresing_render.core.template import Template
    s = scene.fresing
    s.background = "DECK"
    s.sea_state = "ROUGH"
    s.env_detail = "DETAILED"
    states.save_shot(scene, "On the vessel")
    path = str(tmp_path / "tpl.json")
    _template_from_scene(scene).save(path)
    s.background = "COLOR"
    s.sea_state = "CALM"
    assert not _env_objects(scene)
    states.apply_shot(scene, "On the vessel")
    assert s.background == "DECK" and s.sea_state == "ROUGH" and s.env_detail == "DETAILED"
    assert surroundings.root_object()["fr_kind"] == "DECK" and _env_objects(scene, "sea")
    s.background = "COLOR"
    apply_template(scene, Template.load(path))
    assert s.background == "DECK" and _env_objects(scene, "sea")


def test_waves_move_in_animations(scene, tmp_path):
    s = scene.fresing
    s.env_detail = "DETAILED"
    s.background = "SEA"
    sea = _env_objects(scene, "sea")[0]

    def heights(frame):
        scene.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        me = sea.evaluated_get(dg).to_mesh()
        z = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", z)
        sea.evaluated_get(dg).to_mesh_clear()
        return z.reshape(-1, 3)[:2000, 2]

    a, b = heights(1), heights(25)
    assert np.abs(a).max() > 0.02, "waves near the machine"
    assert np.abs(a - b).max() > 0.01, "the waves move"
    s.sea_moving = False
    sea = _env_objects(scene, "sea")[0]           # rebuilt
    a, b = heights(1), heights(25)
    assert np.allclose(a, b), "still sea: the same in every frame"
    scene.frame_set(1)


def test_props_for_scale(scene):
    s = scene.fresing
    mn, mx = logic.cached_bounds(scene)
    for kind in S.PROPS:
        assert bpy.ops.fresing.prop_add(kind=kind) == {"FINISHED"}
    props = surroundings.props(scene)
    assert [p[surroundings.PROP_TAG] for p in props] == list(S.PROPS)
    for p in props:
        assert abs(p.location.z - mn[2]) < 1e-5, "props stand on the floor"
        assert p.location.x > mx[0], "beside the machine"
        assert not p.hide_select and not p.lock_location[0], "props can be moved"
    person = props[0]
    assert 1.75 < person.dimensions.z < 1.85
    s.props_visible = False
    assert all(p.hide_render and p.hide_viewport for p in props)
    states.save_shot(scene, "Without props")
    s.props_visible = True
    assert not any(p.hide_render for p in props)
    states.apply_shot(scene, "Without props")
    assert all(p.hide_render for p in props)
    # surroundings come and go, props stay
    s.background = "QUAY"
    s.background = "COLOR"
    assert len(surroundings.props(scene)) == len(S.PROPS)
    # props stand on the surroundings' floor when it is lowered
    s.background = "FACTORY"
    s.floor_offset = 0.5
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert all(abs(p.location.z - (mn[2] - 0.5)) < 1e-5 for p in surroundings.props(scene))
    assert surroundings.remove_props(scene) == len(S.PROPS) and not surroundings.props(scene)


def _write_hdr(path, sky=(0.9, 1.0, 1.2), ground=(0.35, 0.25, 0.15)):
    w, h = 128, 64
    px = np.zeros((h, w, 4), np.float32)
    px[h // 2:, :, :3] = sky             # rows go bottom-up: the top half is the sky
    px[: h // 2, :, :3] = ground
    px[:, :, 3] = 1.0
    img = bpy.data.images.new("test_hdr", w, h, alpha=False, float_buffer=True)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path
    img.file_format = "HDR"
    img.save()
    bpy.data.images.remove(img)


def test_photo_ground_looks_like_the_photo(scene, tmp_path):
    """The machine stands on the photo's ground: away from the machine the ground shows exactly the
    photo's colour; under it, its shadow."""
    s = scene.fresing
    hdr = str(tmp_path / "test.hdr")
    _write_hdr(hdr)
    s.hdri_path = hdr
    s.background = "HDRI"
    assert surroundings.root_object()["fr_kind"] == "PHOTO"
    assert _env_objects(scene, "photo_dome") and _env_objects(scene, "photo_ground")
    img = next(i for i in bpy.data.images if i.filepath and os.path.samefile(bpy.path.abspath(i.filepath), hdr))
    e = surroundings._irradiance(img)
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    sky = px.reshape(img.size[1], img.size[0], 4)[img.size[1] // 2:, :, :3].mean(axis=(0, 1))
    assert np.allclose(e, sky * math.pi, rtol=0.02), (e, sky)      # an even sky gives π × its brightness
    # look straight down at the ground beside the machine
    cam = scene.camera
    mn, mx = logic.cached_bounds(scene)
    cam.location = ((mn[0] + mx[0]) / 2 + 20.0, (mn[1] + mx[1]) / 2, mn[2] + 3.0)
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (0.0, 0.0, 0.0)
    path = str(tmp_path / "photo.png")
    s.out_custom_w, s.out_custom_h = 32, 32
    render.render_still(scene, s, "preview", filepath=path)
    px, _ = _pixels(path)
    centre = px[12:20, 12:20, :3].mean(axis=(0, 1))
    # same as the photo's ground colour shown straight (tone mapped the same way as the dome)
    s.photo_ground = False
    s.floor = "NONE"
    path2 = str(tmp_path / "photo_plain.png")
    render.render_still(scene, s, "preview", filepath=path2)
    plain = _pixels(path2)[0][12:20, 12:20, :3].mean(axis=(0, 1))
    assert np.allclose(centre, plain, atol=0.04), (centre, plain)
    assert not _env_objects(scene), "photo ground off: dome removed"


def test_panel_draws_for_every_background(scene):
    from test_blender import FakeLayout
    from fresing_render.blender import ui
    s = scene.fresing
    surroundings.add_prop(scene, "PERSON")
    errors = []
    for kind in [k.id for k in S.KINDS]:
        s.background = kind
        for lighting in ("STUDIO", "HDRI", "SKY"):
            s.lighting = lighting
            for cls in (ui.FRESING_PT_scene, ui.FRESING_PT_props):
                fake = type("P", (), {"layout": FakeLayout(errors)})()
                cls.draw(fake, bpy.context)
                cls.draw_header_preset(fake, bpy.context)
    assert not errors, errors


def test_tooltips_in_panel_5():
    """Every setting and button of panel 5 says what it does (CLAUDE.md: tooltips)."""
    from fresing_render.blender import ops_main, ops_surroundings
    props = bpy.types.Scene.bl_rna.properties["fresing"].fixed_type.bl_rna.properties
    keys = states.WORLD_KEYS + states.OUTPUT_KEYS + ("use_gpu", "out_folder", "env_show_in_view")
    for k in keys:
        assert len(props[k].description) > 20, k
    for cls in ops_surroundings.CLASSES + (
            ops_main.FRESING_OT_pick_hdri, ops_main.FRESING_OT_camera_add, ops_main.FRESING_OT_camera_activate,
            ops_main.FRESING_OT_camera_fit, ops_main.FRESING_OT_camera_remove, ops_main.FRESING_OT_camera_dof,
            ops_main.FRESING_OT_preview, ops_main.FRESING_OT_render, ops_main.FRESING_OT_open_folder):
        assert cls.__doc__ and len(cls.__doc__.strip()) > 30, cls.__name__


def test_queue_renders_the_surroundings(scene, tmp_path):
    """A still and a short animation of a saved scene on a vessel deck, in the background queue."""
    from fresing_render.blender import queue
    s = scene.fresing
    s.background = "DECK"
    s.env_detail = "DETAILED"
    s.quality = "draft"
    s.out_resolution = "preview"
    s.out_format = "presentation"
    states.save_shot(scene, "Deck")
    s.background = "COLOR"                        # the queue must switch to the deck itself
    s.background_color = (1.0, 1.0, 1.0)
    a = s.animations.add()
    a.name = "Waves"
    a.out_resolution = "preview"
    a.out_format = "square"                       # 540 x 540: the smallest video
    a.video = "PNG"
    a.quality = "draft"
    a.start_shot = "Deck"
    a.tail = 0.0
    b = a.blocks.add()                            # one instant step: the video is 2 frames long
    b.kind, b.camera_mode, b.camera, b.start = "CAMERA", "CUT", scene.camera, 0.04
    queue.add_job(scene, "STILL", shot="Deck")
    queue.add_job(scene, "ANIMATION", animation="Waves")
    for job in s.queue:
        job.quality = "draft"
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "q.blend"))
    qdir = queue_wait.start(queue, bpy.context)
    queue_wait.until_done(queue, scene)
    queue.sync(scene)
    st = [(x.label, x.status, x.message) for x in s.queue]
    assert all(x.status == "DONE" for x in s.queue), (st, queue.log_tail(qdir, 40))
    log = open(os.path.join(qdir, "log.txt"), encoding="utf-8").read() if os.path.isfile(
        os.path.join(qdir, "log.txt")) else ""
    assert "surroundings not built" not in log, log[-2000:]
    still, _ = _pixels(s.queue[0].output)
    assert still[:, :, 3].min() > 0.99 and still[:, :, :3].std() > 0.02
    frames = os.path.splitext(s.queue[1].output)[0]
    names = sorted(n for n in os.listdir(frames) if n.endswith(".png"))
    assert len(names) == 2, names
    for name in names:
        px, size = _pixels(os.path.join(frames, name))
        assert size == (540, 540)
        assert px[:, :, 3].min() > 0.99 and px[:, :, :3].std() > 0.02
        # the deck, not the white studio background of the scene the file was saved with
        # (frames are 8-bit sRGB; the still is a 16-bit PNG, which loads as linear values)
        assert 0.2 < px[:, :, :3].mean() < 0.85


# ---------------------------------------------------------------------------
# outdoors as a real place (task 0638)
# ---------------------------------------------------------------------------

REAL_SIZES = [(1.0, 0.6, 0.18), (6.4, 2.4, 2.0), (48.0, 9.0, 60.0)]


@pytest.mark.parametrize("kind", ["GROUND", "DECK", "QUAY"])
@pytest.mark.parametrize("detail", ["SIMPLE", "DETAILED"])
@pytest.mark.parametrize("size", REAL_SIZES)
def test_real_outdoors_keeps_machine_space_and_view_free(kind, detail, size):
    lay = S.build(kind, size, detail, look="REAL")
    kx, ky, kh = lay.keepout
    for role, shapes in lay.parts.items():
        for sh in shapes:
            if role != "floor":
                if isinstance(sh, S.Loft):                       # a ship's side runs round the machine: its points count
                    p = np.concatenate([np.asarray(r, float) for r in sh.rings])
                    bad = (np.abs(p[:, 0]) < kx) & (np.abs(p[:, 1]) < ky) & (p[:, 2] > 0.01) & (p[:, 2] < kh)
                    assert not bad.any(), (role, sh.mat, p[bad][:3])
                else:
                    assert not S.overlaps_keepout(sh, lay.keepout), (role, sh.mat, S.footprint(sh))
    # the same every time
    a = S.build(kind, size, detail, look="REAL")
    assert [S.footprint(s) for s in a.all_shapes()] == [S.footprint(s) for s in lay.all_shapes()]


def _patch(lay):
    return next(s for s in lay.parts["floor"] if isinstance(s, S.Patch))


def _covers(patch, x, y):
    """The heights of the ground's faces over a point."""
    out = []
    p = np.asarray(patch.pts, float)
    for f in np.asarray(patch.faces):
        q = p[f]
        if q[:, 0].min() < x < q[:, 0].max() and q[:, 1].min() < y < q[:, 1].max():
            out.append(float(q[:, 2].mean()))
    return out


def test_open_ground_leaves_the_terrain_free_and_meets_its_border():
    hole = (-30.0, -20.0, 50.0, 40.0)
    lay = S.build("GROUND", (6.4, 2.4, 2.0), "SIMPLE", look="REAL", hole=hole, rim=lambda x, y: 0.0 * x + 1.5)
    patch = _patch(lay)
    p = np.asarray(patch.pts, float)
    c = p[np.asarray(patch.faces)].mean(axis=1)
    inside = (c[:, 0] > hole[0]) & (c[:, 0] < hole[2]) & (c[:, 1] > hole[1]) & (c[:, 1] < hole[3])
    assert not inside.any(), "ground over the terrain"
    used = np.unique(np.asarray(patch.faces))
    q = p[used]
    on = (np.abs(q[:, 0] - hole[0]) < 1e-6) & (q[:, 1] >= hole[1]) & (q[:, 1] <= hole[3])
    assert on.sum() >= 3 and np.allclose(q[on][:, 2], 1.5, atol=0.05), "the ground does not meet the terrain's border"
    free = S.build("GROUND", (6.4, 2.4, 2.0), "SIMPLE", look="REAL")
    assert _covers(_patch(free), 0.3, 0.4), "no ground under the machine"
    assert np.abs(np.asarray(_patch(free).pts)[:, :2]).max() > 3000.0


def test_open_ground_faces_look_up():
    patch = _patch(S.build("GROUND", (6.4, 2.4, 2.0), "SIMPLE", look="REAL"))
    p = np.asarray(patch.pts, float)[np.asarray(patch.faces)]
    n = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    assert (n[:, 2] > 0).all()


@pytest.mark.parametrize("length, beam", [(60.0, 14.0), (78.0, 17.0), (150.0, 30.0)])
@pytest.mark.parametrize("bow", [-1, 1])
def test_hull_is_one_closed_ship(length, beam, bow):
    from fresing_render.core.ship_hull import MATS, Hull
    h = Hull(length=length, beam=beam, bow=bow)
    out = h.outline()
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(out, out[1:] + out[:1])) / 2
    assert 0.7 * h.water_length * beam < area < h.water_length * beam, "the waterline is no ship's"
    xs = [p[0] for p in out]
    assert abs(max(xs) - min(xs) - h.water_length) < 0.01
    assert max(abs(p[1]) for p in out) <= beam / 2 + 1e-6
    assert h.half_beam(h.stern_x + bow * 0.5 * length, -h.freeboard) > 0.45 * beam
    assert h.stem(h.foredeck) > h.stem(-h.freeboard), "the bow does not rake forward"
    for sh in h.shapes(deck=False):
        if isinstance(sh, S.Quad) and sh.mat.startswith("hull"):
            assert S.quad_normal(sh)[0] * -bow > 0, "the transom looks into the ship"
    for q in h.decks(MATS):
        if q.mat == "deck_sea":
            assert S.quad_normal(q)[2] > 0


def test_quay_vessel_makes_way_for_a_big_model():
    assert S.build("QUAY", (6.4, 2.4, 2.0), look="REAL").moored is not None
    assert S.build("QUAY", (110.0, 22.0, 40.0), look="REAL").moored is None
    over = S.build("QUAY", (6.4, 2.4, 2.0), look="REAL", hole=(-45.0, -35.0, 45.0, 35.0))      # a terrain over the water
    assert over.moored is None


def test_hull_sides_look_outwards_in_blender(scene):
    s = scene.fresing
    s.background = "DECK"
    ship = _env_objects(scene, "structure")[0]
    me = ship.data
    mats = [m.name[len(surroundings.MAT_PREFIX):] if m else "" for m in me.materials]
    n = len(me.polygons)
    mi, nor, cen = np.empty(n, np.int32), np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.polygons.foreach_get("material_index", mi)
    me.polygons.foreach_get("normal", nor)
    me.polygons.foreach_get("center", cen)
    nor, cen = nor.reshape(-1, 3), cen.reshape(-1, 3)
    pick = np.isin(mi, [mats.index(k) for k in ("hull_red_sea", "hull_boot")]) & (np.abs(cen[:, 1]) > 1.0) \
        & (np.abs(nor[:, 1]) > 0.3)
    assert pick.sum() > 50
    assert (nor[pick, 1] * np.sign(cen[pick, 1]) > 0).mean() > 0.99


def test_a_new_project_gets_real_places_an_old_one_keeps_plain(scene):
    """Real comes with a background picked; what an older project stored (no choice at all) stays plain."""
    s = scene.fresing
    assert not s.is_property_set("env_look")
    s.background = "SKY"
    assert s.env_look == "REAL" and surroundings.root_object()["fr_kind"] == "GROUND"
    # an older project: the background is stored, the look is not
    s.property_unset("env_look")
    world.apply(scene, s)
    assert s.env_look == "PLAIN" and not _env_objects(scene)
    s.exposure = 0.3                                              # any other setting: still plain
    assert not _env_objects(scene)
    s.background = "QUAY"                                         # a click: the real quay
    assert s.env_look == "REAL" and s.live_update
    s.env_look = "PLAIN"                                          # the user's own choice stands
    s.background = "DECK"
    assert s.env_look == "PLAIN"


def test_saved_scenes_keep_their_look(scene):
    import json
    s = scene.fresing
    s.background = "DECK"
    states.save_shot(scene, "Real ship")
    shot = scene.fresing.shots["Real ship"]
    assert json.loads(shot.world)["env_look"] == "REAL"
    old = json.loads(shot.world)
    del old["env_look"]                                           # as saved by an older version
    states.apply_settings_json(scene, json.dumps(old))
    assert s.background == "DECK" and s.env_look == "PLAIN"
    states.apply_shot(scene, "Real ship")
    assert s.env_look == "REAL"


def test_a_saved_studio_scene_leaves_the_look_open(scene):
    import json
    s = scene.fresing
    states.save_shot(scene, "Studio")
    assert "env_look" not in json.loads(scene.fresing.shots["Studio"].world)
    states.apply_shot(scene, "Studio")
    s.background = "SKY"
    assert s.env_look == "REAL"


def test_open_ground_follows_the_terrain(scene):
    from fresing_render.blender import maker_terrain
    s = scene.fresing
    s.background = "SKY"
    before = surroundings.root_object()["fr_key"]
    maker_terrain.make(scene, 200.0, 160.0)
    root = surroundings.root_object()
    assert root["fr_key"] != before
    t = maker_terrain.current(scene)
    x0, y0, x1, y1 = t.rect
    floor = _env_objects(scene, "floor")[0]
    me = floor.data
    cen = np.empty(len(me.polygons) * 3, np.float32)
    me.polygons.foreach_get("center", cen)
    cen = cen.reshape(-1, 3) + np.array(floor.matrix_world.translation)
    inside = (cen[:, 0] > x0 + 0.01) & (cen[:, 0] < x1 - 0.01) & (cen[:, 1] > y0 + 0.01) & (cen[:, 1] < y1 - 0.01)
    assert not inside.any(), "the ground covers the terrain"
    maker_terrain.remove(scene)
    assert surroundings.root_object()["fr_key"] == before


def test_vessel_motion_and_foam_read_the_real_hull(scene):
    from fresing_render.blender import vessel_motion
    s = scene.fresing
    s.background = "DECK"
    mn, mx = logic.cached_bounds(scene)
    lay = S.build("DECK", tuple(float(v) for v in np.maximum(mx - mn, 0.05)), s.env_detail, s.water_level, look="REAL")
    hull = vessel_motion.hull(scene)
    root = surroundings.root_object()
    assert abs(hull["length"] - lay.ship.water_length) < 0.01 and abs(hull["beam"] - lay.ship.beam) < 0.01
    assert abs(hull["middle"][0] - root.location.x - lay.ship.middle[0]) < 0.01
    lines = surroundings._measure_waterlines(scene, s, "DECK", root, -lay.ship.freeboard + root.location.z)
    assert len(lines) == 1 and np.ptp(lines[0][:, 0]) == pytest.approx(lay.ship.water_length, abs=0.01)


# ---------------------------------------------------------------------------
# the ship and the quay, round 2 (task 0815)
# ---------------------------------------------------------------------------

def _count(lay, *mats):
    return sum(1 for s in lay.all_shapes() if s.mat in mats)


@pytest.mark.parametrize("detail", ["SIMPLE", "DETAILED"])
@pytest.mark.parametrize("size", [(2.0, 1.0, 1.5), (12.0, 3.0, 40.0), (80.0, 12.0, 30.0)])
def test_things_around_go_from_none_to_many_and_keep_clear(size, detail):
    lays = [S.build("QUAY", size, detail, look="REAL", things=a) for a in (0.0, 0.6, 1.0)]
    counts = [sum(1 for _ in lay.all_shapes()) for lay in lays]
    assert counts[0] < counts[1] < counts[2]
    assert _count(lays[0], "fence_wire", "weeds") == _count(lays[0], "weeds"), "0 % still has a fence"
    assert _count(lays[1], "fence_wire") > 10
    for lay in lays:
        for role in ("structure", "contents"):
            for sh in lay.parts[role]:
                if not isinstance(sh, S.Loft):
                    assert not S.overlaps_keepout(sh, lay.keepout), (sh.mat, S.footprint(sh))
        for sh in lay.parts["contents"]:
            if sh.mat in ("rubber", "wood", "cardboard", "fence_wire", "gate"):
                assert not S.blocks_view(sh, lay), (sh.mat, S.footprint(sh))
        q = lay.quay
        assert q.qx > size[0] / 2 + 5 and q.land > size[1] / 2 + 5, "the quay does not fit the machine"


def test_the_concrete_ends_broken_not_straight():
    from fresing_render.core import quay_place as Q
    p = Q.place_for(8.0, 4.0, 10.0, 60.0, 40.0)
    strips = Q.broken_edge(p, 8.0)
    back = strips[0][0][1::3]
    assert np.ptp(back[:, 1]) > 3.0, "the back edge is a straight line"
    assert back[:, 1].max() <= -p.land - 0.05 + 1e-9, "a hole in the quay itself"
    for pts, quads in strips:
        q = pts[quads]
        n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
        assert (n[::2, 2] > -1e-9).all(), "the edge's top looks down"
    # the road runs on where the concrete ends, straight through the gate, then bends
    assert float(p.road_at(p.fence_y)) == p.road_x
    assert abs(float(p.road_at(p.fence_y - 200.0)) - p.road_x) > 5.0


@pytest.mark.parametrize("bow", [-1, 1])
def test_the_ship_wears_her_name_on_the_side_and_the_house_has_windows(bow):
    from fresing_render.core.ship_hull import MATS, Hull
    h = Hull(length=78.0, beam=17.0, bow=bow)
    marks = [s for s in h.marks(MATS) if s.mat == MATS["mark"]]
    assert len(marks) > 100
    for sh in marks:
        rings = sh.rings if isinstance(sh, S.Loft) else [sh.pts]
        for x, y, z in (p for r in rings for p in r):
            s = (x - h.stern_x) * h.bow
            if s < 0:                                              # on the transom
                continue
            assert 0.0 < abs(y - h.y) - h.half_at(s, z - h.z) < 0.05, "a mark in the plating or in the air"
    house = h.house(True)
    assert sum(1 for s in house if s.mat == MATS["window"]) > 25
    assert not {"spool", "carousel", "tensioner"} & {s.mat for s in house + [x for g in h.deck_gear() for x in g]}


def test_the_ground_behind_the_quay_has_a_ditch_the_road_crosses():
    lay = S.build("QUAY", (12.0, 3.0, 40.0), "DETAILED", look="REAL")
    q = lay.quay
    patch = next(s for s in lay.parts["floor"] if isinstance(s, S.Patch) and s.mat == "quay_land")
    p = np.asarray(patch.pts, float)
    near = np.abs(p[:, 1] - q.ditch_y) < 1.0
    away = near & (np.abs(p[:, 0] - q.road_x) > 25.0) & (np.abs(p[:, 0] - q.road_x) < 60.0)
    road = near & (np.abs(p[:, 0] - q.road_x) < 3.0)
    assert away.any() and p[away, 2].min() < -0.8, "no ditch"
    assert road.any() and p[road, 2].min() > -0.3, "the road falls into the ditch"


def test_things_around_in_blender(scene):
    import json
    s = scene.fresing
    s.background = "QUAY"
    assert s.env_look == "REAL" and s.env_things == 60

    def names():
        return {m.name[len(surroundings.MAT_PREFIX):] for ob in surroundings._objects(scene) for m in ob.data.materials if m}
    assert {"fence_wire", "ship_glass", "quay_land"} <= names()
    states.save_shot(scene, "Busy quay")
    assert json.loads(scene.fresing.shots["Busy quay"].world)["env_things"] == 60
    s.env_things = 0
    assert "fence_wire" not in names() and "ship_glass" in names()
    states.apply_shot(scene, "Busy quay")
    assert s.env_things == 60 and "fence_wire" in names()
    s.env_look = "PLAIN"
    assert not {"fence_wire", "ship_glass", "quay_land", "quay_used"} & names()
    key = surroundings.root_object()["fr_key"]
    s.env_things = 20                                              # a plain quay has no such row: nothing changes
    assert surroundings.root_object()["fr_key"] == key
