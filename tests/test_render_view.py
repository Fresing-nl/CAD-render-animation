"""Task 0308: Make – the large icons, the outputs strip of the output windows (switching), Blender's tabs hidden there,
and Render this view (the same picture as Render image from a camera at the same place; nothing left behind after a
render, an error or a cancel).

The fitting rule and the icon drawings are checked without Blender; the rest in Blender as a Python module (a 3D view
does not exist there: the view is a stand-in with the same matrices a real one has – the real app's test is
``tools/ui_test_left.py`` and the PC check's ``scene.render_view``).
"""

import math
import os
from types import SimpleNamespace

import numpy as np
import pytest

from fresing_render.core import make_icons, view_camera

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


# ---------------------------------------------------------------------------
# pure Python
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("view, aspect, want", [
    ((0.6, 0.3375), 16 / 9, (0.6, 0.3375)),        # the picture has the view's shape: exactly the view
    ((0.6, 0.45), 16 / 9, (0.8, 0.45)),            # a 4:3 view into a 16:9 picture: more at the sides
    ((0.6, 0.45), 1.0, (0.6, 0.6)),                # … into a square picture: more above and below
    ((0.6, 0.3375), 3 / 4, (0.6, 0.8)),            # a wide view into an upright picture: the width is kept
])
def test_the_picture_is_fitted_round_the_view(view, aspect, want):
    x, y = view_camera.fit_halves(*view, aspect)
    assert x == pytest.approx(want[0]) and y == pytest.approx(want[1])
    assert x >= view[0] - 1e-12 and y >= view[1] - 1e-12           # nothing of the view is cut off
    assert x / y == pytest.approx(aspect)


