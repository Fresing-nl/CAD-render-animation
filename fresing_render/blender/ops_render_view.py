"""Render this view (task 0308): a picture of exactly what the 3D view shows, without adding or picking a camera.

The button sits under Make (and in the 3D view header's Make list). It renders like Render image – Cycles, the
Picture's format, size, quality, file type, background and folder, the result shown the same way – through a camera
made for this one render:

- **a normal view** (perspective or orthographic): a temporary camera at the view's eye, looking the same way, as wide
  as the view (``core/view_camera.fit``: the picture's shape is fitted round the view, so nothing it shows is cut
  off);
- **camera view** (Numpad 0): the camera the view looks through (the view's own local camera, else the scene's).

The scene's active camera is put back afterwards and the temporary camera deleted with its data – after the render,
when it is cancelled, when it fails and when the operator is stopped (``cancel``). Nothing else changes: the saved
cameras, the animations and their cameras are not touched. The file is called ``<project>_View_<date>_<time>``.

Refused, with one plain line, while a render, the render queue or a long job (House bake, web 3D export, clash check,
cable re-bake) runs.

Task 0467: the button opens a small settings window first (``render_view_settings.py``: quality, size, shape, light,
denoise, file, folder – for this picture only, the Picture's settings stay as they are; the last choice is kept in the
project). Shift-click, and a call without the window's values (scripts, the PC check), use the last choice.
"""

from __future__ import annotations

import os
import time

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, StringProperty
from mathutils import Matrix, Vector

from ..core import view_camera
from ..core import view_render as _vr
from . import last_picture, ops_main, ops_setup, render

TEMP_NAME = "FR view camera (temporary)"
VIEW_MARK = "fr_view_camera"            # on the temporary camera object: a leftover is found and removed


def busy_line(scene) -> str:
    """Why Render this view cannot start now ("" when it can)."""
    from . import queue
    if bpy.app.is_job_running("RENDER") or ops_main.running():
        return ("A render is already running: wait for it (or stop it – Esc over the picture, or ✕ beside "
                "\"Rendering…\"), then press Render this view again")
    job = queue.busy_job(scene)
    if job:
        return f"The {job} is running: Render this view when it is done (or Cancel it first)"
    try:
        if queue.is_running(scene):
            return "The render queue is running: Render this view when it is done (or stop the queue first)"
    except Exception:  # noqa: BLE001
        pass
    return ""


def the_view(context):
    """(area, region, RegionView3D) of the 3D view the user looks at: the main window's biggest 3D view – also when the
    button was pressed in an output window or the header's Make list. (None, None, None) without one."""
    _win, area, region = ops_setup.main_view(context)
    if area is None or area.type != "VIEW_3D":
        return None, None, None
    rv3d = area.spaces.active.region_3d
    if region is None or region.type != "WINDOW":
        region = next((r for r in area.regions if r.type == "WINDOW"), None)
    return area, region, rv3d


