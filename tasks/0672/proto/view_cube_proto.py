"""Study 0672 prototype (never merged): an own view cube drawn in the 3D view's corner + a mouse-scheme switch, put into
the RUNNING app at run time (``install()``) – a build task would make this ``fresing_render/blender/view_cube.py``.

* The cube: a POST_PIXEL draw handler on every 3D view's main region (``gpu`` triangles + lines, ``blf`` labels), in
  the top-right corner where Blender's navigation gizmo sits (that gizmo is switched off per view while the cube is on:
  ``space.show_gizmo_navigate``). 26 zones (``view_cube_core.zone_at``), the zone under the mouse lit up, a Home
  button (a small house) at its top-left.
* A click on a zone: a smooth turn (Blender's Smooth View time, by the clock – a slow redraw skips frames, never
  lengthens the turn) to that side, the whole model in view (``FIT``) or about the view's pivot (``FIT = False``). A
  drag on the cube turns the view about the model's middle (0564's turntable maths).
* Keys: own items at the head of the add-on keymap "3D View" (LEFTMOUSE on the cube, MOUSEMOVE for the hover, the
  number-row view keys) – everything else passes on.
* ``apply_scheme(key)`` swaps 0564's own view items for ``view_cube_core.scheme_items(key)``.

Numbers: ``STATS`` (ms per cube draw, turn frames and ms).
"""

from __future__ import annotations

import importlib.util
import math
import os
import sys
import time

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader

HERE = os.path.dirname(os.path.abspath(__file__))
if "view_cube_core" not in sys.modules:
    _spec = importlib.util.spec_from_file_location("view_cube_core", os.path.join(HERE, "view_cube_core.py"))
    _m = importlib.util.module_from_spec(_spec)
    sys.modules["view_cube_core"] = _m
    _spec.loader.exec_module(_m)
C = sys.modules["view_cube_core"]
nav = C.nav

SIZE = 64            # px at UI scale 1: the cube's half-footprint (its corner-to-corner reach on the screen)
MARGIN = 18          # px from the region's top-right corner
FIT = True           # a click shows the whole model from that side (False: turn about the view's pivot)
STATS = {"draw_ms": [], "turns": []}
_S = {"hover": None, "mouse": None, "handler": None, "keymaps": [], "turn": None, "on": True}


def _app(name):
    import importlib
    for pkg in ("bl_ext.user_default.fresing_render", "fresing_render"):
        try:
            return importlib.import_module(pkg + "." + name)
        except ImportError:
            continue
    raise ImportError(name)


def _scale() -> float:
    try:
        return bpy.context.preferences.system.ui_scale
    except AttributeError:
        return 1.0


def geometry(region):
    """(cx, cy, s, home rect) in region pixels: the cube's middle, the pixels per half-size, the Home button."""
    sc = _scale()
    reach = SIZE * sc
    cx = region.width - (MARGIN * sc) - reach
    cy = region.height - (MARGIN * sc) - reach
    s = reach / math.sqrt(3.0)
    hs = 13 * sc
    home = (cx - reach, cy + reach - 2 * hs, 2 * hs, 2 * hs)       # x, y, w, h – top-left of the cube's square
    return cx, cy, s, home


def _in_rect(x, y, r):
    return r[0] <= x <= r[0] + r[2] and r[1] <= y <= r[1] + r[3]


def hit(region, rv3d, x, y):
    """'home', a zone (sign vector) or None for a point in region pixels."""
    cx, cy, s, home = geometry(region)
    if _in_rect(x, y, home):
        return "home"
    return C.zone_at(tuple(rv3d.view_rotation), (x - cx) / s, (y - cy) / s)


def _covers(region, x, y) -> bool:
    cx, cy, s, home = geometry(region)
    reach = s * math.sqrt(3.0)
    return abs(x - cx) <= reach and abs(y - cy) <= reach or _in_rect(x, y, home)


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

FACE = (0.80, 0.82, 0.85)
LINE = (0.18, 0.20, 0.23, 1.0)
LIT = (0.34, 0.62, 0.95)
TEXT = (0.10, 0.11, 0.13)
UPRIGHT = {(0, -1, 0): ((1, 0, 0), (0, 0, 1)), (0, 1, 0): ((-1, 0, 0), (0, 0, 1)), (1, 0, 0): ((0, 1, 0), (0, 0, 1)),
           (-1, 0, 0): ((0, -1, 0), (0, 0, 1)), (0, 0, 1): ((1, 0, 0), (0, 1, 0)), (0, 0, -1): ((1, 0, 0), (0, -1, 0))}


