"""The Surroundings maker window (task 0619, study 0571 §2 "Window": one window, tabs Outdoor · Workshop).

Fresing > **Surroundings maker…** opens a window of its own (screen mark ``MARK``), made like the app's other windows
(``ops_setup.open_window``), then laid out in timer steps (CLAUDE.md section 8: nothing set on a 3D view before it was
drawn): ONE 3D view whose **toolbar region is the page** (``ui_maker.FRESING_PT_maker_window``, ``PAGE_W`` wide) and
whose main region beside it is **the view of the floor from above** – the plan lies there, the two clicks of Set the
scale land there, Move / Turn drag the plan there. The window fits a 1080p screen (``SIZE``); its size (and on Windows
its place) is kept (``ops_make.remember``).

**The help line** while a click tool runs (Set the scale, Move, Turn) is drawn in this view by ``draw_pixel``: the text
at the bottom, the snapped point and the line from the first click (``HELP``).
"""

from __future__ import annotations

import time

import bpy
from bpy.app.handlers import persistent

from .areas import set_regions
from . import maker_plan

MARK = "fr_maker"                # the window's screen carries it
PLACE = "maker"                  # the key its size and place are kept under (ops_make.place_key)
SIZE = (1440, 860)               # px at UI scale 1: fits a 1920 x 1080 screen with its taskbar and title bar
PAGE_W = 380                     # the page (px at UI scale 1): the mock-up's 330 + room for the step titles
TITLE = "Surroundings maker"

W = {"view": 0, "laid": False, "framed": False, "t_open": 0.0, "layout_s": None, "tries": 0}
HELP = {"text": "", "a": None, "b": None, "snap": "", "label": "", "bad": False}
_HANDLES: list = []


def window():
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


def area_of(win):
    if win is None:
        return None
    return next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)


def view_region(area):
    return next((r for r in area.regions if r.type == "WINDOW"), None) if area is not None else None


def redraw() -> None:
    win = window()
    if win is not None:
        for a in win.screen.areas:
            a.tag_redraw()


def open_window(context) -> str:
    """Open the window (or bring it to the front). '' or why not."""
    from . import ops_make, ops_setup
    there = window()
    if there is not None:
        from .. import winplace
        winplace.raise_window(there, PLACE)
        if W.get("brought") or not W.get("laid"):     # task 0700: one a project brought along – asked for now, so
            W.update(brought=False, laid=False, framed=False, t_open=time.perf_counter(), tries=0)  # it stays and
            _opened(there)                                                                   # is laid out
        return ""
    if bpy.app.background:
        return "The Surroundings maker opens only in the app's own window, not in a background run"
    if ops_setup.busy():
        return "A window is opening: a moment, then press again"
    win, area, _region = ops_setup.main_view(context)
    if area is None:
        return "The Surroundings maker needs a 3D view in the main window"
    if win.screen.show_fullscreen:
        return "The 3D view fills the whole window: go back to the normal layout first (Ctrl+Space)"
    W.update(laid=False, framed=False, layout_s=None, t_open=time.perf_counter(), tries=0, view=0)
    _remember_side(win)
    size = ops_make.kept_size(PLACE) or SIZE
    ops_setup.open_window(win, area, mark=MARK, value=PLACE, done=_opened, size=size)
    return ""


def _main_views(win) -> list:
    return [a for a in win.screen.areas if a.type == "VIEW_3D"]


def _remember_side(win) -> None:
    """Task 0700 (0664 row 12, as 0690 did for the Lifting gear window): the main window's side panels as they are
    before the split – the window is split off the main 3D view, and Blender squeezed its side panel to ~110 px
    beside it. ``_watch_side`` puts the width back while the window is open and after it closed."""
    from . import ui_left
    side = []
    for a in _main_views(win):
        r = next((x for x in a.regions if x.type == "UI"), None)
        shown = r is not None and a.spaces.active.show_region_ui and r.width > 60
        ratio = ui_left.note_side(a) if shown else None
        side.append((int(r.width), ratio or 0.0) if shown else None)
    W["side"] = side
    W["side_tries"] = 0


