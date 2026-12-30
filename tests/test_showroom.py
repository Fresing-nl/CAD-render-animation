"""Task 0643: the exhibition stand – its sizes, the logo's place, the brand's colours, what a project keeps of it."""
import json
import os

import numpy as np
import pytest

from fresing_render.core import brand
from fresing_render.core import showroom as R
from fresing_render.core import surroundings as S

SIZES = ((1.0, 1.0, 1.0), (2.5, 2.0, 2.4), (1.0, 6.0, 2.0), (8.0, 3.0, 4.0), (40.0, 12.0, 10.0))


def _lay(size, **kw):
    return S.build("SHOWROOM", size, kw.pop("detail", "SIMPLE"), **kw)


# ------------------------------------------------------------------------------------------------ the shapes (no Blender)


def test_its_number_is_12_and_it_is_made_by_the_app():
    assert S.KIND["SHOWROOM"].number == 12 and "SHOWROOM" in S.BUILT
    assert "SHOWROOM" not in S.HALL_KINDS and "SHOWROOM" in S.INDOOR_KINDS


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("style", R.STYLES)
def test_a_stand_fits_the_machine_with_room_to_walk(size, style):
    lay = _lay(size, style=style, around=True, detail="DETAILED")
    st = lay.stand
    w, d, h = size
    assert st.walls
    e = 1e-9
    assert -w / 2 - st.x0 >= 1.3 - e and st.x1 - w / 2 >= 2.0 - e
    assert -d / 2 - st.y0 >= 2.0 - e and st.y1 - d / 2 >= 1.3 - e
    assert 3.0 <= st.height <= 12.0
    # everything of the walls and the things stands outside the walking room round the machine
    for role in ("back", "side", "brand", "things"):
        for sh in lay.parts[role]:
            assert not S.overlaps_keepout(sh, (w / 2 + 0.6, d / 2 + 0.6, h)), (role, sh)
    for x, y, *_ in st.plants:
        assert abs(x) > w / 2 + 0.6 or abs(y) > d / 2 + 0.6
    assert (len(st.plants) > 0) == (style == "WOOD")
    # the logo's box lies on the back wall, inside the band
    px, pz, pw, ph = st.panel
    assert st.x0 < px - pw / 2 and px + pw / 2 < st.x1 and 0.0 < pz - ph / 2 and pz + ph / 2 < st.height


def test_above_40_m_a_floor_without_walls():
    for size in ((40.5, 5.0, 5.0), (5.0, 5.0, 60.0)):
        lay = _lay(size, around=True, style="WOOD")
        assert not lay.stand.walls and set(lay.parts) <= {"floor", "rim", "aisle", "backdrop", "soft_light"}
    assert _lay((40.0, 5.0, 5.0)).stand.walls


def _logo_seen(st, boxes, view):
    px, pz, pw, ph = st.panel
    g = np.array([(px + a * pw / 2, st.y1, pz + b * ph / 2) for a in (-0.8, 0.0, 0.8) for b in (-0.8, 0.0, 0.8)])
    return float(R.seen(boxes, g, view).mean())


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("aspect", (1.0, 3.6))
def test_the_logo_is_whole_in_the_hero_view(size, aspect):
    """A machine as machines are: a bed, and a column on its right at the back. The box goes where it is seen."""
    w, d, h = size
    parts = np.array([((-w / 2, -d / 2, 0.0), (w / 2, d / 2, 0.3 * h)), ((0.25 * w, 0.1 * d, 0.0), (w / 2, d / 2, h))])
    assert _logo_seen(_lay(size, boxes=parts, aspect=aspect).stand, parts, R.VIEWS[0][0]) > 0.6


@pytest.mark.parametrize("size", SIZES)
def test_a_solid_block_leaves_the_logo_whole_in_one_of_the_views(size):
    """The worst case: the machine fills the picture without a gap."""
    w, d, h = size
    block = [((-w / 2, -d / 2, 0.0), (w / 2, d / 2, h))]
    st = _lay(size, aspect=3.6).stand
    assert max(_logo_seen(st, block, v) for v, _k in R.VIEWS) > 0.3


