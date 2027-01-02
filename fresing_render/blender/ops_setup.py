"""The Set-up window (task 0062, the owner's pick "float 2" of study 0200): the window and its step buttons.

What the window shows is ui_setup.py (the tab "Set-up": one step of a set-up at a time). This file opens it and
moves through the steps.

**How the window is made** (measured in study 0200 and again here, Blender 5.2.3): Blender gives a script no way
to open a window of a chosen size. ``screen.area_dupli`` copies an area into a window of its own, and that window
gets the area's size and place. So a piece of the main window's 3D view (top left) is split off, copied into a
window and closed again in the main window:

    split left  →  (the piece has its size only after a redraw: a timer waits for it)  →  split its top
    →  wait  →  ``area_dupli``  →  close the two pieces (the 3D view gets its space back, to the pixel)

**Its size.** A script cannot set a side panel's width either: the copy's side panel is as wide as the main
view's. So the window is made exactly that wide (292 px at UI scale 1.04 by default; wider when the user dragged
his side panel wider) and ``HEIGHT`` high: the panel fills the window, no strip of 3D view beside it. (The
prototype's 380 px left 100 px of empty view.) A side panel that does not fit its area is squeezed to it, never
hidden – measured with and without Preferences > Region Overlap.

The new window's screen is marked (``screen["fr_setup"] = 1``, saved with the project): ``is_setup_window`` reads
it, the panel's ``poll`` shows the tab only there, and code that puts every 3D view on the Fresing tab leaves such
a window alone. A side panel's tab can be set only after the panel has drawn its tabs once
(``Region.active_panel_category`` is read-only before): ``restore_tabs`` tries on a timer. Call it after a project
is loaded – Blender brings the window back with the project, the tab it was on too, but a handler that sets
"Fresing" everywhere would win.

The 3D view of the copy is switched to what costs nothing and shows nothing: solid shading (a copy of a view in
Rendered mode would start a second render), no overlays, no gizmos, no header, no toolbar, no "adjust last operation" box, looking at
an empty spot far from the model (with Region Overlap the view shows behind the panel). The tool header goes away only when it is
switched off while the header is still on (its setting reads "off" as soon as the header is hidden, but it stays).
"""

from __future__ import annotations

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from .areas import set_regions
from . import ui_setup
from .ui_setup import MARK, SETUPS, STEP_OF, TAB

HEIGHT = 560                   # the window's height, px at UI scale 1.0
SIDE = 280                     # its width when the main view's side panel is closed: Blender's own panel width
WIDEST = 520                   # … and at most this wide, however wide the user's side panel is (same unit)
KEEP = 60                      # what the main 3D view must keep beside / under the piece that is split off
SMALLEST = 150                 # a piece smaller than this is not worth a split: the window takes the view's size
EDGE = 7                       # px a split-off piece must be wider than its side panel (borders, the split's grid)
FAR = (1.0e5, 1.0e5, 1.0e5)    # where the copy's 3D view looks: nothing there
FAR_CLIP = 1.0                 # task 0747: the near clip of a view at FAR (m) – Blender's 0.01 m made its 32-bit matrix
#                                impossible to invert in 1.5 % of the turns, 173 km from the world's middle
PICKERS = ("fresing.cnc_zero_click",)      # operators that wait for a click in the 3D view: run in the main window

_STATE = {"busy": False, "gen": 0, "phase": 0}
# Try after one display frame. _settled still requires both new sizes.
SPLIT_WAIT = 1 / 60


def opening_progress() -> float:
    """Three stages in the main view header, only while a window opens."""
    return _STATE.get("phase", 0) / 3 if busy() else 0.0


# ---------------------------------------------------------------------------------------------------------------
# which window is which
# ---------------------------------------------------------------------------------------------------------------

def is_setup_window(window) -> bool:
    """True when ``window`` is a Set-up window (its screen carries the mark)."""
    try:
        return bool(window is not None and window.screen.get(MARK))
    except (AttributeError, ReferenceError):
        return False


def setup_windows() -> list:
    """Every open Set-up window."""
    wm = getattr(bpy.context, "window_manager", None)
    return [w for w in wm.windows if is_setup_window(w)] if wm is not None else []


def busy() -> bool:
    """A window (Set-up or output) is being opened."""
    return bool(_STATE["busy"])


def main_view(context=None) -> tuple:
    """(window, area, region) of the 3D view the user works in: the window the button was pressed in when that is
    not a Set-up window, else the first other window with a 3D view; its biggest 3D view. (None, None, None)
    without one."""
    context = context or bpy.context
    wm = getattr(context, "window_manager", None)
    if wm is None:
        return None, None, None
    wins = [w for w in wm.windows if not tab_of(w)]
    cur = getattr(context, "window", None)
    wins.sort(key=lambda w: w != cur)
    for win in wins:
        areas = [a for a in win.screen.areas if a.type == "VIEW_3D"]
        if not areas:
            continue
        here = getattr(context, "area", None)
        area = here if win == cur and here in areas else max(areas, key=lambda a: a.width * a.height)
        region = next((r for r in area.regions if r.type == "WINDOW"), None)
        return win, area, region
    return None, None, None


