"""The side panel's own headers, what is open, the section tabs, and who shows (task 0062).

Blender keeps a panel's open / closed state per panel name and gives an add-on no way to set it. The owner wants
sections 1–8 folded at every start, a section tab that opens its section, and (later) lessons that open the fold they
point into. So every panel of the Fresing tab is registered **without Blender's header** (``HIDE_HEADER``) and draws
its own title row, and the open set is the app's:

* ``install(classes)`` runs once before the classes are registered (``fresing_render._classes``). For each panel of
  the Fresing tab it keeps the class's own ``draw`` and puts one around it that draws the title row first (fold arrow,
  the class's ``draw_header`` icon, the title; the class's ``draw_header_preset`` state on the right) and the body
  only when the panel is open. A panel file needs no change for it. It also puts a ``poll`` on the class: a panel
  shows when its section's tab is chosen (or All), its parents are open and the project's workspace shows it.
  For each ``fresing.*`` operator it puts a ``poll`` that refuses it while the Client view's lock is on
  (``lock.ALLOWED`` is what still works).
* The open set (``is_open`` / ``set_open`` / ``open_to`` / ``fold_sections``) lives in this module, not in the
  project: it is no undo step and no change of the file. Sections start folded at every start and every load;
  sub-panels start as their class says (open unless ``DEFAULT_CLOSED``). With Preferences > "Keep sections as I left
  them" the set is written into the project when it is saved and read back when it opens.
* Click on a title = open / fold. **Ctrl+click = only this one stays open** (its neighbours on the same level fold).
* ``FRESING_UI_OPEN_FOLDS`` (screenshots of everything): every panel counts as open.

A panel drawn as a popover (the Make list) or called directly with a stand-in ``self`` (tests) draws its body
without a title row.
"""

from __future__ import annotations

import os

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import places
from . import panel_cache

CATEGORY = "Fresing"
SECTIONS = list(places.SECTIONS)             # the section classes, in order (8 since task 0201)
_ALL_OPEN = bool(os.environ.get("FRESING_UI_OPEN_FOLDS"))

PARENT: dict = {}            # panel class name -> its parent's ("" for a top panel), read from the classes
TITLE: dict = {}             # panel class name -> bl_label
DEFAULT_OPEN: set = set()    # what is open when nothing was changed: sub-panels without DEFAULT_CLOSED, top notices
OPEN: set = set()            # what is open now
_TAB = {"v": "ALL"}          # the section tab: "ALL" or "1" … "8" (a copy of the window manager's, read at every poll)
_PLAIN = set()               # panels that keep their own (header-less) drawing: the workspace row, the tabs
LEFT: set = set()            # task 0260: the panels of the left panel (the 3D view's toolbar region, ``ui_left.py``)
ORDER: dict = {}             # task 0448: side-panel class name -> its place in the registration order
_DRAWN: dict = {}            # task 0448: region -> {panel class name: its Blender panel} drawn in the current draw
_HANDLE = [None]
_BLINK = {"name": "", "region": 0}  # task 0448: a panel left out for one draw, so Blender lays the panel out again
ORDERED = [0]                # task 0448: how often Blender's order was put right (tests, the PC check)
QUICK = "FRESING_PT_left_quick"     # … the one that shows also in the folded strip
SIDE_MARKS = ("fr_setup", "fr_output", "fr_settings", "fr_form",    # Set-up, output windows (task 0260),
              "fr_first_setup",                                 # + the first-start set-up (task 0276)
              "fr_materials",                                   # + the Materials window (task 0273)
              "fr_gear",                                        # + the Lifting gear window (task 0546)
              "fr_maker",                                       # + the Surroundings maker (task 0619)
              "fr_own_gear",                                    # + Make lifting gear (task 0606)
              "fr_multi")                                       # + the Multi-crane lift window (task 0611)
#                                                    Settings (task 0271), function windows (task 0282)


def side_window(win) -> bool:
    """A window of the app's own (the Set-up window, an output window of Make): no left panel, no steps, never
    tidied like the main window."""
    try:
        screen = win.screen if win is not None else None
        return bool(screen is not None and any(screen.get(m) for m in SIDE_MARKS))
    except (AttributeError, ReferenceError):
        return False


def is_left(cls) -> bool:
    return (getattr(cls, "bl_space_type", "") == "VIEW_3D" and getattr(cls, "bl_region_type", "") == "TOOLS"
            and bool(getattr(cls, "_fr_left", False)))


# ---------------------------------------------------------------------------
# the open set
# ---------------------------------------------------------------------------

def section_of(name: str) -> str:
    """The section a panel belongs to ("" for the panels above 1 Import)."""
    seen = set()
    while PARENT.get(name) and name not in seen:
        seen.add(name)
        name = PARENT[name]
    return name if name in places.SECTIONS else ""


def tab() -> str:
    return _TAB["v"]


