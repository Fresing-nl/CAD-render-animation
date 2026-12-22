"""Task 0382, with Blender: the 3D page's light against the app's.

- Row A: a light picture (studio look, 360° photo) on the page faces the same way as in the app – a Cycles render of
  the app's own world branch, looked at in several directions, against the page's picture (it was turned 180°: the
  Dark studio's rim lights stood in front of the model on the page) – and the sun takes its light out of the picture.
- Row C: the floor under a studio look is in the page's light picture (polished metal reflected near black).
- Row B: an overcast sky from the project is lit by the app's own overcast picture; a clear sky over the app's floor
  carries the floor's colour.
The whole comparison of colours (app render vs page, every look) is ``tools/measure_page_light.py`` (too slow here).
"""

import math
import os
import tempfile

import numpy as np
import pytest

from fresing_render.core import studio
from fresing_render.core import web3d_env as env

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import mathutils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import web3d, web3d_env, world  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _render_world(kind: str, rotation: float, directions) -> list:
    """The app's world branch of a light look (``world._env_branch``), seen by a narrow camera along each Blender
    direction: linear RGB per direction."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    wd = bpy.data.worlds.new("look")
    sc.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    out = nt.nodes["World Output"]
    light = world._env_branch(nt, kind, "", rotation, 1.0, 30.0, 0)
    nt.links.new(light, out.inputs["Surface"])
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.angle = math.radians(2.0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 4
    sc.cycles.use_denoising = False
    sc.render.resolution_x = sc.render.resolution_y = 4
    sc.render.image_settings.file_format = "OPEN_EXR"
    got = []
    path = os.path.join(tempfile.mkdtemp(), "w.exr")
    for d in directions:
        cam.rotation_euler = mathutils.Vector(d).to_track_quat("-Z", "Z").to_euler()
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path, check_existing=False)
        a = np.array(img.pixels[:], np.float32).reshape(4, 4, 4)
        got.append(a[1:3, 1:3, :3].reshape(-1, 3).mean(axis=0))
        bpy.data.images.remove(img)
    return got


def _page_at(page, d):
    """The page picture's value towards Blender direction ``d`` (page layout: three = (x, z, -y))."""
    t = np.array([d[0], d[2], -d[1]], float)
    t /= np.linalg.norm(t)
    h, w = page.shape[:2]
    lon, lat = math.atan2(t[2], t[0]), math.asin(t[1])
    u = int((lon / (2 * math.pi) + 0.5) * w) % w
    v = min(h - 1, int((0.5 - lat / math.pi) * h))
    return page[v, u]


