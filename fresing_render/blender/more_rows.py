"""More rows / Fewer rows on the time line (task 0856f, study 0601 row 7): one click makes it high enough for a row per track,
the same button puts back the height it had.

* **How high:** ``core/anim_bars.more_height`` – 280 px at 100 % text size, more when the film's rows need more, never over
  half the window. The edge is moved by ``areas.move_edge`` from a timer; the time line stays the same area.
* **Remembered per user**, not in the project: ``<config>/fresing_time_line.json`` – ``more`` (True after More rows, False
  after Fewer rows, None = never pressed, or dragged by hand since) and ``low``, the height before (px at 100 %). At the
  app's start and after a project was opened the main window's time line follows it (``follow``): a low one becomes high after
  More rows; after Fewer rows only one that is as high as the button makes it becomes low.
* **A height dragged by hand wins:** ``drew`` (at every draw of the time line) sees that the height is no longer the one the
  button made and forgets ``more``: nothing changes it again until the button is pressed.
* **Never** while a drag, a build, a render or the film runs, in the Client view, or in an editor shown full screen.
"""

from __future__ import annotations

import json
import os

import bpy

from ..core import anim_bars as core
from . import anim_bars, areas, editors

FILE_NAME = "fresing_time_line.json"
NEAR = 4                          # px: two heights this near are the same
TRIES = 100                       # looks at a window that is not ready after a project was opened (0.1 s apart)
MADE: dict = {}                   # what the button (or ``follow``) made last: {"area", "height", "at": (window, scale)}
_KEPT: list = [None]              # the file as read once
_LOOKS = [0]
_ROWS = [None, 0]

BUSY = "Not while the film plays, something is dragged or built, or a render runs"
FULL = "An editor fills the window: go back first (Ctrl + Space)"
SMALL = "The window is too low for more rows"
BESIDE = "The editors over the time line are not as wide as it: drag its top edge up by hand"
LOCKED = "Not in the Client view – Full access brings it back"


# -- the user's choice -------------------------------------------------------

def _path() -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), FILE_NAME)


def load() -> dict:
    if _KEPT[0] is None:
        out = {"more": None, "low": core.LOW}
        try:
            with open(_path(), encoding="utf-8") as fh:
                got = json.load(fh)
            if got.get("more") in (True, False):
                out["more"] = bool(got["more"])
            if 20 <= float(got.get("low", 0)) <= 4000:
                out["low"] = float(got["low"])
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        _KEPT[0] = out
    return dict(_KEPT[0])


def save(**changed) -> None:
    now = {**load(), **changed}
    if now == _KEPT[0]:
        return
    _KEPT[0] = now
    try:
        editors.write(_path(), now)
    except OSError as exc:
        print("Fresing Render: could not save the time line's height:", exc)


# -- which time line, how high ----------------------------------------------

def _main_windows(window=None) -> list:
    """The app's main windows, ``window`` first when it is one."""
    return sorted(editors._windows(), key=lambda w: w != window)


def time_line(window=None, area=None) -> tuple:
    """(window, time line) a press means: the one it stands in, else the lowest one of that window, else of the first main
    window. (window, None) without one."""
    wins = _main_windows(window)
    if not wins:
        return None, None
    win = wins[0]
    if window is not None and win == window and anim_bars.is_timeline(area):
        return win, area
    return win, min((a for a in win.screen.areas if anim_bars.is_timeline(a)), key=lambda a: a.y, default=None)


def _region(area):
    return next((r for r in area.regions if r.type == "WINDOW"), None)