def _draw():
    region = bpy.context.region
    rv3d = bpy.context.region_data
    if not _S["on"] or region is None or rv3d is None or region.type != "WINDOW":
        return
    t0 = time.perf_counter()
    rot = tuple(rv3d.view_rotation)
    cx, cy, s, home = geometry(region)
    hover = _S["hover"] if _S["hover"] and _S["hover"][0] == region.as_pointer() else None
    lit = hover[1] if hover else None
    tris, cols, lines = [], [], []
    faces = []
    for n in C.FACES:
        sx, sy, sz = C.to_screen(rot, n)
        if sz > 1e-4:
            faces.append((sz, n))
    faces.sort()
    for facing, n in faces:
        shade = 0.72 + 0.28 * facing
        for signs, quad in C.face_cells(n):
            pts = []
            for p in quad:
                u, v, _w = C.to_screen(rot, p)
                pts.append((cx + s * u, cy + s * v))
            col = LIT if signs == lit else FACE
            c = (col[0] * shade, col[1] * shade, col[2] * shade, 0.92)
            tris += [pts[0], pts[1], pts[2], pts[0], pts[2], pts[3]]
            cols += [c] * 6
        # the face's outline and its grid lines
        for signs, quad in C.face_cells(n):
            pts = [(cx + s * C.to_screen(rot, p)[0], cy + s * C.to_screen(rot, p)[1]) for p in quad]
            for a in range(4):
                lines += [pts[a], pts[(a + 1) % 4]]
    STATS.setdefault("build_ms", []).append((time.perf_counter() - t0) * 1000)
    del STATS["build_ms"][:-200]
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    gpu.state.blend_set("ALPHA")
    batch_for_shader(shader, "TRIS", {"pos": tris, "color": cols}).draw(shader)
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.line_width_set(1.0)
    flat.uniform_float("color", (0.30, 0.32, 0.36, 0.55))
    batch_for_shader(flat, "LINES", {"pos": lines}).draw(flat)
    # the labels
    font = 0
    sc = _scale()
    for facing, n in faces:
        if facing < 0.35:
            continue
        right, up = UPRIGHT[n]
        rx, ry, _ = C.to_screen(rot, right)
        ux, uy, _ = C.to_screen(rot, up)
        ang = math.atan2(ry, rx)
        text = C.FACES[n]
        size = max(8.0, 11.0 * sc * (0.55 + 0.45 * facing))
        blf.size(font, size)
        w, h = blf.dimensions(font, text)
        mx, my, _ = C.to_screen(rot, n)
        px, py = cx + s * mx, cy + s * my
        # put the text's middle on the face's middle
        ox = -w / 2 * math.cos(ang) + h / 2 * math.sin(ang)
        oy = -w / 2 * math.sin(ang) - h / 2 * math.cos(ang)
        blf.enable(font, blf.ROTATION)
        blf.rotation(font, ang)
        blf.color(font, TEXT[0], TEXT[1], TEXT[2], min(1.0, 0.25 + facing))
        blf.position(font, px + ox, py + oy, 0)
        blf.draw(font, text)
        blf.disable(font, blf.ROTATION)
    # the Home button: a small house
    hx, hy, hw, hh = home
    on = hover is not None and hover[1] == "home"
    bg = (0.34, 0.62, 0.95, 0.9) if on else (0.80, 0.82, 0.85, 0.85)
    flat.uniform_float("color", bg)
    m = hw * 0.18
    body = [(hx + m, hy + m), (hx + hw - m, hy + m), (hx + hw - m, hy + hh * 0.55), (hx + m, hy + hh * 0.55)]
    roof = [(hx + m * 0.4, hy + hh * 0.55), (hx + hw - m * 0.4, hy + hh * 0.55), (hx + hw / 2, hy + hh - m * 0.6)]
    batch_for_shader(flat, "TRIS", {"pos": [body[0], body[1], body[2], body[0], body[2], body[3]] + roof}).draw(flat)
    flat.uniform_float("color", LINE)
    out = [body[0], body[1], body[1], body[2], body[3], body[0], roof[0], roof[1], roof[1], roof[2], roof[2], roof[0]]
    batch_for_shader(flat, "LINES", {"pos": out}).draw(flat)
    gpu.state.blend_set("NONE")
    STATS["draw_ms"].append((time.perf_counter() - t0) * 1000)
    del STATS["draw_ms"][:-200]


# ---------------------------------------------------------------------------
# the turn
# ---------------------------------------------------------------------------

def _model_box(scene):
    hdr = _app("blender.ui_header")
    box = hdr.frame_box(hdr.whole_model_objects(scene))
    return None if box is None else (tuple(box[0]), tuple(box[1]))


