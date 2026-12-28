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
own setting.

``move_edge`` (task 0856f) makes an area higher or lower, as a drag of its top edge would (Blender's own operator for that
refuses a script: its poll wants the mouse on the edge): a strip is split off and joined to the other side, one small step
per timer tick.

``set_regions`` is the one way to switch a side region or a header on or off. No other file may do that, or call
``area_split``, ``area_close`` or ``area_join`` (``tests/test_areas.py``).
"""

from __future__ import annotations

import contextlib
import time
import weakref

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
#                                  "was": what was switched off, "place": its ``Place``}
_DREW: dict = {}                 # area pointer -> when its panels were last drawn (editors that say so: ``_WATCHED``)
_RESTS: dict = {}                # area pointer -> [since when, looks after the rest, how long it rests]
_LATER: dict = {}                # work that goes on from a timer (``close_all``, a view's panels put back) -> its ``Place``
_PLACES = weakref.WeakSet()      # every ``Place`` in use
AWAY_S = 0.5                     # s between two looks while that screen is not shown
_WATCHED = ("PROPERTIES",)       # editors whose last draw is known; an Outliner has no panels
_NO_PANELS = ("OUTLINER",)
_DRAW: list = []


class Place:
    """A window and the screen it shows now: where areas are to be closed later. Another project brings new windows and
    screens, and a later one may have them at the old addresses (so the screen's ``session_uid`` counts too) – unless
    Blender opens it without its window layout: then all of them stay, and the work must go on."""

    def __init__(self, win):
        self.win, self.screen, self.uid = win, win.screen, win.screen.session_uid
        _PLACES.add(self)

    def follow(self) -> None:
        """Right after a load: the same screen has a new ``session_uid`` when the window layout was not loaded. (Blender
        reads the new windows and screens while the old ones are there: none of them has an old one's address yet.)"""
        same = next((s for s in bpy.data.screens if s == self.screen), None)
        self.uid = same.session_uid if same is not None else None

    def there(self) -> bool:
        return (any(w == self.win for w in bpy.context.window_manager.windows)
                and any(s == self.screen and s.session_uid == self.uid for s in bpy.data.screens))

    def shown(self) -> bool:
        """The window shows this screen (not another Blender workspace, nor an area full screen)."""
        return self.there() and self.win.screen == self.screen


def _override(win, area):
    """The context of ``area`` in its window. (No ``screen=``: Blender refuses that while an area is maximised.)"""
    kw = {"window": win, "area": area}
    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    if region is not None:
        kw["region"] = region
    return bpy.context.temp_override(**kw)


def window_of(area):
    """The window that shows this area now, or None."""
    for win in bpy.context.window_manager.windows:
        if win.screen is not None and any(a == area for a in win.screen.areas):
            return win
    return None


def set_regions(area, **values) -> None:
    """Switch side regions and headers of an area on or off (``show_region_ui=True`` …) – **the only way to do it**
    (``tests/test_areas.py``). Blender lays the area out again at once and reads the *window* of the context for that;
    a timer sometimes runs while the context has none, and Blender 5.2.3 stopped there (task 0821: five of five runs
    with a small main window; ``show_region_hud`` stops without the area too, task 0332). So the area's own window is
    always named."""
    space = area.spaces.active
    win = window_of(area)
    if win is not None:
        ctx = _override(win, area)
    elif bpy.context.window is None and len(bpy.context.window_manager.windows):       # on a screen not shown now
        ctx = bpy.context.temp_override(window=bpy.context.window_manager.windows[0])
    else:
        ctx = contextlib.nullcontext()
    with ctx:
        for name, value in values.items():
            if not space.is_property_readonly(name):       # (the asset shelf outside the modes that have one)
                setattr(space, name, value)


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
    if was:
        set_regions(area, **{name: False for name in was})
    win = window_of(area)
    _PIECES[area.as_pointer()] = {"since": since, "was": was, "place": Place(win) if win is not None else None}


def give_back(win) -> None:
    """A window that did not open: what is still there of its pieces is the user's view again (a piece bigger than half
    was his own) and shows what it showed. From a timer, once the areas were drawn (CLAUDE.md 8, task 0221)."""
    for area in win.screen.areas:
        piece = _PIECES.pop(area.as_pointer(), None)
        if piece and area.as_pointer() not in _RESTS:
            set_regions(area, **{n: True for n in piece["was"] if hasattr(area.spaces.active, n)})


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


def close_all(win, pieces, done=None, place=None) -> bool:
    """Close these areas one after the other (those still there, never the window's last one): at once when none of them
    can slide – the usual case –, else from a timer until all are gone. ``done`` is called when they are. True = all
    gone now. ``place`` (the window's screen now): where they are. While the window shows another one – a view shown
    full screen, another Blender workspace – they wait for it to come back: nothing can be closed on a screen that is not
    shown, and forgetting them left the main window split."""
    todo = list(pieces)
    place = place or Place(win)

    def step():
        if not place.there():
            return True
        if not place.shown():
            return False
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
    job = object()
    _LATER[job] = place

    def later():
        try:
            shown = place.shown()
            tries[0] += shown
            if not step() and tries[0] < 60:
                return 0.05 if shown else AWAY_S
        except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
            print("Fresing Render: the main window was not put back in one piece:", exc)
        _LATER.pop(job, None)
        if done is not None:
            done()
        return None

    bpy.app.timers.register(later, first_interval=0.05, persistent=True)
    return False


EDGE_GAP = 8                     # px: areas this near each other touch
STRIP = 32.0                     # px at UI scale 1: Blender makes no area lower than its header
SHARE = 0.49                     # a strip up to this share of an area is what Blender makes new: the area itself stays
TICK_S = 0.02                    # between two steps: a new area has no size before the window was laid out again


def _in(win, area) -> bool:
    return any(a == area for a in win.screen.areas)


def _join(win, keep, gone) -> bool:
    """``gone`` – a strip made a moment ago, a time line: nothing in it slides or has a gizmo – becomes part of ``keep``."""
    try:
        with _override(win, keep):
            bpy.ops.screen.area_join(source_xy=(keep.x + keep.width // 2, keep.y + keep.height // 2),
                                     target_xy=(gone.x + gone.width // 2, gone.y + gone.height // 2))
    except RuntimeError:
        return False
    return not _in(win, gone)


def over(win, low) -> list:
    """The areas that stand on ``low``, from left to right; [] when they are not exactly as wide as it."""
    top, end = low.y + low.height, low.x + low.width
    out = sorted((a for a in win.screen.areas if a != low and abs(a.y - top) <= EDGE_GAP
                  and a.x < end - EDGE_GAP and a.x + a.width > low.x + EDGE_GAP), key=lambda a: a.x)
    if out and abs(out[0].x - low.x) <= EDGE_GAP and abs(out[-1].x + out[-1].width - end) <= EDGE_GAP:
        return out
    return []


def next_strip(now: int, want: int, above: int, least: float) -> int:
    """How far the edge goes in the next round (px, + = up). ``above``: the lowest area over it; ``least``: the lowest
    strip there can be. 0 = there, or it goes no further. A way that strips cannot make goes up first, then down."""
    d, least = want - now, int(least) + 1
    if abs(d) <= 1:
        return 0
    if d > 0:
        most = int(SHARE * above)
        px = max(d, least) if d >= least else d + 2 * least          # (too short a way: higher, then down)
        if px > most:                                # (what is left is a strip again)
            px = most if px - most >= least else px - least
        return px if least <= px <= most else 0
    most, d = int(SHARE * now), -d
    if least <= d <= most:
        return -d
    if d > most and d - least >= least:              # half of it at most, and a strip is left for the last round
        return -min(most, d - least)
    up = 2 * least - d                               # from here no strip fits: from 2 strips over ``want`` two do
    up = up if up >= least else least
    return up if up <= int(SHARE * above) else 0


def _up(win, low, above: list, px: int):
    """The lowest ``px`` of every area over ``low`` become ``low``'s."""
    strips = []
    for a in above:
        strip = split(win, a, "HORIZONTAL", (px - 0.5) / a.height)
        if strip is not None:
            strip.ui_type = low.ui_type              # (at once: nothing of the view is ever drawn in it)
            strips.append((a, strip))
        yield
    whole = len(strips) == len(above)
    if whole:
        for _a, strip in strips[1:]:
            whole = _join(win, strips[0][1], strip) and whole
            yield
        whole = whole and _join(win, low, strips[0][1])
    if not whole:                                    # Blender refused one: every strip back to where it came from
        for a, strip in strips:
            if _in(win, strip):
                _join(win, a, strip)
                yield
    yield
    return whole


def _down(win, low, above: list, px: int):
    """The highest ``px`` of ``low`` go to the areas over it."""
    rest = split(win, low, "HORIZONTAL", 1.0 - (px - 0.5) / low.height)
    yield
    if rest is None:
        return False
    pairs = []
    for a in above[:-1]:                             # a strip as wide as each of them
        new = split(win, rest, "VERTICAL", (a.x + a.width - rest.x) / rest.width)
        yield
        if new is None:
            break
        left, rest = sorted((rest, new), key=lambda x: x.x)
        pairs.append((a, left))
    pairs.append((above[len(pairs)], rest))
    whole = True
    for a, strip in pairs:
        whole = _join(win, a, strip) and whole
        yield
    for _a, strip in pairs:
        if _in(win, strip):
            _join(win, low, strip)
            yield
    return whole


def move_edge(win, low, height: int, done=None) -> bool:
    """Make ``low`` – a time line, or another area without panels – ``height`` px high, from a timer; the areas over it get
    the rest. ``low`` and they stay the same areas. ``done(height reached)`` at its end. False: nothing was started (no areas
    of the same width over it, or one shown full screen)."""
    if win.screen.show_fullscreen or not over(win, low):
        return False
    place, job = Place(win), object()
    least = STRIP * (bpy.context.preferences.system.ui_scale or 1.0)

    def steps():
        for _ in range(12):
            above = over(win, low)
            px = next_strip(low.height, height, min(a.height for a in above), least) if above else 0
            if not px or not (yield from (_up if px > 0 else _down)(win, low, above, abs(px))):
                return

    _run(job, place, steps(), lambda: done is not None and _in(win, low) and done(low.height))
    return True


def open_low(win, view, height: int, ui_type: str, done=None) -> bool:
    """A new area ``height`` px high (at most half of ``view``) under ``view``."""
    if win.screen.show_fullscreen:
        return False
    new = split(win, view, "HORIZONTAL", min(SHARE, height / max(1, view.height)))
    if new is None:
        return False
    new.ui_type = ui_type

    def steps():
        yield
    _run(object(), Place(win), steps(), lambda: done is not None and _in(win, new) and done(new.height))
    return True


def _run(job, place, steps, end) -> None:
    """One step of ``steps`` per timer tick while the window shows that screen; ``busy`` until it is over."""
    _LATER[job] = place

    def tick():
        try:
            if place.there():
                if not place.shown():
                    return AWAY_S
                next(steps)
                return TICK_S
        except StopIteration:
            _LATER.pop(job, None)
            end()
            return None
        except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
            print("Fresing Render: the edge between two editors was not moved:", exc)
        _LATER.pop(job, None)
        return None

    bpy.app.timers.register(tick, first_interval=TICK_S, persistent=True)


def hold(job, place) -> None:
    """``busy`` until ``release(job)``: a view is being put back in order, nothing else may split it."""
    _LATER[id(job)] = place


def release(job) -> None:
    _LATER.pop(id(job), None)


def busy() -> bool:
    """An area is about to be closed (it rests until nothing in it slides), or a view gets its panels back."""
    return any(place.shown() for place in _LATER.values())


def forget(_dummy=None) -> None:
    """Another project is open: its areas are new ones, at addresses that may have been used before – what is known of the
    old ones goes. (After the load, not before it: a file that cannot be opened leaves everything as it is.) Opened
    without its window layout, the windows and the pieces in them are still there, and so is what is known of them."""
    for place in list(_PLACES):
        place.follow()
    for job in [j for j, place in _LATER.items() if not place.there()]:
        del _LATER[job]
    kept = {key for key, piece in _PIECES.items() if piece["place"] is not None and piece["place"].there()}
    for known in (_PIECES, _DREW, _RESTS):
        for key in [k for k in known if k not in kept]:
            del known[key]


forget = bpy.app.handlers.persistent(forget)


def _drew() -> None:
    area = bpy.context.area
    if area is not None:
        _DREW[area.as_pointer()] = time.monotonic()


def register() -> None:
    if not _DRAW and not bpy.app.background:
        _DRAW.append(bpy.types.SpaceProperties.draw_handler_add(_drew, (), "WINDOW", "POST_PIXEL"))
    if forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.insert(0, forget)


def unregister() -> None:
    while _DRAW:
        bpy.types.SpaceProperties.draw_handler_remove(_DRAW.pop(), "WINDOW")
    if forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(forget)