@pytest.mark.parametrize("size", SIZES)
def test_no_plant_stands_before_the_logo(size):
    w, d, h = size
    st = _lay(size, style="WOOD").stand
    px, pz, pw, ph = st.panel
    g = np.array([(px + a * pw, st.y1, pz + b * ph) for a in (-0.4, 0.0, 0.4) for b in (-0.4, 0.0, 0.4)])
    assert len(st.plants) >= 3
    for x, y, z, height, *_ in st.plants:
        bush = ((x - 0.3, y - 0.3, 0.0), (x + 0.3, min(y + 0.3, st.y1 - 0.15), z + height))
        for view, _k in R.VIEWS:
            assert not R.hidden(bush, g, ((-w / 2, -d / 2, 0.0), (w / 2, d / 2, h)), view), (x, y, view)


def test_the_walls_know_their_side():
    st = R.dims(2.0, 2.0, 2.0)
    assert R.plane(st, "back")[:3] == (0.0, 1.0, st.y1) and R.plane(st, "side")[:3] == (-1.0, 0.0, -st.x0)
    assert R.plane(st, "frame_right")[2] == st.x1 and R.plane(st, "frame_front")[2] == -st.y0
    assert R.plane(st, "back")[3] < -1e5 < R.plane(st, "frame_front")[3]       # a beam only hides from above
    assert R.plane(st, "floor") is None


def test_the_stand_is_the_same_every_time():
    a, b = (_lay((3.0, 2.0, 2.0), style="WOOD", around=True, detail="DETAILED") for _ in range(2))
    assert a.stand == b.stand and [repr(s) for s in a.parts["back"]] == [repr(s) for s in b.parts["back"]]


# ------------------------------------------------------------------------------------------------ the brand's colours


def test_the_light_for_a_grey_grows_with_the_grey():
    v = R.to_scene([(g, g, g) for g in np.linspace(0.05, 0.98, 60)])
    assert (np.diff(v.mean(1)) > 0).all() and 0.15 < R.to_scene((0.5, 0.5, 0.5))[1] < 0.3


def test_a_logo_that_does_not_read_gets_a_plate():
    dark = np.zeros((10, 30, 4), np.float32)
    dark[2:8, 2:28] = (0.05, 0.05, 0.06, 1.0)
    c1 = brand.hex_to_rgb("#1A2027")
    assert R.panel_colour(c1, dark) == R.PLATES[0]                                      # dark on dark: a white plate
    white = dark.copy()
    white[2:8, 2:28, :3] = 1.0
    assert R.panel_colour(c1, white) == pytest.approx(c1)
    solid = np.ones((10, 30, 4), np.float32)
    solid[..., :3] = (0.2, 0.4, 0.6)
    solid[4:6, 10:20, :3] = 1.0
    assert R.panel_colour(c1, solid) == pytest.approx((0.2, 0.4, 0.6))                  # a picture with its own ground
    assert R.panel_colour(c1, None) == pytest.approx(c1)
    assert R.ink_on((1, 1, 1)) == R.PLATES[1] and R.ink_on(c1) == R.PLATES[0]


def test_the_logo_loses_its_empty_border_and_big_ones_shrink():
    px = np.zeros((400, 5000, 4), np.float32)
    px[100:300, 1000:4000] = (1.0, 0.0, 0.0, 1.0)
    t = R.trim(px)
    assert t.shape[:2] == (200, 3000)
    out = R.picture_on(t, (0.0, 0.0, 0.0))
    assert out.shape == (100, 1500, 3) and out[50, 700, 0] > 0.5
    assert R.trim(np.zeros((4, 4, 4))).shape == (4, 4, 4)


# ------------------------------------------------------------------------------------------------ in Blender

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import render, showroom_looks, states, surroundings  # noqa: E402

