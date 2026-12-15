"""Shape a screen in the 3D view (task 0579c, study 0579 pick 6 "fit, then drag").

**Shape** (``fresing.screen_shape``, on the picked screen's row in 5 Scene & Render > Screens and in the Screens
window): the screen shows nine handles on its face – four corners, four edge middles and the middle.

* a corner keeps the screen's shape (the video's 16:9 …); **Shift** = a free shape;
* an edge handle moves that edge (the shape changes: the screen's Shape becomes "Own", its width and height in mm);
* the middle moves the whole screen;
* it snaps to the face's corners, edges and middle lines (``core.SNAP_PX`` pixels; a small mark shows it);
  **Ctrl** = no snap;
* it never leaves the face and never covers a hole: the handle stops at the border (``core.drag_handle``), and a
  screen is never smaller than ``core.MIN_SIZE`` (20 mm) a side;
* **F** = fit again (as large as fits in its shape);
* **Esc / right-click while dragging**: that drag back; **Enter, Esc, a right-click or a click beside the screen**:
  done.

**Undo:** every finished drag (and F) is ONE undo step of its own (``ops_panels.undo_step``, 0565's rule for a modal
that lets Ctrl+Z through between its changes – the operator itself has no UNDO flag). While a handle is held, Ctrl+Z
and other keys are swallowed. While the mouse moves, only the screen's own objects are moved and stretched
(``preview``); the release writes only that screen's quad (``screens._write_mesh``) – nothing else of the model
(owner's rule, 1 Dec).

``fresing.screen_drag`` is the same drag by numbers (one handle, to a point on the face, in metres): the PC check and
the tests call it; it is one undo step (UNDO flag)."""

from __future__ import annotations

import math

import bpy
from bpy.props import BoolProperty, FloatProperty, FloatVectorProperty, IntProperty, StringProperty
from mathutils import Vector

from ..core import screens as core
from . import screens
from .ops_panels import undo_step

HELP = ("Drag a corner (keeps the shape), an edge or the middle  ·  Shift: free shape  ·  Ctrl: no snap  ·  "
        "F: fit again  ·  Esc / right-click: that drag back  ·  Enter or a click beside it: done")
UNDO_TEXT = "Shape the screen"

_DRAW: dict = {"handlers": [], "key": "", "part": "", "hot": -1, "held": -1, "snap": None, "token": None}


# =============================================================================
# where the screen is (pure helpers over its settings)
# =============================================================================


def copy_of(item, context=None):
    """The part copy the handles are drawn on: the active object when the screen is on it, else its first copy."""
    users = screens.users(item)
    ob = (context or bpy.context).active_object
    for p in users:
        if ob is not None and p.name == ob.name:
            return p
    return users[0] if users else None


def _frame(item):
    fr = screens.face_frame(item)
    return tuple(Vector(tuple(float(v) for v in fr[k])) for k in ("anchor", "right", "up", "normal"))


def face_to_world(item, part, pts) -> list:
    """Points (x, y) on the screen's face (metres) -> world points, just over the face."""
    a, r, u, n = _frame(item)
    m = part.matrix_world
    lift = 0.0004                                     # over the screen's own quad (0.2 mm)
    return [m @ (a + r * x + u * y + n * lift) for x, y in pts]


def ray_to_face(item, part, origin, direction):
    """Where a world ray meets the plane of the screen's face, as (x, y) on the face (metres); None when the ray runs
    along the face or away from it."""
    a, r, u, n = _frame(item)
    inv = part.matrix_world.inverted()
    o = inv @ Vector(origin)
    d = inv.to_3x3() @ Vector(direction)
    den = d.dot(n)
    if abs(den) < 1e-12:
        return None
    t = (a - o).dot(n) / den
    if t < 0:
        return None
    p = o + d * t - a
    return (p.dot(r), p.dot(u))


def mouse_to_face(region, rv3d, mouse, item, part):
    from bpy_extras import view3d_utils
    o = view3d_utils.region_2d_to_origin_3d(region, rv3d, mouse)
    d = view3d_utils.region_2d_to_vector_3d(region, rv3d, mouse)
    return ray_to_face(item, part, o, d)