def side_fix(win=None) -> int:
    """Each main view's side panel squeezed below the width it had before the window opened gets it back. Returns
    how many were put back."""
    from . import ui_left
    side = W.get("side") or []
    if win is None:
        wm = bpy.context.window_manager
        win = next((w for w in wm.windows if not w.screen.get(MARK)), None) if wm is not None else None
    if win is None or not any(side):
        return 0
    n = 0
    for a, kept in zip(_main_views(win), side):
        r = next((x for x in a.regions if x.type == "UI"), None)
        if kept and r is not None and a.spaces.active.show_region_ui and 1 < r.width < kept[0] - 8:
            if not (ui_left.fit_side(a, kept[0]) or ui_left.squeezed_side(a, kept[0], kept[1])):
                ui_left.note_side(a)
            n += 1
    return n


def _watch_side():
    """A timer: while the window is open (its split pieces are closed a moment after it opened) and for ~6 s after
    it closed, a squeezed side panel of the main window gets its width back."""
    try:
        fixed = side_fix()
    except (ReferenceError, RuntimeError, AttributeError):
        fixed = 0
    if window() is not None:
        W["side_tries"] = 0
        return 0.5
    W["side_tries"] = W.get("side_tries", 0) + 1
    if fixed:
        W["side_tries"] = max(W["side_tries"], 8)
    if W["side_tries"] > 20:
        W["side"] = []
        W["watching"] = False
        return None
    return 0.3


def _opened(win) -> None:
    from . import ops_make
    try:
        ops_make._placed(win)
    finally:
        bpy.app.timers.register(_layout_timer, first_interval=0.15)
        if not W.get("watching"):
            W["watching"] = True
            bpy.app.timers.register(_watch_side, first_interval=0.5)


def _layout_timer():
    W["tries"] += 1
    try:
        done = layout_step()
    except (ReferenceError, RuntimeError, AttributeError) as exc:
        print("Fresing Render: the Surroundings maker window was not laid out:", exc)
        return None
    if done:
        W["laid"] = True
        W["layout_s"] = time.perf_counter() - W["t_open"]
        return None
    return 0.1 if W["tries"] < 150 else None


def page_width() -> int:
    """The page's width in real pixels."""
    scale = bpy.context.preferences.system.ui_scale or 1.0
    return int(round(PAGE_W * scale))


def page_px(area) -> int:
    """How wide the page should be in this window as it is now (task 0821, ``page_fit``): as it is while the view beside
    it keeps its room (the user may have dragged it), else the page's own width or what the window leaves."""
    now = next((r.width for r in area.regions if r.type == "TOOLS"), 0)
    most = max(200, area.width - 320)
    return now if 1 < now <= most else min(page_width(), most)


def layout_step() -> bool:
    """One step of laying the window out; True when it is done."""
    from . import editors, ui_left
    win = window()
    if win is None:
        return True
    if not editors.settled():
        return False
    area = area_of(win)
    if area is None:
        return False
    W["view"] = area.as_pointer()
    sp = area.spaces.active
    ok = True
    tool_header = next((r for r in area.regions if r.type == "TOOL_HEADER"), None)
    if sp.show_region_header or (tool_header is not None and tool_header.height > 1):
        set_regions(area, show_region_header=True)            # the tool header can only be switched off while this is on
        set_regions(area, show_region_tool_header=False)
        set_regions(area, show_region_header=False)
        ok = False
    for name, value in (("show_region_toolbar", True), ("show_region_ui", False), ("show_region_asset_shelf", False),
                        ("show_region_hud", False), ("lock_camera", False)):
        if getattr(sp, name, value) != value:
            set_regions(area, **{name: value})
            ok = False
    _dress_view(sp)
    tools = next((r for r in area.regions if r.type == "TOOLS"), None)
    want = min(page_width(), max(200, area.width - 320))
    if tools is None or tools.width <= 1:
        return False
    if abs(tools.width - want) > 6:
        if not ui_left.fit_width(area, want):
            print("Fresing Render: the Surroundings maker keeps its page's width (its width was not found)")
            return True
        return False
    if ok and not W["framed"]:
        frame(win)
    return ok