STEP = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def _registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _kit(folder, name="Nordwerk", color1="#0B5D66", color2="#F2A03D", ink=(255, 255, 255)):
    px = np.zeros((60, 240, 4), np.uint8)
    px[10:28, 10:110] = px[32:50, 130:230] = (*ink, 255)      # (see-through between: the box shows round it)
    png = os.path.join(folder, "logo_src.png")
    brand.write_png(png, px)
    brand.save_kit(folder, brand.BrandKit(name, color1=color1, color2=color2, contact="nordwerk.example"), png)


@pytest.fixture()
def scene(tmp_path, monkeypatch):
    kits = tmp_path / "kits"
    kits.mkdir()
    monkeypatch.setenv("FRESING_BRAND_KITS_DIR", str(kits))
    _kit(str(kits))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    s = sc.fresing
    s.out_folder = str(tmp_path)
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = 128, 72
    s.use_gpu = False
    return sc


def _objs(role=None):
    return [ob for ob in surroundings._objects(bpy.context.scene) if role is None or ob[surroundings.TAG] == role]


def _names():
    return {ob.name.split(": ")[-1] for ob in _objs()}


def test_the_project_without_a_kit_shows_fresings_and_says_so(scene):
    scene.fresing.background = "SHOWROOM"
    assert {"logo", "contact", "back", "side", "floor", "rim", "backdrop", "soft_light"} <= _names()
    assert showroom_looks.kit(scene).name == brand.SHIPPED_NAME and "no brand kit" in showroom_looks.note(scene)
    assert "Fresing" in showroom_looks.label(scene)


def test_a_picked_kit_and_the_projects_own(scene):
    s = scene.fresing
    s.background = "SHOWROOM"
    assert bpy.ops.fresing.stand_kit(pick="KIT:Nordwerk") == {"FINISHED"}
    assert s.env_stand_kit == "Nordwerk" and showroom_looks.note(scene) == ""
    ob = _objs("rim")[0]
    assert tuple(ob["fr_c1"]) == pytest.approx(brand.rgb_linear("#0B5D66"), abs=1e-6)
    assert tuple(ob["fr_c2"]) == pytest.approx(brand.rgb_linear("#F2A03D"), abs=1e-6)
    assert bpy.data.images[showroom_looks.SOURCE].packed_file and bpy.data.images[showroom_looks.PICTURE].packed_file
    # the project's own kit: a name without a logo stands on the wall as words, a changed colour shows at once
    assert bpy.ops.fresing.stand_kit(pick="OWN") == {"FINISHED"}
    s.brand_name = "Own company"
    assert "name" in _names() and "logo" not in _names() and "this project's" in showroom_looks.label(scene)
    s.brand_color2 = (0.5, 0.1, 0.1)
    assert tuple(_objs("rim")[0]["fr_c2"]) == pytest.approx((0.5, 0.1, 0.1), abs=0.01)


def test_the_logo_goes_along_to_a_pc_without_the_kit(scene, tmp_path, monkeypatch):
    s = scene.fresing
    s.env_stand_kit = "Nordwerk"
    s.background = "SHOWROOM"
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    empty = tmp_path / "none"
    empty.mkdir()
    monkeypatch.setenv("FRESING_BRAND_KITS_DIR", str(empty))
    for f in os.listdir(tmp_path / "kits"):
        os.remove(tmp_path / "kits" / f)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    before = surroundings.root_object()["fr_key"]
    logo = next(o for o in _objs("brand") if o.name.endswith("logo")).name
    surroundings.ensure(sc, sc.fresing)
    assert surroundings.root_object()["fr_key"] == before and logo in bpy.data.objects          # nothing made again
    sc.fresing.env_stand_style = "DARK"                                 # and made again it still has the kit
    assert showroom_looks.kit(sc).state == "kept" and "logo" in _names() and showroom_looks.note(sc) == ""
    assert tuple(_objs("rim")[0]["fr_c1"]) == pytest.approx(brand.rgb_linear("#0B5D66"), abs=1e-6)
    sc.fresing.background = "COLOR"                                     # away and back
    sc.fresing.background = "SHOWROOM"
    assert "logo" in _names() and showroom_looks.kit(sc).name == "Nordwerk"
    sc.fresing.env_stand_kit = "Unknown"
    assert "not on this PC" in showroom_looks.note(sc)