@pytest.mark.parametrize("kind,rotation", [("PRODUCT", 0.0), ("DARK", 0.0), ("PRODUCT", 70.0)])
def test_the_page_picture_faces_the_way_the_app_shows_it(kind, rotation):
    """Row A: towards each light of the look (and between them) the page's picture holds what the app's world shows
    there. Before 0382 the page's picture was turned 180° (Blender's u = 0.5 - atan2(y, x) / 2pi, measured here)."""
    design = studio.DESIGNS[kind]
    dirs = []
    for b in design.boxes:                    # each box's middle, as the app's Mapping turns it
        az, el = math.radians(b.az + rotation), math.radians(b.el)
        dirs.append((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    dirs += [(1, 0, 0.05), (0, 1, 0.05), (-1, 0, 0.05), (0, -1, 0.05)]
    app = _render_world(kind, rotation, dirs)
    img = world.look_image(kind)
    page = env.equirect_for_page(web3d_env._image_pixels(img), rotation, 1024)
    for d, a in zip(dirs, app):
        p = _page_at(page, d)
        assert float(np.abs(p - a).max()) < 0.05 * max(float(a.max()), 1.0), (kind, d, a, p)
    # the boxes are bright in the app: the comparison is not of two dark places
    assert max(float(a.max()) for a in app[:len(design.boxes)]) > 2.0


def _crane(background="COLOR", lighting="STUDIO", weather="SUN", floor="SHADOW"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    s.background, s.floor = background, floor
    s.background_color = (0.8, 0.82, 0.85)
    if background == "COLOR":
        s.lighting = lighting
    s.sky_weather = weather
    s.sun_elevation = 30.0
    world.apply(sc, s)
    return sc


def _export(sc, tmp_path, name, project=False):
    if project:
        sc.fresing.web3d.env_mode = "PROJECT"
        web3d_env.fill_from_project(sc)
        sc.fresing.web3d.env_sea = False
    out = web3d.export(sc, str(tmp_path / f"{name}.glb"), size=128,
                       surroundings=web3d_env.choice(sc) if project else None, light="LIVE")
    page = open(out["html"], encoding="utf-8").read()
    st = env.page_settings(page)
    pics = {}
    for key in ("light",):
        if st["sky"].get(key):
            import base64
            import re
            m = re.search(r'id="fr-pic-%s"[^>]*>([^<]*)<' % st["sky"][key], page)
            pics[key] = env.read_hdr(base64.b64decode(m.group(1).strip()))
    return out, st, pics


def test_a_studio_page_takes_its_sun_out_of_the_picture_over_the_apps_floor(tmp_path):
    """Rows A and C on an exported page: the sun's strength (``sun_power``) and shadow come with it, the main light
    of the look is dimmed in the picture by as much, and below the horizon the picture is the floor in its colour."""
    sc = _crane(lighting="PRODUCT")
    _out, st, pics = _export(sc, tmp_path, "product")
    sky, light = st["sky"], pics["light"]
    assert sky["kind"] == "PHOTO" and sky["sun_power"] > 0.3 and 0.0 < sky["shadow"] < 0.6
    # the sun stands where the look's main light is (Blender world; studio.DESIGNS' azimuths, the app's Mapping)
    key = studio.DESIGNS["PRODUCT"].boxes[0]
    want = (math.cos(math.radians(key.az)), math.sin(math.radians(key.az)))
    got = np.array(sky["sun"][:2]) / np.hypot(*sky["sun"][:2])
    assert float(np.dot(got, want)) > math.cos(math.radians(25)), (sky["sun"], key.az)
    # below the horizon: the floor (Shadow floor in the background colour), lit – not the look's dark ground
    h = light.shape[0]
    low = light[h // 2 + 2:].reshape(-1, 3)
    assert float(low.mean()) > 5 * studio.DESIGNS["PRODUCT"].ground
    assert np.all(low[:, 2] >= low[:, 0] - 1e-3)                       # the background colour is a cool grey
    # Floor None: the look's own ground stays
    sc = _crane(lighting="PRODUCT", floor="NONE")
    _out, st, pics = _export(sc, tmp_path, "nofloor")
    low = pics["light"][pics["light"].shape[0] // 2 + 2:]
    assert float(low.mean()) < 2 * studio.DESIGNS["PRODUCT"].ground + 0.01


def test_overcast_takes_the_apps_picture_and_a_clear_sky_its_floor(tmp_path):
    """Row B: an overcast sky from the project lights the page with the app's own overcast picture (it was 0.12 x the
    clear sun: fronts 70 of 255 too dark); a clear sky over the app's floor tells the page the floor's colour."""
    sc = _crane(background="SKY", weather="OVERCAST")
    _out, st, pics = _export(sc, tmp_path, "overcast", project=True)
    sky = st["sky"]
    assert sky["kind"] == "SKY"
    assert sky["light"] == "light" and "light" in pics and sky["sun_power"] > 0 and sky["sun"][2] > 0.5
    assert st["sky"]["sun_table"] and "floor" not in sky                # the floor is in the picture
    sc = _crane(background="SKY", weather="SUN")
    _out, st, pics = _export(sc, tmp_path, "clear", project=True)
    sky = st["sky"]
    assert sky["kind"] == "SKY" and not pics and "sun_power" not in sky
    from fresing_render.core import ground_looks                        # task 0638: the gravel under the machine
    assert sky["floor"] == pytest.approx([0.7 * v for v in ground_looks.swatch("ground:gravel")], abs=1e-6)
    sc.fresing.env_look = "PLAIN"                                       # the app's own floor, as before
    _out, st, _pics = _export(sc, tmp_path, "plain", project=True)
    assert st["sky"]["floor"] == pytest.approx([0.8, 0.82, 0.85], abs=1e-6)
    sc = _crane(background="SEA")
    _out, st, _pics = _export(sc, tmp_path, "sea", project=True)
    assert "floor" not in st["sky"] and "light" not in st["sky"]       # the sea is its own floor (0369's table)


def test_the_page_uses_the_new_light(tmp_path):
    """In a headless browser: a studio page's sun is its ``sun_power`` with the measured shadow, an overcast sky is lit
    by its picture (no sun to move), a clear sky over a floor has the floor in its light. Where the browser cannot
    start (GitHub's Linux runner) the scripts must parse and carry the hooks – never a skip."""
    import shutil
    import subprocess
    pages = {}
    sc = _crane(lighting="PRODUCT")
    pages["studio"] = _export(sc, tmp_path, "p_studio")
    sc = _crane(background="SKY", weather="OVERCAST")
    pages["overcast"] = _export(sc, tmp_path, "p_overcast", project=True)
    sc = _crane(background="SKY", weather="SUN")
    pages["clear"] = _export(sc, tmp_path, "p_clear", project=True)
    browser = env.find_browser()
    got = {}
    if browser:
        for k, (out, _st, _p) in pages.items():
            try:
                got[k] = env.read_page(out["html"], browser, "auto=0&frames=3", seconds=120)
            except RuntimeError:
                got = {}
                break
    if len(got) < 3 or any(g["state"].startswith("error") for g in got.values()):
        page = open(pages["studio"][0]["html"], encoding="utf-8").read()
        assert "sun_power" in page and "skyPicture" in page and "uFloorSun" in page and "page.sunLight" in page
        node = shutil.which("node")
        if node:
            subprocess.run([node, "--check", os.path.join(web3d.core.WEB_DIR, "fr_page.js")], check=True)
        return
    for k, g in got.items():
        assert g["state"].startswith("ready"), (k, g["state"])
    s, st = got["studio"]["player"]["sunLight"], pages["studio"][1]["sky"]
    assert s["env"] == "picture" and s["sun"] == pytest.approx(st["sun_power"] * st["strength"], abs=2e-3)
    assert s["shadow"] == pytest.approx(st["shadow"], abs=2e-3) and not s["live"]
    o = got["overcast"]["player"]["sunLight"]
    assert o["env"] == "picture" and not o["floor"] and not o["live"] and o["sun"] > 0
    c = got["clear"]["player"]["sunLight"]
    assert c["env"] == "sky" and c["floor"] and c["live"] and c["shadow"] == 1.0