def tab_section() -> str:
    """The section the chosen tab shows ("" for All)."""
    v = _TAB["v"]
    return SECTIONS[int(v) - 1] if v.isdigit() and 1 <= int(v) <= len(SECTIONS) else ""


def is_open(name: str) -> bool:
    if not _LEFT_DONE and name in LEFT:                # the first look after the app started: the user's folds
        apply_left()
    return _ALL_OPEN or name in OPEN or (name in places.SECTIONS and name == tab_section())


def set_open(name: str, on: bool = True) -> None:
    """Open or fold a panel. Task 0481a: with Settings > Side panel "One function open at a time" (on), opening a
    function folds the other functions of its step (Ctrl+click and ``show_only`` keep their own rules)."""
    (OPEN.add if on else OPEN.discard)(name)
    if on and _one_open():
        from ..core import side_look
        for other in side_look.one_open(name, PARENT, level_of(name)):
            OPEN.discard(other)


def _one_open() -> bool:
    try:
        from . import side_look
        return side_look.one_open()
    except Exception:  # noqa: BLE001 - no settings (Blender as a module): on
        return True


# task 0278: the sections of the left panel keep the fold the user gave them – per user, in a small file in Blender's
# settings folder (``ui_left.STORE``: Blender does not keep an extension's own preferences over a restart while the app
# template is on), so a restart, another project and an update keep it. Only the user's own click
# (``FRESING_OT_panel_toggle``) is remembered; a lesson, a test or a picture that opens a panel is not.

def left_saved() -> dict:
    """The folds the user gave the left panel's sections: {panel name: open}."""
    from . import ui_left
    return ui_left.store().get("open", {})


def remember_left(name: str, on: bool) -> None:
    if name not in LEFT:
        return
    from . import ui_left
    opened = dict(left_saved())
    opened[name] = bool(on)
    ui_left.store_set(open=opened)


_LEFT_DONE: list = []          # not empty once the user's folds were put back since the app started


def apply_left() -> None:
    """Put the left panel's sections as the user left them (after the open set was reset)."""
    from . import ui_left
    if not ui_left._usable():                # a background Blender (queue, PC check): nothing of the user's
        return
    if not _LEFT_DONE:
        _LEFT_DONE.append(True)
    for name, on in left_saved().items():
        if name in LEFT:
            (OPEN.add if on else OPEN.discard)(name)


def open_to(name: str) -> None:
    """Open a panel and every panel above it (a lesson points into it; a test wants to see it)."""
    seen = set()
    while name and name not in seen:
        seen.add(name)
        set_open(name, True)                           # task 0481a: one function open at a time here too
        name = PARENT.get(name, "")
    redraw()


def open_all() -> None:
    OPEN.update(PARENT)
    redraw()


def fold_sections() -> None:
    """The calm start: sections 1–8 folded, sub-panels as their class says."""
    OPEN.clear()
    OPEN.update(DEFAULT_OPEN)
    apply_left()
    redraw()


def only(name: str) -> None:
    """Ctrl+click: this panel open, its neighbours on the same level folded."""
    parent = PARENT.get(name, "")
    for other, p in PARENT.items():
        if p == parent and other != name and (parent or other in places.SECTIONS):
            OPEN.discard(other)
    OPEN.add(name)


_ONLY: set = set()           # tests and pictures: when not empty, only these panels (and what is above them) show


def show_only(names=(), opened: bool = True) -> None:
    """For real-app tests and pictures: show only these panels of the Fresing tab (with the panels above them, so
    they can show at all), opened. ``show_only()`` without names shows everything again. The top of the tab
    (Workspace, tabs, Make …) is hidden too unless named."""
    _ONLY.clear()
    for name in names:
        n, seen = name, set()
        while n and n not in seen:
            seen.add(n)
            _ONLY.add(n)
            if opened or n != name:
                OPEN.add(n)
            n = PARENT.get(n, "")
    redraw()


NOTHING = "-"                # the saved open set of a project with everything folded ("" = nothing was saved)


FOLD = "fold:"               # task 0481a: an app fold's state in the saved text ("fold:<id>=1" open, "=0" closed)


def saved_text() -> str:
    from . import ui
    folds = [f"{FOLD}{k}={int(v)}" for k, v in sorted(ui.FOLDS.items())]
    return ",".join(sorted(OPEN) + folds) or NOTHING


def restore(text: str) -> None:
    from . import ui
    OPEN.clear()
    ui.FOLDS.clear()
    for n in (text or "").split(","):
        if n in PARENT:
            OPEN.add(n)
        elif n.startswith(FOLD) and "=" in n:
            key, _, v = n[len(FOLD):].rpartition("=")
            if key:
                ui.FOLDS[key] = v == "1"


