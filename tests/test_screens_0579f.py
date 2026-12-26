"""Task 0579f: one Pause / Play of all screens (the Client view; never saved) and the screens' review fixes of 0668
(FG 2 – 6): a missing beside-video shows standby instead of pink, keys written for the scene that renders, "Add
screen…"'s on/off never opens on, the Shape's lookups without a pass over the file, the Shape's end when Blender ends
it. Each fix's test failed on ``main`` before (0.2.53x)."""

import os
import shutil
import sys
import time
import types

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_test_video import read_code  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, ops_import, ops_screen_shape, screens  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")     # 300 frames, 25 fps, a frame code
TOP = 5


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=DECALS_A, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 100
    sc.render.fps, sc.render.fps_base = 25, 1.0
    return sc


def panel(sc):
    return next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL")


def add_screen(sc, **kw):
    return screens.add(panel(sc), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO, **kw)


def look_down(sc, ob, size=(320, 180)):
    co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])[:4]
    mid = co.mean(axis=0)
    cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", float(np.ptp(co[:, 0]))
    cam.location = (mid[0], mid[1], mid[2] + 1.0)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 1, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = size[0], size[1], 100
    sc.view_settings.view_transform = "Standard"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0, 0, 0)


def picture(sc, f, tmp):
    sc.frame_set(f)
    path = os.path.join(str(tmp), f"p{f}_{time.perf_counter_ns()}.png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1, :, :3]


def holds(it) -> bool:
    ad = it.material.node_tree.animation_data
    return ad is not None and any(d.data_path == screens.OFFSET_PATH for d in ad.drivers)


# ============================================================================ Pause / Play of all screens
def test_pause_holds_the_picture_over_the_keys_and_play_gives_them_back(tmp_path):
    sc = fresh()
    it = add_screen(sc)
    two = screens.add(panel(sc), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO, only_copy=True)
    (ob,) = [o for o in screens.objects_of(it)]
    look_down(sc, ob)
    nt = it.material.node_tree
    keys = [tuple(k.co) for f in screens._fcurves(nt) if f.data_path == screens.OFFSET_PATH for k in f.keyframe_points]
    assert read_code(picture(sc, 30, tmp_path)) == 29
    assert not screens.paused()
    assert screens.pause_all(sc) == 2                 # every screen of the file, held at the frame shown
    assert screens.paused() and holds(it) and holds(two)
    for d in nt.animation_data.drivers:
        assert d.driver.is_simple_expression          # works with "Auto Run Python Scripts" off
    assert read_code(picture(sc, 70, tmp_path)) == 29
    assert screens.pause_all(sc) == 0                 # already held: nothing more
    assert screens.go_on_all() == 2
    assert not screens.paused()
    assert read_code(picture(sc, 70, tmp_path)) == 69
    assert [tuple(k.co) for f in screens._fcurves(nt) if f.data_path == screens.OFFSET_PATH
            for k in f.keyframe_points] == keys      # the keys untouched


def test_the_button_toggles_and_is_allowed_in_the_client_view():
    sc = fresh()
    assert not bpy.ops.fresing.screen_pause_all.poll()   # no screens: nothing to pause
    add_screen(sc)
    assert bpy.ops.fresing.screen_pause_all() == {"FINISHED"}
    assert screens.paused()
    assert bpy.ops.fresing.screen_pause_all() == {"FINISHED"}
    assert not screens.paused()
    from fresing_render.blender import ops_screens
    assert ops_screens.FRESING_OT_screen_pause_all.fr_client_view
    assert "Pause" in ops_screens.pause_text() or "Play" in ops_screens.pause_text()


def test_a_project_saved_while_paused_opens_playing(tmp_path):
    sc = fresh()
    it = add_screen(sc)
    key = it.key
    sc.frame_set(30)
    screens.pause_all(sc)
    path = str(tmp_path / "paused.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    it = screens.find(key)[1]
    assert screens.paused() and holds(it)             # put back after the save: still paused here
    bpy.ops.wm.open_mainfile(filepath=path)
    it = screens.find(key)[1]
    assert not screens.paused() and not holds(it)     # the file on disk never held it
    # a file that still holds one (an autosave, an older build) is freed at load
    screens.pause_all(bpy.context.scene)
    screens._SAVING[:] = [("no such material", "0")]                        # as if save_pre had not run
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "held.blend"))
    finally:
        screens._SAVING[:] = []
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "held.blend"))
    assert not screens.paused()


def test_build_and_stop_while_paused_take_the_pause_off():
    sc = fresh()
    it = add_screen(sc)
    a = sc.fresing.animations.add()
    a.name = "A"
    screens.pause_all(sc)
    assert screens.paused()
    animation.bake(sc, a)
    assert not screens.paused() and not holds(it)
    screens.pause_all(sc)
    animation.clear_keys(sc)
    assert not screens.paused()


