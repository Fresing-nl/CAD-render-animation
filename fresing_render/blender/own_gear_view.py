"""Make lifting gear – the window (task 0606): open / lay out / close, the gear's own 3D view, its drawing, hover,
clicks and keys. The state and everything that runs without a window is ``own_gear.py``.

The window (screen mark ``MARK``) is made like the Lifting gear window (task 0546): ``ops_setup.open_window``, then
laid out in timer steps (CLAUDE.md 8: no area change in a handler, nothing set on a 3D view before it was drawn):

* **the page left** – the toolbar region of a 3D view used as a page (``ui_own_gear.FRESING_PT_own_gear_page``): the
  steps 1–5, ONE open at a time (the others one title row with their state), and "6 Keep it" always in view, so the
  window fits a 1080p screen (owner's note);
* **the gear's own 3D view right** – every object type switched off in THIS view only (the project is neither drawn
  nor clickable there), the gear drawn by the app from the model's triangles (``draw_view``), the points as markers
  with their names (``draw_pixel``); hovering a round hole lights it, a click ticks / unticks a proposed point or adds
  the hole (``frowngear.pick``); Ctrl+Z over this window is the window's own (``frowngear.undo``), over the main
  window Blender's.
"""
from __future__ import annotations

import math
import time

import bpy
import numpy as np

from . import own_gear as OG

MARK = "fr_own_gear"
PLACE = "own_gear"
TITLE = "Make lifting gear"
SIZE = (1440, 900)              # px at UI scale 1: 1505 x 936 with the title bar – fits 1920 x 1080 with the taskbar
PAGE_W = 500                    # the page's width (px at UI scale 1)
VIEW_TURN = (1.18, 0.0, 0.62)
MIN_SIZE = (900, 600)

W: dict = {"view": 0, "laid": False, "tries": 0, "t_open": 0.0, "layout_s": None, "framed": False}


def window():
    """The open Make lifting gear window, or None."""
    wm = getattr(bpy.context, "window_manager", None)
    for w in (wm.windows if wm is not None else ()):
        try:
            if w.screen.get(MARK):
                return w
        except (AttributeError, ReferenceError):
            continue
    return None


def window_of(context):
    win = getattr(context, "window", None)
    try:
        return win if win is not None and win.screen.get(MARK) else None
    except (AttributeError, ReferenceError):
        return None


def parts(win) -> dict:
    """{'page', 'view'} areas of the window (None while it is laid out)."""
    out = {"page": None, "view": None}
    if win is None:
        return out
    areas = [a for a in win.screen.areas if a.type == "VIEW_3D"]
    if len(areas) != 2:
        return out
    out["page"] = min(areas, key=lambda a: a.x)
    out["view"] = max(areas, key=lambda a: a.x)
    return out


def is_view(context) -> bool:
    area = getattr(context, "area", None)
    try:
        return area is not None and bool(W["view"]) and area.as_pointer() == W["view"] \
            and window_of(context) is not None
    except ReferenceError:
        return False


def is_page(context) -> bool:
    win = window_of(context)
    a = parts(win)["page"] if win is not None else None
    area = getattr(context, "area", None)
    return a is not None and area is not None and a.as_pointer() == area.as_pointer()


def redraw() -> None:
    win = window()
    if win is not None:
        for a in win.screen.areas:
            a.tag_redraw()


def fit_size(size, scale: float, screen) -> tuple:
    """The window's size at UI scale 1, made smaller where it would not fit the main window (the screen less the
    taskbar: a maximised main window) at this UI scale – 1080p at 125 % too; the page then scrolls."""
    scale = max(0.5, float(scale or 1.0))
    w = min(float(size[0]), (screen[0] - 40) / scale)
    h = min(float(size[1]), (screen[1] - 60) / scale)
    return int(max(MIN_SIZE[0] / scale, w)), int(max(MIN_SIZE[1] / scale, h))


def open_window(context) -> str:
    """Open the window (or bring it to the front). '' or why not."""
    from . import ops_make, ops_setup
    there = window()
    if there is not None:
        from .. import winplace
        winplace.raise_window(there, PLACE)
        return ""
    if bpy.app.background:
        return "The Make lifting gear window opens only in the app's own window, not in a background run"
    if ops_setup.busy():
        return "A window is opening: a moment, then press again"
    win, area, _region = ops_setup.main_view(context)
    if area is None:
        return "The Make lifting gear window needs a 3D view in the main window"
    if win.screen.show_fullscreen:
        return "The 3D view fills the whole window: go back to the normal layout first (Ctrl+Space)"
    W.update(laid=False, layout_s=None, t_open=time.perf_counter(), tries=0, view=0, framed=False)
    OG.S["hover"] = None
    if not OG.S.get("scene") or OG.S.get("door") == "FILE":
        OG.S["scene"] = context.scene.name
    size = fit_size(ops_make.kept_size(PLACE) or SIZE, bpy.context.preferences.system.ui_scale or 1.0,
                    (win.width, win.height))
    ops_setup.open_window(win, area, mark=MARK, value=PLACE, done=_opened, size=size)
    return ""


