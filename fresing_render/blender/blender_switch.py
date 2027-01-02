"""The Blender / Fresing switch at the top bar's right end (task 0647; study 0297, the owner's picks: look B, slide
150 ms, words + the Fr mark).

A two-part pill – **Fr Fresing Render | Blender** – whose filled half shows where you are. A click on the other half
runs the same switch as Fresing > Show > Show all of Blender / Back to the Fresing window; the fill then slides across in
``SLIDE_MS``. Only for users who want it (owner, 11 Dec 2026): the pill is drawn only while the setting **Show the
Blender switch** is on (Fresing Settings > Colours, or the first start's tick "I already know Blender"); it is off by
default and then its draw is not even in the top bar's draw list.

- The setting lives in the user's ``<config>/fresing_layout.json`` (``editors.py``'s file, key ``switch``), read once
  and kept in memory (``ON``): the top bar draws often, never a file read per draw.
- The top bar has no Python draw handler (study 0297): the pill is Blender's own buttons in a draw appended to
  ``TOPBAR_HT_upper_bar``, which runs in BOTH of its regions – it draws only in the right one, as its last item (so
  nothing else moves when it is hidden: the Client view, the setting off).
- The slide: the fill is drawn as three pieces (empty, filled, empty) whose widths move with an eased clock; a 1/60 s
  timer that exists only while a slide runs tags only the right region kept by the last draw, and ends itself.
  ``SLIDE_MS = 0`` = the fill jumps at once.
- ``keep_area`` (called from the Fresing menu's draw in the top bar's left region, ``ui_topbar``) keeps the top bar's
  area of each window: ``window.screen.areas`` does not list it, and ``lock._topbar_redraw`` tags it so the bar shows a
  switch at once, without a mouse move (the whole-window trick of before gave the bar no frame).
"""

from __future__ import annotations

import math
import time

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty

SLIDE_MS = 150                 # the fill's slide; 0 = it jumps (the fallback the lead may pick from the PC check)
TICK = 1 / 60                  # s between the slide's redraws
UNITS = 12.0                   # the pill's width in UI units (study 0297's slot)
UNITS_SHORT = 9.0              # in a narrow window ("Fresing | Blender")
NARROW_UNITS = 80              # a window narrower than this many UI units gets the short words (1920 px at scale 1.25)
SETTING = "fresing_blender_switch"      # WindowManager property (get / set: no scene update when it changes)
LABEL = {"fresing": "Fresing Render", "blender": "Blender"}
SHORT = {"fresing": "Fresing", "blender": "Blender"}

ON: list = [None]              # the setting in memory; None = not read yet
S = {"shown": None, "frm": "fresing", "to": "fresing", "t0": 0.0, "busy": False, "clicked": 0.0,
     "frames": [], "rest_ms": -1.0}
REGIONS: dict = {}             # window pointer -> the top bar's right region (kept by the pill's draw)
AREAS: dict = {}               # window pointer -> the top bar's area (kept by the Fresing menu's draw)
WINDOWS = [frozenset()]        # the open windows when a bar was last kept
DRAWN = {"pill": 0, "slide": 0, "skipped": 0, "short": 0}     # tests, the PC check
TIMES: list = []               # ms of the pill's own Python per draw (the last 50; the PC check)

TIP_FRESING = ("The Fresing window: Blender's menus, tools and tabs hidden again, the project back in the workspace "
               "it was in. Your model and settings are not changed")
TIP_BLENDER = ("All of Blender: its menus (Object, Add, Select), tools, workspace tabs and keys – for users who know "
               "Blender (Workspace Full access). Your model and settings are not changed")
TIP_SETTING = ("Shows the switch Fresing Render | Blender at the right end of the top bar: one click shows all of "
               "Blender, one click brings the Fresing window back. For users who already know Blender. Fresing > Show > Show all of Blender always works; change it any time in Fresing Settings > Look")


# ---------------------------------------------------------------------------
# the setting (the user's own file, kept in memory)
# ---------------------------------------------------------------------------

def shown_setting() -> bool:
    """Is "Show the Blender switch" on? Read from the layout file once, then from memory."""
    if ON[0] is None:
        try:
            from . import editors
            ON[0] = bool(editors.load().get("switch", False))
        except Exception:  # noqa: BLE001 - no settings folder (a test): off
            ON[0] = False
    return bool(ON[0])