def start_turn(area, region, rv3d, zone, fit=None):
    fit = FIT if fit is None else fit
    if zone == "home":
        zone, fit = C.HOME, True
    if rv3d.view_perspective == "CAMERA":
        rv3d.view_perspective = "PERSP"
    space = area.spaces.active
    rot1, loc1, dist1 = C.target(zone, _model_box(bpy.context.scene), tuple(rv3d.view_location),
                                 float(rv3d.view_distance), getattr(space, "lens", 50.0) or 50.0, fit)
    rot0 = tuple(rv3d.view_rotation)
    ms = float(bpy.context.preferences.view.smooth_view)
    angle = C.angle_between(rot0, rot1)
    dur = ms / 1000.0 * (0.35 + 0.65 * min(1.0, angle / math.pi))
    face = C.kind_of(zone) == "face"
    persp = "ORTHO" if face and bpy.context.preferences.inputs.use_auto_perspective else "PERSP"
    if rv3d.view_perspective == "ORTHO" and persp == "PERSP":
        rv3d.view_perspective = "PERSP"
    _S["turn"] = {"area": area, "rv3d": rv3d, "t0": time.perf_counter(), "dur": dur, "from": (rot0, tuple(
        rv3d.view_location), float(rv3d.view_distance)), "to": (rot1, loc1, dist1), "frames": 0, "persp": persp,
        "zone": zone}
    if dur <= 0 or bpy.app.background:
        _finish()
        return
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=0.0)


def _set(rv3d, rot, loc, dist):
    rv3d.view_rotation = rot
    rv3d.view_location = loc
    rv3d.view_distance = dist


def _finish():
    T = _S["turn"]
    _S["turn"] = None
    if T is None:
        return
    try:
        _set(T["rv3d"], *T["to"])
        if T["persp"] == "ORTHO":
            T["rv3d"].view_perspective = "ORTHO"
        T["area"].tag_redraw()
    except ReferenceError:
        pass
    STATS["turns"].append({"zone": T["zone"], "frames": T["frames"] + 1,
                           "ms": round((time.perf_counter() - T["t0"]) * 1000, 1), "planned_ms": round(T["dur"] * 1000)})


def _tick():
    T = _S["turn"]
    if T is None:
        return None
    t = (time.perf_counter() - T["t0"]) / T["dur"]
    if t >= 1.0:
        _finish()
        return None
    e = C.ease(t)
    (r0, l0, d0), (r1, l1, d1) = T["from"], T["to"]
    try:
        _set(T["rv3d"], C.slerp(r0, r1, e), tuple(a + (b - a) * e for a, b in zip(l0, l1)),
             d0 * (d1 / d0) ** e if d0 > 0 and d1 > 0 else d0)
        T["area"].tag_redraw()
    except ReferenceError:
        _S["turn"] = None
        return None
    T["frames"] += 1
    return 1 / 60


# ---------------------------------------------------------------------------
# operators
# ---------------------------------------------------------------------------

def _region_at(context, event):
    area = context.area
    if area is None or area.type != "VIEW_3D":
        return None
    for r in area.regions:
        if r.type == "WINDOW" and r.x <= event.mouse_x < r.x + r.width and r.y <= event.mouse_y < r.y + r.height:
            return area, r, r.data, event.mouse_x - r.x, event.mouse_y - r.y
    return None


class FRESING_OT_proto_cube_hover(bpy.types.Operator):
    """Prototype 0672: lights up the cube's zone under the mouse"""
    bl_idname = "fresing.proto_cube_hover"
    bl_label = "View cube hover (prototype)"
    bl_options = {"INTERNAL"}
    fr_client_view = "prototype"

    def invoke(self, context, event):
        got = _region_at(context, event) if _S["on"] else None
        new = None
        if got is not None:
            area, region, rv3d, x, y = got
            if rv3d is not None and _covers(region, x, y):
                z = hit(region, rv3d, x, y)
                new = (region.as_pointer(), z) if z is not None else None
            if new != _S["hover"]:
                _S["hover"] = new
                region.tag_redraw()
        return {"PASS_THROUGH"}