def redraw_all() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in (wm.windows if wm is not None else ()):
        for area in win.screen.areas:
            area.tag_redraw()


# ---------------------------------------------------------------------------------------------------------------
# the kind and the step (stored in the project)
# ---------------------------------------------------------------------------------------------------------------

def set_kind(scene, kind: str) -> None:
    """Shows another set-up, from its first step. The same kind again changes nothing."""
    s = scene.fresing
    was, _k, _steps = ui_setup.current(scene)
    if kind != s.setup_kind:
        s.setup_kind = kind
    if kind != was or scene.get(STEP_OF) != kind:
        go(scene, 0 if kind != was else ui_setup.current(scene)[1])
    _KEPT[scene.name] = (s.setup_kind, s.setup_step, scene.get(STEP_OF, ui_setup.current(scene)[0]))
    _watch_loads()


def go(scene, step: int) -> int:
    """Goes to a step of the scene's set-up, clamped to its steps; returns the step it went to."""
    kind, _k, steps = ui_setup.current(scene)
    step = max(0, min(int(step), len(steps) - 1))
    if scene.fresing.setup_step != step:
        scene.fresing.setup_step = step
    if scene.get(STEP_OF) != kind:
        scene[STEP_OF] = kind
    _KEPT[scene.name] = (scene.fresing.setup_kind, step, kind)
    _watch_loads()
    return step


# Task 0213: the kind and the step are saved with the project, but Ctrl+Z must not throw the window back (a memfile
# undo of any other action restored the step of that moment). The last ones picked are kept here, outside undo's
# reach, and put back after an undo or redo. A project that opens starts from what it saved.
_KEPT: dict = {}                          # scene name -> (setup_kind, setup_step, the kind the step counts in)


@persistent
def _after_undo(_dummy=None):
    for name, (kind, step, of) in list(_KEPT.items()):
        scene = bpy.data.scenes.get(name)
        if scene is None or getattr(scene, "fresing", None) is None:
            continue
        s = scene.fresing
        if (s.setup_kind, s.setup_step, scene.get(STEP_OF)) == (kind, step, of):
            continue
        try:
            if s.setup_kind != kind:
                s.setup_kind = kind
            if s.setup_step != step:
                s.setup_step = step
            if scene.get(STEP_OF) != of:
                scene[STEP_OF] = of
        except (TypeError, ValueError, AttributeError):     # a kind this version no longer has
            _KEPT.pop(name, None)
            continue
        redraw_all()


# ---------------------------------------------------------------------------------------------------------------
# the window
# ---------------------------------------------------------------------------------------------------------------

@persistent
def _on_load(_dummy=None):
    _STATE["gen"] += 1                      # a window that was being opened belongs to the project before
    _STATE["busy"] = False
    _KEPT.clear()


_UNDO_LISTS = ("undo_post", "redo_post")


def _watch_loads() -> None:
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.insert(0, _on_load)
    for name in _UNDO_LISTS:
        lst = getattr(bpy.app.handlers, name)
        if _after_undo not in lst:
            lst.append(_after_undo)


def _dress(window) -> None:
    """The Set-up window's 3D view shows the side panel and nothing that costs time or space. Sets only what is
    not so yet: it runs again whenever the tab is put back. The Settings window (task 0271) shows its page in the
    toolbar region instead (a region without tabs): its side panel is off, the toolbar on."""
    settings = is_page_window(window)       # (task 0282: a function window too)
    if not far_allowed(window):
        return                                 # task 0747: never the main window or any window without an app mark
    for area in window.screen.areas:
        if area.type != "VIEW_3D":
            continue
        sp = area.spaces.active
        tool_header = next((r for r in area.regions if r.type == "TOOL_HEADER"), None)
        if sp.show_region_header or (tool_header is not None and tool_header.height > 1):
            set_regions(area, show_region_header=True)            # the tool header can only be switched off while this is on
            set_regions(area, show_region_tool_header=False)
            set_regions(area, show_region_header=False)
        strip = _is_output(window)                 # task 0308: the outputs strip lives in the toolbar region
        settling = strip and window.screen.get(STRIP_SETTLE)   # … being made narrow (ops_make.settle_strip)
        for name, value in (("show_region_ui", not settings), ("show_region_toolbar", settings or strip),
                            ("show_region_asset_shelf", False), ("show_region_hud", False),
                            ("show_gizmo", False), ("lock_camera", False)):
            if settling and name in ("show_region_ui", "show_region_toolbar"):
                continue                            # (both at once would squeeze the settings for good)
            if getattr(sp, name, value) != value:
                set_regions(area, **{name: value})
        if sp.overlay.show_overlays:
            sp.overlay.show_overlays = False
        if sp.shading.type != "SOLID":
            sp.shading.type = "SOLID"
        rv = sp.region_3d
        if rv is not None and tuple(rv.view_location) != FAR:
            if rv.view_perspective == "CAMERA":
                rv.view_perspective = "ORTHO"
            rv.view_location = FAR
            rv.view_distance = 1.0
        if sp.clip_start < FAR_CLIP:
            sp.clip_start = FAR_CLIP
        if sp.clip_end < FAR_CLIP * 1000.0:
            sp.clip_end = FAR_CLIP * 1000.0