def _dress_view(sp) -> None:
    ov = sp.overlay
    if not ov.show_overlays:
        ov.show_overlays = True                   # (the plan and the help line show only with the overlays on)
    for name in ("show_text", "show_stats", "show_cursor", "show_object_origins", "show_relationship_lines",
                 "show_bones", "show_annotation", "show_axis_z"):
        if getattr(ov, name, False):
            setattr(ov, name, False)
    for name in ("show_floor", "show_axis_x", "show_axis_y", "show_extras"):
        if not getattr(ov, name, True):
            setattr(ov, name, True)
    if sp.shading.type not in ("SOLID", "MATERIAL", "RENDERED"):
        sp.shading.type = "SOLID"
    if sp.clip_end < 2000.0:
        sp.clip_end = 5000.0


def frame(win=None) -> None:
    """The view looks straight down on the plan (or the model when there is none)."""
    win = win or window()
    area = area_of(win)
    if area is None:
        return
    rv = area.spaces.active.region_3d
    reg = view_region(area)
    size = (reg.width, reg.height) if reg is not None else (1.0, 1.0)
    maker_plan.frame_view(rv, bpy.context.scene, size)
    _frame_workshop(rv, bpy.context.scene, size)
    try:
        from . import view_nav
        view_nav.floor_clip(area.spaces.active, rv)     # task 0747: a near clip that fits the view's reach
    except (AttributeError, ReferenceError, TypeError, ValueError):
        pass
    W["framed"] = True
    area.tag_redraw()


def look_down(lo, hi, win=None) -> None:
    """Task 0860h: the view straight down with the whole box (x, y) – (x, y) in it."""
    from mathutils import Vector
    win = win or window()
    area = area_of(win)
    if area is None:
        return
    rv = area.spaces.active.region_3d
    reg = view_region(area)
    rw, rh = (max(1.0, reg.width), max(1.0, reg.height)) if reg is not None else (1.0, 1.0)
    w, h = hi[0] - lo[0], hi[1] - lo[1]
    rv.view_location = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.0))
    rv.view_distance = max(2.0, max(w * max(1.0, rh / rw), h * max(1.0, rw / rh)) * 1.1 / 1.44)
    try:
        from . import view_nav
        view_nav.floor_clip(area.spaces.active, rv)
    except (AttributeError, ReferenceError, TypeError, ValueError):
        pass
    area.tag_redraw()


def _frame_workshop(rv, scene, size) -> None:
    """Task 0700 (0664 row 13): with no plan, a workshop is framed whole (the model alone gave a view of its 2 m, and
    a new workshop's roof filled it – no wall to click)."""
    from . import maker_workshop
    from mathutils import Vector
    if maker_plan.has_plan(scene):
        return
    ws = maker_workshop.get(scene)
    if ws is None or not ws.nodes:
        return
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    s = scene.fresing
    if getattr(s, "bounds_valid", False):
        xs += [s.bounds_min[0], s.bounds_max[0]]
        ys += [s.bounds_min[1], s.bounds_max[1]]
    w, h = max(xs) - min(xs) + 4.0, max(ys) - min(ys) + 4.0   # 2 m round it: the walls' outsides, the eaves
    rw, rh = max(1.0, size[0]), max(1.0, size[1])
    need = max(w * max(1.0, rh / rw), h * max(1.0, rw / rh))
    rv.view_location = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0.0))
    rv.view_distance = max(2.0, need * 1.1 / 1.44)


def close() -> None:
    from . import ops_make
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


def close_soon() -> None:
    """Close the window from a timer (a button or key pressed in the window itself: Blender still needs it)."""
    bpy.app.timers.register(_close_timer, first_interval=0.01)


def _close_timer():
    try:
        close()
    except (RuntimeError, ReferenceError, IndexError) as exc:
        print("Fresing Render: the Surroundings maker window did not close:", exc)
    return None


def lock_on(_scene=None) -> None:
    """Task 0700 (owner's pick 0666-1 ★): the Client view's lock went on – the window closes (its fields are locked
    too: ``maker_workshop.locked``). From a timer of its own: closing a window in the step that switches the workspace
    crashed Blender 5.2.3 (CLAUDE.md 8)."""
    if window() is not None and not bpy.app.background:
        bpy.app.timers.register(_close_locked, first_interval=0.25)