def tab_check(scene) -> None:
    """Back to All when the chosen tab's section no longer shows (the workspace hides it)."""
    sec = tab_section()
    if not sec or scene is None:
        return
    from . import workspaces
    if workspaces.panel_hidden(scene, sec):
        _TAB["v"] = "ALL"
        wm = getattr(bpy.context, "window_manager", None)
        if wm is not None and hasattr(wm, "fresing_tab") and wm.fresing_tab != "ALL":
            wm.fresing_tab = "ALL"


def redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    if wm is None:
        return
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _keep() -> bool:
    try:
        from . import prefs
        p = prefs.get()
        return bool(p is not None and p.keep_sections)
    except Exception:  # noqa: BLE001
        return False


def on_load(scene) -> None:
    """A project is open: sections folded – or, with the preference, as they were when it was saved."""
    s = getattr(scene, "fresing", None)
    if _keep() and s is not None and s.panels_open:
        restore(s.panels_open)
    else:
        OPEN.clear()
        OPEN.update(DEFAULT_OPEN)
        from . import ui
        ui.FOLDS.clear()                               # task 0481a: the app's own folds start as their code says
    apply_left()
    _TAB["v"] = "ALL"
    wm = getattr(bpy.context, "window_manager", None)
    if wm is not None and hasattr(wm, "fresing_tab") and wm.fresing_tab != "ALL":
        wm.fresing_tab = "ALL"


def on_save(scene) -> None:
    s = getattr(scene, "fresing", None)
    if s is None:
        return
    text = saved_text() if _keep() else ""
    if s.panels_open != text:
        s.panels_open = text


# ---------------------------------------------------------------------------
# who shows
# ---------------------------------------------------------------------------

def visible(name: str, context, folds: bool | None = None) -> bool:
    """Does this panel show now? The project's workspace must show it; and in the app's window (``folds``) its
    section's tab must be chosen (or All) and the panels above it open. Without a window (a script, a test, the
    render queue's background app) nothing is folded: there the answer is only whether the project shows it."""
    if _ONLY and name not in _ONLY:
        return False
    if folds is None:
        folds = not bpy.app.background
    if folds:
        win = getattr(context, "window", None)
        if side_window(win):                  # the Set-up window and the output windows show their own tab only
            return False
        if name in LEFT and name != QUICK:    # task 0260: the left panel folded to its strip
            from . import ui_left
            if ui_left.strip(context):
                return False
        sec = section_of(name)
        if sec:
            t = tab_section()
            if t and t != sec:
                return False
        p = PARENT.get(name, "")
        while p:
            if not is_open(p):
                return False
            p = PARENT.get(p, "")
    scene = getattr(context, "scene", None)
    if scene is not None:
        from . import workspaces
        if workspaces.panel_hidden(scene, name):
            return False
    return True


# ---------------------------------------------------------------------------
# the title row
# ---------------------------------------------------------------------------

class _Stand:
    """Stands in for a panel's ``self`` while its ``draw_header`` / ``draw_header_preset`` draw into a part of
    the app's title row: the same object, another ``layout``."""

    def __init__(self, real, layout):
        object.__setattr__(self, "_real", real)
        object.__setattr__(self, "layout", layout)

    def __getattr__(self, item):
        return getattr(object.__getattribute__(self, "_real"), item)


class _Toggling:
    """A layout whose plain labels (an icon, a short state) are the title row's own toggle buttons (task 0335): a
    click on them opens / folds the panel, as on Blender's own panels. Everything else passes through."""

    def __init__(self, layout, name, fixed):
        object.__setattr__(self, "_l", layout)
        object.__setattr__(self, "_name", name)
        object.__setattr__(self, "_fixed", fixed)

    def label(self, *args, **kw):
        lay = object.__getattribute__(self, "_l")
        if object.__getattribute__(self, "_fixed") or args or "icon_value" in kw or kw.get("translate") is False:
            return lay.label(*args, **kw)
        op = lay.operator("fresing.panel_toggle", text=kw.get("text", ""), icon=kw.get("icon", "NONE"), emboss=False)
        op.name = object.__getattribute__(self, "_name")
        return None

    def row(self, *args, **kw):
        sub = object.__getattribute__(self, "_l").row(*args, **kw)
        return _Toggling(sub, object.__getattribute__(self, "_name"), object.__getattribute__(self, "_fixed"))

    def __getattr__(self, item):
        return getattr(object.__getattribute__(self, "_l"), item)

    def __setattr__(self, item, value):
        setattr(object.__getattribute__(self, "_l"), item, value)


def level_of(name: str) -> int:
    n, seen = 0, set()
    while PARENT.get(name) and name not in seen:
        seen.add(name)
        name = PARENT[name]
        n += 1
    return n