# ============================================================================ 0668 FG 2: missing beside-video
def test_a_missing_beside_video_shows_standby_not_pink(tmp_path):
    from fresing_render.blender import ops_screen_video as sv
    sc = fresh()
    old = screens.INSIDE_MAX
    screens.INSIDE_MAX = 1000                          # the test video counts as "above 100 MB"
    try:
        it = screens.add(panel(sc), TOP, (0.2, 0.15, 0.01), (0, 0, 1))
        key = it.key
        os.makedirs(tmp_path / "project")
        blend = str(tmp_path / "project" / "Mill.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        assert bpy.ops.fresing.screen_beside(key=key, filepath=VIDEO) == {"FINISHED"}
        it = screens.find(key)[1]
        look_down(bpy.context.scene, screens.objects_of(it)[0], size=(32, 18))
        bpy.ops.wm.save_mainfile()
        assert not screens.video_missing(it)
        shutil.rmtree(tmp_path / "project" / "Mill screens")
        bpy.ops.wm.open_mainfile(filepath=blend)
        sc = bpy.context.scene
        it = screens.find(key)[1]
        assert [i.key for _p, i in sv.missing(sc)] == [key]
        assert screens.video_missing(it)
        assert it.material.node_tree.nodes["Video"].image is not it.movie       # off the Video node
        px = picture(sc, 10, tmp_path)[9, 16]
        assert not (px[0] > 0.6 and px[2] > 0.6 and px[1] < 0.75 * px[0]), px  # not Blender's pink
        assert it.video_beside                                                  # kept: put it back and it plays
    finally:
        screens.INSIDE_MAX = old


# ============================================================================ 0668 FG 3: two scenes, two frame rates
def test_the_keys_follow_the_scene_that_renders():
    sc = fresh()
    it = add_screen(sc)
    B = bpy.data.scenes.new("Second scene")
    for o in sc.collection.all_objects:
        B.collection.objects.link(o)
    B.render.fps, B.render.fps_base = 50, 1.0
    B.frame_start, B.frame_end = sc.frame_start, sc.frame_end
    nt = it.material.node_tree

    def keyed(scene, f):
        (fc,) = [c for c in screens._fcurves(nt) if c.data_path == screens.OFFSET_PATH]
        return core._hold(screens.plan_of(scene, it), f - scene.frame_start + int(round(fc.evaluate(f))))

    screens.on_depsgraph(B, None)                    # B's update before its render
    screens.on_render(B)
    assert [keyed(B, f) for f in (1, 51, 99)] == [screens.shows(B, it, f).video_frame for f in (1, 51, 99)]
    assert list(it.material[screens.KEYS_STAMP]) == [50.0, 1]
    screens.on_render(sc)
    assert [keyed(sc, f) for f in (1, 51, 99)] == [screens.shows(sc, it, f).video_frame for f in (1, 51, 99)]


# ============================================================================ 0668 FG 4: "Add screen…" saved on
def test_add_screen_never_opens_switched_on(tmp_path):
    sc = fresh()
    sc.fresing_screen.placing = True                  # a Ctrl+S while Add screen… waits for a click
    path = str(tmp_path / "placing.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert bpy.context.scene.fresing_screen.placing is False


# ============================================================================ 0668 FG 5 + 6: Shape
def test_the_shape_drawing_looks_the_screen_up_on_its_part(monkeypatch):
    sc = fresh()
    it = add_screen(sc)
    part = panel(sc)
    for i in range(3000):                             # a bigger file: a pass over it is what we must not do
        sc.collection.objects.link(bpy.data.objects.new(f"e{i}", None))
    assert screens.find_on(part.name, it.key) == it
    assert screens.find_on(part.name, "nope") is None
    assert screens.find_on("no such part", it.key) is None
    calls = []
    monkeypatch.setattr(screens, "find", lambda key: calls.append(key) or (None, None))
    ops_screen_shape._DRAW.update(key=it.key, part=part.name)
    try:
        ops_screen_shape._draw_pixel()                 # no region in the background: it returns early
    finally:
        ops_screen_shape._DRAW.update(key="", part="")
    assert calls == []
    t = time.perf_counter()
    for _ in range(100):
        screens.find_on(part.name, it.key)
    assert (time.perf_counter() - t) / 100 < 0.002


def test_the_shape_ends_its_drawing_when_blender_cancels_it():
    sc = fresh()
    it = add_screen(sc)
    ops_screen_shape.start_drawing(it.key, panel(sc).name)
    assert ops_screen_shape.shaping() == it.key
    cls = ops_screen_shape.FRESING_OT_screen_shape
    assert hasattr(cls, "cancel")
    me = types.SimpleNamespace(key=it.key, _part=panel(sc).name, _held=-1, _changed=False, _start=None, _names=[])
    for name in ("_end", "_say"):
        setattr(me, name, types.MethodType(getattr(cls, name), me))
    cls.cancel(me, bpy.context)
    assert ops_screen_shape.shaping() == ""


def test_the_lead_motions_drop_down_draws_the_row_only_with_screens():
    from fresing_render.blender import ui_lead_motions

    class Layout:
        def __init__(self, log):
            self.log = log

        def __getattr__(self, name):
            if name in ("column", "row", "box", "grid_flow", "split"):
                return lambda *a, **k: Layout(self.log)
            if name == "operator":
                return lambda op, **k: self.log.append((op, k.get("text"), k.get("icon"))) or types.SimpleNamespace()
            return lambda *a, **k: Layout(self.log)

        def __setattr__(self, name, value):
            object.__setattr__(self, name, value)

    sc = fresh()
    log: list = []
    ui_lead_motions.draw_menu(Layout(log), bpy.context)
    assert not [x for x in log if x[0] == "fresing.screen_pause_all"]
    add_screen(sc)
    log.clear()
    ui_lead_motions.draw_menu(Layout(log), bpy.context)
    assert ("fresing.screen_pause_all", "Pause the screens", "PAUSE") in log
    screens.pause_all(sc)
    log.clear()
    ui_lead_motions.draw_menu(Layout(log), bpy.context)
    assert ("fresing.screen_pause_all", "Play the screens", "PLAY") in log