def test_things_around_and_styles(scene):
    s = scene.fresing
    s.background = "SHOWROOM"
    assert not s.env_stand_things and not _objs("things") and not _objs("person") and not _objs("plants")
    s.env_stand_things = True
    assert len(_objs("things")) == 1 and len(_objs("person")) == 1
    assert not [m.name for m in _objs("person")[0].data.materials if "hivis" in m.name or "reflective" in m.name]
    s.env_stand_style = "WOOD"
    assert len(_objs("plants")) >= 6
    s.background = "COLOR"
    assert not _objs() and not [m for m in bpy.data.meshes if m.get("fr_stand_plant")]


def test_a_ready_made_tv_hangs_on_the_stands_wall(scene):
    """What Add ready-made screen does with a click on the wall: it hangs there, and the stand keeps its size and it."""
    from mathutils import Vector
    from fresing_render.blender import hover, screen_models
    s = scene.fresing
    s.background = "SHOWROOM"
    bpy.context.view_layer.update()
    st = _objs("side")[0]
    c = [st.matrix_world @ Vector(v) for v in st.bound_box]
    x, y, z0 = max(v.x for v in c), sum(v.y for v in c) / 8, min(v.z for v in c)
    away = Vector((-1.0, 0.0, 0.0))
    hit, loc, normal, _i, ob, _m = hover.ray(scene, bpy.context.evaluated_depsgraph_get(), Vector((x + 1.0, y, z0 + 2.0)), away)
    assert hit and ob.name == st.name and normal.x > 0.99
    screen_models.put(scene, "MONITOR", tuple(loc), tuple(normal), tuple(away), style="TV")
    bpy.context.view_layer.update()
    tv = screen_models.models(scene)[0]
    place, size = tv.matrix_world.copy(), dict(surroundings.root_object().items())["fr_max"][:]
    assert abs(place.translation.x - x) < 0.2
    s.env_stand_style = "DARK"
    assert surroundings.root_object()["fr_max"][:] == size and tv.matrix_world == place
    assert not surroundings.misfit(scene)


def test_a_saved_scene_and_the_queue_know_the_stand(scene):
    from fresing_render.blender import queue
    s = scene.fresing
    s.background = "SHOWROOM"
    s.env_stand_kit, s.env_stand_style, s.env_stand_things = "Nordwerk", "DARK", True
    shot = states.save_shot(scene, "Stand")
    data = json.loads(shot.world)
    assert data["env_stand_style"] == "DARK" and data["env_stand_kit"] == "Nordwerk" and data["env_stand_things"] is True
    stamp = dict(queue._scene_settings(s))
    assert "Nordwerk" in stamp["stand"]
    s.env_stand_kit, s.env_stand_style, s.env_stand_things = "", "WHITE", False
    s.background = "COLOR"
    assert "stand" not in dict(queue._scene_settings(s))
    assert "env_stand_style" not in json.loads(states.settings_json(s, states.WORLD_KEYS))   # no other place names it
    states.apply_shot(scene, "Stand")
    assert (s.env_stand_kit, s.env_stand_style, s.env_stand_things) == ("Nordwerk", "DARK", True) and _objs("things")