def to_pixels(region, rv3d, world) -> list:
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    out = []
    for w in world:
        v = location_3d_to_region_2d(region, rv3d, w)
        out.append((v.x, v.y) if v is not None else None)
    return out


def metres_per_pixel(region, rv3d, item, part) -> float:
    """How many metres on the face one pixel is, at the screen's middle (for the snap and the pick distances)."""
    x0, y0, x1, y1 = item.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    step = max(abs(x1 - x0), abs(y1 - y0), 1e-3) * 0.25
    px = to_pixels(region, rv3d, face_to_world(item, part, [(cx, cy), (cx + step, cy), (cx, cy + step)]))
    if any(p is None for p in px):
        return 0.0
    d = max(math.hypot(px[1][0] - px[0][0], px[1][1] - px[0][1]), math.hypot(px[2][0] - px[0][0], px[2][1] - px[0][1]))
    return step / d if d > 1e-6 else 0.0


def _rect(item) -> core.Rect:
    return core.Rect(*tuple(item.rect))


def outline(item):
    """(outer loop, holes) of the screen's face in its face frame, or None."""
    me = screens.part_mesh(item)
    if me is None:
        users = screens.users(item)
        me = users[0] if users else None
    return screens.face_outline(me, item.face, screens.face_frame(item)) if me is not None else None


def write(item, rect: core.Rect) -> None:
    """The rectangle while it is dragged: only the screen's quad is written again."""
    screens._set_quiet(item, "rect", (rect.x0, rect.y0, rect.x1, rect.y1))
    screens._write_mesh(item)