def role(name: str) -> str:
    """Task 0481a: step (a section 1–8) · fn (a function of a step) · sub (a function's sub-function) · left (a part of
    the left panel) · other (the rest: notices above the steps …)."""
    if name in LEFT:
        return "left"
    if not section_of(name):
        return "other"
    lvl = level_of(name)
    return "step" if lvl == 0 else "fn" if lvl == 1 else "sub"


def has_kids(name: str) -> bool:
    return any(p == name for p in PARENT.values())


def _title_px(text: str, context) -> float:
    try:
        import blf
        s = context.preferences.system.ui_scale or 1.0
        blf.size(0, 11 * s)
        return blf.dimensions(0, text)[0]
    except Exception:  # noqa: BLE001
        return 7.0 * len(text)


def draw_title(self, context, cls) -> bool:
    """The title row of a panel; True when its body is to be drawn.

    Task 0481a (the owner's picks of study 0481): the arrow in the app colour, the title at the left after the arrow and
    the icon, the rest of the row one button (a filler). On the right side panel a step's row and a function's row
    carry a marker on their arrow's left edge (``side_look``): the overlay makes the step's bar lighter with a line on
    its left and a closed function's row darker, indented; without the overlay (fallback) a step is drawn in a box."""
    from . import side_look
    name = cls.__name__
    layout = self.layout
    r = role(name)
    section = name in places.SECTIONS
    fixed = section and name == tab_section()          # the tab's own section cannot be folded
    opened = is_open(name)
    marks = r in ("step", "fn", "sub") and side_look.marks_here(context)
    kind = ""
    if marks:
        kind = {"step": "step", "fn": "fnk" if has_kids(name) else "fn"}.get(r, "fold" if opened else "foldc")
        side_look.expect(context)
    boxed = r == "other" or (r == "step" and not marks)
    holder = layout.box() if boxed else layout
    row = holder.row(align=True)
    if r in ("step", "left") or (r == "other" and level_of(name) == 0):
        row.scale_y = 1.15
    left = row.row(align=True)
    left.alignment = "LEFT"
    if r == "fn":
        left.separator(factor=1.0)                     # the indent of a function row (~10 px)
    elif r == "sub":
        left.separator(factor=2.6)
    elif r == "other":
        for _ in range(max(0, level_of(name) - 1)):
            left.separator(factor=1.6)
    if fixed:                                          # the tab's own section cannot fold: no arrow, its marker stays
        if kind:                                       # (a button: a label's icon is drawn dimmed – study 0244)
            op = left.operator("fresing.panel_toggle", text="", emboss=False,
                               **side_look.arrow_kw(True, kind, chevron=False))
            op.name = ""
        else:
            left.label(text="", icon="BLANK1")
    else:
        op = left.operator("fresing.panel_toggle", text="", emboss=False, **side_look.arrow_kw(opened, kind))
        op.name = name
    if kind:                                           # task 0481a: a lesson's header marker goes after the title (below)
        from . import highlight
        highlight._HOOKED.add(name)
    head = getattr(cls, "draw_header", None)
    if head is not None:
        head(_Stand(self, _Toggling(left, name, fixed)), context)
    from . import ui
    hook = ui.HOOKS.get("header")
    if hook is not None:
        hook(left, name)
    title = TITLE.get(name, getattr(cls, "bl_label", name))
    mid = row.row(align=True)                          # the title at the left; the rest of the row opens / folds too
    mid.alignment = "LEFT"
    if fixed:
        mid.label(text=title)
    else:
        op = mid.operator("fresing.panel_toggle", text=title, emboss=False)
        op.name = name
    if kind:                                           # in the filler's room: nothing on the row moves when a lesson starts
        highlight.mark_header(mid, name)
    if not fixed:
        fill = row.row(align=True)                     # takes what is left; asks for little, so a long title and its
        fill.scale_x = 0.3                             # state are not squeezed ("5 Scene & Render  Solid colour")
        op = fill.operator("fresing.panel_toggle", text=" ", emboss=False)
        op.name = name
    preset = getattr(cls, "draw_header_preset", None)
    if preset is not None and (not boxed or r != "step" or _state_fits(context, title)):
        right = row.row(align=True)
        right.alignment = "RIGHT"
        preset(_Stand(self, _Toggling(right, name, fixed)), context)
        if fixed:
            right.label(text="", icon="BLANK1")        # the usual right margin (the arrow's place on other rows)
    return opened


def _state_fits(context, title: str) -> bool:
    """A step in a box (the fallback): its state only where it leaves the title whole ("5 Scene & Render" at the
    default width – a cut title "Scene & Rend…" was the study's finding)."""
    from ..core import side_look as L
    region = getattr(context, "region", None)
    if region is None:
        return True
    s = context.preferences.system.ui_scale or 1.0
    return L.title_room(region.width, s, _title_px(title, context), True) >= 70 * s


def _frames(name: str) -> bool:
    """An open function of a step is drawn in a frame (task 0481a: its title and body in one box)."""
    return role(name) == "fn" and is_open(name)