OUTPUT_MARK = "fr_output"      # task 0260: an output window of Make (ops_make.py): screen ID property = the output's key
OUTPUT_TAB = "Make"
SETTINGS_MARK = "fr_settings"  # task 0271: the Fresing Settings window (ops_settings.py): screen ID property = "settings"
SETTINGS_TAB = "Settings"
FORM_MARK = "fr_form"          # task 0282: a function window (form_window.py): screen ID property = the operator's id
FORM_TAB = "Window"
FIRST_SETUP_MARK = "fr_first_setup"   # task 0276: the first-start set-up window (first_setup.py)
FIRST_SETUP_TAB = "Set up"
MATERIALS_MARK = "fr_materials"       # task 0273: the Materials window (ops_material_picker.py)
MATERIALS_TAB = "Materials"
PAGE_MARKS = (SETTINGS_MARK, FORM_MARK, FIRST_SETUP_MARK, MATERIALS_MARK, "fr_gear", "fr_maker", "fr_own_gear", "fr_multi")   # windows whose page is in the toolbar
#                                                                             region (no tab strip); task 0546: the Lifting gear window
#                                                                             task 0619: the Surroundings maker
STRIP_SETTLE = "fr_strip_settle"           # task 0308: an output window whose strip is being made narrow
STRIP = 46                     # task 0308: the outputs strip of an output window, px at UI scale 1 (one large icon)
STRIP_GAP = 12                 # … and the room a side panel needs beside it (one that only just fits is drawn empty)


def _is_output(window) -> bool:
    try:
        return bool(window is not None and window.screen.get(OUTPUT_MARK))
    except (AttributeError, ReferenceError):
        return False


def is_page_window(window) -> bool:
    """Fresing Settings or a function window: its page fills the toolbar region (task 0271 / 0282)."""
    try:
        screen = window.screen
        return bool(screen is not None and any(screen.get(m) for m in PAGE_MARKS))
    except (AttributeError, ReferenceError):
        return False


def far_allowed(window) -> bool:
    """May this window's 3D views look at ``FAR`` (nothing there)? Only an app window that shows a page or a side
    panel – one with an app mark (task 0747: never the main window, whose view would go blank)."""
    return bool(tab_of(window)) or is_page_window(window) or _is_output(window)


def tab_of(window) -> str:
    """The side-panel tab of an app window: "Set-up", "Make" or "Settings" ("" for any other window)."""
    try:
        screen = window.screen
        if screen.get(SETTINGS_MARK):
            return SETTINGS_TAB
        if screen.get(FORM_MARK):
            return FORM_TAB
        if screen.get(FIRST_SETUP_MARK):
            return FIRST_SETUP_TAB
        if screen.get(MATERIALS_MARK):
            return MATERIALS_TAB
        return TAB if screen.get(MARK) else (OUTPUT_TAB if screen.get(OUTPUT_MARK) else "")
    except (AttributeError, ReferenceError):
        return ""


def app_windows() -> list:
    """Every open Set-up window, output window, Settings window and function window."""
    wm = getattr(bpy.context, "window_manager", None)
    return [w for w in wm.windows if tab_of(w)] if wm is not None else []


def _show_tab(window) -> bool:
    """Puts the window's side panel on its tab (Set-up, Make for an output window, Settings); False when the tabs are not
    drawn yet (try again)."""
    ok = True
    tab = tab_of(window) or TAB
    _dress(window)
    if tab in (SETTINGS_TAB, FORM_TAB, MATERIALS_TAB):   # task 0271 / 0282 / 0273: the page is in the toolbar region (no tabs)
        return True
    for area in window.screen.areas:
        if area.type != "VIEW_3D":
            continue
        for region in area.regions:
            if region.type != "UI":
                continue
            try:
                if region.active_panel_category != tab:
                    region.active_panel_category = tab
            except (AttributeError, TypeError, ValueError):
                ok = False
        area.tag_redraw()
    return ok


def restore_tabs() -> None:
    """Puts every Set-up window's side panel (back) on the "Set-up" tab – after a project is loaded, and after the
    window opened. The tab can be set only once the panel has drawn: tried for up to 15 seconds on a timer."""
    if bpy.app.background:
        return
    tries = [0]

    def later():
        tries[0] += 1
        try:
            waiting = [w for w in app_windows() if not _show_tab(w)]
        except ReferenceError:
            return None
        return 0.25 if waiting and tries[0] < 60 else None       # a new window's first drawing can take seconds

    bpy.app.timers.register(later, first_interval=0.1)


def _alive(job) -> bool:
    """The main window and the pieces of this job still exist (no project was opened meanwhile)."""
    if job["gen"] != _STATE["gen"]:
        return False
    wm = bpy.context.window_manager
    win = job["win"]
    if not any(w == win for w in wm.windows):
        return False
    areas = win.screen.areas[:]
    return all(any(a == p for a in areas) for p in job["pieces"])