class FRESING_OT_proto_cube_click(bpy.types.Operator):
    """Prototype 0672: a click on the cube turns the view to that side; a drag on it turns the view"""
    bl_idname = "fresing.proto_cube_click"
    bl_label = "View cube (prototype)"
    bl_options = {"INTERNAL"}
    fr_client_view = "prototype"

    def invoke(self, context, event):
        got = _region_at(context, event) if _S["on"] else None
        if got is None:
            return {"PASS_THROUGH"}
        area, region, rv3d, x, y = got
        if rv3d is None or not _covers(region, x, y):
            return {"PASS_THROUGH"}
        z = hit(region, rv3d, x, y)
        if z is None:
            return {"PASS_THROUGH"}
        self._z, self._area, self._region, self._rv3d = z, area, region, rv3d
        self._xy0 = self._prev = (event.mouse_x, event.mouse_y)
        self._drag = False
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type in ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE"):
            xy = (event.mouse_x, event.mouse_y)
            if not self._drag and math.hypot(xy[0] - self._xy0[0], xy[1] - self._xy0[1]) > 4:
                self._drag = True
                box = _model_box(context.scene)
                self._pivot = tuple((a + b) / 2 for a, b in zip(*box)) if box else tuple(self._rv3d.view_location)
                if self._rv3d.view_perspective == "ORTHO":
                    self._rv3d.view_perspective = "PERSP"
            if self._drag:
                rv = self._rv3d
                rot0 = tuple(rv.view_rotation)
                sens = context.preferences.inputs.view_rotate_sensitivity_turntable
                rot = nav.turntable(rot0, xy[0] - self._prev[0], xy[1] - self._prev[1], sens, nav.reverse_of(rot0))
                rv.view_location = nav.turn_about(tuple(rv.view_location), rot0, rot, self._pivot)
                rv.view_rotation = rot
                self._area.tag_redraw()
            self._prev = xy
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            if not self._drag:
                start_turn(self._area, self._region, self._rv3d, self._z)
            return {"FINISHED"}
        if event.type in ("ESC", "RIGHTMOUSE"):
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}


class FRESING_OT_proto_view_key(bpy.types.Operator):
    """Prototype 0672: a view key on the number row (1 front, 3 right, 7 top, Ctrl = the other side, 0 home)"""
    bl_idname = "fresing.proto_view_key"
    bl_label = "View key (prototype)"
    bl_options = {"INTERNAL"}
    fr_client_view = "prototype"

    key: bpy.props.StringProperty(options={"SKIP_SAVE"})
    other: bpy.props.BoolProperty(options={"SKIP_SAVE"})

    def invoke(self, context, event):
        area = context.area
        if area is None or area.type != "VIEW_3D":
            return {"PASS_THROUGH"}
        region = next(r for r in area.regions if r.type == "WINDOW")
        z = C.VIEW_KEYS[self.key]
        if self.other and self.key != "ZERO":
            z = tuple(-c for c in z)
        start_turn(area, region, region.data, "home" if self.key == "ZERO" else z)
        return {"FINISHED"}


CLASSES = (FRESING_OT_proto_cube_hover, FRESING_OT_proto_cube_click, FRESING_OT_proto_view_key)


def install():
    for cls in CLASSES:
        try:
            bpy.utils.register_class(cls)
        except ValueError:
            pass
    if _S["handler"] is None:
        _S["handler"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")
    kc = bpy.context.window_manager.keyconfigs.addon
    for kmname in ("3D View", "Object Mode"):
        km = kc.keymaps.new(name=kmname, space_type="VIEW_3D" if kmname == "3D View" else "EMPTY")
        kmi = km.keymap_items.new("fresing.proto_cube_click", "LEFTMOUSE", "PRESS", head=True)
        _S["keymaps"].append((km, kmi))
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    kmi = km.keymap_items.new("fresing.proto_cube_hover", "MOUSEMOVE", "ANY", head=True)
    _S["keymaps"].append((km, kmi))
    # the view keys sit in "Object Mode" (as the app's own keys): Blender's Ctrl+1 … 5 (subdivision) is there and is
    # handled before "3D View" – found by the first run (Ctrl+3 did nothing)
    km = kc.keymaps.new(name="Object Mode", space_type="EMPTY")
    for key in C.VIEW_KEYS:
        for other in (False, True):
            kmi = km.keymap_items.new("fresing.proto_view_key", key, "PRESS", ctrl=other, head=True)
            kmi.properties.key = key
            kmi.properties.other = other
            _S["keymaps"].append((km, kmi))
    show_cube(True)


def show_cube(on: bool):
    """The own cube on (Blender's navigation gizmo off in every 3D view) or off (Blender's gizmo back)."""
    _S["on"] = on
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if a.type == "VIEW_3D":
                a.spaces.active.show_gizmo_navigate = not on
                a.tag_redraw()


def apply_scheme(key: str) -> list:
    """Swap 0564's own view items for a scheme's (the add-on keymap "3D View", at its head). Returns what is there."""
    vn = _app("blender.view_nav")
    vn._remove_keys()
    kc = bpy.context.window_manager.keyconfigs.addon
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    for idname, k, value, mods, props in reversed(C.scheme_items(key)):
        kmi = km.keymap_items.new(idname, k, value, head=True, **mods)
        for p, v in props.items():
            setattr(kmi.properties, p, v)
        vn._KEYMAPS.append((km, kmi))
    # the cube's own items stay first
    return vn.items()
