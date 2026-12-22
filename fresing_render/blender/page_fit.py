"""The pages of the app's windows follow a resize (task 0821).

An app window's page is a side region of its 3D view (``ops_settings.py``), and a script cannot say "as wide as the
window": Blender keeps a number of px (``ui_left.fit_width``). Every window fitted its page once, while it opened – so a
window resized in its first second, or any time later, kept the old width with an empty view beside it, and the lead
motions window never got its strip of bars (``lead_strip._step`` waited for a page as wide as the window).

Now each drawing of an app window compares its page with the window (three draw handlers; a resize always draws). When
they differ a timer fits it: not while the border is still being dragged (the size must stand still for one look), and
at most ``TRIES`` times for one size, so a width Blender refuses never becomes a loop. Nothing runs while nothing
changes.
"""

from __future__ import annotations

import bpy

SLACK = 6                       # px a page may be narrower than it should be
WAIT = 0.1                      # s between two looks
TRIES = 12                      # looks at one window size
DRAGS = ("SCREEN_OT_region_scale", "SCREEN_OT_area_move")
_DRAW: list = []
_STATE: dict = {}               # window pointer -> {"size": the size looked at, "tries": n, "on": a timer runs}


def _region(area, kind: str):
    return next((r for r in area.regions if r.type == kind), None)


def wanted(win) -> list:
    """[(area, px)]: the toolbar regions of this window that hold a page, and how wide each should be. Empty for a window
    that is still being laid out by its own code, or has none."""
    from . import ops_setup as S
    screen = win.screen
    if screen.get("fr_gear"):
        from . import gear_window as W
        if not W.W.get("laid") or W.window() != win:
            return []
        p = W.parts(win)
        return [(a, a.width - 4) for a in (p["strip"], p["words"]) if a is not None]
    if screen.get("fr_multi") or screen.get("fr_own_gear"):
        from . import multi_window, own_gear_view
        W = multi_window if screen.get("fr_multi") else own_gear_view
        page = W.parts(win)["page"] if W.W.get("laid") and W.window() == win else None
        return [(page, page.width - 4)] if page is not None else []
    if screen.get("fr_maker"):
        from . import maker_window as W
        area = W.area_of(win) if W.W.get("laid") and W.window() == win else None
        return [(area, W.page_px(area))] if area is not None else []
    if any(screen.get(m) for m in (S.SETTINGS_MARK, S.FORM_MARK, S.FIRST_SETUP_MARK, S.MATERIALS_MARK)):
        return [(a, a.width - 4) for a in screen.areas if a.type == "VIEW_3D"][:1]
    return []


def _side_only(win) -> bool:
    """The Set-up window and the output windows: their page is the side panel (``ops_make.fill``)."""
    from . import ops_setup as S
    screen = win.screen
    return bool((screen.get(S.MARK) or screen.get(S.OUTPUT_MARK)) and not screen.get(S.STRIP_SETTLE))


def _off(area, px: int) -> bool:
    """The page is narrower than it should be – or wider: Blender squeezes a page that no longer fits to the area's very
    edge and then draws it empty (measured: 556 px in an area of 556)."""
    tools = _region(area, "TOOLS")
    return bool(tools is not None and area.spaces.active.show_region_toolbar
                and not px - SLACK <= tools.width <= px + 1)


def _no_strip(win) -> bool:
    from . import lead_strip
    return win.screen.get("fr_form") == lead_strip.IDNAME and lead_strip.strip_area(win) is None


def differs(win) -> bool:
    """Does a page of this window not fill the room it should fill (or the strip of bars miss)?"""
    if _side_only(win):
        from . import ops_make
        return ops_make.fill_px(win) is not None
    return any(_off(a, px) for a, px in wanted(win)) or _no_strip(win)


def fit(win) -> bool:
    """One look: fit what differs. True when nothing did."""
    from . import editors, lead_strip, ops_make, ui_left
    if not differs(win):
        return True
    if not editors.settled():
        return False
    if _side_only(win):
        ops_make.fill(win)
        return False
    for area, px in wanted(win):
        if _off(area, px):
            ui_left.fit_width(area, px)
    if _no_strip(win):
        lead_strip.watch()
    return False


def _look(key: int):
    st = _STATE.get(key)
    if st is None:
        return None
    try:
        win = next((w for w in bpy.context.window_manager.windows if w.as_pointer() == key), None)
        if win is None or not marked(win.screen):
            _STATE.pop(key, None)
            return None
        size = (win.width, win.height)
        if any(o.bl_idname in DRAGS for o in win.modal_operators):       # a border in the window is being dragged
            return WAIT
        if st["size"] != size:                       # the border is still being dragged
            st.update(size=size, tries=0)
            return WAIT
        st["tries"] += 1
        if not fit(win) and st["tries"] < TRIES:
            return WAIT
    except Exception as exc:  # noqa: BLE001 - a window works at any width
        print("Fresing Render: a window's page was not fitted:", exc)
        st["tries"] = TRIES
    st["on"] = False
    return None


def marked(screen) -> bool:
    from . import ops_setup as S
    return screen is not None and any(m in screen for m in (S.MARK, S.OUTPUT_MARK) + S.PAGE_MARKS)


def _drew() -> None:
    """A region of a 3D view was drawn (any window: keep it short)."""
    c = bpy.context
    win = c.window
    if win is None or len(c.window_manager.windows) < 2 or not marked(win.screen):
        return
    key, size = win.as_pointer(), (win.width, win.height)
    st = _STATE.setdefault(key, {"size": size, "tries": 0, "on": False})
    if st["on"] or (st["size"] == size and st["tries"] >= TRIES):
        return
    try:
        if not differs(win):
            st["tries"] = 0
            return
    except Exception:  # noqa: BLE001 - a draw handler never breaks drawing
        return
    st["on"] = True
    bpy.app.timers.register(lambda: _look(key), first_interval=WAIT)


def new_window(win) -> None:
    """A window just made may stand at the address of a closed one: nothing known of that one counts for it."""
    _STATE.pop(win.as_pointer(), None)


def forget(_dummy=None) -> None:
    _STATE.clear()


forget = bpy.app.handlers.persistent(forget)


def register() -> None:
    if not _DRAW and not bpy.app.background:
        for kind in ("WINDOW", "TOOLS", "UI"):
            _DRAW.append((bpy.types.SpaceView3D.draw_handler_add(_drew, (), kind, "POST_PIXEL"), kind))
    if forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.insert(0, forget)


def unregister() -> None:
    while _DRAW:
        h, kind = _DRAW.pop()
        bpy.types.SpaceView3D.draw_handler_remove(h, kind)
    if forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(forget)
    _STATE.clear()