def _plain_draw(body):
    """Panels with their own heading (including the section tabs) share the same count."""
    def draw(self, context):
        with panel_cache.drawing(context):
            return body(self, context)
    draw.__doc__ = body.__doc__
    draw._fr_body = body
    return draw


def _make_draw(cls, body):
    def _draw(self, context):
        if getattr(self, "is_popover", True):          # no such attribute: a stand-in, not Blender's panel
            return body(self, context)                 # a test's stand-in, or a popover: the body only
        try:
            self.layout.context_string_set("fr_panel", cls.__name__)    # task 0181: a click knows its panel
        except Exception:  # noqa: BLE001
            pass
        if not C_PANEL["tried"]:                       # task 0367: Blender's C panels of the side panel
            _note_panel(self, cls)
        if cls.__name__ in ORDER:                      # task 0448: Blender's order of a panel shown late
            try:
                _DRAWN.setdefault(context.region.as_pointer(), {})[cls.__name__] = self.as_pointer()
            except (AttributeError, ReferenceError):
                pass
        me = self
        if _frames(cls.__name__):                      # task 0481a: the open function in its frame
            me = _Stand(self, self.layout.box())
        if draw_title(me, context, cls):
            scene = getattr(context, "scene", None)
            if scene is not None:
                from . import workspaces
                if workspaces.panel_title_only(scene, cls.__name__):
                    return None            # shown for the sub-panels under it; its own functions are hidden
            from . import side_look
            start = side_look.start_panel()
            try:
                return body(me, context)
            finally:
                side_look.close_folds(start)           # each open fold's end marker, after the body
        return None
    draw = _plain_draw(_draw)
    draw.__doc__ = body.__doc__
    draw._fr_body = body
    return draw


def _make_poll(cls, own):
    name = cls.__name__

    def poll(c, context):
        with panel_cache.drawing(context):
            return _poll(c, context)

    def _poll(c, context):
        if not visible(name, context):
            return False
        if _BLINK["name"] == name:                       # task 0448: left out for one draw of that region
            try:
                if context.region.as_pointer() == _BLINK["region"]:
                    return False
            except (AttributeError, ReferenceError):
                pass
        return own(context) if own is not None else True
    return classmethod(poll)


def _make_op_poll(cls, own):
    from . import lock
    on = lock.ON

    def poll(c, context):
        if on[0] and lock.scene_locked(context):
            c.poll_message_set(lock.MESSAGE)
            return False
        return own(context) if own is not None else True
    return classmethod(poll)


P_NAME, P_OFSY, P_SORT = 32, 108, 140   # Blender 5.2's Panel (DNA_screen_types.h): panelname[64], ofsy, sortorder
SHOWN: list = []             # task 0448: the top sections of the last side-panel draw, top to bottom (tests)


def fix_order(drawn: dict) -> bool:
    """Task 0448 (0455 row 22): Blender places a panel drawn for the first time in a region BELOW every panel it has
    there already – a section the workspace hid at first (Sales hides 1 and 2) came under 8 once Full access showed
    it, and Blender keeps that place. ``drawn`` = {class name: Blender's panel} of ONE draw of one region (all alive
    now): where siblings (same parent) stand out of the app's order, their sort numbers are handed out again in the
    app's order (the same numbers, so other tabs' panels keep their places). Each panel is checked by its name first;
    only on Blender 5.2. True when something changed."""
    if bpy.app.version[:2] != (5, 2) or len(drawn) < 2:
        return False
    import ctypes
    groups: dict = {}
    for name, addr in drawn.items():
        if not addr or addr % 8 or name not in ORDER:
            continue
        if ctypes.string_at(addr + P_NAME, 64).split(b"\0")[0] != name.encode():
            return False                                  # not the layout this reads: leave Blender's order alone
        groups.setdefault(PARENT.get(name, ""), []).append((ORDER[name], addr))
    changed = False
    for rows in groups.values():
        if len(rows) < 2:
            continue
        rows.sort()
        slots = [ctypes.c_int.from_address(addr + P_SORT) for _i, addr in rows]
        now = [v.value for v in slots]
        if all(a < b for a, b in zip(now, now[1:])):
            continue
        for slot, value in zip(slots, sorted(now)):
            slot.value = value
        changed = True
    if changed:
        ORDERED[0] += 1
    return changed


def shown_order(drawn: dict) -> list:
    """The top-level sections of one draw as Blender placed them, top to bottom ([] when not readable)."""
    if bpy.app.version[:2] != (5, 2):
        return []
    import ctypes
    rows = []
    for name, addr in drawn.items():
        if name not in ORDER or PARENT.get(name, "") or not addr or addr % 8:
            continue
        if ctypes.string_at(addr + P_NAME, 64).split(b"\0")[0] != name.encode():
            return []
        rows.append((-ctypes.c_int.from_address(addr + P_OFSY).value, name))
    return [n for _y, n in sorted(rows)]


