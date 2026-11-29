"""Task 0361: the light pictures and 360° photos of the Fresing assets pack (``blender/world.py``).

Blender as a Python module with the app registered and 0354's made-up test pack (written at test time). Row A: a light
look's picture is the pack's under the same name when the project uses the pack, today's otherwise – a project made
without the pack renders as today. Row B: the photo picker's level "Fresing" (hidden without the pack or with the
switch off), a picked pack photo kept inside the project and complete on a "client PC" with the pack hidden. A client
is the saved file opened alone by a plain Blender (``test_assets_bring.client``).
"""

from __future__ import annotations

import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import assets, lock, ops_main, surroundings, web3d_env, world  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402
from fresing_render.pccheck import assets_test_pack as tp  # noqa: E402

from test_assets_bring import client, complete, same_picture  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def pack(tmp_path_factory):
    base = tmp_path_factory.mktemp("packs")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    folder = str(base / "1.0.0" / ap.FOLDER)
    tp.make(folder, "1.0.0")
    none = str(base / "none")
    os.makedirs(none)
    return {"pack": folder, "none": none}


@pytest.fixture()
def use(monkeypatch):
    monkeypatch.setitem(assets.SWITCH, "read", None)
    monkeypatch.setitem(assets.STATE, "notes", [])
    monkeypatch.setitem(assets.STATE, "log", [])
    ops_main._LIBRARY_SCAN.clear()

    def point(folder):
        monkeypatch.setenv(ap.ENV, folder)
        assets.forget()
        return assets.registry()
    yield point
    assets.forget()
    ops_main._LIBRARY_SCAN.clear()


