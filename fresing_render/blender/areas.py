"""Splitting and closing areas without stopping Blender (task 0821) – the ONE place that does either.

**The crash.** When a function in a side panel opens, closes or changes height, Blender lets the panels under it slide
to their new place (0.3 s). The slide hangs on the *window* and points at the panel. Closing an area stops the slides of
the area's top panels only (``ED_region_exit``); a sliding **sub-panel** is freed while the window still points at it –
and the next mouse move or timer tick stops Blender (``handler_panel``, an access violation). So an area whose panels
may slide must never be closed. ``tasks/0821/BLENDER-REPORT.md`` has the lines.

**The rule here.** Panels slide only once they were drawn, so:

- ``split_off`` takes off the piece a window is made from and switches its side regions off in the same step, before
  anything is drawn: nothing in it can start to slide any more. Blender makes the smaller half new, and a new area's
  panels never slid at all: a piece up to half the view is closed at once. A bigger piece is the user's own view (the new
  half stays as the view): it is closed when what slid in it has ended.
- The piece's gizmos go off too: a mouse resting on one starts its tooltip's timer, which points at the area's region
  and fires half a second later – with the area gone Blender stops there as well (seen once in the long test).
- ``close`` closes such a piece once it has rested. Any other area that drew panels a moment ago is blanked first –
  another editor type: nothing in it is drawn any more – and closed after the same rest. It never waits itself: it
  returns False, call it again from a timer until it returns True (``close_all`` does).

Blender's *Reduce Motion* is not touched: with it on a slide still lives until the next timer tick, and it is the user's
own setting. No other file may call ``area_split``, ``area_close`` or ``area_join`` (``tests/test_areas.py``).
"""

from __future__ import annotations

import time

import bpy

SLIDE_S = 0.30                   # Blender's ANIMATION_TIME: how long a panel slides
TIP_S = 0.50                     # Blender's delay of a tooltip (a gizmo's timer points at the area's region)
REST_S = TIP_S + 0.10            # a 3D view rests this long, nothing in it drawn that could slide, before it is closed
REST_EDITOR_S = SLIDE_S + 0.05   # … an editor without gizmos
BLANK_MARK = "fr_area_blank"     # on the screen while it holds a blanked area: a project saved or opened in that moment
#                                  keeps the empty area, and nothing else would know it is ours (``editors.column``)
BLANK = "INFO"                   # an editor without panels
SIDES = ("show_region_ui", "show_region_toolbar", "show_region_hud", "show_region_asset_shelf")
OFF = SIDES + ("show_gizmo",)    # what a piece is without
NEVER = float("-inf")
_PIECES: dict = {}               # a piece (as_pointer) -> {"since": when something in it could last start to slide,
#                                  "was": what was switched off}
_DREW: dict = {}                 # area pointer -> when its panels were last drawn (editors that say so: ``_WATCHED``)
_RESTS: dict = {}                # area pointer -> [since when, looks after the rest, how long it rests]
_WATCHED = ("PROPERTIES",)       # editors whose last draw is known; an Outliner has no panels
_NO_PANELS = ("OUTLINER",)
_DRAW: list = []


def _override(win, area=None):
    kw = {"window": win, "screen": win.screen}
    if area is not None:
        kw["area"] = area
        region = next((r for r in area.regions if r.type == "WINDOW"), None)
        if region is not None:
            kw["region"] = region
    return bpy.context.temp_override(**kw)


def split(win, area, direction: str, factor: float):
    """Blender's split, for areas that both stay. Returns the new area, or None when Blender refuses."""
    before = list(win.screen.areas)
    try:
        with _override(win, area):
            bpy.ops.screen.area_split(direction=direction, factor=factor)
    except RuntimeError:                       # (an area shown full screen …)
        return None
    new = [a for a in win.screen.areas if a not in before]
    if not new:
        return None
    for known in (_PIECES, _DREW, _RESTS):           # (its address may have been another area's before)
        known.pop(new[0].as_pointer(), None)
    return new[0]


def split_off(win, area, direction: str, px: int):
    """Takes the left (VERTICAL) or top (HORIZONTAL) ``px`` of ``area`` off as a piece that will be closed again. Returns
    (the piece, what is left of the view) – for a piece bigger than half of ``area`` it is the view that is the new
    area. None when Blender refuses."""
    vertical = direction == "VERTICAL"
    share = px / max(1, area.width if vertical else area.height)
    new = split(win, area, direction, share if vertical else 1.0 - share)
    if new is None:
        return None
    made = share <= 0.5 if vertical else 1.0 - share > 0.5                 # Blender's rule (area_split)
    piece, rest = (new, area) if made else (area, new)
    if area.as_pointer() in _PIECES:                 # a piece halved again: both halves are pieces
        _piece(new, NEVER)
    else:
        _piece(piece, NEVER if made else time.monotonic())
    return piece, rest