def _last_top(drawn: dict) -> str:
    """The top-level panel drawn last in the app's order (the one left out for a draw: the least seen)."""
    top = [n for n in drawn if n in ORDER and not PARENT.get(n, "") and n not in _PLAIN]
    return max(top, key=ORDER.get) if top else ""


def _after_draw():
    """After every draw of a 3D view's side panel: put the sections' order right (``fix_order``) – its panels were
    laid out in this same draw, so all of them are alive."""
    region = getattr(bpy.context, "region", None)
    if region is None:
        return
    try:
        drawn = _DRAWN.pop(region.as_pointer(), None)
    except ReferenceError:
        return
    key = region.as_pointer()
    if _BLINK["name"] and _BLINK["region"] == key:
        if _BLINK["name"] not in (drawn or {}):          # it was left out: show it again – Blender lays out once more
            _BLINK.update(name="", region=0)
            region.tag_redraw()
        return
    if not drawn:
        return
    try:
        top = shown_order(drawn)
        if top:
            SHOWN[:] = top
        if fix_order(drawn):
            # Blender lays its panels out again only when one comes or goes: one panel is left out for one draw
            _BLINK.update(name=_last_top(drawn), region=key)
            region.tag_redraw()
    except Exception as exc:  # noqa: BLE001 - never break drawing
        print("Fresing Render: the side panel's order not put right:", exc)


def body_of(cls):
    """The panel's own ``draw`` (its body, without the title row): the Make list draws it in a popover."""
    return getattr(cls.draw, "_fr_body", cls.draw)


# ---------------------------------------------------------------------------
# task 0367: Blender's "Transform" panel (tab Item) is C code – hidden outside Full access by its poll
# ---------------------------------------------------------------------------
#
# Blender's side-panel tabs are hidden by registering their Python panel classes again with a ``poll``
# (``ops_settings.quiet_panels``, task 0332). The tab Item's "Transform" panel is no Python class: registering a Python
# panel of that name REPLACES it for good (measured), and with it shown the Item tab stays beside Fresing whenever a part
# is selected. Blender keeps every panel of the 3D view's side panel in one list of panel types (C ``PanelType``:
# next, prev, idname at 16, label at 80, category at 284, flag at 688, poll at 696, draw at 720 in Blender 5.2.3 –
# read on its Linux build; the struct is plain C++ without platform types, the same on Windows x64). While the window is
# quiet the Transform panel's ``poll`` is the one of Blender's own Vertex Weights panel (``VIEW3D_PT_vgroup``, same tab,
# same signature: true only in Edit / Weight Paint with weights, false in Object Mode) – so the tab Item is gone in
# Object Mode, Blender's other modes (only reached in Full access) keep it – and Full access writes Blender's own back.
# Nothing is written unless every field read matches: the list is reached from a Fresing panel being drawn (its
# ``Panel`` holds its type at 16), whose idname, category "Fresing", HIDE_HEADER flag, poll and draw must all be
# right, and both C panels must be found by idname, label and category. Another Blender version: nothing is touched.

C_PANEL = {"tried": False, "transform": 0, "own": 0, "other": 0, "hidden": False, "want": None}
C_OFF = {"next": 0, "prev": 8, "idname": 16, "label": 80, "category": 284, "flag": 688, "poll": 696, "draw": 720,
         "panel_type": 16}
C_HIDDEN = ("VIEW3D_PT_transform",)          # what this hides (tests, the PC check)
_NO_HEADER = 2                               # PANEL_TYPE_NO_HEADER


def _ptr(addr: int) -> int:
    import ctypes
    return ctypes.c_void_p.from_address(addr).value or 0


def _text(addr: int) -> bytes:
    import ctypes
    return ctypes.string_at(addr, 64).split(b"\0")[0]


def _note_panel(panel, cls) -> None:
    """At the first draw of a Fresing side-panel panel: find Blender's Transform panel type (see above)."""
    if getattr(cls, "bl_region_type", "") != "UI":
        return                               # the left panel's types are another list
    C_PANEL["tried"] = True
    try:
        found = _find_c_panels(panel.as_pointer(), cls)
    except Exception as exc:  # noqa: BLE001 - Blender's Item tab then stays
        print("Fresing Render: Blender's Transform panel not found:", exc)
        return
    if found is None:
        print("Fresing Render: Blender's Transform panel not found for certain; its tab Item stays")
        return
    C_PANEL["transform"], C_PANEL["own"], C_PANEL["other"] = found
    if C_PANEL["want"] is not None:
        hide_c_panels(C_PANEL["want"])


