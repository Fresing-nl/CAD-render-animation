"""The item window (task 0579b2; study 0580's shared window "W0"): one function window that lists a kind of thing –
screens now, cameras next (0580 C1) – grouped, with the picked one's settings and a picture of it under the list.

A kind of thing is a ``Page``; a window that shows it is an operator whose ``invoke`` ends in
``form_window.open(self, context, **item_window.opening(PAGE))`` and whose ``draw`` calls ``draw(self.layout, context,
PAGE)`` – the Exploded-views pattern (``confirm=None``: a window with only Close; Esc and Return close it).

* **Rows** – ``Page.rows(scene)`` gives ``Row``s (group, key, label, note, icon). They are drawn as buttons, one group
  under its title, the picked one pressed in; a click runs ``Page.pick_op`` with the row's key. The rows are kept per
  file state (``panel_cache.state_key`` + ``Page.stamp``) – a big file is never walked at every redraw – and dropped by
  ``changed()`` (the page's own buttons call it) or when the picked row's own text no longer matches.
* **The picked item** – its key is window state only: a plain value here, never saved with the project and never part
  of an undo step (0580's rule: a click must not touch the scene – switching the scene's camera on a click cost 0.8 s /
  7.9 s at 11k / 99k parts). ``Page.draw_picked`` draws its settings.
* **Its picture** – ``Page.picture(scene, key, frame, size)`` -> an (h, w, 4) array (top row first, the screen's
  colours) made in a timer step AFTER the click has drawn, never in a draw; remade when the frame changes and then
  stands still ``STILL`` s, and when ``Page.picture_key`` (what the picture depends on) changes. Shown with
  ``bpy.utils.previews`` (``SIZE`` px, square: the item fitted, ``BACK`` round it), freed at unregister.

Nothing here writes to the project.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

import bpy
import numpy as np

from . import ui

SIZE = 256                 # the picture's side (px)
STILL = 0.3                # the frame must stand still this long before the picture is made again (s)
TICK = 0.12                # the picture timer's step while a window is open (s)
BACK = (0.11, 0.11, 0.11, 1.0)      # round the item in the square picture


@dataclass
class Row:
    group: str                 # the group title the row is listed under ("Control panel · 2 screens")
    key: str                   # the item's handle (the page's own: a screen's key, a camera's name)
    label: str
    note: str = ""             # right of the label (its state)
    icon: str = "NONE"
    ref: tuple = ()            # the page's own way back to the item (plain values only: names, never RNA)


@dataclass
class Page:
    id: str                                        # the window's operator id (its form_window key)
    title: str
    icon: str
    pick_op: str                                   # the operator a row runs, with ``key``
    rows: Callable                                 # rows(scene) -> [Row]
    draw_picked: Callable                          # draw_picked(layout, context, row | None)
    picture: Callable | None = None                # picture(scene, row, frame, size) -> ndarray | None
    picture_key: Callable | None = None            # picture_key(scene, row, frame) -> hashable
    stamp: Callable = lambda scene: ()             # more of the file state the rows depend on
    empty: Callable | str = ""                     # the hint when there are no rows (a text, or a call that gives one)
    width: int = 460
    height: int = 900
    extra: dict = field(default_factory=dict)


PAGES: dict = {}
_PICKED: dict = {}         # page id -> key (window state: not saved, not undone)
_ROWS: dict = {}           # page id -> (state key, [Row])
_PIC: dict = {}            # page id -> {"made": key, "icon": id, "array": ndarray, "f": frame, "since": t, "row": key}
_T = {"on": False}
_COLL = {"c": None}
STATS = {"rows_made": 0, "pictures": 0, "picture_ms": []}


def add_page(page: Page) -> Page:
    PAGES[page.id] = page
    return page


# ---------------------------------------------------------------------------------------------------------------------
# rows and the picked one

def _state(scene, page) -> tuple:
    from . import panel_cache
    try:
        return (panel_cache.state_key(scene), page.stamp(scene))
    except Exception:  # noqa: BLE001 - when unsure, make them again
        return (time.perf_counter(),)


def rows(scene, page: Page) -> list:
    """The page's rows, kept while the file state is the same (plain values: safe across undo)."""
    st = _state(scene, page)
    got = _ROWS.get(page.id)
    if got is None or got[0] != st:
        STATS["rows_made"] += 1
        got = _ROWS[page.id] = (st, list(page.rows(scene)))
    return got[1]