def _close_locked():
    from . import lock
    try:
        if lock.ON[0] and window() is not None:
            close()
    except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
        print("Fresing Render: the Surroundings maker did not close under the lock:", exc)
    return None


class FRESING_OT_maker_close(bpy.types.Operator):
    """Closes the Surroundings maker window. Your workshop, plan and terrain stay as they are: open it again from the
    Fresing menu (Esc closes it too)"""

    bl_idname = "fresing.maker_close"
    bl_label = "Close"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return window() is not None

    def execute(self, context):
        if window_of(context) is not None:
            close_soon()
        else:
            close()
        return {"FINISHED"}


class FRESING_OT_maker_esc(bpy.types.Operator):
    """Esc in the Surroundings maker window closes it (a click tool that runs takes its own Esc first)"""

    bl_idname = "fresing.maker_esc"
    bl_label = "Close the Surroundings maker"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return window_of(context) is not None          # elsewhere the key is Blender's own

    def execute(self, context):
        close_soon()
        return {"FINISHED"}


CLASSES = (FRESING_OT_maker_close, FRESING_OT_maker_esc)

# Esc: in the window's page (the 3D view's toolbar region) Blender's "Frames" keymap takes Esc first (CLAUDE.md 8), so
# the add-on's Esc sits there with head=True, as the function windows' (form_window.KEYS); in the view itself it sits
# in "3D View" too. A click tool that runs is a modal handler: it takes its own Esc before either.
_KEYMAPS: list = []


def _add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    for name, space in (("Frames", "EMPTY"), ("3D View", "VIEW_3D")):   # the page; the view (measured: its region
        km = kc.keymaps.new(name=name, space_type=space)                # took Esc before "Frames", task 0700)
        _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_maker_esc.bl_idname, "ESC", "PRESS", head=True)))


def _remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


# --------------------------------------------------------------------------------------------------------------------
# the help line and the points of a click tool

def say(text: str, a=None, b=None, snap: str = "", label: str = "", bad: bool = False) -> None:
    HELP.update(text=text, a=a, b=b, snap=snap, label=label, bad=bad)
    redraw()


def done() -> None:
    say("")


def is_view(context) -> bool:
    area = getattr(context, "area", None)
    return area is not None and W["view"] and area.as_pointer() == W["view"]


def _under():
    """The dark under-line colour for texts and lines with no backing (task 0549a3); None = nothing to add."""
    try:
        from . import ui_colours
        return ui_colours.palette().under
    except Exception:  # noqa: BLE001 - no theme / no Blender: draw as before
        return None


def _floor_z(scene, p) -> float:
    """The floor under a click tool's point (task 0834c): the building's it is in, else 0."""
    try:
        from . import machine_floor as MF
        from . import maker_workshop_draw as DR
        on = DR.DRAW["level"]
        return on if on is not None else MF.level_at(scene, float(p[0]), float(p[1]), MF.NEAR) or 0.0
    except Exception:  # noqa: BLE001 – a workshop that cannot be read never stops the drawing
        return 0.0