def new_project():
    """An empty project with a grey box and a camera, as the app sees a new one (its source not stored yet)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assets.forget()
    sc = bpy.context.scene
    me = bpy.data.meshes.new("box")
    s = 0.4
    me.from_pydata([(x * s, y * s, z * s) for x in (-1, 1) for y in (-1, 1) for z in (0, 2)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mat = bpy.data.materials.new("grey")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.6, 0.6, 0.6, 1)
    bsdf.inputs["Metallic"].default_value = 0.6
    bsdf.inputs["Roughness"].default_value = 0.25
    me.materials.append(mat)
    ob = bpy.data.objects.new("box", me)
    sc.collection.objects.link(ob)
    from mathutils import Vector
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.location = Vector((1.6, -2.6, 1.4))
    cam.rotation_euler = (Vector((0, 0, 0.4)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc


def look(sc, name):
    bpy.ops.fresing.light_look(look=name)
    return env_image(sc)


def env_image(sc):
    imgs = [n.image for n in sc.world.node_tree.nodes if n.bl_idname == "ShaderNodeTexEnvironment"]
    assert len(imgs) == 1, imgs
    return imgs[0]


def render(sc, path, samples=4):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.seed = 1
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 96, 54, 100
    sc.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    took = time.perf_counter() - t
    img = bpy.data.images.load(path, check_existing=False)
    px = list(img.pixels)
    bpy.data.images.remove(img)
    n = len(px) // 4
    return [sum(px[c::4]) / n for c in range(3)], took


# ---------------------------------------------------------------------------
# row A: the looks' light pictures
# ---------------------------------------------------------------------------

def test_without_the_pack_every_look_keeps_todays_picture_and_render(pack, use, tmp_path):
    use(pack["none"])
    sc = new_project()
    means = {}
    for name in world.LOOK_IMAGES:
        if name == "OVERCAST":
            continue                                    # the overcast look is the sky; its picture: SKY's weather
        img = look(sc, name)
        assert img.name == world.LOOK_IMAGES[name][0] and not assets.stamp_of(img), (name, img.name)
        means[name] = render(sc, str(tmp_path / f"code_{name}.png"))[0]
    sc.fresing.lighting = "STUDIO"
    world.apply(sc, sc.fresing)
    assert env_image(sc).name == world.STUDIO_IMAGE
    # the same project with the pack beside the app, made before it (source "code"): the very same pictures
    use(pack["pack"])
    sc.fresing.assets_source = "code"
    for name, want in means.items():
        img = look(sc, name)
        assert img.name == world.LOOK_IMAGES[name][0] and not assets.stamp_of(img)
        got = render(sc, str(tmp_path / f"code_again_{name}.png"))[0]
        assert max(abs(a - b) for a, b in zip(got, want)) < 0.01, (name, got, want)
    assert not any(assets.stamp_of(i) for i in bpy.data.images)


def test_a_pack_project_takes_the_packs_light_picture_under_the_same_name(pack, use, tmp_path):
    use(pack["pack"])
    sc = new_project()
    assert assets.source(sc) == "pack"
    img = look(sc, "PRODUCT")
    st = assets.stamp_of(img)
    assert st["id"] == "light:PRODUCT" and st["version"] == "1.0.0", st
    assert img.packed_file is not None and img.size[0] == 2048
    assert not bpy.data.images.get(world.LOOK_IMAGES["PRODUCT"][0])       # today's picture was not made too
    assert world.look_image("PRODUCT") == img                               # asked again: the project's copy
    assert web3d_env.light_picture(sc, {"sky": True})[0] == img           # the 3D page reads the same picture
    # a look the pack does not have keeps today's picture
    other = look(sc, "DARK")
    assert other.name == world.LOOK_IMAGES["DARK"][0] and not assets.stamp_of(other)
    # with the switch off a new project takes today's pictures
    assets.SWITCH["read"] = lambda: False
    try:
        sc2 = new_project()
        assert look(sc2, "PRODUCT").name == world.LOOK_IMAGES["PRODUCT"][0]
    finally:
        assets.SWITCH["read"] = None


def test_a_pack_light_project_is_complete_on_a_client_and_renders_as_fast(pack, use, tmp_path):
    use(pack["none"])
    sc = new_project()
    look(sc, "PRODUCT")
    render(sc, str(tmp_path / "warm.png"))
    code_t = min(render(sc, str(tmp_path / f"code_{i}.png"), samples=16)[1] for i in range(3))
    use(pack["pack"])
    sc = new_project()
    look(sc, "PRODUCT")
    render(sc, str(tmp_path / "warm2.png"))
    pack_t = min(render(sc, str(tmp_path / f"pack_{i}.png"), samples=16)[1] for i in range(3))
    print(f"render 96 x 54, 16 samples: code {code_t:.3f} s, pack {pack_t:.3f} s")
    assert pack_t <= 1.3 * code_t + 0.05, (pack_t, code_t)
    path = str(tmp_path / "work" / "Light é.blend")
    os.makedirs(os.path.dirname(path))
    bpy.ops.wm.save_as_mainfile(filepath=path)
    with_pack = client(path, (), render=True, tmp=str(tmp_path))
    alone = client(path, [pack["pack"]], render=True, tmp=str(tmp_path))
    complete(alone)
    same_picture(alone, with_pack)
    assert any(i["name"].startswith("FRP") for i in alone["images"]), alone["images"]


# ---------------------------------------------------------------------------
# row B: the photo picker's level "Fresing"
# ---------------------------------------------------------------------------

def test_the_picker_lists_the_packs_photos_only_with_the_pack_and_the_switch(pack, use):
    use(pack["none"])
    new_project()
    assert world.pack_photos() == []
    assert not any(v.startswith(world.PHOTO_PREFIX) for v, *_ in ops_main.hdri_items())
    use(pack["pack"])
    rows = ops_main.hdri_items()
    assert rows[0][0] == "fresing:test_hall" and rows[0][1] == "Test hall  ·  Fresing", rows
    assert isinstance(rows[0][3], int)                                   # its picker picture as the icon (0 = none)
    pic = world.pack_photos()[0][2]
    assert os.path.isfile(pic) and pic.endswith("pictures/hdri.test_hall.jpg")
    assets.SWITCH["read"] = lambda: False
    try:
        assert world.pack_photos() == []
    finally:
        assets.SWITCH["read"] = None
    # the Client view may use the picker (its lock lets the operator through)
    assert "fresing.pick_hdri" in lock.ALLOWED


@pytest.mark.parametrize("target", ["BACKGROUND", "LIGHT"])
def test_a_picked_fresing_photo_is_kept_in_the_project_and_complete_on_a_client(pack, use, tmp_path, target):
    use(pack["pack"])
    sc = new_project()
    sc.fresing.assets_source = "code"           # even a project made before the pack: the user picked it
    s = sc.fresing
    if target == "BACKGROUND":
        s.background = "HDRI"
    else:
        s.background, s.lighting = "COLOR", "HDRI"
    ops_main._LIBRARY_SCAN.clear()
    assert bpy.ops.fresing.pick_hdri(path="fresing:test_hall", target=target) == {"FINISHED"}
    assert (s.hdri_path if target == "BACKGROUND" else s.light_hdri_path) == "fresing:test_hall"
    world.apply(sc, s)
    img = env_image(sc)
    st = assets.stamp_of(img)
    assert st["id"] == "hdri:test_hall" and img.packed_file is not None and img.size[0] == 2048, (img.name, st)
    if target == "BACKGROUND":
        assert surroundings._photo_path(s) == "fresing:test_hall"     # "Stand on its ground" finds the photo too
        assert web3d_env.light_picture(sc, {"sky": True})[0] == img
    path = str(tmp_path / f"photo_{target}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    with_pack = client(path, (), render=True, tmp=str(tmp_path))
    alone = client(path, [pack["pack"]], render=True, tmp=str(tmp_path))
    complete(alone)
    same_picture(alone, with_pack)
    # opened again in the app with no pack at all: the project's copy still answers
    use(pack["none"])
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    world.apply(sc, sc.fresing)
    assert assets.stamp_of(env_image(sc))["id"] == "hdri:test_hall"


def test_a_fresing_photo_without_its_copy_or_the_pack_shows_its_fallback(pack, use):
    use(pack["none"])
    sc = new_project()
    s = sc.fresing
    s.background = "HDRI"
    s.hdri_path = "fresing:test_hall"
    world.apply(sc, s)                                                   # never a traceback
    assert env_image(sc).name == world.STUDIO_IMAGE                      # nobody knows the id without a pack
    use(pack["pack"])
    assets.SWITCH["read"] = lambda: False                                # pack there, switch off: its fallback
    try:
        world.apply(sc, s)
        assert env_image(sc).name == world.LOOK_IMAGES["OVERCAST"][0]
    finally:
        assets.SWITCH["read"] = None