def changed(page_id: str | None = None) -> None:
    """The rows are out of date (a page's own button added, removed or renamed an item): made again at the next draw."""
    for k in ([page_id] if page_id else list(_ROWS)):
        _ROWS.pop(k, None)
        if k in _PIC:
            _PIC[k]["made"] = None
    redraw()


def picked(page: Page, scene=None) -> Row | None:
    """The picked row: the one last clicked, else the first (None without rows)."""
    scene = scene or bpy.context.scene
    rs = rows(scene, page)
    key = _PICKED.get(page.id)
    for r in rs:
        if r.key == key:
            return r
    return rs[0] if rs else None


def pick(page: Page, key: str) -> None:
    """Window state only: no undo step, nothing selected, nothing in the scene changes."""
    _PICKED[page.id] = key
    p = _PIC.setdefault(page.id, {})
    p["since"] = -1.0                      # a new item: its picture at the next timer step, not after STILL
    start_pictures()
    redraw()


def picked_key(page: Page) -> str:
    return _PICKED.get(page.id, "")


# ---------------------------------------------------------------------------------------------------------------------
# the window

def opening(page: Page) -> dict:
    """Call in the window operator's ``invoke`` right before ``form_window.open(self, context, **opening(PAGE))``: the
    rows as the file is now, the picture timer on; returns the window's size, title and icon (a window with only
    Close – Esc and Return close it)."""
    add_page(page)
    _ROWS.pop(page.id, None)
    start_pictures()
    return {"width": page.width, "height": page.height, "title": page.title, "confirm": None, "icon": page.icon}


def is_open(page: Page) -> bool:
    from . import form_window
    try:
        return form_window.is_open(page.id)
    except Exception:  # noqa: BLE001
        return False


def redraw() -> None:
    from . import panels
    try:
        panels.redraw()                    # the windows' pages are drawn in a 3D view's toolbar region
    except Exception:  # noqa: BLE001
        pass


def draw(layout, context, page: Page) -> None:
    """The page: the rows grouped (the picked one pressed in), then the picked item's picture and settings."""
    scene = context.scene
    rs = rows(scene, page)
    if not rs:
        text = page.empty() if callable(page.empty) else page.empty
        ui.hint(layout, context, text or "Nothing here yet.")
        return
    cur = picked(page, scene)
    col = layout.column(align=True)
    group = None
    for r in rs:
        if r.group != group:
            if group is not None:
                col.separator(factor=0.6)
            group = r.group
            col.label(text=r.group)
        row = col.row(align=True)
        op = row.operator(page.pick_op, text=r.label, icon=r.icon, depress=(cur is not None and r.key == cur.key))
        op.key = r.key
        if r.note:
            sub = row.row(align=True)
            sub.alignment = "RIGHT"
            sub.ui_units_x = 6.5
            sub.label(text=r.note)
    ui.gap(layout)
    if page.picture is not None:
        draw_picture(layout, context, page, cur)
    page.draw_picked(layout, context, cur)


def draw_picture(layout, context, page: Page, row: Row | None) -> None:
    box = layout.box()
    p = _PIC.get(page.id) or {}
    icon = p.get("icon") or 0
    if row is not None and page.picture_key is not None:
        try:
            want = page.picture_key(context.scene, row, int(context.scene.frame_current))
        except Exception:  # noqa: BLE001
            want = None
        if want != p.get("made"):
            start_pictures()                    # made in a timer step, after this draw
    if row is None or not icon or p.get("row") != row.key:
        col = box.column()
        col.scale_y = 4.0
        col.label(text="Making the picture…" if row is not None else "", icon="TIME" if row is not None else "NONE")
        return
    width = getattr(getattr(context, "region", None), "width", 400) or 400
    scale = max(4.0, min(14.0, width / (20.0 * _ui_scale()) - 2.0))
    box.template_icon(icon_value=icon, scale=scale)
    box.label(text=f"Frame {p.get('f', context.scene.frame_current)}: what it shows then", icon="IMAGE_DATA")


def _ui_scale() -> float:
    try:
        return float(bpy.context.preferences.system.ui_scale) or 1.0
    except Exception:  # noqa: BLE001
        return 1.0


# ---------------------------------------------------------------------------------------------------------------------
# the picture