def _split(job, direction: str) -> bool:
    """Splits the piece the window is made from: its left part (VERTICAL) or its top part (HORIZONTAL), as big as
    wanted or as big as the 3D view allows. False when the view is too small to split at all – the window then
    takes the view's own width or height. The piece has no side panel from here on: nothing in it slides when it is
    closed (task 0821, ``areas.split_off``)."""
    from . import areas
    win, piece = job["win"], job["piece"]
    size, want = (piece.width, job["w"]) if direction == "VERTICAL" else (piece.height, job["h"])
    want = min(want, size - job["keep"])
    if want < job["smallest"]:
        return False
    halves = areas.split_off(win, piece, direction, want)
    if halves is None:                         # Blender refuses (an area shown full screen …)
        return False
    job["pair"] = (*halves, direction, size)
    job["pieces"].append(halves[1] if halves[0] == piece else halves[0])
    if direction == "VERTICAL":
        _narrow(job, halves[1], size - want)
    return True


def _room(job) -> int:
    """The width the user's view needs for its two side panels and a strip of picture between them – never more than it
    had when the window was asked for."""
    return min(job.get("side", 0) + job.get("left", 0) + job["keep"], job.get("full", 1 << 30) - 6)


def _narrow(job, view, room: int) -> None:
    """A window nearly as wide as the main one leaves the user's view a strip of ``KEEP`` px for a moment, and Blender
    squeezes a side panel that does not fit beside the left panel – for good (27 px of 292, tasks 0690 and 0821). So it
    is off, before it is ever drawn there, until the view has its room again (``_room_again``)."""
    if view.type != "VIEW_3D" or room >= _room(job):
        return
    job["narrow"] = True                       # (the left panel too: ``_take`` leaves it off)
    if view.spaces.active.show_region_ui:
        job["side_on"] = True
        set_regions(view, show_region_ui=False)


