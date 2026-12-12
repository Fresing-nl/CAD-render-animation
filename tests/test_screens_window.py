"""Task 0579b2: the Screens window (bpy as a module) – its rows, a pick that changes nothing, the picture of the picked
screen = what ``screens.shows`` says at that frame (the video's frame code read back), View's eye on the screen's
normal, the Client view, and the cost of a pick on a big file."""

import math
import os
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
from fresing_render.blender import build, item_window, ops_import, screens  # noqa: E402
from fresing_render.blender import ui_screens_window as W  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
VIDEO = os.path.join(ROOT, "tasks", "0579", "hmi_720p25.mp4")     # 300 frames, 25 fps, 1280 x 720, a frame code
TOP = 5
PAGE = W.PAGE


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    item_window.forget()
    assert bpy.ops.fresing.import_step(filepath=DECALS_A, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def part(sc, name, n=0):
    hits = sorted((o for o in build.iter_parts(sc) if o[build.PROP_NAME] == name), key=lambda o: o[build.PROP_UID])
    return hits[n]


def two_screens(sc):
    p = part(sc, "PANEL")
    a = screens.add(p, TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    b = screens.add(p, TOP, (0.2, 0.15, 0.01), (0, 0, 1), only_copy=True)
    item_window.changed()
    return p, a, b


def screen_part(img: np.ndarray, aspect: float) -> np.ndarray:
    """The screen's rectangle out of the square picture (as ``fit_square`` placed it)."""
    size = img.shape[0]
    w, h = (size, round(size / aspect)) if aspect >= 1 else (round(size * aspect), size)
    x0, y0 = (size - w) // 2, (size - h) // 2
    return img[y0:y0 + h, x0:x0 + w, :3]


def test_the_window_lists_every_screen_by_its_part_and_opens_in_the_background():
    sc = fresh()
    p, a, b = two_screens(sc)
    rs = item_window.rows(sc, PAGE)
    assert [r.key for r in rs] == sorted([a.key, b.key], key=lambda k: screens.find(k)[1].name.lower())
    assert {r.group for r in rs} == {"PANEL · 2 screens"}
    labels = {r.key: r for r in rs}
    assert labels[a.key].note == "Video" and labels[a.key].icon == "PLAY"
    assert labels[b.key].note == "Standby"                          # "Video" start without a video
    assert W.item_of(labels[b.key]) == (p, b)
    # the window opens (a background run: as the dialog did) and the first screen is the picked one
    assert bpy.ops.fresing.screens_window("INVOKE_DEFAULT") in ({"RUNNING_MODAL"}, {"FINISHED"}, {"CANCELLED"})
    assert item_window.picked(PAGE, sc).key == rs[0].key
    # the rows are kept while the file stands still, and made again when a screen goes
    made = item_window.STATS["rows_made"]
    item_window.rows(sc, PAGE)
    assert item_window.STATS["rows_made"] == made
    screens.remove(b)
    assert [r.key for r in item_window.rows(sc, PAGE)] == [a.key]


def test_a_pick_changes_nothing_in_the_project():
    sc = fresh()
    _p, a, b = two_screens(sc)
    sel = {o.name for o in bpy.context.selected_objects}
    cam = sc.camera
    stack = len(getattr(bpy.context.window_manager, "operators", []))
    depsgraph_before = sc.frame_current
    assert bpy.ops.fresing.screen_pick(key=b.key) == {"FINISHED"}
    assert item_window.picked_key(PAGE) == b.key and item_window.picked(PAGE, sc).key == b.key
    assert {o.name for o in bpy.context.selected_objects} == sel and sc.camera is cam
    assert sc.frame_current == depsgraph_before
    assert "INTERNAL" in bpy.types.FRESING_OT_screen_pick.bl_options
    assert "UNDO" not in bpy.types.FRESING_OT_screen_pick.bl_options       # no undo step
    assert "UNDO" not in getattr(bpy.types.FRESING_OT_screen_view, "bl_options", set())
    assert len(getattr(bpy.context.window_manager, "operators", [])) == stack
    # a key that is gone: the first screen is shown
    item_window.pick(PAGE, "s-gone")
    assert item_window.picked(PAGE, sc).key in (a.key, b.key)


@pytest.mark.parametrize("frame", [1, 26, 113])
def test_the_picture_shows_the_frame_the_screen_shows_then(frame):
    sc = fresh()
    sc.frame_start, sc.frame_end = 1, 250
    sc.render.fps, sc.render.fps_base = 25, 1.0       # the video's own rate: one film frame = one video frame
    _p, a, _b = two_screens(sc)
    a.start_at = 2.0                         # the video starts at its frame 50
    row = next(r for r in item_window.rows(sc, PAGE) if r.key == a.key)
    shown = screens.shows(sc, a, frame)
    assert shown.state == core.VIDEO and shown.video_frame == 50 + frame - 1
    t = time.perf_counter()
    big = W.picture(sc, row, frame, 1280)                # large enough to read the frame code
    ms = (time.perf_counter() - t) * 1000
    assert big.shape == (1280, 1280, 4)
    part_ = screen_part(big, (a.rect[2] - a.rect[0]) / (a.rect[3] - a.rect[1]))
    assert read_code(part_) == shown.video_frame
    small = item_window.make_picture(PAGE, sc, row, frame)
    assert small.shape == (item_window.SIZE, item_window.SIZE, 4)
    assert item_window._PIC[PAGE.id]["made"] == W.picture_key(sc, row, frame)
    print(f"\n0579b2 picture at 1280 px: {ms:.0f} ms; at {item_window.SIZE} px: {item_window.STATS['picture_ms'][-1]:.0f} ms")


def test_off_standby_and_a_still_picture():
    sc = fresh()
    _p, a, b = two_screens(sc)
    row_b = next(r for r in item_window.rows(sc, PAGE) if r.key == b.key)
    standby = W.picture(sc, row_b, 1, 256)
    a_ = (b.rect[2] - b.rect[0]) / (b.rect[3] - b.rect[1])
    inner = screen_part(standby, a_)
    sb = W._standby(b)[..., :3]
    assert abs(float(inner.mean()) - float(sb.mean())) < 0.03     # the standby picture, as the material lays it
    b.hidden = True
    off = screen_part(W.picture(sc, row_b, 1, 256), a_)
    assert np.allclose(off, W.OFF_GLASS[:3], atol=1e-6)
    b.hidden = False
    b.start = "OFF"
    assert np.allclose(screen_part(W.picture(sc, row_b, 1, 256), a_), W.OFF_GLASS[:3], atol=1e-6)
    # what the picture depends on: a changed setting asks for a new picture, a pick of the same frame does not
    k1 = W.picture_key(sc, row_b, 1)
    assert W.picture_key(sc, row_b, 1) == k1
    b.fit = "FILL"
    assert W.picture_key(sc, row_b, 1) != k1


def test_fit_draws_black_bars_on_a_square_screen():
    sc = fresh()
    _p, a, _b = two_screens(sc)
    a.shape, a.own_w, a.own_h = "OWN", 1.0, 1.0           # a square screen, a 16:9 video: bars above and below
    row = next(r for r in item_window.rows(sc, PAGE) if r.key == a.key)
    img = W.picture(sc, row, 1, 256)
    inner = screen_part(img, (a.rect[2] - a.rect[0]) / (a.rect[3] - a.rect[1]))
    h = inner.shape[0]
    assert float(inner[: h // 10].max()) == 0.0 and float(inner[-h // 10:].max()) == 0.0     # the bars
    assert float(inner[h // 2].max()) > 0.05                                                # the video
    a.fit = "FILL"
    inner = screen_part(W.picture(sc, row, 1, 256), 1.0)
    assert float(inner[: h // 10].max()) > 0.05


def test_view_puts_the_eye_on_the_screens_normal():
    sc = fresh()
    p, a, _b = two_screens(sc)
    p.matrix_world = p.matrix_world @ __import__("mathutils").Matrix.Rotation(0.7, 4, "X")   # a tilted part
    bpy.context.view_layer.update()
    tan_x, tan_y = math.tan(math.radians(30)), math.tan(math.radians(20))
    loc, rot, dist = W.view_of(a, p, tan_x, tan_y)
    c, n, up, w, h = W.screen_frame(a, p)
    from mathutils import Quaternion, Vector
    q = Quaternion(rot)
    eye = Vector(loc) + q @ Vector((0, 0, dist))
    assert (Vector(loc) - c).length < 1e-4
    assert (eye - (c + n * dist)).length < 1e-4                          # on the normal, 0.1 mm
    assert (q @ Vector((0, 1, 0)) - up).length < 1e-4                    # the screen's up is the view's up
    assert math.isclose(dist, max(w / 2 / (tan_x * W.FILL), h / 2 / (tan_y * W.FILL)), rel_tol=1e-9)
    # the screen's width (or height) fills 80 % of the view
    assert max(w / 2 / (dist * tan_x), h / 2 / (dist * tan_y)) == pytest.approx(W.FILL)
    # the centre is the screen's own: its quad's corners lie in the plane through it, round it
    ob = next(o for o in screens.objects_of(a) if o.parent == p)
    co = [p.matrix_world @ v.co for v in ob.data.vertices][:4]
    assert max(abs((v - c).dot(n)) for v in co) < 1e-5
    assert (sum(co, Vector()) / 4 - c).length < 1e-5
    # the part's face lies 0.2 mm behind it
    assert max((p.matrix_world @ v.co - c).dot(n) for v in p.data.vertices) == pytest.approx(-0.0002, abs=1e-5)


def test_the_client_view_allows_the_window_the_pick_and_view_only():
    from fresing_render.blender import lock
    for op in (screens.OP_WINDOW, screens.OP_PICK, screens.OP_VIEW):
        assert lock.allowed(op), op
    assert screens.OP_WINDOW in fresing_render.blender.form_window.WINDOWS
    sc = fresh()
    two_screens(sc)
    saved = lock.ON[0]
    try:
        lock.ON[0] = True
        from fresing_render.blender import workspaces
        old = workspaces.locked
        workspaces.locked = lambda scene: True
        try:
            assert W.locked(sc)
        finally:
            workspaces.locked = old
    finally:
        lock.ON[0] = saved
    assert not W.locked(sc)


def test_a_pick_costs_nothing_on_a_big_file():
    """11,000 more objects (a stand-in of the stress model's size: what a pick could cost is a scene update, and that
    grows with the object count): a pick and a redraw's row lookup stay far below 20 ms."""
    sc = fresh()
    _p, a, b = two_screens(sc)
    me = bpy.data.meshes.new("stand-in")
    me.from_pydata([(0, 0, 0), (0.01, 0, 0), (0, 0.01, 0)], [], [(0, 1, 2)])
    coll = bpy.data.collections.new("stand-ins")
    for i in range(11000):
        ob = bpy.data.objects.new(f"s{i}", me)
        ob[build.PROP_KIND] = "part"
        ob[build.PROP_NAME] = f"BOLT {i % 50}"
        coll.objects.link(ob)
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    item_window.rows(sc, PAGE)                                    # the rows of this file state, once
    times = []
    for key in (a.key, b.key, a.key, b.key, a.key):
        t = time.perf_counter()
        bpy.ops.fresing.screen_pick(key=key)
        row = item_window.picked(PAGE, sc)
        W.item_of(row)
        W.picture_key(sc, row, sc.frame_current)
        times.append((time.perf_counter() - t) * 1000)
    print(f"\n0579b2 pick on 11,000 more objects: {[round(x, 2) for x in times]} ms")
    pics = []
    for f in (1, 2, 3):
        t = time.perf_counter()
        item_window.make_picture(PAGE, sc, item_window.picked(PAGE, sc), f)
        bpy.context.view_layer.update()                       # what the helper picture's coming and going costs
        pics.append((time.perf_counter() - t) * 1000)
    print(f"0579b2 picture (timer step) on 11,000 more objects: {[round(x) for x in pics]} ms")
    assert max(pics) < 500.0
    assert max(times) < 20.0


def test_the_helper_texture_is_not_saved_with_the_project(tmp_path):
    sc = fresh()
    _p, a, _b = two_screens(sc)
    row = next(r for r in item_window.rows(sc, PAGE) if r.key == a.key)
    W.picture(sc, row, 5, 64)
    tex = bpy.data.textures.get(W.HELPER)
    assert tex is not None and tex.users == 0 and tex.image is a.movie
    n_images = len(bpy.data.images)
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert bpy.data.textures.get(W.HELPER) is None
    assert len(bpy.data.images) == n_images                    # nothing of the picture's stays in the project


def test_a_turned_screen_has_a_portrait_picture():
    sc = fresh()
    _p, a, _b = two_screens(sc)
    a.turned = True                                         # a portrait screen; the video stays upright on it
    x0, y0, x1, y1 = a.rect
    assert (y1 - y0) > (x1 - x0)
    row = next(r for r in item_window.rows(sc, PAGE) if r.key == a.key)
    img = W.picture(sc, row, 1, 256)
    screen = np.argwhere(np.abs(img[..., :3] - np.array(item_window.BACK[:3])).max(axis=2) > 1e-4)   # not the rim
    h = int(np.ptp(screen[:, 0])) + 1 if len(screen) else 0
    w = int(np.ptp(screen[:, 1])) + 1 if len(screen) else 0
    assert h == 256 and w < 200                            # the screen stands: full height, narrower than square