def _opened(win) -> None:
    from . import ops_make
    try:
        ops_make._placed(win)
    finally:
        bpy.app.timers.register(_layout_timer, first_interval=0.15)


def _layout_timer():
    W["tries"] += 1
    try:
        done = layout_step()
    except (ReferenceError, RuntimeError, AttributeError) as exc:
        print("Fresing Render: the Make lifting gear window was not laid out:", exc)
        return None
    if done:
        W["laid"] = True
        W["layout_s"] = time.perf_counter() - W["t_open"]
        return None
    return 0.1 if W["tries"] < 150 else None


def layout_step() -> bool:
    """One step of laying the window out (True when it is done): split, the page in the left view's toolbar region,
    the right view dressed and framed."""
    from . import editors, ui_left
    win = window()
    if win is None:
        return True
    if not editors.settled():
        return False
    scale = bpy.context.preferences.system.ui_scale or 1.0
    areas = list(win.screen.areas)
    if len(areas) == 1:
        a = areas[0]
        if a.width < 400:
            return False
        with bpy.context.temp_override(window=win, screen=win.screen, area=a):
            bpy.ops.screen.area_split(direction="VERTICAL", factor=max(0.2, min(0.6, PAGE_W * scale / a.width)))
        return False
    p = parts(win)
    page, view = p["page"], p["view"]
    if page is None or view is None:
        return False
    W["view"] = view.as_pointer()
    dress_view(view)
    ok = True
    sp = page.spaces.active
    if not sp.show_region_toolbar:
        sp.show_region_toolbar = True
        ok = False
    for name in ("show_region_ui", "show_region_header", "show_region_tool_header"):
        if getattr(sp, name, False):
            setattr(sp, name, False)
    tools = next((r for r in page.regions if r.type == "TOOLS"), None)
    if tools is None or tools.width <= 1:
        ok = False
    elif abs(tools.width - (page.width - 4)) > 6:
        ui_left.fit_width(page, page.width - 4)
        ok = False
    if ok and not W["framed"]:
        frame()
    return ok


TYPES = ("mesh", "curve", "surf", "meta", "font", "pointcloud", "volume", "grease_pencil", "armature", "lattice",
         "empty", "light", "light_probe", "camera", "speaker")


def dress_view(view) -> None:
    """The gear's own view: no object of the project is drawn or clickable in it (object types off, in THIS view
    only), no header, toolbar, side panel, gizmos, floor or axes."""
    sp = view.spaces.active
    for name, value in (("show_region_toolbar", False), ("show_region_ui", False), ("show_region_header", False),
                        ("show_region_tool_header", False), ("show_gizmo", False)):
        if getattr(sp, name, value) != value:
            setattr(sp, name, value)
    for t in TYPES:
        for kind in ("viewport", "select"):
            n = f"show_object_{kind}_{t}"
            if getattr(sp, n, False):
                setattr(sp, n, False)
    ov = sp.overlay
    if not ov.show_overlays:
        ov.show_overlays = True
    for name in ("show_floor", "show_axis_x", "show_axis_y", "show_axis_z", "show_cursor", "show_text", "show_stats",
                 "show_object_origins", "show_relationship_lines", "show_extras", "show_annotation", "show_outline_selected"):
        if getattr(ov, name, False):
            setattr(ov, name, False)


def frame() -> None:
    """Turn the gear's view to its standard angle and fit the gear in it."""
    from mathutils import Euler, Vector
    win = window()
    view = parts(win)["view"] if win is not None else None
    it = OG.S["item"]
    if view is None or it is None:
        return
    if OG.S["mesh"] is not None:
        pts = OG.S["mesh"][0]
        lo, hi = Vector(pts.min(axis=0).tolist()), Vector(pts.max(axis=0).tolist())
    else:
        lo, hi = Vector(it.lo), Vector(it.hi)
    rv = view.spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler(VIEW_TURN).to_quaternion()
    rv.view_location = (lo + hi) / 2
    rv.view_distance = max(0.5, (hi - lo).length * 1.3)
    W["framed"] = True
    view.tag_redraw()