def _find_c_panels(panel_addr: int, cls):
    """(Transform's type, its own poll, Vertex Weights' poll) or None when anything read does not match."""
    if bpy.app.version[:2] != (5, 2) or not panel_addr or getattr(cls, "bl_region_type", "") != "UI":
        return None
    o = C_OFF
    pt = _ptr(panel_addr + o["panel_type"])
    if not pt or pt % 8:
        return None
    import ctypes
    idname = (getattr(cls, "bl_idname", "") or cls.__name__).encode()
    if (_text(pt + o["idname"]) != idname or _text(pt + o["category"]) != CATEGORY.encode()
            or not ctypes.c_int.from_address(pt + o["flag"]).value & _NO_HEADER
            or not _ptr(pt + o["poll"]) or not _ptr(pt + o["draw"])):
        return None
    head, steps = pt, 0
    while _ptr(head + o["prev"]) and steps < 5000:
        head, steps = _ptr(head + o["prev"]), steps + 1
    types, p, steps = {}, head, 0
    while p and steps < 5000:
        name = _text(p + o["idname"])
        if name in (b"VIEW3D_PT_transform", b"VIEW3D_PT_vgroup"):
            types[name] = p
        p, steps = _ptr(p + o["next"]), steps + 1
    t, v = types.get(b"VIEW3D_PT_transform"), types.get(b"VIEW3D_PT_vgroup")
    if not t or not v:
        return None
    if (_text(t + o["label"]) != b"Transform" or _text(t + o["category"]) != b"Item"
            or _text(v + o["label"]) != b"Vertex Weights" or _text(v + o["category"]) != b"Item"):
        return None
    own, other = _ptr(t + o["poll"]), _ptr(v + o["poll"])
    if not own or not other or not _ptr(t + o["draw"]) or own == other:
        return None
    return t, own, other


def hide_c_panels(hide: bool) -> bool:
    """Blender's Transform panel (tab Item) hidden (quiet window) or Blender's own again. True when it is as asked;
    False while its type is not found yet (the next Fresing panel draw tries) or cannot be found."""
    import ctypes
    hide = bool(hide)
    C_PANEL["want"] = hide
    t = C_PANEL["transform"]
    if not t:
        return False
    slot = ctypes.c_void_p.from_address(t + C_OFF["poll"])
    now = slot.value or 0
    if now not in (C_PANEL["own"], C_PANEL["other"]):      # someone else changed it: leave it alone
        return False
    slot.value = C_PANEL["other"] if hide else C_PANEL["own"]
    C_PANEL["hidden"] = hide
    return True


def c_panels_hidden() -> bool:
    """Is Blender's Transform panel hidden now? (tests, the PC check)"""
    return bool(C_PANEL["hidden"])


def install(classes) -> None:
    """Run once over the classes before they are registered (safe to run again)."""
    from . import lock
    panels = [c for c in classes if isinstance(c, type) and issubclass(c, bpy.types.Panel)]
    for cls in panels:
        left = is_left(cls)
        if not left and (getattr(cls, "bl_space_type", "") != "VIEW_3D" or getattr(cls, "bl_region_type", "") != "UI"
                         or getattr(cls, "bl_category", "") != CATEGORY):
            continue
        name = cls.__name__
        if not left and name not in ORDER:
            ORDER[name] = len(ORDER)
        if left:
            LEFT.add(name)
        PARENT[name] = getattr(cls, "bl_parent_id", "") or ""
        TITLE[name] = getattr(cls, "bl_label", name)
        if cls.__dict__.get("_fr_installed"):
            continue
        cls._fr_installed = True
        opts = set(getattr(cls, "bl_options", ()) or ())
        plain = "HIDE_HEADER" in opts                  # draws its own top (the workspace row, the tabs)
        if plain:
            _PLAIN.add(name)
        elif "DEFAULT_CLOSED" not in opts and name not in places.SECTIONS:
            DEFAULT_OPEN.add(name)
        cls.bl_options = (opts - {"DEFAULT_CLOSED"}) | {"HIDE_HEADER"}
        own = getattr(cls, "poll", None)
        cls.poll = _make_poll(cls, own)
        cls.draw = _plain_draw(cls.draw) if plain else _make_draw(cls, cls.draw)
    lock.collect()                                     # task 0585c: the Client view's set, from the classes
    for cls in classes:
        if not (isinstance(cls, type) and issubclass(cls, bpy.types.Operator)):
            continue
        idname = getattr(cls, "bl_idname", "")
        if not idname.startswith("fresing.") or lock.allowed(idname) or cls.__dict__.get("_fr_installed"):
            continue
        cls._fr_installed = True
        cls.poll = _make_op_poll(cls, getattr(cls, "poll", None))
    from . import pattern
    for cls in classes:                                # task 0798: light copies kept right after what changes a model
        if isinstance(cls, type) and issubclass(cls, bpy.types.Operator):
            pattern.wrap(cls)
    from . import usage
    for cls in classes:                                # task 0181: every fresing.* button counts its clicks
        if isinstance(cls, type) and issubclass(cls, bpy.types.Operator):
            usage.wrap(cls)
    from . import review_try
    for cls in classes:                                # task 0777: a button that changes the project waits while a
        review_try.guard(cls)                          # try is open (around the counting: a refusal is not a click)
    if not OPEN:
        OPEN.update(DEFAULT_OPEN)
        apply_left()