def fit_square(img: np.ndarray | None, aspect: float, size: int = SIZE) -> np.ndarray:
    """A square (size x size x 4) picture, top row first: ``img`` (top row first, any size) drawn into a rectangle of
    ``aspect`` (w / h) as large as fits, ``BACK`` round it. ``img`` None: a black rectangle."""
    out = np.empty((size, size, 4), np.float32)
    out[:] = BACK
    aspect = max(1e-3, float(aspect))
    w, h = (size, max(1, round(size / aspect))) if aspect >= 1 else (max(1, round(size * aspect)), size)
    x0, y0 = (size - w) // 2, (size - h) // 2
    if img is None:
        out[y0:y0 + h, x0:x0 + w] = (0, 0, 0, 1)
        return out
    ih, iw = img.shape[:2]
    ys = np.minimum(ih - 1, (np.arange(h) + 0.5) * ih / h).astype(int)
    xs = np.minimum(iw - 1, (np.arange(w) + 0.5) * iw / w).astype(int)
    out[y0:y0 + h, x0:x0 + w] = img[ys][:, xs]
    out[y0:y0 + h, x0:x0 + w, 3] = 1.0
    return out


def _coll():
    if _COLL["c"] is None:
        import bpy.utils.previews
        _COLL["c"] = bpy.utils.previews.new()
    return _COLL["c"]


def _icon(name: str, img: np.ndarray) -> int:
    """A preview icon of a square picture (top row first); 0 where there are no icons (a background run)."""
    try:
        c = _coll()
        p = c.get(name) or c.new(name)
        px = img.shape[0]
        flat = np.ascontiguousarray(img[::-1], np.float32)          # Blender's pictures start at the bottom row
        p.image_size = (px, px)
        p.image_pixels_float.foreach_set(flat.ravel())
        p.icon_size = (px, px)
        p.icon_pixels_float.foreach_set(flat.ravel())
        return p.icon_id
    except Exception:  # noqa: BLE001 - background: no icons
        return 0


def make_picture(page: Page, scene=None, row: Row | None = None, frame: int | None = None) -> np.ndarray | None:
    """Make the picked item's picture now (the timer's work; tests call it): stored for the next draw."""
    scene = scene or bpy.context.scene
    row = row or picked(page, scene)
    if row is None or page.picture is None:
        return None
    f = int(scene.frame_current if frame is None else frame)
    t = time.perf_counter()
    img = page.picture(scene, row, f, SIZE)
    ms = (time.perf_counter() - t) * 1000.0
    STATS["pictures"] += 1
    STATS["picture_ms"] = (STATS["picture_ms"] + [ms])[-20:]
    p = _PIC.setdefault(page.id, {})
    p.update(made=page.picture_key(scene, row, f) if page.picture_key else (row.key, f), row=row.key, f=f, array=img)
    p["icon"] = _icon(page.id, img) if img is not None else 0
    redraw()
    return img


def start_pictures() -> None:
    if _T["on"] or bpy.app.background:
        return
    _T["on"] = True
    bpy.app.timers.register(_tick, first_interval=0.05)


def _playing() -> bool:
    try:
        return bool(bpy.context.screen and bpy.context.screen.is_animation_playing)
    except Exception:  # noqa: BLE001
        return False


def _tick():
    """While a page's window is open: its picture follows the frame (once it stands still) and its settings."""
    try:
        scene = bpy.context.scene
        any_open = False
        for page in list(PAGES.values()):
            if page.picture is None or not is_open(page):
                continue
            any_open = True
            if _playing():
                continue
            p = _PIC.setdefault(page.id, {})
            f = int(scene.frame_current)
            now = time.perf_counter()
            if p.get("f_seen") != f:
                p["f_seen"] = f
                if p.get("since", 0.0) >= 0.0:
                    p["since"] = now           # moved: wait until it stands still
            if p.get("since", -1.0) >= 0.0 and now - p["since"] < STILL:
                continue
            row = picked(page, scene)
            if row is None:
                continue
            want = page.picture_key(scene, row, f) if page.picture_key else (row.key, f)
            if want != p.get("made"):
                make_picture(page, scene, row, f)
            p["since"] = 0.0
        if not any_open:
            _T["on"] = False
            return None
    except Exception as exc:  # noqa: BLE001 - a picture must never stop the app
        print("Fresing item window picture:", exc)
    return TICK


def forget() -> None:
    """Another project: no picked item, no rows, no pictures from the one before."""
    _PICKED.clear()
    _ROWS.clear()
    _PIC.clear()


def unregister() -> None:
    try:
        if bpy.app.timers.is_registered(_tick):
            bpy.app.timers.unregister(_tick)
    except Exception:  # noqa: BLE001
        pass
    _T["on"] = False
    forget()
    if _COLL["c"] is not None:
        import bpy.utils.previews
        try:
            bpy.utils.previews.remove(_COLL["c"])
        except Exception:  # noqa: BLE001
            pass
        _COLL["c"] = None