def test_the_camera_from_a_projection():
    tx, ty = math.tan(math.radians(30)), math.tan(math.radians(30)) * 9 / 16
    persp = view_camera.fit([[1 / tx, 0, 0, 0], [0, 1 / ty, 0, 0], [0, 0, -1, -0.2], [0, 0, -1, 0]], True, 1920, 1080)
    assert persp["type"] == "PERSP"
    assert persp["lens"] == pytest.approx(18 / tx)                  # 60° across a 36 mm sensor
    ortho = view_camera.fit([[2 / 8.0, 0, 0, 0], [0, 2 / 4.5, 0, 0], [0, 0, -0.01, 0], [0, 0, 0, 1]], False, 1920, 1080)
    assert ortho == {"type": "ORTHO", "ortho_scale": pytest.approx(8.0), "half": (pytest.approx(4.0),
                                                                                   pytest.approx(2.25))}
    with pytest.raises(ValueError):
        view_camera.fit([[0, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], True, 10, 10)


@pytest.mark.parametrize("key", make_icons.KEYS)
def test_each_output_has_a_large_icon(key):
    coords, cols = make_icons.icon(key)
    n = len(coords) // 6
    assert n >= 4 and len(coords) == 6 * n and len(cols) == 12 * n
    for a, b, c, _col in make_icons.triangles(key):                  # the drawing stays on its grid: nothing clipped
        for x, y in (a, b, c):
            assert -0.5 <= x <= make_icons.SIZE + 0.5 and -0.5 <= y <= make_icons.SIZE + 0.5, (key, x, y)


def test_every_make_output_has_its_icon():
    from fresing_render.blender import ui_top
    assert [o[0] for o in ui_top.OUTPUTS] == list(make_icons.KEYS)


# ---------------------------------------------------------------------------
# Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, cameras, ops_make, ops_render_view, ops_settings, ops_setup  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def crane(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    s = sc.fresing
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = 64, 36
    s.use_gpu = False
    s.quality = "draft"
    return sc


def _shot_camera(scene, lens=30.0):
    """A camera looking at the crane from the front corner – the 'Render image' side of the comparison."""
    data = bpy.data.cameras.new("Shot")
    data.sensor_fit, data.sensor_width, data.lens = "HORIZONTAL", 36.0, lens
    ob = bpy.data.objects.new("Shot", data)
    scene.collection.objects.link(ob)
    target = Vector((0.0, 0.0, 1.0))
    eye = Vector((9.0, -11.0, 6.0))
    rot = (target - eye).to_track_quat("-Z", "Y")
    ob.matrix_world = Matrix.LocRotScale(eye, rot, None)
    bpy.context.view_layer.update()
    return ob


def _view_like(cam, aspect, perspective=True, view_perspective="PERSP"):
    """A stand-in for a 3D view that looks exactly as ``cam`` does: its matrices as Blender gives them."""
    tx = cam.data.sensor_width / 2 / cam.data.lens
    ty = tx / aspect
    n, f = cam.data.clip_start, cam.data.clip_end
    if perspective:
        win = Matrix(((1 / tx, 0, 0, 0), (0, 1 / ty, 0, 0), (0, 0, -(f + n) / (f - n), -2 * f * n / (f - n)),
                      (0, 0, -1, 0)))
    else:
        win = Matrix(((2 / 8.0, 0, 0, 0), (0, 2 / (8.0 / aspect), 0, 0), (0, 0, -1 / f, 0), (0, 0, 0, 1)))
    rv3d = SimpleNamespace(view_matrix=cam.matrix_world.inverted(), window_matrix=win, is_perspective=perspective,
                           view_perspective=view_perspective)
    space = SimpleNamespace(clip_start=n, clip_end=f, camera=None, use_local_camera=False, region_3d=rv3d)
    area = SimpleNamespace(type="VIEW_3D", spaces=SimpleNamespace(active=space), regions=())
    return area, rv3d


@pytest.fixture()
def view(monkeypatch):
    holder = {}
    monkeypatch.setattr(ops_render_view, "the_view", lambda context: (holder["area"], None, holder["rv3d"]))
    return holder


def _pixels(path):
    img = bpy.data.images.load(path)
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    size = tuple(img.size)
    bpy.data.images.remove(img)
    return px.reshape(size[1], size[0], 4), size


def _things(scene):
    return (scene.camera, sorted(o.name for o in bpy.data.objects), sorted(c.name for c in bpy.data.cameras))


def test_render_this_view_gives_the_picture_of_a_camera_at_the_same_place(crane, view):
    scene, s = crane, crane.fresing
    shot = _shot_camera(scene)
    scene.camera = shot
    assert bpy.ops.fresing.render() == {"FINISHED"}
    by_camera = s.last_render
    other = bpy.data.objects.new("Other camera", bpy.data.cameras.new("Other camera"))
    scene.collection.objects.link(other)
    scene.camera = other                                     # the active camera is another one: it must stay so
    view["area"], view["rv3d"] = _view_like(shot, 64 / 36)
    before = _things(scene)
    assert bpy.ops.fresing.render_view() == {"FINISHED"}
    assert "_View_" in os.path.basename(s.last_render) and s.last_render != by_camera
    assert _things(scene) == before                          # the camera back, no camera made is left
    a, size = _pixels(by_camera)
    b, size_b = _pixels(s.last_render)
    assert size == size_b == (32, 18)                        # the Picture's size (draft: half)
    assert a[:, :, :3].std() > 0.02, "the crane must be in the picture"
    assert np.abs(a - b).max() < 0.02, np.abs(a - b).max()


def test_a_wider_picture_shows_more_at_the_sides(crane, view):
    """A 4:3 view into the 16:9 Picture: the camera is wider than the view – nothing it shows is cut off."""
    shot = _shot_camera(crane)
    area, rv3d = _view_like(shot, 4 / 3)
    ob = bpy.data.objects.new("probe", bpy.data.cameras.new("probe"))
    crane.collection.objects.link(ob)
    spec = ops_render_view.place_camera(ob, area.spaces.active, rv3d, 64, 36)
    tx_view = 18 / 30
    assert spec["tan"][0] == pytest.approx(tx_view * (16 / 9) / (4 / 3))
    assert spec["tan"][1] == pytest.approx(tx_view / (4 / 3))
    assert ob.data.lens == pytest.approx(18 / spec["tan"][0])
    assert (ob.matrix_world.translation - shot.matrix_world.translation).length < 1e-5


def test_an_orthographic_view_stands_back_by_half_the_clip(crane):
    shot = _shot_camera(crane)
    area, rv3d = _view_like(shot, 64 / 36, perspective=False)
    ob = bpy.data.objects.new("probe", bpy.data.cameras.new("probe"))
    crane.collection.objects.link(ob)
    spec = ops_render_view.place_camera(ob, area.spaces.active, rv3d, 64, 36)
    assert ob.data.type == "ORTHO" and ob.data.ortho_scale == pytest.approx(8.0) and spec["type"] == "ORTHO"
    back = ob.matrix_world.translation - shot.matrix_world.translation
    fwd = shot.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    assert back.length == pytest.approx(shot.data.clip_end / 2, rel=1e-4)
    assert back.normalized().dot(fwd) == pytest.approx(-1.0, abs=1e-5)
    assert ob.data.clip_end == pytest.approx(shot.data.clip_end)


def test_camera_view_renders_that_camera_and_makes_none(crane, view):
    shot = _shot_camera(crane)
    other = bpy.data.objects.new("Other camera", bpy.data.cameras.new("Other camera"))
    crane.collection.objects.link(other)
    crane.camera = other
    area, rv3d = _view_like(shot, 64 / 36, view_perspective="CAMERA")
    area.spaces.active.use_local_camera, area.spaces.active.camera = True, shot
    view["area"], view["rv3d"] = area, rv3d
    before = _things(crane)
    assert bpy.ops.fresing.render_view() == {"FINISHED"}
    assert _things(crane) == before


def test_an_error_leaves_nothing_behind(crane, view, monkeypatch):
    shot = _shot_camera(crane)
    crane.camera = shot
    view["area"], view["rv3d"] = _view_like(shot, 64 / 36)
    before = _things(crane)

    def fails(*_a, **_k):
        raise RuntimeError("the render broke")

    from fresing_render.blender import render
    monkeypatch.setattr(render, "finish_still", fails)         # task 0467: its own render-and-wait, then the file
    with pytest.raises(RuntimeError):
        bpy.ops.fresing.render_view()
    assert _things(crane) == before
    monkeypatch.setattr(ops_render_view, "place_camera", fails)       # … and while the camera is placed
    with pytest.raises(RuntimeError):
        ops_render_view.setup(crane, bpy.context)
    assert _things(crane) == before


def test_cancel_leaves_nothing_behind(crane, view):
    """What the operator's cancel (and a cancelled render) does: the camera made is gone, the scene's is back."""
    shot = _shot_camera(crane)
    crane.camera = shot
    view["area"], view["rv3d"] = _view_like(shot, 64 / 36)
    before = _things(crane)
    state = ops_render_view.setup(crane, bpy.context)
    assert crane.camera.name.startswith(ops_render_view.TEMP_NAME) and crane.camera.get(ops_render_view.VIEW_MARK)
    op = SimpleNamespace(_state=state)
    ops_render_view.FRESING_OT_render_view._done(op, SimpleNamespace(scene=crane))
    assert _things(crane) == before
    ops_render_view.undo(crane, state)                                 # twice is harmless
    assert _things(crane) == before


def test_a_leftover_view_camera_is_removed(crane):
    data = bpy.data.cameras.new(ops_render_view.TEMP_NAME)
    ob = bpy.data.objects.new(ops_render_view.TEMP_NAME, data)
    ob[ops_render_view.VIEW_MARK] = 1
    crane.collection.objects.link(ob)
    crane.camera = ob
    assert ops_render_view.remove_leftovers(crane) == 1
    assert crane.camera is None and not [o for o in bpy.data.objects if o.get(ops_render_view.VIEW_MARK)]


def test_refused_while_a_long_job_or_the_queue_runs(crane, view, monkeypatch):
    from fresing_render.blender import queue
    shot = _shot_camera(crane)
    crane.camera = shot
    view["area"], view["rv3d"] = _view_like(shot, 64 / 36)
    before = _things(crane)
    monkeypatch.setattr(queue, "busy_job", lambda scene: "Clash check")
    assert "Clash check is running" in ops_render_view.busy_line(crane)
    assert bpy.ops.fresing.render_view() == {"CANCELLED"}
    monkeypatch.setattr(queue, "busy_job", lambda scene: "")
    monkeypatch.setattr(queue, "is_running", lambda scene: True)
    assert "render queue is running" in ops_render_view.busy_line(crane)
    assert _things(crane) == before


def test_without_a_3d_view_it_says_so(crane, monkeypatch):
    shot = _shot_camera(crane)
    crane.camera = shot
    monkeypatch.setattr(ops_setup, "main_view", lambda context=None: (None, None, None))
    before = _things(crane)
    with pytest.raises(RuntimeError, match="needs a 3D view"):        # the plain line the user sees
        bpy.ops.fresing.render_view()
    assert _things(crane) == before


# ----- the outputs strip -----

class _Screen(dict):
    areas = ()


def _window(key):
    return SimpleNamespace(screen=_Screen({ops_setup.OUTPUT_MARK: key}), width=340, height=560)


def test_the_strip_switches_its_window(monkeypatch):
    win, other = _window("still"), _window("queue")
    monkeypatch.setattr(ops_make, "output_windows", lambda key=None: [w for w in (win, other)
                                                                        if key is None or w.screen[ops_setup.OUTPUT_MARK] == key])
    monkeypatch.setattr(ops_make, "remember", lambda w: None)
    assert ops_make.switch(win, "web") == ""
    assert win.screen[ops_setup.OUTPUT_MARK] == "web"
    assert ops_make.switch(win, "web") == ""                           # already showing it
    assert "open already" in ops_make.switch(win, "queue")            # another window shows it: that one comes up
    assert win.screen[ops_setup.OUTPUT_MARK] == "web"
    assert "No output" in ops_make.switch(win, "nothing")
    assert "no output window" in ops_make.switch(SimpleNamespace(screen=_Screen()), "still")


def test_the_window_handle_follows_the_output():
    from fresing_render import winplace
    winplace._HWND.clear()
    winplace._HWND["still"] = 1234
    winplace.rekey("still", "web")
    assert winplace._HWND == {"web": 1234}
    winplace.rekey("anim", "turn")                                     # no handle kept: nothing happens
    assert winplace._HWND == {"web": 1234}
    winplace._HWND.clear()


def test_the_strip_panel_shows_only_in_output_windows():
    strip = bpy.types.FRESING_PT_make_strip
    assert strip.poll(SimpleNamespace(window=_window("still")))
    assert not strip.poll(SimpleNamespace(window=SimpleNamespace(screen=_Screen())))
    assert not strip.poll(SimpleNamespace(window=None))


def test_blenders_tabs_and_tools_hide_in_output_windows():
    """Blender's own panels of the tabs Item, Tool, View, Animation (and its tool buttons) do not show in an output
    window; their sub-panels are registered again under them; elsewhere they ask their own poll as before."""
    tabs = ops_settings.tab_panels()
    assert {c.bl_category for c in tabs} >= {"Tool", "View"}
    out = SimpleNamespace(window=_window("still"))
    for cls in tabs + [bpy.types.VIEW3D_PT_tools_active]:
        assert cls.__name__ in ops_settings._QUIET, cls.__name__
        assert cls.poll(out) is False, cls.__name__
        for kid in ops_settings._QUIET[cls.__name__][2]:
            assert kid.is_registered, kid.__name__
    props = bpy.types.VIEW3D_PT_view3d_properties             # no poll of its own: shows anywhere else
    assert props.poll(SimpleNamespace(window=None)) is True


def test_the_large_icons_are_made():
    from fresing_render.blender import make_icons as icons
    assert all(icons.icon_id(k) > 0 for k in make_icons.KEYS)
    assert icons.icon_id("nothing") == 0


# ----- task 0467: the settings window -----

from fresing_render.core import view_render as vr  # noqa: E402


@pytest.mark.parametrize("size, shape, picture, aspect, want", [
    (vr.PICTURE, vr.PICTURE, (1920, 1080), 4 / 3, (1920, 1080)),       # the Picture exactly
    (vr.PICTURE, vr.VIEW, (1920, 1080), 16 / 9, (1920, 1080)),         # same shape: the same
    (vr.PICTURE, vr.VIEW, (1920, 1080), 1.0, (1440, 1440)),            # a square view: as many pixels
    (vr.PICTURE, vr.VIEW, (1920, 1080), None, (1920, 1080)),           # camera view: the Picture's shape
    ("4k", vr.VIEW, (1920, 1080), 2.0, (4320, 2160)),                  # a size gives the short side
    ("hd", vr.PICTURE, (1080, 1920), 2.0, (1080, 1920)),               # … upright
    ("preview", vr.VIEW, (64, 36), 0.5, (540, 1080)),
])
def test_the_window_size(size, shape, picture, aspect, want):
    assert vr.full_size(size, shape, picture, aspect) == want


def test_the_view_shape_from_its_projection_and_the_lines():
    assert vr.view_aspect([[1 / 0.6, 0, 0, 0], [0, 1 / 0.45, 0, 0], [0, 0, -1, 0], [0, 0, -1, 0]]) == \
        pytest.approx(4 / 3)
    assert vr.view_aspect([[0, 0], [0, 1]]) is None
    assert vr.saved_size((1920, 1080), "draft") == (960, 540)
    assert vr.picture_line((960, 540), "draft") == \
        "Picture settings: 960 × 540, Draft – change them under Make > Picture"
    assert vr.view_line((3840, 2160), "final") == "Render this view: 3840 × 2160, Final"


def _picture_state(scene):
    s, r = scene.fresing, scene.render
    cams = sorted((o.name, tuple(round(v, 6) for row in o.matrix_world for v in row))
                  for o in scene.objects if o.type == "CAMERA")
    return (s.quality, s.out_format, s.out_resolution, s.out_custom_w, s.out_custom_h, s.out_file_type, s.out_folder,
            s.lighting, s.background, r.resolution_x, r.resolution_y, r.resolution_percentage, cams,
            scene.camera.name if scene.camera else "")


def _size(path):
    img = bpy.data.images.load(path)
    size = tuple(img.size)
    bpy.data.images.remove(img)
    return size


def test_an_old_project_starts_from_the_picture(crane):
    from fresing_render.blender import render_view_settings as rvs
    s = crane.fresing
    assert not s.view_render.used                                    # nothing kept yet (as a project before 0467)
    s.quality, s.out_file_type = "preview", "JPEG"
    assert rvs.last_choice(crane) == {"quality": "preview", "size": vr.PICTURE, "shape": vr.VIEW,
                                      "light": vr.SCENE, "denoise": True, "file_type": "JPEG", "folder": ""}


def test_the_windows_choice_renders_and_is_kept(crane, view, tmp_path, monkeypatch):
    from fresing_render.blender import ops_main, render, render_view_settings as rvs
    scene, s = crane, crane.fresing
    shot = _shot_camera(scene)
    scene.camera = shot
    view["area"], view["rv3d"] = _view_like(shot, 2.0)               # a wide view
    before = _picture_state(scene)
    seen = {}
    real = render.finish_still

    def look(sc, st, rendered, final, *a, **k):
        seen.update(lighting=st.lighting, denoise=sc.cycles.use_denoising, file=st.out_file_type,
                    pct=sc.render.resolution_percentage, size=(sc.render.resolution_x, sc.render.resolution_y))
        return real(sc, st, rendered, final, *a, **k)

    monkeypatch.setattr(render, "finish_still", look)
    lines = []
    monkeypatch.setattr(ops_main.RenderStill, "_start_line",
                        lambda self, sc, st, q, _f=ops_main.RenderStill._start_line: lines.append(_f(self, sc, st, q))
                        or lines[-1])
    folder = tmp_path / "views"
    assert bpy.ops.fresing.render_view(quality="draft", size="preview", shape=vr.VIEW, light="DARK", denoise=False,
                                       file_type="JPEG", folder=str(folder)) == {"FINISHED"}
    path = s.last_render
    assert os.path.dirname(path) == str(folder) and path.endswith(".jpg") and "_View_" in path
    assert _size(path) == (540, 270)                                 # 540 short side, the view's 2:1, Draft half
    assert seen == {"lighting": "DARK", "denoise": False, "file": "JPEG", "pct": 50, "size": (1080, 540)}
    assert _picture_state(scene) == before                           # the Picture, the light, the cameras: unchanged
    assert scene.cycles.use_denoising                                 # put back
    kept = rvs.last_choice(scene)
    assert s.view_render.used and kept["quality"] == "draft" and kept["light"] == "DARK" and not kept["denoise"]
    # Shift-click / a call without values: the last choice again
    assert bpy.ops.fresing.render_view() == {"FINISHED"}
    assert os.path.dirname(s.last_render) == str(folder) and s.last_render.endswith(".jpg")
    assert s.last_render != path and _size(s.last_render) == (540, 270)
    assert _picture_state(scene) == before
    # the operator's window starts from the kept choice; Render image keeps its own line
    s.out_format = "custom"
    assert bpy.ops.fresing.render() == {"FINISHED"}
    assert lines[-1] == "Picture settings: 32 × 18, Draft – change them under Make > Picture"


def test_the_picture_setting_window_is_a_function_window():
    from fresing_render.blender import form_window
    assert "fresing.render_view" in form_window.WINDOWS


# ---------------------------------------------------------------------------
# task 0851a: "Where I look now" keeps exactly the view; cameras, their names and the list
# ---------------------------------------------------------------------------

def _edges_of_view(rv3d, distance=10.0):
    """World points on the corners of what a stand-in view shows."""
    w = rv3d.window_matrix
    eye = rv3d.view_matrix.inverted()
    out = []
    for x in (-1.0, 1.0):
        for y in (-1.0, 1.0):
            if rv3d.is_perspective:
                p = Vector(((x + w[0][2]) / w[0][0] * distance, (y + w[1][2]) / w[1][1] * distance, -distance))
            else:
                p = Vector(((x - w[0][3]) / w[0][0], (y - w[1][3]) / w[1][1], -distance))
            out.append(eye @ p)
    return out


def _in_picture(scene, cam, points):
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    return np.array([world_to_camera_view(scene, cam, p)[:2] for p in points])


@pytest.mark.parametrize("perspective", [True, False])
@pytest.mark.parametrize("shape", [(64, 36), (48, 48), (36, 64)])
@pytest.mark.parametrize("view_aspect", [1.2, 2.1])
def test_where_i_look_now_keeps_the_edges_of_the_view(crane, view, perspective, shape, view_aspect):
    s = crane.fresing
    s.out_custom_w, s.out_custom_h = shape
    s.view_frame = "MODEL"
    shot = _shot_camera(crane)
    view["area"], view["rv3d"] = _view_like(shot, view_aspect, perspective=perspective)
    assert bpy.ops.fresing.camera_add(view="VIEW") == {"FINISHED"}
    cam = crane.camera
    assert cam is not shot and view["rv3d"].view_perspective == "CAMERA"
    seen = _in_picture(crane, cam, _edges_of_view(view["rv3d"]))
    assert seen.min() > -1e-3 and seen.max() < 1 + 1e-3, seen               # nothing the view showed is cut off
    assert min(abs(seen.min(axis=0)).max(), abs(seen.min(axis=0)).min()) < 1e-3   # and it fits it on one axis
    assert np.ptp(seen, axis=0).max() == pytest.approx(1.0, abs=1e-3)


@pytest.mark.parametrize("zoom", [2.0, 0.5])
def test_where_i_look_now_while_looking_through_a_camera(crane, view, zoom):
    """The app leaves the view looking through each new camera; zooming there does not move that camera."""
    shot = _shot_camera(crane)
    crane.camera = shot
    area, rv3d = _view_like(shot, 1.5, view_perspective="CAMERA")
    tx = shot.data.sensor_width / 2 / shot.data.lens
    # the camera's frame shown `zoom` times as wide as the region, a little to the side
    rv3d.window_matrix[0][0] = zoom / tx
    rv3d.window_matrix[1][1] = zoom * 1.5 / tx
    rv3d.window_matrix[0][2] = -0.1
    view["area"], view["rv3d"] = area, rv3d
    assert bpy.ops.fresing.camera_add(view="VIEW") == {"FINISHED"}
    cam = crane.camera
    on_screen = _in_picture(crane, shot, _edges_of_view(rv3d))       # where the region's corners lie in that camera
    lo, hi = on_screen.min(axis=0).clip(0, 1), on_screen.max(axis=0).clip(0, 1)
    pts = []
    frame = shot.data.view_frame(scene=crane)
    xs, ys = [c.x for c in frame], [c.y for c in frame]
    for u in (lo[0], hi[0]):
        for v in (lo[1], hi[1]):
            p = Vector((min(xs) + u * (max(xs) - min(xs)), min(ys) + v * (max(ys) - min(ys)), frame[0].z))
            pts.append(shot.matrix_world @ p)
    seen = _in_picture(crane, cam, pts)
    assert seen.min() > -1e-3 and seen.max() < 1 + 1e-3, seen
    assert np.ptp(seen, axis=0).max() == pytest.approx(1.0, abs=1e-3)
    if zoom < 1:                                                     # zoomed out: the same picture as that camera
        assert cam.data.lens == pytest.approx(shot.data.lens, rel=1e-3)


def test_a_camera_is_not_named_after_the_hull_or_twice_the_same(crane, view):
    shot = _shot_camera(crane)
    view["area"], view["rv3d"] = _view_like(shot, 64 / 36)
    names = []
    for _k in range(3):
        view["rv3d"].view_perspective = "PERSP"
        assert bpy.ops.fresing.camera_add(view="VIEW") == {"FINISHED"}
        names.append(crane.camera.name.split(cameras.NAME_DASH, 1)[-1])
    big = max(cameras.machine_parts(crane), key=lambda o: o.dimensions.length)
    assert names[0] not in (big.get(build.PROP_NAME), cameras.unit_of(big)), names
    assert names[0] != names[1], names


def test_every_kind_of_step_keeps_its_length_when_copied(crane):
    from fresing_render.blender import steps
    bpy.ops.fresing.anim_add()
    a = crane.fresing.animations[0]
    for kind in steps.all():
        a.blocks.clear()
        assert bpy.ops.fresing.block_add(kind=kind.id) == {"FINISHED"}
        a.blocks[0].duration = 3.5
        assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
        assert a.blocks[1].duration == pytest.approx(a.blocks[0].duration), kind.id


def test_the_camera_list_keeps_one_height(crane):
    from unittest.mock import MagicMock
    from fresing_render.blender import ui
    rows = []
    for _k in range(2):
        layout = MagicMock()
        ui.FRESING_PT_camera.draw(SimpleNamespace(layout=layout), bpy.context)
        kw = layout.template_list.call_args.kwargs
        rows.append((kw["rows"], kw["maxrows"]))
        cameras.add_camera(crane, "FRONT")
    assert rows == [(ui.CAMERA_ROWS,) * 2] * 2