def draw_pixel() -> None:
    ctx = bpy.context
    if not HELP["text"] or not is_view(ctx):
        return
    region = ctx.region
    if region is None or region.type != "WINDOW":
        return
    import blf
    import gpu
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from gpu_extras.batch import batch_for_shader
    from mathutils import Vector
    rv = ctx.region_data
    scale = ctx.preferences.system.ui_scale or 1.0
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    pts = []
    for p in (HELP["a"], HELP["b"]):
        if p is None:
            pts.append(None)
            continue
        q = location_3d_to_region_2d(region, rv, Vector((p[0], p[1], _floor_z(ctx.scene, p))))
        pts.append(q)
    a, b = pts
    under = _under()
    if a is not None and b is not None:
        batch = batch_for_shader(sh, "LINES", {"pos": [(a.x, a.y), (b.x, b.y)]})
        if under is not None:
            gpu.state.line_width_set(6.0)
            sh.uniform_float("color", under)
            batch.draw(sh)
        gpu.state.line_width_set(2.0)
        sh.uniform_float("color", (1.0, 0.55, 0.1, 0.95))
        batch.draw(sh)
    for q, col in ((a, (1.0, 0.55, 0.1, 1.0)), (b, (0.2, 0.85, 1.0, 1.0) if HELP["snap"] not in ("", "none")
                                                 else (1.0, 1.0, 1.0, 0.9))):
        if q is None:
            continue
        r = 6 * scale
        import math
        ring = [(q.x + r * math.cos(t * math.pi / 8), q.y + r * math.sin(t * math.pi / 8)) for t in range(17)]
        batch = batch_for_shader(sh, "LINE_STRIP", {"pos": ring})
        if under is not None:
            gpu.state.line_width_set(6.0)
            sh.uniform_float("color", under)
            batch.draw(sh)
        gpu.state.line_width_set(2.0)
        sh.uniform_float("color", col)
        batch.draw(sh)
    gpu.state.line_width_set(1.0)
    font = 0
    size = int(13 * scale)
    blf.size(font, size)
    if b is not None and (HELP["label"] or HELP["snap"] not in ("", "none")):
        words = " · ".join(x for x in (HELP["label"], HELP["snap"] if HELP["snap"] != "none" else "") if x)
        if under is not None:
            blf.color(font, *under)
            blf.position(font, b.x + 12 * scale + 1, b.y + 10 * scale - 1, 0)
            blf.draw(font, words)
        blf.color(font, 1.0, 1.0, 1.0, 1.0)
        blf.position(font, b.x + 12 * scale, b.y + 10 * scale, 0)
        blf.draw(font, words)
    text = HELP["text"]
    tw, th = blf.dimensions(font, text)
    x, y = 14 * scale, 14 * scale
    box = [(x - 8 * scale, y - 7 * scale), (x + tw + 8 * scale, y - 7 * scale), (x + tw + 8 * scale, y + th + 7 * scale),
           (x - 8 * scale, y + th + 7 * scale)]
    batch = batch_for_shader(sh, "TRI_FAN", {"pos": box})
    sh.uniform_float("color", (0.55, 0.1, 0.1, 0.85) if HELP["bad"] else (0.08, 0.08, 0.08, 0.82))
    batch.draw(sh)
    blf.color(font, 1.0, 1.0, 1.0, 1.0)
    blf.position(font, x, y, 0)
    blf.draw(font, text)
    gpu.state.blend_set("NONE")


@persistent
def _on_load(_d=None):
    W.update(view=0, laid=False, framed=False, brought=True)
    HELP.update(text="", a=None, b=None, snap="", label="", bad=False)
    if not bpy.app.background:
        bpy.app.timers.register(_close_brought, first_interval=0.5)


def _close_brought():
    """Task 0700 (0664 row 11): a project saved with the Surroundings maker open brings the window back when it is
    opened – not laid out, on top of the main window's left panel and its workspace switcher. It closes, as the
    function windows do (form_window._on_load); Fresing > Surroundings maker… opens it again. One step of its own,
    once the main window is settled (CLAUDE.md 8: no screen change inside a load)."""
    from . import editors, ops_setup
    W["brought_tries"] = W.get("brought_tries", 0) + 1
    if W["brought_tries"] > 200:
        W["brought_tries"] = 0
        return None
    try:
        if editors.busy() or ops_setup.busy():
            return 0.1
        W["brought_tries"] = 0
        if W.get("brought") and window() is not None:   # (not when the user opened the maker meanwhile)
            close()
        W["brought"] = False
    except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
        W["brought_tries"] = 0
        print("Fresing Render: the Surroundings maker of the project before did not close:", exc)
    return None


def register():
    if not _HANDLES:
        _HANDLES.append(bpy.types.SpaceView3D.draw_handler_add(draw_pixel, (), "WINDOW", "POST_PIXEL"))
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    if not _KEYMAPS:
        _add_keys()


def unregister():
    _remove_keys()
    while _HANDLES:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_HANDLES.pop(), "WINDOW")
        except (ValueError, RuntimeError):
            pass
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