def set_setting(on: bool, save: bool = True) -> None:
    """Turn the pill on or off: the memory copy, the file (``save``), the top bar's draw list and a redraw."""
    on = bool(on)
    ON[0] = on
    if save:
        from . import editors
        state = editors.load()
        state["switch"] = on
        editors.save(state)
    _hook(on)
    S["shown"] = None                       # the next draw starts without a slide
    try:
        from . import lock
        lock._topbar_redraw()
    except Exception:  # noqa: BLE001
        pass


_TEMP: list = [None]           # the user's choice while a tour stop or the PC check shows the pill for a while


def show_for_a_while() -> None:
    """On for a tour stop or a PC-check line, in memory only (the file keeps the user's choice); ``put_back`` ends it."""
    if _TEMP[0] is None:
        _TEMP[0] = shown_setting()
    set_setting(True, save=False)


def put_back() -> None:
    """The user's own choice again after ``show_for_a_while`` (another stop, a load, the end of the check)."""
    if _TEMP[0] is not None:
        was, _TEMP[0] = _TEMP[0], None
        set_setting(was, save=False)


def forget() -> None:
    """Read the file again at the next ask (tests; the settings folder changed)."""
    ON[0] = None


def _get(_self) -> bool:
    return shown_setting()


def _set(_self, value) -> None:
    if bool(value) != shown_setting():
        set_setting(value)


# ---------------------------------------------------------------------------
# where you are, the slide
# ---------------------------------------------------------------------------

def where(scene=None) -> str:
    """'blender' when all of Blender is shown (Full access), else 'fresing'."""
    from . import quiet
    scene = scene if scene is not None else getattr(bpy.context, "scene", None)
    try:
        return "blender" if quiet.all_shown(scene) else "fresing"
    except Exception:  # noqa: BLE001
        return "fresing"


def _ms() -> float:
    return SLIDE_MS


def progress(now: float | None = None) -> float:
    """0 … 1: how far the running slide is (1 when none runs)."""
    if not S["busy"] or _ms() <= 0:
        return 1.0
    now = time.perf_counter() if now is None else now
    return max(0.0, min(1.0, (now - S["t0"]) * 1000.0 / _ms()))


def ease(t: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def fill_at(frm: str, to: str, t: float, half: float) -> float:
    """The filled piece's left edge in UI units at eased progress ``t`` (0 = on ``frm``'s half, 1 = on ``to``'s)."""
    pos = {"fresing": 0.0, "blender": half}
    return pos[frm] + (pos[to] - pos[frm]) * ease(t)


def _start(frm: str, to: str) -> None:
    S.update(frm=frm, to=to, t0=time.perf_counter(), frames=[], rest_ms=-1.0)
    if _ms() <= 0 or bpy.app.background:
        S["busy"] = False
        return
    S["busy"] = True
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=0.0)


def _tag_right() -> None:
    for key, region in list(REGIONS.items()):
        try:
            region.tag_redraw()
        except (ReferenceError, AttributeError):
            REGIONS.pop(key, None)


def _tick():
    _tag_right()
    if progress() >= 1.0:
        S["busy"] = False
        _tag_right()                        # the resting pill
        return None
    return TICK


def stop() -> None:
    """End a slide at once (tests, unregister)."""
    S["busy"] = False
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)


# ---------------------------------------------------------------------------
# no undo step: the switch is kept through a later Ctrl+Z
# ---------------------------------------------------------------------------
# A switch is a view switch, as Blender's own workspace tabs: no undo step (an undo push cost 46 ms on the 11,228-part
# Stress model, the switch ~2 ms). But the project's workspace is stored in the scene, so an undo to a step from before
# the switch would put the scene's workspace back while the window still shows the other one. ``remember`` keeps what
# the switch left; an undo that starts while the scene still shows it (nothing switched the workspace since) puts it
# back after the undo – the workspace stays, the undo undoes the rest.

VIEW: dict = {}                # scene name -> the workspace fields the last switch left
_PRE: dict = {}                # scene name -> True when an undo started on the switch's workspace


def _fields(scene) -> tuple:
    from . import quiet
    s = scene.fresing
    return s.ws_name, s.ws_data, s.ws_ticks, scene.get(quiet.KEEP)


def remember(scene) -> None:
    if scene is not None and getattr(scene, "fresing", None) is not None:
        VIEW[scene.name] = _fields(scene)


@persistent
def _undo_pre(*_args):
    _PRE.clear()
    scene = getattr(bpy.context, "scene", None)
    if scene is None or getattr(scene, "fresing", None) is None:
        return
    kept = VIEW.get(scene.name)
    if kept is not None and kept == _fields(scene):
        _PRE[scene.name] = True
    else:
        VIEW.pop(scene.name, None)          # the workspace changed since (Workspace, a load): not the switch's any more