def _picture(scene, path, eye, to, lens=24.0):
    from mathutils import Vector
    cam = bpy.data.objects.get("t cam") or bpy.data.objects.new("t cam", bpy.data.cameras.new("t cam"))
    if cam.name not in scene.collection.objects:
        scene.collection.objects.link(cam)
    cam.data.lens = lens
    cam.matrix_world = (Vector(eye) - Vector(to)).to_track_quat("Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = Vector(eye)
    cam.data.clip_end = 500.0
    scene.camera = cam
    render.render_still(scene, scene.fresing, "draft", filepath=str(path))
    img = bpy.data.images.load(str(path))
    a = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[..., :3]
    bpy.data.images.remove(img)
    return a


def _patches(a, b) -> float:
    """The largest difference of two pictures over patches of 4 x 4 pixels (single pixels are render noise)."""
    d = (a - b)[:a.shape[0] // 4 * 4, :a.shape[1] // 4 * 4]
    return float(np.abs(d.reshape(d.shape[0] // 4, 4, -1, 4, 3).mean((1, 3))).max())


def _calm(scene, path, eye, to):
    """The median of five pictures with other noise: in one 64 px draft a patch on a small bright part differs by up to
    0.03 from noise alone (task 0807e: its crane has more of those)."""
    out = []
    for seed in range(5):
        scene.cycles.seed = seed
        out.append(_picture(scene, path, eye, to))
    scene.cycles.seed = 0
    return np.median(out, axis=0)


def test_a_wall_never_stands_between_the_camera_and_the_machine(scene, tmp_path):
    """From behind each wall the picture is the same with and without that wall's objects."""
    s = scene.fresing
    s.true_colours = False                       # (the limit below was measured in these colours, task 0855a)
    s.env_stand_style = "WOOD"
    s.background = "SHOWROOM"
    from fresing_render.blender import logic
    mn, mx = logic.cached_bounds(scene)
    mid, r = (np.array(mn) + np.array(mx)) / 2, float(np.linalg.norm(np.array(mx) - np.array(mn)))
    for sides, eye in ((("back", "brand", "plants"), (0.1 * r, 1.6 * r, 0.3 * r)), (("side",), (-1.6 * r, -0.1 * r, 0.3 * r))):
        away = np.array(eye) + mid
        seen = _calm(scene, tmp_path / "a.png", away, mid)
        gone = [o for o in _objs() if o[surroundings.TAG] in sides and o.get("fr_side_of", sides[0]) == sides[0]]
        assert gone
        for o in gone:
            o.visible_camera = False
        bare = _calm(scene, tmp_path / "b.png", away, mid)
        for o in gone:
            o.visible_camera = True
        assert _patches(seen, bare) < 0.04, sides            # calmed: 0.027 with the crane before 0807e, 0.030 now (the floor)
        front = _picture(scene, tmp_path / "c.png", mid - np.array(eye) * (1, 1, -1), mid)      # from the open side: there
        for o in gone:
            o.visible_camera = False
        assert _patches(front, _picture(scene, tmp_path / "d.png", mid - np.array(eye) * (1, 1, -1), mid)) > 0.08
        for o in gone:
            o.visible_camera = True


def test_the_logo_keeps_its_colours_whatever_the_exposure(scene, tmp_path):
    """The light box in the brand's first colour, read from pictures at two exposures and brightnesses."""
    s = scene.fresing
    s.env_stand_kit = "Nordwerk"
    s.background = "SHOWROOM"
    box = next(o for o in _objs("brand") if o.data.materials and "st_box" in o.data.materials[0].name)
    want = np.array(brand.hex_to_rgb("#0B5D66"))
    for exposure, light in ((0.0, 1.0), (1.0, 2.0)):
        s.exposure, s.light_strength = exposure, light
        bpy.context.view_layer.update()
        c = np.array([box.matrix_world @ v.co for v in box.data.vertices])
        at = np.array((c[:, 0].min() + 0.08, c[:, 1].min(), c[:, 2].mean()))
        a = _picture(scene, tmp_path / "x.png", at - (0, 0.6, 0), at, lens=400.0)
        got = np.median(a.reshape(-1, 3), axis=0)
        if np.abs(got - want).max() > 0.03:                              # (a 16-bit PNG loads as linear values)
            got = 1.055 * got ** (1 / 2.4) - 0.055
        assert np.abs(got - want).max() < 0.03, (exposure, got, want)


def test_an_older_project_is_not_touched(scene):
    """The other backgrounds' keys name nothing of the stand: nothing is built again in a project from before."""
    s = scene.fresing
    s.background = "FACTORY"
    assert "stand" not in json.loads(surroundings.root_object()["fr_key"])