def picture_size(scene) -> tuple:
    r = scene.render
    return max(1, r.resolution_x * r.resolution_percentage // 100), max(1, r.resolution_y * r.resolution_percentage // 100)


def place_camera(cam_ob, space, rv3d, width: int, height: int, keep: bool = False,
                 rect=(-1.0, -1.0, 1.0, 1.0)) -> dict:
    """Put ``cam_ob`` (a camera object) where the view's eye is, as wide as the view (the picture fitted round it).
    ``keep`` (task 0851a): a camera that stays – set the way the app's other cameras are, holding the part ``rect``
    of the view."""
    eye = rv3d.view_matrix.inverted()
    loc, rot, _scale = eye.decompose()
    persp = rv3d.is_perspective
    matrix = [list(row) for row in rv3d.window_matrix]
    spec = (view_camera.keep(matrix, persp, width, height, rect) if keep
            else view_camera.fit(matrix, persp, width, height))
    cam = cam_ob.data
    cam.sensor_fit = "AUTO" if keep else "HORIZONTAL"
    cam.sensor_width = view_camera.SENSOR
    cam.shift_x, cam.shift_y = spec.get("shift", (0.0, 0.0))
    if persp:
        cam.type = "PERSP"
        cam.lens = spec["lens"]
        cam.clip_start = space.clip_start
        cam.clip_end = space.clip_end
    else:
        cam.type = "ORTHO"
        cam.ortho_scale = spec["ortho_scale"]
        back = view_camera.ortho_back(space.clip_end)
        loc = loc + rot @ Vector((0.0, 0.0, back))          # the camera looks along its -Z: back = +Z
        cam.clip_start = 0.001
        cam.clip_end = 2.0 * back
    cam_ob.matrix_world = Matrix.LocRotScale(loc, rot, None)
    return spec


def stand_in(cam_ob, aspect: float):
    """(area, rv3d) – a stand-in for a 3D view that looks exactly as perspective camera ``cam_ob`` (its sensor fitted to
    the width, as the app's cameras of a wide picture are) does, with the matrices Blender gives a real view (the PC check and the tests compare Render this view with Render image through it)."""
    from types import SimpleNamespace
    data = cam_ob.data
    tx = data.sensor_width / 2 / data.lens
    ty = tx / aspect
    n, f = data.clip_start, data.clip_end
    win = Matrix(((1 / tx, 0, 0, 0), (0, 1 / ty, 0, 0), (0, 0, -(f + n) / (f - n), -2 * f * n / (f - n)),
                  (0, 0, -1, 0)))
    rv3d = SimpleNamespace(view_matrix=cam_ob.matrix_world.inverted(), window_matrix=win, is_perspective=True,
                           view_perspective="PERSP")
    space = SimpleNamespace(clip_start=n, clip_end=f, camera=None, use_local_camera=False, region_3d=rv3d)
    return SimpleNamespace(type="VIEW_3D", spaces=SimpleNamespace(active=space), regions=()), rv3d


def setup(scene, context, view=None) -> dict:
    """Make the scene render what the view shows (``view`` = (area, rv3d), else the main 3D view). Returns what
    ``undo`` needs; raises RuntimeError with a plain line."""
    if view is not None:
        area, rv3d = view
    else:
        area, _region, rv3d = the_view(context)
    if rv3d is None:
        raise RuntimeError("Render this view needs a 3D view in the main window")
    space = area.spaces.active
    state = {"camera": scene.camera.name if scene.camera else "", "made": ""}
    if rv3d.view_perspective == "CAMERA":
        cam = space.camera if (space.use_local_camera and space.camera) else scene.camera
        if cam is None or cam.type != "CAMERA":
            raise RuntimeError("The view looks through no camera: leave camera view (View > Cameras) and press again")
        if scene.camera != cam:
            scene.camera = cam
        state["kind"] = "camera " + cam.name
        return state
    remove_leftovers(scene)
    data = bpy.data.cameras.new(TEMP_NAME)
    ob = bpy.data.objects.new(TEMP_NAME, data)
    ob[VIEW_MARK] = 1
    ob.hide_select = True
    scene.collection.objects.link(ob)
    state["made"] = ob.name
    try:
        spec = place_camera(ob, space, rv3d, *picture_size(scene))
    except Exception:
        undo(scene, state)
        raise
    state["kind"] = "perspective" if spec["type"] == "PERSP" else "orthographic"
    scene.camera = ob
    return state


def undo(scene, state: dict) -> None:
    """The scene's camera back, the temporary camera gone (safe to call twice)."""
    if not state:
        return
    old = bpy.data.objects.get(state.get("camera", "")) if state.get("camera") else None
    try:
        if scene.camera != old:
            scene.camera = old
    except ReferenceError:
        pass
    made = state.get("made")
    if made:
        ob = bpy.data.objects.get(made)
        if ob is not None and ob.get(VIEW_MARK):
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data is not None and data.users == 0:
                bpy.data.cameras.remove(data)
    state.clear()


def remove_leftovers(scene=None) -> int:
    """Temporary view cameras left by a crash: removed (at a load, and before a new one is made)."""
    n = 0
    for ob in [o for o in bpy.data.objects if o.get(VIEW_MARK)]:
        data = ob.data
        if scene is not None and scene.camera == ob:
            scene.camera = None
        bpy.data.objects.remove(ob, do_unlink=True)
        if data is not None and data.users == 0:
            bpy.data.cameras.remove(data)
        n += 1
    return n


@persistent
def _on_load(_dummy=None):
    try:
        remove_leftovers(bpy.context.scene)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: a temporary view camera was left:", exc)


def _choice_of(op, scene) -> dict:
    """The operator's values when it was called with them (the window's Render), else the last choice in the project
    (Shift-click, scripts) – task 0467."""
    from . import render_view_settings as rvs
    if any(op.properties.is_property_set(k) for k in rvs.KEYS):
        return {k: getattr(op, k) for k in rvs.KEYS}
    return rvs.last_choice(scene)


class FRESING_OT_render_view(ops_main.RenderStill, bpy.types.Operator):
    """Renders exactly what the 3D view shows now – its angle and zoom – without adding or picking a camera. A small
    window asks first: quality, size, shape, light, denoise, file and folder for this one picture (your Picture
    settings are not changed; the last choice is kept in the project). Shift-click renders at once with the last
    choice. In camera view it renders that camera"""

    bl_idname = "fresing.render_view"
    fr_try_gate = "renders the model as it stands"  # task 0777
    fr_client_view = "renders a picture or a video – changes nothing in the model"
    fr_form = "window"
    bl_label = "Render this view"

    # task 0467: this picture's own settings (the window's values; ``render_view_settings``)
    quality: EnumProperty(name="Quality", items=_vr.QUALITY_ITEMS, default="final",
                          description="How clean the picture is: Draft is a quick check at half size, Final is clean, "
                                      "Best very clean for big prints (slow)")
    size: EnumProperty(name="Size", items=_vr.SIZE_ITEMS, default=_vr.PICTURE,
                       description="How many pixels the picture has: as the Picture, or a size (its short side)")
    shape: EnumProperty(name="Shape", items=_vr.SHAPE_ITEMS, default=_vr.VIEW,
                        description="The picture's shape: the 3D view's (exactly what it shows), or the Picture's "
                                    "(fitted round the view)")
    light: EnumProperty(name="Light", items=_vr.LIGHT_ITEMS, default=_vr.SCENE,
                        description="What lights the machine in this picture. As the scene: the light it has now. "
                                    "The scene's light is put back afterwards")
    denoise: BoolProperty(name="Denoise", default=True,
                          description="Smooths the render's grain away. Off: the raw render, grainier but every "
                                      "detail as rendered")
    file_type: EnumProperty(name="File", items=_vr.FILE_ITEMS, default="PNG",
                            description="PNG: best quality, keeps a transparent background. JPEG: small files")
    folder: StringProperty(name="Save to", subtype="DIR_PATH",
                           description="The folder the picture goes to. Empty: where the Picture's pictures go "
                                       "(Make > Picture > Files)")

    _view_path = ""
    _state = None
    _borrow = None
    _choice = None

    @classmethod
    def register(cls):
        if _on_load not in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.append(_on_load)

    @classmethod
    def unregister(cls):
        while _on_load in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.remove(_on_load)

    def invoke(self, context, event):
        """Task 0467: the settings window first (Shift-click: at once, with the last choice)."""
        scene = context.scene
        line = busy_line(scene)
        if line:
            self.report({"WARNING"}, line)
            return {"CANCELLED"}
        if event is not None and event.shift:
            return self.execute(context)
        from . import form_window, render_view_settings as rvs
        for k, v in rvs.last_choice(scene).items():
            setattr(self, k, v)
        return form_window.open(self, context, width=440, height=440, title="Render this view", confirm="Render",
                                icon="RESTRICT_VIEW_OFF")

    def draw(self, context):
        from . import render_view_settings as rvs
        rvs.draw(self, self.layout, context)

    def _file(self, scene, s):
        if not self._view_path:
            from . import render_view_settings as rvs
            self._view_path = rvs.output_path(scene, self._choice) if self._borrow else \
                render.view_output_path(scene, s)
        return self._view_path

    def _start_line(self, scene, s, quality):
        if self._borrow is None:
            return super()._start_line(scene, s, quality)
        return _vr.view_line(_vr.saved_size(self._borrow.size, quality), quality)

    def _prepare(self, scene, s, quality):
        out = super()._prepare(scene, s, quality)
        if self._borrow is not None:
            self._borrow.after_prepare(scene)
        return out

    def _done(self, context) -> None:
        undo(context.scene, self._state or {})
        self._state = None
        borrow = getattr(self, "_borrow", None)
        if borrow is not None:
            borrow.put_back(context.scene)
            self._borrow = None

    def _after(self, scene):
        """Task 0444: the render goes on after this operator returned – the scene's camera (and task 0467: the
        borrowed settings) are put back when it ended (saved or stopped), by the render's timer."""
        state, name, borrow = self._state or {}, scene.name, self._borrow
        self._state = None
        self._borrow = None

        def put_back():
            sc = bpy.data.scenes.get(name)
            if sc is not None:
                undo(sc, state)
            if borrow is not None:
                borrow.put_back(sc)
        return put_back

    def _render_here(self, context, scene, s):
        """Without a window (background, scripts): render and wait, with this picture's settings."""
        self.report({"INFO"}, self._start_line(scene, s, self._choice["quality"]))
        final, target, _device = self._prepare(scene, s, self._choice["quality"])
        t0 = time.time()
        scene.render.filepath = target
        os.makedirs(os.path.dirname(os.path.abspath(final)), exist_ok=True)
        try:
            bpy.ops.render.render(write_still=True, scene=scene.name)
        finally:
            from . import round_edges
            round_edges.off()                            # task 0855b
            from . import close_up
            close_up.drop()                                      # task 0918
        render.finish_still(scene, s, target, final)
        s.last_render = final
        last_picture.ended(scene, "saved", render.saved_note(final), path=final)
        self.report({"INFO"}, f"Saved {final} ({time.time() - t0:.1f} s)")
        return {"FINISHED"}

    def execute(self, context):
        from . import render_view_settings as rvs
        scene = context.scene
        line = busy_line(scene)
        if line:
            self.report({"WARNING"}, line)
            return {"CANCELLED"}
        choice = _choice_of(self, scene)
        if any(self.properties.is_property_set(k) for k in rvs.KEYS):
            rvs.remember(scene, choice)                  # the window's choice: kept in the project
        self._choice = choice
        area, _region, rv3d = the_view(context)
        self._borrow = rvs.Borrow(scene, choice, rvs.full_size(scene, choice, rv3d))
        self.quality = choice["quality"]
        self._view_path = ""
        try:
            self._borrow.before(scene)
            self._state = setup(scene, context, view=(area, rv3d) if rv3d is not None else None)
        except RuntimeError as exc:
            self._done(context)
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        except Exception:
            self._done(context)
            raise
        try:
            if bpy.app.background or context.window is None:
                s = scene.fresing
                if scene.camera is None:
                    self.report({"ERROR"}, "Add a camera first")
                    result = {"CANCELLED"}
                else:
                    s.rendered_once = True
                    result = self._render_here(context, scene, s)
                self._handed_over = False
            else:
                result = super().execute(context)
        except Exception:
            self._done(context)
            raise
        if not self._handed_over:                        # rendered at once (background) or did not start
            self._done(context)
        return result


CLASSES = (FRESING_OT_render_view,)
