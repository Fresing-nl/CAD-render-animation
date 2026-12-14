"""The camera path as a curve you edit in the 3D view (task 0528, user tests M2).

**Edit in the view** (``fresing.path_edit``, 6 Animation > a Fly a path camera step): the path's points show as white
dots on its line.

* drag a dot: the point moves with the mouse (square to the view, at its own depth); the line follows, and when the
  animation is built the camera follows at once (its keys are worked out again – ``camera_path.rekey``);
* click on the line: a point is added there – and can be dragged at once;
* X or Delete over a dot: that point goes;
* Enter, Space or a right-click: done (one undo step); Esc: the path as it was.

**Make it a curve** (``fresing.path_make_curve``): a built Move to / Orbit / Ride along step becomes a Fly a path step
whose path runs through a few points fitted to where its keys took the camera (``camera_path.make_curve``).

What the mouse is over is worked out by ``ops_route.hot`` (the hose route's editor: the same rules).
"""

from __future__ import annotations

import time

import bpy
import numpy as np

from ..core.words import plural
from . import camera_path, hover
from ..core import units_text as ut
from .ops_route import hot, screen

HELP = ("Drag a white dot to move the path.  Click on the line to add a point.  X: remove the dot under the mouse."
        "  Enter: done.  Esc: as it was")
SLOW = 0.08                     # s: a camera re-key slower than this waits for the mouse's release while dragging
_DRAW = {"handlers": [], "where": None, "hot": None}


def _anim_and_step(context):
    from . import animation
    a = animation.active(context.scene)
    if a is None or not 0 <= a.blocks_index < len(a.blocks):
        return None, None
    return a, a.blocks[a.blocks_index]


def _path_step(context):
    a, b = _anim_and_step(context)
    if b is None or b.kind != "CAMERA" or b.camera_mode != "PATH":
        return None, None
    return a, b


def _find(scene, where):
    """The step again by (animation name, step index) – a held item goes stale when a collection changes."""
    if where is None:
        return None
    a = scene.fresing.animations.get(where[0])
    if a is None or not 0 <= where[1] < len(a.blocks):
        return None
    b = a.blocks[where[1]]
    return b if b.kind == "CAMERA" and b.camera_mode == "PATH" else None


def _dots(b) -> np.ndarray:
    return np.array([tuple(p.co) for p in b.path_points], dtype=float).reshape(-1, 3)


def _under():
    """The dark under-line colour for texts and lines with no backing (task 0549a3); None = nothing to add."""
    try:
        from . import ui_colours
        return ui_colours.palette().under
    except Exception:  # noqa: BLE001 - no theme / no Blender: draw as before
        return None


def _draw_view():
    import gpu
    from gpu_extras.batch import batch_for_shader
    b = _find(bpy.context.scene, _DRAW["where"])
    if b is None:
        return
    try:
        pts = [tuple(p) for p in _dots(b)]
        line = [tuple(p) for p in camera_path.line_points(b)]
    except Exception:                           # noqa: BLE001 - never break the drawing
        return
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("ALPHA")
    under = _under()
    if len(line) >= 2:
        bt = batch_for_shader(sh, "LINE_STRIP", {"pos": line})
        if under is not None:
            gpu.state.line_width_set(6.0)
            sh.uniform_float("color", under)
            bt.draw(sh)
        gpu.state.line_width_set(2.0)
        sh.uniform_float("color", (1.0, 1.0, 1.0, 0.55))
        bt.draw(sh)
    if pts:
        gpu.state.point_size_set(12.0)
        bt = batch_for_shader(sh, "POINTS", {"pos": pts})
        sh.uniform_float("color", (1.0, 1.0, 1.0, 1.0))
        bt.draw(sh)
    h = _DRAW["hot"]
    if h is not None and h[0] == "dot" and h[1] < len(pts):
        gpu.state.point_size_set(15.0)
        bt = batch_for_shader(sh, "POINTS", {"pos": [pts[h[1]]]})
        sh.uniform_float("color", (1.0, 0.55, 0.1, 1.0))
        bt.draw(sh)
    gpu.state.point_size_set(1.0)
    gpu.state.line_width_set(1.0)
    gpu.state.blend_set("NONE")


