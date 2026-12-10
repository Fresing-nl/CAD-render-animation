"""Prep 0579b (prototype, branch prep/0579b-screens-s2 only): a screen on a CAD face in real Blender – the carrier
written out at load, a video's numbers, one frame as a picture, the material's light, keys read back from Cycles."""

import os
import shutil
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tasks", "0579"))
from make_test_video import read_code  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, ops_import, screens  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
VIDEO = os.path.join(ROOT, "tasks", "0579", "hmi_720p25.mp4")
STANDBY = os.path.join(ROOT, "tasks", "0579", "standby.png")
TOP = 5
TIMES: dict = {}


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    screens.install()
    yield
    screens.uninstall()
    fresing_render.unregister()
    print("\nprep 0579b times:", {k: round(v * 1000, 1) for k, v in TIMES.items()}, "ms")


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=DECALS_A, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def panel(sc):
    return next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL")


def look_down(sc, ob):
    """An ortho camera filling its picture with the screen; Standard view, Cycles, 1 sample."""
    co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    mid = co.mean(axis=0)
    w = np.ptp(co[:, 0])
    cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = w
    cam.location = (mid[0], mid[1], mid[2] + 1.0)
    cam.rotation_euler = (0, 0, 0)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.device = "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    sc.view_settings.view_transform = "Standard"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0, 0, 0)
    return cam