def _piece(area, since: float) -> None:
    space = area.spaces.active
    was = {name: True for name in OFF if getattr(space, name, False)}
    for name in was:
        setattr(space, name, False)
    _PIECES[area.as_pointer()] = {"since": since, "was": was}


def give_back(win) -> None:
    """A window that did not open: what is still there of its pieces is the user's view again (a piece bigger than half
    was his own) and shows what it showed. From a timer, once the areas were drawn (CLAUDE.md 8, task 0221)."""
    for area in win.screen.areas:
        piece = _PIECES.pop(area.as_pointer(), None)
        for name in (piece["was"] if piece and area.as_pointer() not in _RESTS else ()):
            if hasattr(area.spaces.active, name):
                setattr(area.spaces.active, name, True)


def _last_start(area) -> tuple:
    """(when a panel of this area could last start to slide – ``NEVER`` or a time –, one can still start)."""
    key, space = area.as_pointer(), area.spaces.active
    if key in _PIECES and not any(getattr(space, name, False) for name in SIDES[:2]):
        return _PIECES[key]["since"], False
    if area.type in _NO_PANELS + (BLANK,) + _WATCHED:
        return _DREW.get(key, NEVER), area.type in _WATCHED
    return time.monotonic(), True


def waits(area) -> bool:
    """This area rests and is about to be closed (``close`` returned False for it)."""
    return area.as_pointer() in _RESTS


def close(win, area) -> bool:
    """Close this area. True when it is gone; False when something in it may still slide (call again from a timer) or
    Blender refused."""
    key, now = area.as_pointer(), time.monotonic()
    rest = _RESTS.get(key)
    if rest is None:
        last, drawn = _last_start(area)
        long = REST_EDITOR_S if area.type in _WATCHED else REST_S
        if now - last < long:
            rest = _RESTS[key] = [now if drawn else last, 0, long]
            if drawn:                                # nothing in it is drawn any more from here on
                area.type = BLANK
                win.screen[BLANK_MARK] = 1
    if rest is not None:
        if now - rest[0] < rest[2]:
            return False
        rest[1] += 1
        if rest[1] < 2:                              # one whole round of Blender's loop after the last slide's end
            return False
    try:
        with _override(win, area):
            gone = "FINISHED" in bpy.ops.screen.area_close()
    except RuntimeError:
        gone = False
    if gone:
        for known in (_PIECES, _DREW, _RESTS):
            known.pop(key, None)
        if BLANK_MARK in win.screen and not any(a.type == BLANK for a in win.screen.areas):
            del win.screen[BLANK_MARK]
    return gone


def close_all(win, pieces, done=None) -> bool:
    """Close these areas one after the other (those still there, never the window's last one): at once when none of them
    can slide – the usual case –, else from a timer until all are gone. ``done`` is called when they are. True = all
    gone now."""
    todo = list(pieces)

    def step():
        if not any(w == win for w in bpy.context.window_manager.windows):
            return True
        while todo:
            area = todo[0]
            if any(a == area for a in win.screen.areas) and len(win.screen.areas) > 1:
                if not close(win, area):
                    return False
            todo.pop(0)
        return True

    if step():
        if done is not None:
            done()
        return True
    tries = [0]
    _LATER[0] += 1

    def later():
        tries[0] += 1
        try:
            if not step() and tries[0] < 60:
                return 0.05
        except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
            print("Fresing Render: the main window was not put back in one piece:", exc)
        _LATER[0] = max(0, _LATER[0] - 1)
        if done is not None:
            done()
        return None

    bpy.app.timers.register(later, first_interval=0.05)
    return False


_LATER = [0]


def busy() -> bool:
    """An area is about to be closed (it rests until nothing in it slides)."""
    return _LATER[0] > 0


def forget(_dummy=None) -> None:
    """Another project: its areas are new ones, at addresses that may have been used before."""
    _PIECES.clear()
    _DREW.clear()
    _RESTS.clear()
    _LATER[0] = 0


forget = bpy.app.handlers.persistent(forget)


def _drew() -> None:
    area = bpy.context.area
    if area is not None:
        _DREW[area.as_pointer()] = time.monotonic()


def register() -> None:
    if not _DRAW and not bpy.app.background:
        _DRAW.append(bpy.types.SpaceProperties.draw_handler_add(_drew, (), "WINDOW", "POST_PIXEL"))
    if forget not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(forget)


def unregister() -> None:
    while _DRAW:
        bpy.types.SpaceProperties.draw_handler_remove(_DRAW.pop(), "WINDOW")
    if forget in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(forget)