def close() -> None:
    """Close the window (its size and place are kept); a file still being read is stopped."""
    from . import ops_make
    OG.cancel_file()
    win = window()
    if win is None:
        return
    try:
        ops_make.remember(win)
    except Exception:  # noqa: BLE001
        pass
    with bpy.context.temp_override(window=win, screen=win.screen, area=win.screen.areas[0]):
        bpy.ops.wm.window_close()
    W.update(view=0, laid=False, framed=False)
    OG.S["hover"] = None


# --------------------------------------------------------------------------------------------------------------------
# drawing in the gear's view

_SH: dict = {}
COLOURS = {"top": (0.24, 0.75, 0.35, 1.0), "bottom": (0.25, 0.55, 0.95, 1.0), "": (0.55, 0.55, 0.55, 1.0),
           "off": (0.85, 0.85, 0.85, 1.0), "cog": (0.95, 0.55, 0.15, 1.0), "lit": (1.0, 0.78, 0.2, 1.0),
           "other": (0.25, 0.4, 0.6, 1.0)}


def _shader(name):
    import gpu
    if name not in _SH:
        _SH[name] = gpu.shader.from_builtin(name)
    return _SH[name]


def _batch():
    """The model, lit once from one side (a colour per vertex from its face's normal), made once per model."""
    S = OG.S
    if S["batch"] is not None or S["mesh"] is None:
        return S["batch"]
    from gpu_extras.batch import batch_for_shader
    pts, tris = S["mesh"]
    tri_pts = pts[tris]                                         # (m, 3, 3)
    n = np.cross(tri_pts[:, 1] - tri_pts[:, 0], tri_pts[:, 2] - tri_pts[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    light = np.array([0.35, -0.55, 0.75])
    light /= np.linalg.norm(light)
    k = 0.35 + 0.65 * np.abs(n @ light)
    base = np.array([0.72, 0.52, 0.18])
    col = np.repeat((k[:, None] * base[None, :]), 3, axis=0)
    col = np.concatenate([col, np.ones((len(col), 1))], axis=1).astype(np.float32)
    S["batch"] = batch_for_shader(_shader("SMOOTH_COLOR"), "TRIS",
                                  {"pos": tri_pts.reshape(-1, 3).astype(np.float32), "color": col})
    return S["batch"]


def draw_view() -> None:
    ctx = bpy.context
    if not is_view(ctx) or OG.S["mesh"] is None:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(True)
    b = _batch()
    if b is not None:
        b.draw(_shader("SMOOTH_COLOR"))
    h = OG.S["hover"]
    if h is not None and h[1] >= 0:
        pts, tris = OG.S["mesh"]
        sel = pts[tris[OG.S["tri_axis"] == h[1]]].reshape(-1, 3)
        sh = _shader("UNIFORM_COLOR")
        sh.uniform_float("color", COLOURS["lit"])
        batch_for_shader(sh, "TRIS", {"pos": sel.astype(np.float32)}).draw(sh)
    gpu.state.depth_mask_set(False)
    gpu.state.depth_test_set("NONE")


def colour_of(q, where: str) -> tuple:
    """The marker's colour: green top, blue bottom, light grey = not ticked, grey = a grey row, dim blue = a load
    point of another position, orange = the centre of gravity."""
    if where == "cog":
        return COLOURS["cog"]
    if where == "":
        return COLOURS[""]
    if not q.sure:
        return COLOURS["off"]
    it = OG.S["item"]
    if where == "bottom" and it.positions and q not in it.position_points():
        return COLOURS["other"]
    return COLOURS[where]


def markers(region) -> list:
    """[(Point or None, where, (x, y))]: every point and the centre of gravity as seen in ``region``."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    it = OG.S["item"]
    if it is None or region is None or region.data is None:
        return []
    out = []
    for q, where in OG.all_points():
        xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(q.p))
        if xy is not None:
            out.append((q, where, (float(xy.x), float(xy.y))))
    xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(it.cog))
    if xy is not None:
        out.append((None, "cog", (float(xy.x), float(xy.y))))
    return out


def _disc(cx, cy, r, n=20):
    pts = [(cx, cy)]
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _under():
    """The dark under-line colour for texts and lines with no backing (task 0549a3); None = nothing to add."""
    try:
        from . import ui_colours
        return ui_colours.palette().under
    except Exception:  # noqa: BLE001 - no theme / no Blender: draw as before
        return None


def draw_pixel() -> None:
    ctx = bpy.context
    if not is_view(ctx):
        return
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    scale = ctx.preferences.system.ui_scale or 1.0
    gpu.state.blend_set("ALPHA")
    under = _under()
    if OG.S["item"] is not None:
        sh = _shader("UNIFORM_COLOR")
        for q, where, (x, y) in markers(ctx.region):
            col = colour_of(q, where)
            r = (6 if where in ("", "cog") else 9) * scale
            sh.uniform_float("color", (0.05, 0.05, 0.05, 0.9))
            batch_for_shader(sh, "TRI_FAN", {"pos": _disc(x, y, r + 2 * scale)}).draw(sh)
            sh.uniform_float("color", col)
            batch_for_shader(sh, "TRI_FAN", {"pos": _disc(x, y, r)}).draw(sh)
            blf.size(0, 12 * scale)
            text = "CoG" if where == "cog" else (q.label if q is not None else "")
            if under is not None:
                blf.color(0, *under)
                blf.position(0, x + r + 4 * scale + 1, y - 4 * scale - 1, 0)
                blf.draw(0, text)
            blf.color(0, 1, 1, 1, 1)
            blf.position(0, x + r + 4 * scale, y - 4 * scale, 0)
            blf.draw(0, text)
    else:
        blf.size(0, 14 * scale)
        note = "The item shows here once it is read (step 1 on the left)"
        if under is not None:
            blf.color(0, *under)
            blf.position(0, 20 * scale + 1, ctx.region.height / 2 - 1, 0)
            blf.draw(0, note)
        blf.color(0, 0.8, 0.8, 0.8, 1.0)
        blf.position(0, 20 * scale, ctx.region.height / 2, 0)
        blf.draw(0, note)
    if OG.S["msg"]:
        blf.size(0, 13 * scale)
        if under is not None:
            blf.color(0, *under)
            blf.position(0, 14 * scale + 1, 14 * scale - 1, 0)
            blf.draw(0, OG.S["msg"])
        blf.color(0, *((1.0, 0.45, 0.4, 1.0) if OG.S["bad"] else (0.9, 0.9, 0.9, 1.0)))
        blf.position(0, 14 * scale, 14 * scale, 0)
        blf.draw(0, OG.S["msg"])
    gpu.state.blend_set("NONE")


def hover_event(context, event) -> None:
    """A mouse move: the round face under the mouse lit (only in the gear's view)."""
    from . import hover
    old = OG.S["hover"]
    new = None
    if is_view(context) and OG.S["bvh"] is not None:
        ray = hover._region_ray(context, event)
        if ray is not None:
            new = OG.look(ray[1], ray[2])
    OG.S["hover"] = new
    if (old is None) != (new is None) or (old is not None and new is not None and old[1] != new[1]):
        redraw()


def click(context, event) -> bool:
    """A click in the gear's view: tick / untick, add a hole, or say why not. True when it was over the view."""
    from . import hover
    ray = hover._region_ray(context, event)
    if ray is None:
        return False
    words = OG.click_ray(ray[1], ray[2], OG.F().click_as)
    OG.say(words, words.startswith("Not"))
    return True


_H: list = []
_KEYS: list = []


@bpy.app.handlers.persistent
def _on_load(_d=None):
    OG.reset()
    OG.S.update(scene="", msg="")
    W.update(view=0, laid=False, framed=False)


def register():
    from . import ops_own_gear
    bpy.types.WindowManager.own_gear_fields = bpy.props.PointerProperty(type=ops_own_gear.FROwnGearFields)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    if bpy.app.background:
        return
    V = bpy.types.SpaceView3D
    _H.append(V.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    _H.append(V.draw_handler_add(draw_pixel, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is not None:
        km = kc.keymaps.new(name="Window", space_type="EMPTY")
        _KEYS.append((km, km.keymap_items.new("frowngear.hover", "MOUSEMOVE", "ANY", head=True)))
        _KEYS.append((km, km.keymap_items.new("frowngear.undo", "Z", "PRESS", ctrl=True, head=True)))
        km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
        for value in ("PRESS", "DOUBLE_CLICK"):
            _KEYS.append((km, km.keymap_items.new("frowngear.pick", "LEFTMOUSE", value, head=True)))


def unregister():
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
        except (ValueError, RuntimeError):
            pass
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    OG.cancel_file()
    OG.free_previews()
    try:
        del bpy.types.WindowManager.own_gear_fields
    except AttributeError:
        pass
    _SH.clear()