# ---------------------------------------------------------------------------
# the operator behind every title, the tabs
# ---------------------------------------------------------------------------

class FRESING_OT_panel_toggle(bpy.types.Operator):
    """Opens or folds this part of the side panel. Ctrl+click: only this one stays open, the others on its
    level fold – the quick way to a calm panel"""

    bl_idname = "fresing.panel_toggle"
    bl_label = "Open or fold"
    bl_options = {"INTERNAL"}

    name: StringProperty(options={"SKIP_SAVE"})
    only: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE"})

    def invoke(self, context, event):
        self.only = bool(event.ctrl)
        return self.execute(context)

    def execute(self, context):
        if self.name not in PARENT:
            return {"CANCELLED"}
        if self.only:
            only(self.name)
            try:
                from . import prefs
                p = prefs.get()
                if p is not None and not p.knows_ctrl_click:
                    p.knows_ctrl_click = True
            except Exception:  # noqa: BLE001
                pass
        else:
            set_open(self.name, self.name not in OPEN)
        if self.name in LEFT:                          # task 0278: a left section keeps its fold after a restart
            remember_left(self.name, self.name in OPEN)
        if self.name in OPEN:
            try:
                from . import usage
                usage.panel_opened(self.name)          # task 0181: opening a panel is a use of it
            except Exception:  # noqa: BLE001
                pass
        redraw()
        return {"FINISHED"}


class FRESING_OT_panel_tab(bpy.types.Operator):
    """Shows one section of the side panel at a time, opened – or all of them again"""

    bl_idname = "fresing.panel_tab"
    bl_label = "Section"
    bl_options = {"INTERNAL"}

    tab: StringProperty(default="ALL", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        return tab_tip(properties.tab)       # task 0278 (owner 22:45): short – the longer words are in the guide

    def execute(self, context):
        t = self.tab if self.tab == "ALL" or (self.tab.isdigit() and 1 <= int(self.tab) <= len(SECTIONS)) else "ALL"
        if t != "ALL":
            from . import workspaces
            if workspaces.panel_hidden(context.scene, SECTIONS[int(t) - 1]):
                self.report({"INFO"}, "This project's workspace does not show that section")
                t = "ALL"
        context.window_manager.fresing_tab = t
        return {"FINISHED"}


def _tab_changed(self, context):
    _TAB["v"] = self.fresing_tab
    redraw()


ALL_TIP = "All sections"


def tab_tip(tab: str) -> str:
    """A section tab's tooltip: only the section's name ("Import", "Lifting plan"); All: "All sections"."""
    if tab.isdigit() and 1 <= int(tab) <= len(SECTIONS):
        return list(places.SECTIONS.values())[int(tab) - 1].split(" ", 1)[1]
    return ALL_TIP


def _tab_items():
    return [("ALL", "All", ALL_TIP)] + [(str(i), str(i), tab_tip(str(i))) for i in range(1, len(places.SECTIONS) + 1)]


CLASSES = (FRESING_OT_panel_toggle, FRESING_OT_panel_tab)


def register() -> None:
    bpy.types.WindowManager.fresing_tab = EnumProperty(
        name="Section", items=_tab_items(), default="ALL", update=_tab_changed, options={"SKIP_SAVE"},
        description=f"Which section of the side panel shows: all {len(places.SECTIONS)}, or one at a time")
    bpy.types.WindowManager.fresing_fold_open = bpy.props.BoolProperty(
        name="Open", default=True, options={"SKIP_SAVE"},
        description="A fold a lesson points into is open while the lesson is there")
    _TAB["v"] = "ALL"
    _ONLY.clear()
    OPEN.clear()
    OPEN.update(DEFAULT_OPEN)
    if _HANDLE[0] is None and not bpy.app.background:      # task 0448: the sections' order after every draw
        _HANDLE[0] = bpy.types.SpaceView3D.draw_handler_add(_after_draw, (), "UI", "POST_PIXEL")


def unregister() -> None:
    if _HANDLE[0] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_HANDLE[0], "UI")
        except (ValueError, RuntimeError):
            pass
        _HANDLE[0] = None
    _DRAWN.clear()
    if C_PANEL["hidden"]:
        hide_c_panels(False)                 # task 0367: Blender's own poll back before the extension goes
    C_PANEL.update(tried=False, want=None)
    for attr in ("fresing_tab", "fresing_fold_open"):
        if hasattr(bpy.types.WindowManager, attr):
            delattr(bpy.types.WindowManager, attr)