def rows(scene, area=None) -> int:
    """How many rows the active film needs."""
    a = anim_bars.anim_of(scene)
    if a is None or not len(a.blocks) or not anim_bars.is_on(scene):
        return 0
    bars = anim_bars.cached_bars(scene, a)
    region = _region(area) if area is not None else None
    per_s = anim_bars.View(region, int(a.fps)).px_per_s if region is not None and region.width > 1 else 100.0
    states = anim_bars.is_states(scene)
    extras = anim_bars._extras(scene, a, bars) if states else ()
    key = (anim_bars._BARS["key"], anim_bars._BARS["at"], id(extras), states, round(per_s, 3), anim_bars.scale())
    if _ROWS[0] != key:                                  # (asked at every draw of the header)
        _ROWS[:] = [key, core.rows_wanted(bars, extras, states, per_s, anim_bars.scale())]
    return _ROWS[1]


def goal(scene, win, area=None) -> int:
    """The height (px) More rows gives this window's time line."""
    region = _region(area) if area is not None else None
    header = area.height - region.height if region is not None else 27 * anim_bars.scale()
    return core.more_height(rows(scene, area), header, win.height, anim_bars.scale())


def low_height() -> int:
    return int(round(load()["low"] * anim_bars.scale()))


def is_high(scene, win, area) -> bool:
    """Would More rows change nothing here? Then the button is Fewer rows."""
    return area is not None and area.height >= goal(scene, win, area) - NEAR and area.height > low_height() + NEAR


def refused(win, area, scene) -> str:
    """Why the button cannot be pressed now, "" = it can."""
    from . import hide_later, ops_setup
    if editors.locked():
        return LOCKED
    if win is None:
        return "No window with a 3D view"
    if win.screen.show_fullscreen:
        return FULL
    if hide_later.busy() or editors.busy() or ops_setup.busy():
        return BUSY
    if area is None:
        i = editors.main_index(editors._rects(win.screen))
        return "" if i >= 0 else "No 3D view to put a time line under"
    if not is_high(scene, win, area) and goal(scene, win, area) <= area.height + NEAR:
        return SMALL
    return "" if areas.over(win, area) else BESIDE


def offers() -> bool:
    """Does the time line that is drawn now have the button More rows? (for the words on it)"""
    ctx = bpy.context
    win, area = ctx.window, ctx.area
    if win is None or editors.locked() or win not in editors._windows():
        return False
    return not is_high(ctx.scene, win, area)


# -- the change --------------------------------------------------------------

def _made(win, height: int, area=None) -> None:
    area = area or time_line(win)[1]
    if area is not None:
        MADE.update(area=area.as_pointer(), height=height, at=(win.width, win.height, anim_bars.scale()))
    editors._SETTLING[0] = True          # (a 3D view's settings: only once it was drawn at its new size)
    for a in win.screen.areas:
        a.tag_redraw()


def change(win, area, scene, more: bool) -> bool:
    """Makes the time line high or low, from a timer. False: not possible here."""
    MADE.clear()
    if area is None:
        i = editors.main_index(editors._rects(win.screen))
        return i >= 0 and areas.open_low(win, win.screen.areas[i], goal(scene, win), "TIMELINE", lambda h: _made(win, h))
    want = goal(scene, win, area) if more else low_height()
    if abs(want - area.height) <= 1:
        _made(win, area.height, area)
        return True
    return areas.move_edge(win, area, want, lambda h: _made(win, h, area))


def press(win, area, scene) -> bool:
    """One press of the button."""
    more = not is_high(scene, win, area)
    keep = {"more": more}
    if more and area is not None and load()["more"] is not True:       # (else it is the button's own height, at another
        s = anim_bars.scale()
        region = _region(area)
        room = region is not None and region.height > (core.TOP + core.BOTTOM) * s * 0.25
        # text size say; a folded one is no height to come back to either; 1 px off is the same height)
        if room and area.height < core.MORE * s - NEAR and abs(area.height - low_height()) > 1:
            keep["low"] = round(area.height / s, 1)
    if not change(win, area, scene, more):
        return False
    save(**keep)
    return True