def preview(item, rect: core.Rect, start: core.Rect, names) -> None:
    """The rectangle while the mouse moves: the screen's objects (``names``) moved and stretched from ``start`` to
    ``rect`` on the face – an object's move costs Blender about a third of a mesh's change on a big model (measured,
    task 0579c: 59 against ~140 ms a step with 20,000 objects). The quad itself is written once, at the release
    (``finish``); the video looks stretched until then."""
    from mathutils import Matrix
    screens._set_quiet(item, "rect", (rect.x0, rect.y0, rect.x1, rect.y1))
    a, r, u, n = _frame(item)
    f = Matrix(((r.x, u.x, n.x, a.x), (r.y, u.y, n.y, a.y), (r.z, u.z, n.z, a.z), (0.0, 0.0, 0.0, 1.0)))
    sx = rect.w / start.w if start.w > 0 else 1.0
    sy = rect.h / start.h if start.h > 0 else 1.0
    m2 = Matrix(((sx, 0.0, 0.0, rect.x0 - start.x0 * sx), (0.0, sy, 0.0, rect.y0 - start.y0 * sy),
                 (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    basis = f @ m2 @ f.inverted()
    for name in names:
        ob = bpy.data.objects.get(name)
        if ob is not None:
            ob.matrix_basis = basis


def finish(item, rect: core.Rect, names) -> None:
    """The end of a drag (or its Esc): the objects back in place, the quad written for ``rect``."""
    from mathutils import Matrix
    for name in names:
        ob = bpy.data.objects.get(name)
        if ob is not None and ob.matrix_basis != Matrix.Identity(4):
            ob.matrix_basis = Matrix.Identity(4)
    write(item, rect)


def commit(item, start: core.Rect) -> str:
    """A finished drag: when its shape changed (Shift, an edge), the screen's Shape becomes "Own" with its width and
    height in mm, so 'Fit again' and the panel keep that shape. The words for the status line."""
    r = _rect(item)
    if start.h > 0 and r.h > 0 and abs(r.w / r.h - start.w / start.h) > 1e-6 * (start.w / start.h):
        w, h = r.w * 1000.0, r.h * 1000.0
        k = max(w, h) / 1000.0
        if k > 1.0:                                   # Own's numbers go up to 1000
            w, h = w / k, h / k
        screens._set_quiet(item, "own_w", max(0.1, round(w, 2)))
        screens._set_quiet(item, "own_h", max(0.1, round(h, 2)))
        screens._set_quiet(item, "turned", False)
        screens._set_quiet(item, "shape", "OWN")
    return f"'{item.name}': {core.shape_text(r)}"


def drag(item, k: int, to, *, keep_shape: bool = True, tol: float = 0.0, start: core.Rect | None = None,
         now: core.Rect | None = None, grab=None, shape=None, names=None):
    """One step of a drag of handle k to ``to`` (x, y on the face, m); written to the screen's quad – or, with
    ``names`` (the screen's objects, while the mouse moves), shown by ``preview``. (rect, how)."""
    got = shape if shape is not None else outline(item)
    if got is None:
        raise ValueError("The screen's face has no outline: place the screen again")
    outer, holes = got
    start = start or _rect(item)
    now = now or start
    if grab is None:
        grab = core.handle_points(start)[k]
    r, how = core.drag_handle(now, start, k, to, outer, holes, keep_shape=keep_shape, tol=tol, grab=grab)
    if names is None:
        write(item, r)
    else:
        preview(item, r, start, names)
    return r, how


# =============================================================================
# drawing the handles
# =============================================================================


def _colours():
    try:
        from . import app_colour
        base, _rider = app_colour.highlight()
        return tuple(base)
    except Exception:  # noqa: BLE001 - no theme: Fresing Green
        return (0.28, 0.61, 0.16)


def _draw_pixel():
    """The screen's outline, its nine handles (the one under the mouse or held larger and white) and the snap mark –
    in pixels, so they keep their size when zooming."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    st = _DRAW
    ctx = bpy.context
    try:
        part = bpy.data.objects.get(st["part"])
        item = screens.find_on(st["part"], st["key"])          # 0668 FG 5: never a pass over the file
        if item is None or part is None or ctx.region_data is None:
            return
        rect = _rect(item)
        px = to_pixels(ctx.region, ctx.region_data, face_to_world(item, part, core.handle_points(rect)))
    except Exception:  # noqa: BLE001 - never break the drawing
        return
    if any(p is None for p in px[:4]):
        return
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    colour = _colours()
    loop = batch_for_shader(sh, "LINE_LOOP", {"pos": px[:4]})
    gpu.state.line_width_set(4.0)
    sh.uniform_float("color", (0.0, 0.0, 0.0, 0.5))
    loop.draw(sh)
    gpu.state.line_width_set(2.0)
    sh.uniform_float("color", (*colour, 1.0))
    loop.draw(sh)

    def square(p, half):
        x, y = p
        return [(x - half, y - half), (x + half, y - half), (x + half, y + half),
                (x - half, y - half), (x + half, y + half), (x - half, y + half)]

    hot = st["held"] if st["held"] >= 0 else st["hot"]
    for k, p in enumerate(px):
        if p is None:
            continue
        big = k == hot
        half = 7.0 if big else (5.0 if k in core.CORNERS else 4.0)
        b = batch_for_shader(sh, "TRIS", {"pos": square(p, half + 1.5)})
        sh.uniform_float("color", (0.0, 0.0, 0.0, 0.7))
        b.draw(sh)
        b = batch_for_shader(sh, "TRIS", {"pos": square(p, half)})
        sh.uniform_float("color", (1.0, 1.0, 1.0, 1.0) if big else (*colour, 1.0))
        b.draw(sh)
    if st["snap"] is not None:
        sp = to_pixels(ctx.region, ctx.region_data, face_to_world(item, part, [st["snap"]]))[0]
        if sp is not None:
            x, y = sp
            r = 9.0
            ring = [(x + r * math.cos(t * math.pi / 8), y + r * math.sin(t * math.pi / 8)) for t in range(16)]
            b = batch_for_shader(sh, "LINE_LOOP", {"pos": ring})
            gpu.state.line_width_set(4.0)
            sh.uniform_float("color", (0.0, 0.0, 0.0, 0.5))
            b.draw(sh)
            gpu.state.line_width_set(2.0)
            sh.uniform_float("color", (1.0, 1.0, 1.0, 0.9))
            b.draw(sh)
    gpu.state.line_width_set(1.0)
    gpu.state.blend_set("NONE")


def start_drawing(key: str, part_name: str) -> None:
    stop_drawing()
    _DRAW.update(key=key, part=part_name, hot=-1, held=-1, snap=None)
    _DRAW["handlers"].append(bpy.types.SpaceView3D.draw_handler_add(_draw_pixel, (), "WINDOW", "POST_PIXEL"))


def stop_drawing() -> None:
    for h in _DRAW["handlers"]:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass
    _DRAW["handlers"].clear()
    _DRAW.update(key="", part="", hot=-1, held=-1, snap=None, token=None)


def shaping() -> str:
    """The key of the screen being shaped now ("" = none)."""
    return _DRAW["key"] if _DRAW["handlers"] else ""


def _redraw(context) -> None:
    for win in context.window_manager.windows:
        for area in win.screen.areas:
            if area.type in ("VIEW_3D", "PROPERTIES"):
                area.tag_redraw()


def _usable(area) -> object:
    """The drawing region of a 3D view big enough to drag in (a function window's page lives in a 3D view's toolbar
    region, its own drawing region a sliver) – or None."""
    if area is None or area.type != "VIEW_3D":
        return None
    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    return region if region is not None and region.width >= 200 and region.height >= 200 else None


def target_view(context):
    """(window, area, region) Shape runs in: the 3D view the button was pressed in, else the main window's largest
    3D view, else any window's (pressed in the Screens window)."""
    if _usable(context.area) is not None:
        return context.window, context.area, _usable(context.area)
    wm = context.window_manager
    wins = [wm.windows[0]] + [w for w in wm.windows if w != wm.windows[0]] if len(wm.windows) else []
    for win in wins:
        views = [a for a in win.screen.areas if _usable(a) is not None]
        if views:
            area = max(views, key=lambda a: a.width * a.height)
            return win, area, _usable(area)
    return None


# =============================================================================
# the operators
# =============================================================================


class _Key:
    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def item(self):
        return screens.find(self.key)[1]


class FRESING_OT_screen_shape(_Key, bpy.types.Operator):
    """Shows handles on the screen in the 3D view: drag a corner to make it smaller or larger in its shape (Shift:
    any shape), an edge to move that edge, the middle to move it. It snaps to the face's edges, corners and middle
    lines (Ctrl: no snap) and never leaves its face or covers a hole. F fits it again; each drag is one undo step.
    Enter or a click beside it: done"""

    bl_idname = "fresing.screen_shape"
    bl_label = "Shape"
    bl_options = {"REGISTER"}                 # each finished drag pushes its own undo step (0565's rule)

    @classmethod
    def poll(cls, context):
        return context.window is not None

    def invoke(self, context, event):
        item = self.item()
        if item is None:
            return {"CANCELLED"}
        if item.lost:
            self.report({"WARNING"}, "Place the screen again first: its face changed in a model update")
            return {"CANCELLED"}
        if shaping() == item.key and _DRAW.get("token") is not None:
            _DRAW["token"] = None             # pressed again: done (the running Shape ends at its next event)
            return {"CANCELLED"}
        if context.region is None or context.region.type != "WINDOW" or _usable(context.area) is None:
            view = target_view(context)             # pressed in the side panel or the Screens window
            if view is None:
                self.report({"WARNING"}, "Open a 3D view first")
                return {"CANCELLED"}
            win, area, region = view
            with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                return bpy.ops.fresing.screen_shape("INVOKE_DEFAULT", key=self.key)
        part = copy_of(item, context)
        shape = outline(item)
        if part is None or shape is None:
            self.report({"WARNING"}, "The screen's face has no outline: place the screen again")
            return {"CANCELLED"}
        self._part = part.name
        self._shape = shape
        self._held = -1
        self._start = self._grab = None
        self._names = []
        self._mouse = (event.mouse_region_x, event.mouse_region_y)
        self._changed = False
        start_drawing(item.key, part.name)     # another screen's Shape still running ends at its next event
        self._token = object()
        _DRAW["token"] = self._token
        self._say(context, f"'{item.name}': {core.shape_text(_rect(item))}  ·  {HELP}")
        context.window_manager.modal_handler_add(self)
        _redraw(context)
        return {"RUNNING_MODAL"}

    # ---- small helpers ----
    def _say(self, context, text) -> None:
        try:
            context.workspace.status_text_set(text)
        except Exception:  # noqa: BLE001 - the status bar is a nicety
            pass

    def _end(self, context, item=None):
        if item is not None and self._held >= 0:      # ended while a handle is held: that drag back
            finish(item, self._start, self._names)
            self._held = -1
        if not getattr(self, "_superseded", False):
            stop_drawing()
        self._say(context, None)
        try:
            context.window.cursor_modal_restore()
        except Exception:  # noqa: BLE001
            pass
        if item is not None and self._changed:
            context.scene.fresing.last_message = f"'{item.name}': {core.shape_text(_rect(item))}"
        _redraw(context)
        return {"FINISHED"} if self._changed else {"CANCELLED"}

    def _view(self, context):
        region, rv3d = context.region, context.region_data
        if region is None or rv3d is None or region.type != "WINDOW":
            return None, None
        return region, rv3d

    def _handle_under(self, context, item, mouse) -> int:
        region, rv3d = self._view(context)
        part = bpy.data.objects.get(self._part)
        if region is None or part is None:
            return -1
        px = to_pixels(region, rv3d, face_to_world(item, part, core.handle_points(_rect(item))))
        return core.pick_handle(mouse, px)

    def _step(self, context, item, event) -> None:
        region, rv3d = self._view(context)
        part = bpy.data.objects.get(self._part)
        if region is None or part is None:
            return
        to = mouse_to_face(region, rv3d, self._mouse, item, part)
        if to is None:
            return
        tol = 0.0 if event.ctrl else core.SNAP_PX * metres_per_pixel(region, rv3d, item, part)
        r, how = drag(item, self._held, to, keep_shape=not event.shift, tol=tol, start=self._start, now=_rect(item),
                      grab=self._grab, shape=self._shape, names=self._names)
        _DRAW["snap"] = None
        if how in ("corner", "edge", "middle"):
            pts = core.handle_points(r)
            _DRAW["snap"] = pts[self._held] if self._held != core.MIDDLE else pts[core.MIDDLE]
        note = {"corner": "  ·  on a corner of the face", "edge": "  ·  on an edge of the face",
                "middle": "  ·  on the face's middle line", "clamped": "  ·  at the face's border"}.get(how, "")
        self._say(context, f"{core.shape_text(r)}{note}  ·  {'free shape' if event.shift else 'shape kept'}"
                           f"{'' if event.ctrl else ', snaps'}  ·  Esc: this drag back")

    # ---- the modal ----
    def cancel(self, context):
        """Blender ends the Shape itself (another project opened, the window closed): its drawing goes too (0668
        FG 6 – the handler stayed for the session)."""
        try:
            self._end(context, None)
        except Exception:  # noqa: BLE001 - the drawing must go whatever else is gone
            stop_drawing()

    def modal(self, context, event):
        item = screens.find_on(self._part, self.key)         # 0668 FG 5: on its part, never a pass over the file
        if _DRAW.get("token") is not self._token and _DRAW["key"] != self.key and shaping():
            self._superseded = True             # Shape was started on another screen: its drawing stays
            return self._end(context, item)
        if item is None or item.lost or _DRAW.get("token") is not self._token:
            return self._end(context, item)
        if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            if event.mouse_region_x is not None:
                self._mouse = (event.mouse_region_x, event.mouse_region_y)
            if self._held >= 0:
                self._step(context, item, event)
                _redraw(context)
                return {"RUNNING_MODAL"}
            hot = self._handle_under(context, item, self._mouse)
            if hot != _DRAW["hot"]:
                _DRAW["hot"] = hot
                try:
                    if hot >= 0:
                        context.window.cursor_modal_set("SCROLL_XY" if hot == core.MIDDLE else "CROSSHAIR")
                    else:
                        context.window.cursor_modal_restore()
                except Exception:  # noqa: BLE001
                    pass
                _redraw(context)
            return {"PASS_THROUGH"}

        if self._held >= 0:                                   # a handle is held
            if event.type in {"LEFT_SHIFT", "RIGHT_SHIFT", "LEFT_CTRL", "RIGHT_CTRL"}:
                self._step(context, item, event)              # Shift / Ctrl pressed or let go: the shape follows
                _redraw(context)
                return {"RUNNING_MODAL"}
            if event.type == "LEFTMOUSE" and event.value == "RELEASE":
                start = self._start
                self._held = -1
                _DRAW["held"], _DRAW["snap"] = -1, None
                finish(item, _rect(item), self._names)        # the quad written once, the objects back in place
                if tuple(_rect(item).corners()) != tuple(start.corners()):
                    text = commit(item, start)
                    self._changed = True
                    undo_step(UNDO_TEXT)                      # one step per drag
                    self._say(context, f"{text}  ·  {HELP}")
                _redraw(context)
                return {"RUNNING_MODAL"}
            if event.value == "PRESS" and event.type in {"ESC", "RIGHTMOUSE"}:
                finish(item, self._start, self._names)        # this drag back
                self._held = -1
                _DRAW["held"], _DRAW["snap"] = -1, None
                self._say(context, f"'{item.name}': {core.shape_text(self._start)}  ·  {HELP}")
                _redraw(context)
                return {"RUNNING_MODAL"}
            return {"RUNNING_MODAL"}                          # nothing else while a handle is held (no Ctrl+Z)

        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            from .ops_motion import over_panel
            region, rv3d = self._view(context)
            if region is None or over_panel(context, event):
                return {"PASS_THROUGH"}                       # buttons in the side panel keep working
            self._mouse = (event.mouse_region_x, event.mouse_region_y)
            k = self._handle_under(context, item, self._mouse)
            if k < 0:
                return self._end(context, item)               # a click beside the screen: done
            part = bpy.data.objects.get(self._part)
            self._start = _rect(item)
            self._grab = mouse_to_face(region, rv3d, self._mouse, item, part) if k == core.MIDDLE else None
            if k == core.MIDDLE and self._grab is None:
                return {"RUNNING_MODAL"}
            self._names = [ob.name for ob in screens.objects_of(item)]   # read once a drag (a pass over the file)
            self._held = k
            _DRAW["held"] = k
            _redraw(context)
            return {"RUNNING_MODAL"}
        if event.value == "PRESS" and event.type == "F" and not (event.ctrl or event.alt or event.oskey):
            screens.refit(item)
            self._changed = True
            undo_step("Fit the screen again")
            self._say(context, f"'{item.name}': {core.shape_text(_rect(item))} (fitted again)  ·  {HELP}")
            _redraw(context)
            return {"RUNNING_MODAL"}
        if event.value == "PRESS" and event.type in {"RET", "NUMPAD_ENTER", "ESC", "RIGHTMOUSE"}:
            if event.type == "RIGHTMOUSE":
                from .ops_motion import over_panel
                if over_panel(context, event):
                    return {"PASS_THROUGH"}
            return self._end(context, item)
        return {"PASS_THROUGH"}                               # turn, pan and zoom the view; Ctrl+Z between drags


class FRESING_OT_screen_drag(_Key, bpy.types.Operator):
    """Drags one handle of a screen to a point on its face, by numbers (what Shape does with the mouse): a corner keeps
    the shape unless Free, an edge moves that edge, the middle moves it. It stays on its face and clear of holes"""

    bl_idname = "fresing.screen_drag"
    bl_label = "Shape the screen"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    handle: IntProperty(name="Handle", default=2, min=0, max=8,
                        description="0–3 the corners (bottom-left, bottom-right, top-right, top-left), "
                                    "4–7 the edges "
                                    "(bottom, right, top, left), 8 the middle")
    to: FloatVectorProperty(name="To", size=2, unit="LENGTH",
                            description="Where the handle goes, on the face (metres from the screen's anchor)")
    free: BoolProperty(name="Free shape", default=False, description="A corner does not keep the shape (Shift)")
    snap: FloatProperty(name="Snap", default=0.0, min=0.0, unit="LENGTH",
                        description="How near (metres) it snaps to the face's corners, edges and middle lines")
    fit: BoolProperty(name="Fit again", default=False, description="Make it as large as fits in its shape instead")

    def execute(self, context):
        item = self.item()
        if item is None or item.lost:
            return {"CANCELLED"}
        if self.fit:
            screens.refit(item)
            return {"FINISHED"}
        start = _rect(item)
        try:
            drag(item, self.handle, tuple(self.to), keep_shape=not self.free, tol=float(self.snap), start=start)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        context.scene.fresing.last_message = commit(item, start)
        return {"FINISHED"}


CLASSES = (FRESING_OT_screen_shape, FRESING_OT_screen_drag)