@persistent
def _undo_post(*_args):
    from . import quiet
    scene = getattr(bpy.context, "scene", None)
    if scene is None or getattr(scene, "fresing", None) is None or not _PRE.pop(scene.name, False):
        return
    kept = VIEW.get(scene.name)
    if kept is None or kept == _fields(scene):
        return
    s = scene.fresing
    s.ws_name, s.ws_data, s.ws_ticks = kept[:3]
    if kept[3] is None:
        if quiet.KEEP in scene:
            del scene[quiet.KEEP]
    else:
        scene[quiet.KEEP] = kept[3]
    S["undo_kept"] = S.get("undo_kept", 0) + 1


@persistent
def _forget_view(*_args):
    AREAS.clear()                            # the windows (and their top bars) are made again: never tag a freed one
    VIEW.clear()
    _PRE.clear()
    put_back()                               # a tour stop's pill ends with its project


_HANDLERS = (("undo_pre", _undo_pre), ("redo_pre", _undo_pre), ("undo_post", _undo_post), ("redo_post", _undo_post),
             ("load_pre", _forget_view))


# ---------------------------------------------------------------------------
# the top bar
# ---------------------------------------------------------------------------

def keep_area(context) -> None:
    """The top bar's area of this window, from a draw in it (``ui_topbar``'s Fresing menu): ``lock._topbar_redraw``
    tags it. ``window.screen.areas`` does not list the top bar."""
    area = getattr(context, "area", None)
    win = getattr(context, "window", None)
    if area is not None and win is not None:
        try:
            AREAS[win.as_pointer()] = area
            WINDOWS[0] = _open_windows()
        except (AttributeError, ReferenceError):
            pass


def _open_windows() -> frozenset:
    try:
        return frozenset(w.as_pointer() for w in bpy.context.window_manager.windows)
    except (AttributeError, ReferenceError):
        return frozenset()


def redraw_bar() -> int:
    """Tag every kept top-bar area (both regions) for a redraw; how many were tagged. Only areas of windows that are
    open now: a closed window's top bar is freed memory (a tag on it crashed Blender); a load clears them all."""
    open_now = _open_windows()
    WINDOWS[0] = open_now
    # A closed window's top bar is freed with it: forget it (below). A window's top bar lives as long as its window,
    # so the bars of the windows still open stay valid – forgetting them all left the main window's bar untagged
    # (nothing drew it again, so nothing kept it again) until the mouse moved over it (seen on GitHub, task 0647).
    n = 0
    for key, area in list(AREAS.items()):
        if key not in open_now:
            AREAS.pop(key, None)
            continue
        try:
            area.tag_redraw()
            n += 1
        except (ReferenceError, AttributeError):
            AREAS.pop(key, None)
    return n


def short(context) -> bool:
    """The short words ("Fresing | Blender") when the window is narrower than ``NARROW_UNITS`` UI units."""
    win = context.window
    if win is None:
        return False
    unit = 20.0 * context.preferences.system.ui_scale
    return win.width / max(unit, 1.0) < NARROW_UNITS


def _button(layout, units: float, to: str, text: str, depress: bool, icon: int = 0):
    sub = layout.row(align=True)
    sub.ui_units_x = max(0.05, units)
    kw = {"text": text, "depress": depress}
    if icon:
        kw["icon_value"] = icon
    props = sub.operator("fresing.blender_switch", **kw)
    props.to = to
    return props