def drew(area) -> None:
    """The time line is drawn: is it still as high as it was made? Dragged by hand since: that height stays."""
    if not MADE or MADE["area"] != area.as_pointer() or abs(MADE["height"] - area.height) <= 1:
        return
    win = bpy.context.window
    if win is None or win.screen.show_fullscreen or areas.busy():
        return
    if MADE["at"] != (win.width, win.height, anim_bars.scale()):          # the window or the text size changed, not the user
        MADE.update(height=area.height, at=(win.width, win.height, anim_bars.scale()))
        return
    MADE.clear()
    bpy.app.timers.register(_by_hand, first_interval=0.0)


def _by_hand() -> None:
    save(more=None)


def follow() -> bool:
    """The first main window's time line as the user left it. True = done (or nothing to do), False = not ready yet."""
    more = load()["more"]
    if more is None or editors.locked():
        return True
    win, area = time_line()
    if win is None or area is None:
        return win is not None
    if win.screen.show_fullscreen:
        return True
    region = _region(area)
    if region is None or region.width <= 1:
        return False
    if refused(win, area, win.scene) == BUSY:
        return False
    want, high = goal(win.scene, win, area), is_high(win.scene, win, area)
    if more and not high:
        change(win, area, win.scene, True)
    elif not more and high and abs(area.height - want) <= NEAR:
        change(win, area, win.scene, False)
    elif more:
        _made(win, area.height, area)
    return True


def _look():
    _LOOKS[0] += 1
    try:
        if follow() or _LOOKS[0] >= TRIES:
            return None
    except Exception as exc:  # noqa: BLE001 - never break a start or a load over the layout
        print("Fresing Render: the time line's height:", exc)
        return None
    return 0.1


@bpy.app.handlers.persistent
def _on_load(*_args) -> None:
    MADE.clear()
    _LOOKS[0] = 0
    if not bpy.app.background and not bpy.app.timers.is_registered(_look):
        bpy.app.timers.register(_look, first_interval=0.3, persistent=True)      # (after the app's own tidying)


# -- the button --------------------------------------------------------------

class FRESING_OT_more_rows(bpy.types.Operator):
    """Makes the time line high enough for a row per track – labels, cards and music too –, at most half the window. Press it
    again (Fewer rows): the height it had comes back. Your choice is kept for every project; a height you drag yourself
    stays as it is"""

    bl_idname = "fresing.more_rows"
    bl_label = "More rows on the time line"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        win, area = time_line(context.window, context.area)
        why = refused(win, area, win.scene if win is not None else context.scene)
        if why:
            cls.poll_message_set(why)
        return not why

    def execute(self, context):
        win, area = time_line(context.window, context.area)
        if not press(win, area, win.scene):
            self.report({"WARNING"}, BESIDE)
            return {"CANCELLED"}
        return {"FINISHED"}


def button(layout, context, where: str = "") -> None:
    """More rows / Fewer rows, as the time line is now. ``where``: added to its name outside the time line."""
    win, area = time_line(getattr(context, "window", None), getattr(context, "area", None))
    high = win is not None and is_high(win.scene, win, area)
    layout.operator(FRESING_OT_more_rows.bl_idname, text=("Fewer rows" if high else "More rows") + where,
                    icon="TRIA_DOWN" if high else "TRIA_UP")


def _header(self, context) -> None:
    """In the time line's header, at its left beside Add: at 200 % text size the right end of a header 1,920 px wide is cut
    off. Also before the first step – a drag from the list lands there too."""
    from . import ui_add_list
    if not anim_bars.is_timeline(context.area) or not anim_bars.is_on(context.scene) or editors.locked():
        return
    if ui_add_list.shown(context) or is_high(context.scene, context.window, context.area):     # (high from the last project)
        button(self.layout, context)


CLASSES = (FRESING_OT_more_rows,)


def start() -> None:
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
        bpy.types.DOPESHEET_MT_editor_menus.append(_header)
    _on_load()


def stop() -> None:
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
        bpy.types.DOPESHEET_MT_editor_menus.remove(_header)
    if bpy.app.timers.is_registered(_look):
        bpy.app.timers.unregister(_look)
    MADE.clear()
    _KEPT[0] = None