def _room_again(job, dropped: bool = False) -> None:
    """The pieces are closed: the user's view shows its side panel and the left panel again, once it was drawn at its
    size. Until then no other window splits it (``areas.hold``). ``dropped``: the window did not open – what is left may
    be a piece that was the user's own view, and shows what it showed."""
    if not job.get("narrow") and not dropped:
        return
    from . import areas, ui_left
    place, tries, shown = job["place"], [0], [False]
    areas.hold(job, place)

    def step():
        """Seconds to the next step, or None when done."""
        if not place.there():
            return None
        if not place.shown():                      # shown full screen, another workspace: once it is back
            return areas.AWAY_S
        tries[0] += 1
        view = max((a for a in place.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height, default=None)
        if view is None:
            return None
        if not shown[0]:
            if view.width < _room(job) and tries[0] < 40:                                  # not drawn at its size yet
                return 0.05
            if dropped:
                areas.give_back(job["win"])
            if job.get("side_on"):
                set_regions(view, show_region_ui=True)
            if job.get("restore"):
                set_regions(view, show_region_toolbar=True)
            shown[0], tries[0] = True, 0
            return 0.05
        side = next((r.width for r in view.regions if r.type == "UI"), 0)
        if job.get("side_on") and side <= 1 and tries[0] < 40:
            return 0.05
        if job.get("side_on") and 1 < side < job["side"] - 8 and view.width >= _room(job):
            ui_left.squeezed_side(view, job["side"], job.get("ratio") or 0)    # (Region Overlap on: squeezed all the same)
        return None

    def later():
        try:
            again = step()
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the main view's side panel was not put back:", exc)
            again = None
        if again is None:
            areas.release(job)
        return again

    bpy.app.timers.register(later, first_interval=0.1, persistent=True)      # (a project opened without its layout)


def _settled(job) -> bool:
    """The two halves of the last split have their sizes (they get them at the redraw after the split)."""
    if not job["pair"]:
        return True
    a, b, direction, size = job["pair"]
    got = a.width + b.width if direction == "VERTICAL" else a.height + b.height
    return min(a.width, b.width, a.height, b.height) > 1 and abs(got - size) <= 16


def _take(job) -> None:
    """Of the two halves of the last split, the left / top one is the piece to go on with; both are closed later
    (the piece itself first, then the other half: each time the neighbour with the same edge gets the space)."""
    if not job["pair"]:
        return
    a, b, direction, _size = job["pair"]
    job["pair"] = None
    if direction == "VERTICAL":
        piece = a if a.x < b.x else b
        job["close"] = [piece]
    else:
        piece = a if a.y > b.y else b
        other = b if piece == a else a
        job["close"] = [piece] + ([other] if job["close"] else [])
    job["piece"] = piece
    if direction == "VERTICAL" and job.get("restore") and not job.get("narrow"):
        # task 0260: the main view (the other half) gets its left panel back; it was drawn since the split
        # (``_settled``), so setting it is safe (CLAUDE.md, 0221)
        other = b if piece == a else a
        if other.type == "VIEW_3D":
            set_regions(other, show_region_toolbar=True)
        job["restore"] = False


def _finish(job) -> None:
    """Copies the piece into a window of its own, closes the pieces in the main window, marks the new window."""
    wm = bpy.context.window_manager
    win = job["win"]
    before = wm.windows[:]
    with bpy.context.temp_override(window=win, screen=win.screen, area=job["piece"]):
        bpy.ops.screen.area_dupli("INVOKE_DEFAULT")
    _close(job)                              # (at once, or once it has rested: ``areas.close_all``)
    new = [w for w in wm.windows if w not in before]
    if not new:
        print("Fresing Render: the Set-up window did not open (Blender made no window)")
        return
    new[0].screen[job.get("mark", MARK)] = job.get("value", 1)
    if job.get("mark") == OUTPUT_MARK:
        new[0].screen[STRIP_SETTLE] = 1       # task 0308: ops_make.settle_strip shows the strip, then the settings
    from . import page_fit
    page_fit.new_window(new[0])
    _dress(new[0])
    restore_tabs()
    redraw_all()
    done = job.get("done")
    if done is not None:                     # task 0260: an output window is placed where it was last time
        try:
            done(new[0])
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the window opened, not placed:", exc)
    _first_place_later(new[0], win)          # 0328 row 12: the first time, beside the side panel – not top left


def _first_place_later(new, main, tries: int = 8) -> None:
    """``first_place`` from a timer: the new window, its handle and the main view's sizes (the pieces were just
    closed, the left panel comes back a moment later) are only right after a redraw. Tried again while the window's
    handle is not found yet; never once it was moved or has a kept place (independent review, task 0331)."""
    if not winplace_available():
        return
    left, waits = [tries], [0]

    def later():
        left[0] -= 1
        try:
            wm = bpy.context.window_manager
            if not any(w == new for w in wm.windows) or not any(w == main for w in wm.windows):
                return None
            from . import areas
            if areas.busy():      # task 0821: the main view's panels are not back yet
                left[0], waits[0] = left[0] + 1, waits[0] + 1
                return 0.1 if waits[0] < 50 else None   # (later the user may have put it somewhere himself)
            again = first_place(new, main) is None
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the window opened, not moved to its first place:", exc)
            return None
        return 0.25 if again and left[0] > 0 else None

    bpy.app.timers.register(later, first_interval=0.6)


def winplace_available() -> bool:
    from .. import winplace
    return winplace.available()


def first_place_of(new, main) -> tuple | None:
    """(x, top) in Blender's coordinates where ``new`` should stand the first time it opens (core/window_place.py):
    beside the main window's side panel, the next one offset. None when there is no 3D view to go by."""
    from ..core import window_place
    views = [a for a in main.screen.areas if a.type == "VIEW_3D"]
    if not views:
        return None
    area = max(views, key=lambda a: a.width * a.height)
    regions = {r.type: r for r in area.regions}
    sp = area.spaces.active
    side = regions["UI"].width if "UI" in regions and sp.show_region_ui else 0
    left = regions["TOOLS"].width if "TOOLS" in regions and sp.show_region_toolbar else 0
    view = (main.x + area.x, main.y + area.y, area.width, area.height)
    try:
        form = new.screen.get("fr_form", "")
    except (AttributeError, ReferenceError):
        form = ""
    if form in window_place.CENTRED:                 # task 0340: a question before the action – in the middle
        return window_place.centred(view, (new.width, new.height))
    others = [w for w in bpy.context.window_manager.windows if w != new and w != main and tab_of(w)]
    scale = bpy.context.preferences.system.ui_scale or 1.0
    return window_place.first_place(view, (new.width, new.height), side, left, len(others), scale)


def first_place(new, main):
    """Move a newly opened app window to its first place (Windows: winplace.py) – only when no place is kept for it
    from an earlier time (that one is put back by ``ops_make._placed``). True = moved, False = not to be moved,
    None = its handle or the view is not there yet (try again)."""
    from .. import winplace
    from ..core import window_place
    from . import ops_make
    if not winplace.available():
        return False
    key = ops_make.place_key(new)
    if not key and is_setup_window(new):
        key = f"setup:{new.as_pointer()}"     # (a key of its own: a closed Set-up window's handle is never taken)
    if not key or ops_make.kept_place(key) is not None:
        return False
    at = first_place_of(new, main)
    r = winplace.rect(new, key)
    if at is None or r is None:
        return None
    return winplace.place(new, window_place.moved(r, (new.x, new.y, new.width, new.height), *at), key)


def _close(job) -> None:
    """Closes the pieces, never while a panel in them slides (task 0821: ``areas.py``)."""
    from . import areas
    areas.close_all(job["win"], job["close"], done=lambda: _room_again(job), place=job["place"])
    job["close"] = []


def _run(job):
    """One timer step of opening the window; returns the wait to the next step, or None when done."""
    try:
        if not _alive(job):
            _tidy(job)                     # 0328 row 25: a dropped job left the main window split
            if job["gen"] == _STATE["gen"]:
                _STATE["busy"] = False
            return None
        from . import editors
        if not editors.settled():          # task 0221: an area was just closed or split – sizes are stale
            job["waits"] = job.get("waits", 0) + 1
            if job["waits"] < 100:
                return 0.05
        if not _settled(job):
            job["tries"] += 1
            if job["tries"] < 40:
                return 0.05
            raise RuntimeError("the split-off view did not get its size")
        job["tries"] = 0
        _take(job)
        _STATE["phase"] = 2
        if job["todo"]:
            _split(job, job["todo"].pop(0))
            return SPLIT_WAIT if job["pair"] else 0.0
        _finish(job)
    except Exception as exc:  # noqa: BLE001 - never leave the main window split
        print("Fresing Render: the Set-up window did not open:", exc)
        _tidy(job)
    _STATE["busy"] = False
    return None


def _tidy(job) -> None:
    """Never leave the main window split (0328 row 25): while it has more areas than before the job began, close
    the job's pieces that are still there, the last split first. Nothing when a project was opened meanwhile with its
    own windows, or the window is gone."""
    try:
        from . import areas
        win, place = job["win"], job["place"]
        if not place.there():
            return
        have = place.screen.areas                   # (the view shown full screen meanwhile: once it is back)
        left = [p for p in reversed(job["pieces"]) if any(a == p for a in have)]
        areas.close_all(win, left[:max(0, len(have) - job.get("areas", 0))], done=lambda: _room_again(job, dropped=True),
                        place=place)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the main window was not tidied after a window did not open:", exc)


def window_size(area, size=None, extra: int = 0) -> tuple:
    """(width, height) in px of the piece of ``area`` the window is made from: as wide as the area's side panel
    (the copy's panel then fills the window), ``HEIGHT`` high. ``size`` (px at UI scale 1, task 0271): a window
    whose side panel is made that wide once it is open (the Settings window)."""
    scale = bpy.context.preferences.system.ui_scale or 1.0
    if size is not None:
        return int(size[0] * scale) + EDGE, int(size[1] * scale)
    side = next((r.width for r in area.regions if r.type == "UI"), 0)
    if side < 150 * scale:                          # the side panel is closed: its width cannot be read
        side = int(SIDE * scale)
    return min(side, int(WIDEST * scale)) + EDGE + int(extra * scale), int(HEIGHT * scale)


def open_window(window, area, mark: str = MARK, value=1, done=None, size=None) -> None:
    """Starts opening the Set-up window from a piece of ``area`` (a 3D view of ``window``); it is there about a
    quarter of a second later (timers: see the top of this file). Task 0221: while Blender's right-hand column is
    being closed or opened (``editors.busy``, right after a project opened) the 3D view's size is about to change:
    the split waits for it."""
    from . import editors
    if not editors.busy():
        _open_window(window, area, mark, value, done, size)
        return
    _watch_loads()
    _STATE.update(busy=True, phase=1)
    from .redraw import regions
    regions(area, "HEADER")
    gen, tries = _STATE["gen"], [0]

    def later():
        tries[0] += 1
        if editors.busy() and tries[0] < 100:
            return 0.05
        _STATE["busy"] = False
        try:
            if gen == _STATE["gen"] and any(w == window for w in bpy.context.window_manager.windows):
                views = [a for a in window.screen.areas if a.type == "VIEW_3D"]     # found again: areas changed
                if views:
                    _open_window(window, max(views, key=lambda a: a.width * a.height), mark, value, done, size)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the Set-up window did not open:", exc)
        return None

    bpy.app.timers.register(later, first_interval=0.05)


def _open_window(window, area, mark: str = MARK, value=1, done=None, size=None) -> None:
    if _STATE["busy"]:                  # 0328 row 25: one window at a time – a second open while one is being made
        print("Fresing Render: a window is being opened: the next one waits for a new press")
        return
    from . import areas, ui_left
    scale = bpy.context.preferences.system.ui_scale or 1.0
    w, h = window_size(area, size, STRIP + STRIP_GAP if mark == OUTPUT_MARK and size is None else 0)
    _watch_loads()
    _STATE.update(busy=True, phase=1)
    job = {"win": window, "piece": area, "pieces": [], "pair": None, "close": [], "tries": 0,
           "todo": ["VERTICAL", "HORIZONTAL"], "w": w, "h": h, "keep": int(KEEP * scale),
           "smallest": int(SMALLEST * scale), "gen": _STATE["gen"], "mark": mark, "value": value, "done": done,
           "areas": len(window.screen.areas), "place": areas.Place(window), "full": area.width}
    space = area.spaces.active if area.type == "VIEW_3D" else None
    if space is not None and space.show_region_ui:
        job["side"] = next((r.width for r in area.regions if r.type == "UI"), 0)
        job["ratio"] = ui_left.note_side(area)
    if space is not None and space.show_region_toolbar:
        job["left"] = next((r.width for r in area.regions if r.type == "TOOLS"), 0)
        # task 0260: the toolbar region holds the app's left panel. A split copies it into the piece, and Blender
        # then keeps the side panel squeezed beside it (measured: 27 px of a 297 px piece, also after hiding it
        # later) – so it is off while the view is split and back on the main view after the first split
        set_regions(area, show_region_toolbar=False)
        job["restore"] = True
    try:
        _split(job, job["todo"].pop(0))
        bpy.app.timers.register(lambda: _run(job), first_interval=SPLIT_WAIT if job["pair"] else 0.0, persistent=True)
    except Exception:
        _STATE["busy"] = False
        if len(window.screen.areas) > job["areas"]:         # split already: whole again, its panels back
            _tidy(job)
        elif job.get("restore"):
            set_regions(area, show_region_toolbar=True)
        raise
    if not job["pair"] and job.get("restore"):      # no split was made: nothing to wait for
        set_regions(area, show_region_toolbar=True)
        job["restore"] = False


# ---------------------------------------------------------------------------------------------------------------
# operators
# ---------------------------------------------------------------------------------------------------------------

def _kind_items() -> list:
    return [(k, title, f"The steps of '{title}': " + ", ".join(t for t, _fn in steps),
             ui_setup.KIND_ICONS.get(k, "NONE"), i) for i, (k, (title, steps)) in enumerate(SETUPS.items())]


class FRESING_OT_setup_window(bpy.types.Operator):
    """Opens the Set-up window: a small window of its own that takes you through a set-up one step at a time, with
    the same buttons as the side panel. Drag it where it suits you, also onto a second screen, and click parts
    in the main window as usual"""

    bl_idname = "fresing.setup_window"
    bl_label = "Set-up window"
    bl_options = set()         # (not REGISTER: no "adjust last operation" box in the 3D view for a window button)

    kind: StringProperty(
        name="Set-up", default="", options={"SKIP_SAVE"},
        description="Which set-up the window shows: CNC (a CNC mill) or MECH (a mechanism). Empty: the one the "
                    "project was on")
    step: IntProperty(
        name="Step", default=-1, options={"SKIP_SAVE"},
        description="The step the window opens on, counted from 0 (task 0519: a \"Still to set up\" button). -1: "
                    "where the project was")

    @classmethod
    def description(cls, context, properties):
        entry = SETUPS.get(getattr(properties, "kind", "") or "")
        if entry is None:
            return " ".join(cls.__doc__.split())
        title, steps = entry
        k = getattr(properties, "step", -1)
        if 0 <= k < len(steps):                 # task 0519: a "Still to set up" button
            return (f"Opens the Set-up window on '{title}' at step {k + 1}: {steps[k][0]} – not set up yet. The "
                    "window shows the same buttons as the side panel")
        return (f"Opens the Set-up window on '{title}': " + ", ".join(t for t, _fn in steps) + ", one step at a "
                "time with the same buttons as the side panel. Drag the window where it suits you and click "
                "parts in the main window as usual")

    @classmethod
    def unregister(cls):
        while _on_load in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.remove(_on_load)
        for name in _UNDO_LISTS:
            lst = getattr(bpy.app.handlers, name)
            while _after_undo in lst:
                lst.remove(_after_undo)
        _STATE["busy"] = False
        _KEPT.clear()

    def execute(self, context):
        scene = context.scene
        if self.kind:
            if self.kind not in SETUPS:
                self.report({"ERROR"}, f"No set-up is called '{self.kind}'")
                return {"CANCELLED"}
            set_kind(scene, self.kind)
            if self.step >= 0:
                go(scene, self.step)
        if bpy.app.background:
            self.report({"INFO"}, "The Set-up window opens only in the app's own window, not in a background run")
            return {"CANCELLED"}
        if setup_windows():
            restore_tabs()
            redraw_all()
            self.report({"INFO"}, f"The Set-up window is open: it shows '{SETUPS[ui_setup.current(scene)[0]][0]}'")
            return {"FINISHED"}
        if _STATE["busy"]:
            return {"CANCELLED"}
        win, area, _region = main_view(context)
        if area is None:
            self.report({"WARNING"}, "The Set-up window needs a 3D view in the main window")
            return {"CANCELLED"}
        if win.screen.show_fullscreen:
            self.report({"WARNING"}, "The 3D view fills the whole window: go back to the normal layout first "
                                     "(Ctrl+Space), then open the Set-up window")
            return {"CANCELLED"}
        open_window(win, area)
        return {"FINISHED"}


class FRESING_OT_setup_kind(bpy.types.Operator):
    """Shows the steps of this set-up in the Set-up window, starting at its first step"""

    bl_idname = "fresing.setup_kind"
    bl_label = "Set-up"
    bl_options = {"INTERNAL"}

    kind: EnumProperty(name="Set-up", items=_kind_items(),
                       description="The set-up whose steps the Set-up window shows")

    def execute(self, context):
        set_kind(context.scene, self.kind)
        redraw_all()
        return {"FINISHED"}


class FRESING_OT_setup_go(bpy.types.Operator):
    """Goes to this step of the set-up. What you did in the other steps stays as it is"""

    bl_idname = "fresing.setup_go"
    bl_label = "Go to step"
    bl_options = {"INTERNAL"}

    step: IntProperty(name="Step", default=0, options={"SKIP_SAVE"},
                      description="The step to show, counted from 0. A number outside the set-up's steps goes to "
                                  "its first or last step")
    done: BoolProperty(name="Done", default=False, options={"SKIP_SAVE", "HIDDEN"},
                       description="The Done button of the last step: closes the Set-up window; what is not set up "
                                   "yet shows as \"Still to set up\" in the side panel")

    @classmethod
    def description(cls, context, properties):
        scene = getattr(context, "scene", None)
        if scene is None or not hasattr(scene, "fresing"):
            return " ".join(cls.__doc__.split())
        _kind, k, steps = ui_setup.current(scene)
        if getattr(properties, "done", False):
            return ("Ends this set-up and closes the Set-up window. What you skipped shows as \"Still to set up\" in "
                    "the side panel, each a button back to its step")
        to = max(0, min(int(getattr(properties, "step", 0) or 0), len(steps) - 1))
        name = f"step {to + 1} of {len(steps)}: {steps[to][0]}"
        if to == k:
            return f"This is {name}. The other numbers go to their steps; a tick marks a step that is done"
        word = "on" if to == k + 1 else ("back" if to == k - 1 else "straight")
        return f"Goes {word} to {name}. What you did in the other steps stays as it is"

    def execute(self, context):
        scene = context.scene
        go(scene, self.step)
        redraw_all()
        if self.done:
            kind, _k, _steps = ui_setup.current(scene)
            left = [t for _i, t in ui_setup.still_open(context, kind)]
            if left:                           # task 0519 (C6): Done always closes; the rest stays in the side panel
                self.report({"INFO"}, f"Still to set up in '{SETUPS[kind][0]}': " + ", ".join(left) +
                            ". The side panel lists them, each a button back to its step")
            else:
                self.report({"INFO"}, f"'{SETUPS[kind][0]}': every step is done")
            close_from(context)
        return {"FINISHED"}


class FRESING_OT_setup_in_view(bpy.types.Operator):
    """Starts this button in the main window's 3D view: click there, the Set-up window stays open. Esc cancels"""

    bl_idname = "fresing.setup_in_view"
    bl_label = "Click in the main window"
    bl_options = {"UNDO", "INTERNAL"}

    op: StringProperty(name="Button", default="", options={"SKIP_SAVE"},
                       description="The button to start in the main window's 3D view (one that waits for a click "
                                   "on the model)")

    @classmethod
    def description(cls, context, properties):
        name = getattr(properties, "op", "") or ""
        text = ""
        if name in PICKERS:
            group, _, op = name.partition(".")
            try:
                text = getattr(getattr(bpy.ops, group), op).get_rna_type().description
            except Exception:  # noqa: BLE001
                text = ""
        text = " ".join(text.split()).rstrip(".")
        return (text + ". Click in the main window: the Set-up window stays open") if text \
            else " ".join(cls.__doc__.split())

    def execute(self, context):
        if self.op not in PICKERS:
            self.report({"ERROR"}, f"'{self.op}' is not a button that picks in the 3D view")
            return {"CANCELLED"}
        win, area, region = main_view(context)
        if bpy.app.background or area is None or region is None:
            self.report({"WARNING"}, "This needs a 3D view in the main window")
            return {"CANCELLED"}
        group, _, op = self.op.partition(".")
        with context.temp_override(window=win, screen=win.screen, area=area, region=region):
            res = getattr(getattr(bpy.ops, group), op)("INVOKE_DEFAULT")
        if "CANCELLED" in res:
            return {"CANCELLED"}
        redraw_all()
        return {"FINISHED"}


class FRESING_OT_setup_close(bpy.types.Operator):
    """Closes the Set-up window. The step you were on is kept in the project: the window opens there again"""

    bl_idname = "fresing.setup_close"
    bl_label = "Close the Set-up window"
    bl_options = set()         # (not REGISTER: no "adjust last operation" box in the 3D view for a window button)

    @classmethod
    def poll(cls, context):
        return bool(setup_windows())

    def execute(self, context):
        close_from(context)
        return {"FINISHED"}


def close_from(context) -> None:
    """Close the Set-up windows from a button: pressed in the Set-up window itself, Blender still needs this window
    until the button is done – a timer closes it a moment later."""
    if is_setup_window(getattr(context, "window", None)):
        bpy.app.timers.register(close_windows, first_interval=0.01)
    else:
        close_windows()


def close_windows() -> None:
    """Closes every Set-up window (the main window stays as it is)."""
    for win in setup_windows():
        with bpy.context.temp_override(window=win, screen=win.screen, area=win.screen.areas[0]):
            bpy.ops.wm.window_close()
    redraw_all()


CLASSES = (FRESING_OT_setup_window, FRESING_OT_setup_kind, FRESING_OT_setup_go, FRESING_OT_setup_in_view,
           FRESING_OT_setup_close)