def shown(sc, frame, tmp):
    sc.frame_set(frame)
    path = os.path.join(tmp, f"f{frame}.png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return read_code(a.reshape(h, w, 4)[::-1, :, :3])


def test_video_numbers_and_one_frame_as_a_picture():
    t = time.perf_counter()
    assert screens.video_info(VIDEO) == (25.0, 300, 1280, 720)
    TIMES["video_info"] = time.perf_counter() - t
    for f in (0, 40, 299, 7):
        t = time.perf_counter()
        px = screens.frame_pixels(VIDEO, f)
        TIMES[f"frame_pixels {f}"] = time.perf_counter() - t
        assert px.shape == (720, 1280, 4) and read_code(px[:, :, :3]) == f


def test_a_screen_on_a_face_plays_pauses_and_travels(tmp_path):
    sc = fresh()
    sc.frame_start, sc.frame_end = 1, 100
    p = panel(sc)
    t = time.perf_counter()
    ob = screens.add_on_face(sc, p, TOP, (0.2, 0.15, 0.01), (0, 0, 1), VIDEO, STANDBY)
    TIMES["add_on_face"] = time.perf_counter() - t
    x0, y0, x1, y1 = ob["fr_screen_rect"]
    assert (x1 - x0) / (y1 - y0) == pytest.approx(16 / 9, rel=1e-6)
    z = [v.co.z for v in ob.data.vertices]
    assert max(z) == pytest.approx(min(z)) == pytest.approx(0.01 + 0.0002, abs=1e-6)
    assert ob.parent is p and ob.animation_data.drivers.find("hide_render") is not None
    assert sc[screens.LIGHT_PROP] == core.BRIGHTNESS[core.DAY]
    ob[screens.BRIGHT_PROP] = 0.4                                        # strength 1: true values in Standard
    look_down(sc, ob)
    # play from 0, pause at 1 s, go on at 2 s (25 fps film and video)
    plan = core.Plan(25, 25, 300, 100, 1, events=[core.Event(0, core.PLAY, 0.0), core.Event(1, core.PAUSE),
                                                  core.Event(2, core.GO_ON)])
    nt = ob.data.materials[0].node_tree
    nt.animation_data_clear()
    ob.animation_data.action = None
    screens.write_keys(ob, plan)
    for f in (1, 20, 30, 50, 60, 76):
        t = time.perf_counter()
        assert shown(sc, f, str(tmp_path)) == core.shows_at(plan, f).video_frame, f
        TIMES[f"render {f}"] = time.perf_counter() - t
    # the project travels: saved, the cache emptied, opened again – written out and pointed there by load_post
    blend = str(tmp_path / "screen ä.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    shutil.rmtree(screens.cache_dir())
    t = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=blend)
    TIMES["open (write out)"] = time.perf_counter() - t
    sc = bpy.context.scene
    movie = next(im for im in bpy.data.images if screens.MOVIE_TAG in im)
    assert os.path.dirname(bpy.path.abspath(movie.filepath)) == screens.cache_dir()
    assert os.path.exists(bpy.path.abspath(movie.filepath))
    assert shown(sc, 76, str(tmp_path)) == core.shows_at(plan, 76).video_frame


def test_off_and_standby_and_the_light(tmp_path):
    sc = fresh()
    ob = screens.add_on_face(sc, panel(sc), TOP, (0.2, 0.15, 0.01), (0, 0, 1), VIDEO, STANDBY,
                             start=core.GO_STANDBY)
    look_down(sc, ob)

    def mean(f):
        sc.frame_set(f)
        sc.render.filepath = str(tmp_path / "m.png")
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(sc.render.filepath, check_existing=False)
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(a)
        bpy.data.images.remove(img)
        return float(a.reshape(-1, 4)[:, :3].mean())
    day = mean(1)
    sc.fresing.lighting = "DARK"
    screens.update_light(sc)
    assert sc[screens.LIGHT_PROP] == core.BRIGHTNESS[core.NIGHT]
    night = mean(1)
    assert night < day * 0.6                                 # strength 2.5 → 1: the standby picture dimmer
    ob[screens.STATE_PROP] = core.OFF
    ob.animation_data.action = None
    off = mean(1)
    print(f"\nmean picture: standby day {day:.3f}, night {night:.3f}, off {off:.3f}")
    assert off < night * 0.8                                 # off: dark glass (it still mirrors the studio)


def test_light_classes_and_holes_in_a_face():
    assert core.light_class("DARK", "COLOR") == core.NIGHT
    assert core.light_class("SKY", "SKY", "SUN") == core.OUTDOOR
    assert core.light_class("PRODUCT", "SEA", "SUN") == core.OUTDOOR
    assert core.light_class("SKY", "SKY", "OVERCAST") == core.DAY
    assert core.light_class("STUDIO", "FACTORY") == core.DAY
    outer = [(0, 0), (1, 0), (1, 0.6), (0, 0.6)]
    hole = [(0.45, 0.25), (0.55, 0.25), (0.55, 0.35), (0.45, 0.35)]
    r = core.fit_in(outer, 16 / 9, holes=[hole])
    assert core.rect_in(r, outer, [hole]) and r.w > 0.3
    assert not (r.x0 < 0.5 < r.x1 and r.y0 < 0.3 < r.y1)             # never over the hole
    segs = [((0, 0), (0.5, 0)), ((0.5, 0), (1, 0)), ((1, 0), (1, 0.6)), ((1, 0.6), (0, 0.6)), ((0, 0.6), (0, 0))]
    segs += [(hole[i], hole[(i + 1) % 4]) for i in range(4)]
    got_outer, got_holes = core.face_outline(segs[::-1])
    assert abs(core.loop_area(got_outer)) == pytest.approx(0.6) and len(got_outer) == 4    # the split edge joined
    assert len(got_holes) == 1 and abs(core.loop_area(got_holes[0])) == pytest.approx(0.01)


def test_a_lighter_copy_keeps_every_frame(tmp_path):
    out = str(tmp_path / "lighter.mp4")
    t = time.perf_counter()
    screens.lighter_copy(VIDEO, out, 640)
    TIMES["lighter_copy 300 frames 720p -> 640"] = time.perf_counter() - t
    assert screens.video_info(out) == (25.0, 300, 640, 360)
    assert [read_code(screens.frame_pixels(out, f)[:, :, :3]) for f in (0, 1, 150, 299)] == [0, 1, 150, 299]


def test_view_straight_in_front_of_a_screen():
    from fresing_render.core import view_nav as V
    loc, q, d = V.in_front((1, 2, 3), (0, -1, 0), (0, 0, 1), 0.6, 0.34, 0.5, 0.28, fill=0.8)
    assert V.forward(q) == pytest.approx((0, 1, 0), abs=1e-9)                  # looks into the screen
    assert V.q_rotate(q, (0, 1, 0)) == pytest.approx((0, 0, 1), abs=1e-9)      # its up stays up
    assert d == pytest.approx(max(0.3 / (0.5 * 0.8), 0.17 / (0.28 * 0.8)))
    loc, q, d = V.in_front((0, 0, 0), (0, 0, 1), (0, 1, 0), 0.6, 0.34, 0.5, 0.28)   # a screen facing up
    assert V.forward(q) == pytest.approx((0, 0, -1), abs=1e-9) and V.eye(loc, q, d)[2] == pytest.approx(d)