def _start_drawing(where) -> None:
    _stop_drawing()
    _DRAW["where"], _DRAW["hot"] = where, None
    _DRAW["handlers"].append(bpy.types.SpaceView3D.draw_handler_add(_draw_view, (), "WINDOW", "POST_VIEW"))


def _stop_drawing() -> None:
    for h in _DRAW["handlers"]:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass
    _DRAW["handlers"].clear()
    _DRAW["where"] = _DRAW["hot"] = None


def _redraw(context) -> None:
    for win in context.window_manager.windows:
        for area in win.screen.areas:
            if area.type in ("VIEW_3D", "PROPERTIES", "TIMELINE", "DOPESHEET_EDITOR", "GRAPH_EDITOR"):
                area.tag_redraw()


def piece_of(segment: int, samples: int = 24) -> int:
    """The piece (between path points k and k + 1) that segment ``segment`` of ``line_points``' line lies on."""
    return max(0, int(segment)) // samples


class FRESING_OT_path_edit(bpy.types.Operator):
    """Edits the path in the 3D view: drag a white dot and the path follows – the built camera too, at once. Click on
    the line to add a point there, X over a dot removes it. Enter: done, Esc: as it was"""

    bl_idname = "fresing.path_edit"
    bl_label = "Edit in the view"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        _a, b = _path_step(context)
        if b is None:
            return False
        if len(b.path_points) < 2:
            cls.poll_message_set("Make the path first: at least two points (Make path from saved cameras, or Add "
                                 "this view)")
            return False
        return True

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        a, b = _path_step(context)
        self._where = (a.name, a.blocks_index)
        self._snap = camera_path.snapshot(b)
        self._drag = None                       # (point index, depth point) while a dot is dragged
        self._moved = False
        self._slow = False                      # the last re-key took longer than SLOW: wait for the release
        _start_drawing(self._where)
        self._say(context, HELP)
        hover.watch(self)
        context.window_manager.modal_handler_add(self)
        _redraw(context)
        return {"RUNNING_MODAL"}

    def _say(self, context, text: str) -> None:
        try:
            context.workspace.status_text_set(text)
        except Exception:                       # noqa: BLE001
            pass

    def _end(self, context) -> None:
        _stop_drawing()
        try:
            context.workspace.status_text_set(None)
        except Exception:                       # noqa: BLE001
            pass
        _redraw(context)

    def _what(self, context, event, b) -> tuple:
        region, rv3d = context.region, context.region_data
        if region is None or rv3d is None:
            return (None,), None
        dots = _dots(b)
        line = camera_path.line_points(b)
        h = hot((event.mouse_region_x, event.mouse_region_y), screen(region, rv3d, dots), screen(region, rv3d, line))
        return h, (dots, line)

    def _to_world(self, context, event, depth) -> np.ndarray:
        from bpy_extras.view3d_utils import region_2d_to_location_3d
        p = region_2d_to_location_3d(context.region, context.region_data,
                                     (event.mouse_region_x, event.mouse_region_y), tuple(depth))
        return np.array(p, dtype=float)

    def _follow(self, scene, b) -> None:
        t0 = time.perf_counter()
        camera_path.changed(scene, b)
        self._slow = time.perf_counter() - t0 > SLOW

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)         # task 0681: Ctrl+Z / Ctrl+Shift+Z ends the edit, then undoes
        if asked:
            self._end(context)
            return hover.passed(asked, changed=self._moved)
        scene = context.scene
        b = _find(scene, self._where)
        if b is None:
            self._end(context)
            return {"CANCELLED"}
        from .ops_motion import over_panel
        if event.type == "MOUSEMOVE":
            if self._drag is not None:
                k, depth = self._drag
                b.path_points[k].co = tuple(self._to_world(context, event, depth))
                if self._slow:
                    camera_path.show_path(scene, b)
                else:
                    self._follow(scene, b)
                self._moved = True
                _redraw(context)
                return {"RUNNING_MODAL"}
            h, _info = self._what(context, event, b)
            if h != _DRAW["hot"]:
                _DRAW["hot"] = h
                _redraw(context)
            return {"PASS_THROUGH"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE" and self._drag is not None:
            self._drag = None
            self._follow(scene, b)
            self._say(context, f"{plural(len(b.path_points), 'point')}.  " + HELP)
            _redraw(context)
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS" and not over_panel(context, event):
            h, info = self._what(context, event, b)
            if h[0] == "dot":
                self._drag = (h[1], tuple(info[0][h[1]]))
                return {"RUNNING_MODAL"}
            if h[0] == "line":
                line = info[1]
                i, t = h[1], h[2]
                p = line[i] + t * (line[i + 1] - line[i])
                k = camera_path.insert_point(scene, b, piece_of(i) + 1, p)
                self._drag = (k, tuple(p))
                self._moved = True
                _DRAW["hot"] = None
                _redraw(context)
                return {"RUNNING_MODAL"}
            return {"RUNNING_MODAL"}            # (a click beside the path selects nothing meanwhile)
        if event.value == "PRESS" and event.type in {"X", "DEL"}:
            h, _info = self._what(context, event, b)
            if h[0] == "dot" and len(b.path_points) > 2:
                camera_path.remove_point(scene, b, h[1])
                self._moved = True
                _DRAW["hot"] = None
                _redraw(context)
            elif h[0] == "dot":
                self._say(context, "A path keeps at least two points.  " + HELP)
            return {"RUNNING_MODAL"}
        if event.value == "PRESS" and event.type in {"RET", "NUMPAD_ENTER", "SPACE", "RIGHTMOUSE"}:
            self._end(context)
            scene.fresing.last_message = f"The camera path runs through {plural(len(b.path_points), 'point')}"
            return {"FINISHED"} if self._moved else {"CANCELLED"}
        if event.value == "PRESS" and event.type == "ESC":
            camera_path.restore(scene, b, self._snap)
            self._end(context)
            return {"CANCELLED"}
        return {"PASS_THROUGH"}


MAKE_CURVE = ("MOVE", "ORBIT", "RIDE")
LOOKS = {"AHEAD": "ahead", "MODEL": "at the model", "PART": "at the part"}


def curve_message(n: int, worst: float, look: str, info: dict) -> str:
    """What Make it a curve says (task 0551d: the zoom and the roll measured too, a closed loop named)."""
    keeps = f"within {ut.mm(worst)}"
    if info.get("lens") is not None:
        keeps += f", its zoom within {info['lens']:.1f} mm"
    if info.get("roll") is not None:
        keeps += f", its roll within {info['roll']:.1f}°"
    loop = " – a closed loop" if info.get("closed") else ""
    return (f"Now a curve through {plural(n, 'point')}{loop} ({keeps} of the old camera); it looks "
            f"{LOOKS.get(look, look)} – change it under Look")


class FRESING_OT_path_make_curve(bpy.types.Operator):
    """Makes this camera step a Fly a path step: a curve through a few points, fitted to where the built camera goes
    in it. Then drag its points with Edit in the view. Build the animation first"""

    bl_idname = "fresing.path_make_curve"
    bl_label = "Make it a curve"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        a, b = _anim_and_step(context)
        if b is None or b.kind != "CAMERA" or b.camera_mode not in MAKE_CURVE:
            return False
        if context.scene.fresing.anim_baked != a.name:
            cls.poll_message_set("Build the animation first: the curve follows where its camera goes")
            return False
        return True

    def execute(self, context):
        a, b = _anim_and_step(context)
        try:
            n, worst, look, info = camera_path.make_curve(context.scene, a, b)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc)[:1].upper() + str(exc)[1:])
            return {"CANCELLED"}
        msg = curve_message(n, worst, look, info)
        context.scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        _redraw(context)
        return {"FINISHED"}


CLASSES = (FRESING_OT_path_edit, FRESING_OT_path_make_curve)