def draw(self, context) -> None:
    """Appended to ``TOPBAR_HT_upper_bar`` while the setting is on: the pill, in the right region only."""
    if not ON[0]:
        return
    region = context.region
    if region is None or region.alignment != "RIGHT":
        return                               # the top bar is two regions; this draw runs in both
    from . import lock
    if lock.ON[0]:                           # the Client view: Show all of Blender is refused there
        DRAWN["skipped"] += 1
        return
    t0 = time.perf_counter()
    win = context.window
    if win is not None:
        REGIONS[win.as_pointer()] = region
    cur = where(context.scene)
    if S["shown"] is None:
        S["shown"] = cur
    elif cur != S["shown"]:                  # a switch (the pill, the Fresing menu, Workspace): slide from there
        _start(S["shown"], cur)
        S["shown"] = cur
    is_short = short(context)
    words = SHORT if is_short else LABEL
    width = UNITS_SHORT if is_short else UNITS
    half = width / 2
    from . import ui_topbar
    icon = ui_topbar.mark_icon()
    row = self.layout.row(align=True)
    t = progress()
    if S["busy"] and t < 1.0:
        x = fill_at(S["frm"], S["to"], t, half)
        if x > 0.05:
            _button(row, x, cur, " ", False)
        _button(row, half, cur, words[cur], True)
        if half - x > 0.05:
            _button(row, half - x, cur, " ", False)
        DRAWN["slide"] += 1
        S["frames"].append(time.perf_counter())
    else:
        for key in ("fresing", "blender"):
            _button(row, half, key, words[key], key == cur, icon if key == "fresing" else 0)
        if S["frames"] and S["rest_ms"] < 0 and S["clicked"]:
            S["rest_ms"] = (time.perf_counter() - S["clicked"]) * 1000.0
    DRAWN["pill"] += 1
    DRAWN["short"] = int(is_short)
    TIMES.append((time.perf_counter() - t0) * 1000.0)
    del TIMES[:-50]


def drawn_in_bar() -> bool:
    """Is the pill's draw in the top bar's draw list now? (tests, the PC check)"""
    funcs = bpy.types.TOPBAR_HT_upper_bar._dyn_ui_initialize()
    return draw in funcs


def _hook(on: bool) -> None:
    bar = getattr(bpy.types, "TOPBAR_HT_upper_bar", None)
    if bar is None:
        return
    # Off: the bar's draw list is not touched at all (asking it for its list wraps Blender's own draw, and the
    # Fr mark's turn-off test then saw a top bar that did not redraw).
    funcs = getattr(bar.draw, "_draw_funcs", None)
    there = funcs is not None and draw in funcs
    if there and not on:
        bar.remove(draw)
    elif on and not there:
        bar.append(draw)                     # last: at the far right


# ---------------------------------------------------------------------------
# the button
# ---------------------------------------------------------------------------

class FRESING_OT_blender_switch(bpy.types.Operator):
    """Switches between the Fresing window and all of Blender (the same as Fresing > Show > Show all of Blender / Back to
    the Fresing window). Your model and settings are not changed"""

    bl_idname = "fresing.blender_switch"
    bl_label = "Fresing Render | Blender"
    bl_options = {"INTERNAL"}            # no undo step: a view switch, as Blender's own workspace tabs (task 0647)

    to: EnumProperty(items=[("fresing", "Fresing Render", TIP_FRESING), ("blender", "Blender", TIP_BLENDER)],
                     default="blender", options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        from . import quiet
        return quiet.FRESING_OT_blender_all.poll(context)

    @classmethod
    def description(cls, context, props):
        to = getattr(props, "to", "blender")
        if to == where(getattr(context, "scene", None)):
            return ("You are here. " + ("The other half, Blender, shows all of Blender" if to == "fresing" else
                                        "The other half, Fresing Render, brings the Fresing window back"))
        return TIP_FRESING if to == "fresing" else TIP_BLENDER

    def execute(self, context):
        if self.to == where(context.scene):
            return {"CANCELLED"}             # the filled half: you are there already
        from . import quiet
        S["clicked"] = time.perf_counter()
        return quiet.FRESING_OT_blender_all.execute(self, context)


CLASSES = (FRESING_OT_blender_switch,)


def register_handlers() -> None:
    setattr(bpy.types.WindowManager, SETTING,
            BoolProperty(name="Show the Blender switch", description=TIP_SETTING, get=_get, set=_set))
    _hook(shown_setting())
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister_handlers() -> None:
    stop()
    _hook(False)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    REGIONS.clear()
    AREAS.clear()
    try:
        delattr(bpy.types.WindowManager, SETTING)
    except AttributeError:
        pass


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: Settings > Look > Top bar (task 0647), declared here (order 60).
# ---------------------------------------------------------------------------------------------------------------------

from ..core.settings_pages import Section  # noqa: E402


def draw_settings(layout, context, p) -> None:
    """Task 0647 (owner 11 Dec 2026): the Fresing Render | Blender switch at the top bar's right end, off by default.
    The value is the user's own file (this module), never a preference."""
    from . import ui
    col = layout.column()
    col.label(text="Top bar", icon="TOPBAR")
    col.prop(context.window_manager, SETTING)
    ui.hint(col, context, "For users who know Blender. Fresing > Show > Show all of Blender always works")


SETTINGS_SECTIONS = (Section("colours", "blender_switch", 60, draw_settings),)
