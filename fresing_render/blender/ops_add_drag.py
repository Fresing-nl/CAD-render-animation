"""Press a row of **Add to the animation** (left panel) and drag it onto the time line (task 0856d, study 0601).

``AddDrag`` is the drag without the mouse (the tests drive it): ``over`` = the mouse is over a time line at x, y – the
ghost of ``anim_bars`` shows where the thing lands and what its neighbours become –, ``leave`` = it is not, ``drop`` = let go:
what a click on the row does (``fresing.key_add``), at that moment. Nothing is written before that.

``fresing.add_drag`` has the mouse. The rows are ordinary buttons, and stay it: a click, the tooltip, the right click, a
lesson's Show me are Blender's and ``fresing.key_add``'s. But a button takes the press before any key map and tells nobody
which one it was. So:

- the panel draws a mark in the cell at each row's end; ``_read_rows`` finds them in the panel's pixels, paints them over
  before anybody sees them and keeps each row's place (``core/add_drag.py``). Not while the film plays;
- the mouse comes over the panel (the "Window" key map sees every move): the **watch** starts – the operator runs and
  passes every event on;
- a press on a row: the watch, which is asked before the buttons, takes it. Let go on the row = the click, the same call as
  the button's; moved on = the drag;
- the mouse leaves the panel, or rests for ``REST_S``: the watch ends.

When the marks cannot be read (``OFF``) nothing is watched: the buttons work as before, only the drag is gone.

Study 0601's five rules: the mouse is never held; this operator lives in the window of the press; the release, Esc, the
right button and a second press end it; the press was never Blender's, so its release is not either; an undo or another
project meanwhile ends it without a write (``ops_anim_bars.LIVE``).
"""

from __future__ import annotations

import time

import bpy

from ..core import add_drag as D
from ..core import anim_bars as core
from . import anim_bars, animation, key_states, ops_anim_bars
from . import ops_key_states as K

ROWS: dict = {}              # panel region -> the rows it drew last, in the order of their marks: (row, inset)
BOXES: dict = {}             # panel region -> [(row, box)], read from its pixels at the last draw
WATCH = {"region": 0, "since": 0.0, "held": False}           # the panel region that is watched now (0: none); a row is held
MARKED: set = set()          # panel regions whose last layout holds marks: every draw of theirs paints them over
READ = {"n": 0, "s": 0.0, "worst": 0.0}                      # tests: what finding the rows costs a draw of the panel
OFF = [""]                   # why the rows cannot be found in this session ("" = they can)
STATS = {"moves": 0, "s": 0.0, "worst": 0.0}                 # tests, PC check: what a mouse move of a drag cost
_ICONS: list = [None]
_SHOWN = [""]                # the closed hand and the words in the status bar are on: the workspace that has them
HELD: list = [None]          # (panel region, (kind, name, more)): the row that is held, drawn pressed


# ---------------------------------------------------------------------------
# where the rows are
# ---------------------------------------------------------------------------

def start_list(region) -> None:
    """The panel draws its list from here on (``ui_add_list``)."""
    if region is None or region.type != "TOOLS":
        return
    key = region.as_pointer()
    ROWS[key] = []
    screen = bpy.context.screen
    if not OFF[0] and not bpy.app.background and not (screen is not None and screen.is_animation_playing):
        MARKED.add(key)
    else:
        MARKED.discard(key)
        BOXES.pop(key, None)


def held_row(region) -> tuple | None:
    """The row of this panel that is held, for ``ui_add_list``: it is drawn pressed, as another button – with the one Blender
    had under the mouse its tooltip goes, which would stand over the view during the whole drag."""
    return HELD[0][1] if HELD[0] is not None and region is not None and HELD[0][0] == region.as_pointer() else None


def _icon(i: int, sign: str, ink) -> int:
    if _ICONS[0] is None:
        from bpy.utils import previews
        _ICONS[0] = previews.new()
    pc, key = _ICONS[0], f"{i} {sign} {ink if sign else ''}"
    if key not in pc:
        img = D.cell_image(i, sign, ink)
        p = pc.new(key)                                    # made in memory: ready at the first draw
        for size, pixels in (("icon_size", "icon_pixels_float"), ("image_size", "image_pixels_float")):
            setattr(p, size, (32, 32))
            getattr(p, pixels).foreach_set(img.ravel())
    return pc[key].icon_id


def mark_kw(region, r, icon: str) -> dict:
    """The keyword for the icon in the cell at a row's end: ``icon`` (nothing, the tick or the warning) with the row's mark
    beside it."""
    key = region.as_pointer() if region is not None and region.type == "TOOLS" else 0
    rows = ROWS.get(key)
    if rows is None:
        return {"icon": icon}
    rows.append(r)
    if key in MARKED and len(rows) <= D.MOST:
        try:
            sign = {"CHECKMARK": "ok", "ERROR": "bad"}.get(icon, "")
            ui = bpy.context.preferences.themes[0].user_interface.wcol_regular
            ink = tuple(int(round(c * 255)) for c in ui.text[:3]) if sign != "bad" else (230, 90, 80)
            return {"icon_value": _icon(len(rows) - 1, sign, ink)}
        except Exception as exc:  # noqa: BLE001 - never break a panel over an icon
            _off(exc)
    return {"icon": icon}


def _off(why) -> None:
    MARKED.clear()
    BOXES.clear()
    if not OFF[0]:
        OFF[0] = str(why) or "unknown"
        print("Fresing Render: rows cannot be dragged onto the time line:", OFF[0])
        bpy.app.timers.register(_redraw, first_interval=0.05)                # (the marks in this drawing go)


def _redraw() -> None:
    for w in bpy.context.window_manager.windows:
        for area in w.screen.areas:
            for region in area.regions if area.type == "VIEW_3D" else ():
                if region.type == "TOOLS":
                    region.tag_redraw()


def _scale(region) -> float:
    """px per 1/20 unit in a panel: the UI's scale and the panel's own zoom (Ctrl + wheel)."""
    v = region.view2d
    zoom = (v.view_to_region(1000.0, 0.0, clip=False)[0] - v.view_to_region(0.0, 0.0, clip=False)[0]) / 1000.0
    return anim_bars.scale() * (zoom if 0.2 < zoom < 5.0 else 1.0)


def _read_rows() -> None:
    """After Blender drew the left panel: find the marks, paint them over, keep where each row is."""
    region = bpy.context.region
    key = region.as_pointer() if region is not None else 0
    if key not in MARKED:
        return
    t0 = time.perf_counter()
    try:
        import gpu
        from . import side_look
        s = _scale(region)
        px = side_look._read(region.width)
        rows = ROWS.get(key, [])
        found, m = D.find(px, s, len(rows)), 1 if s >= 1.0 else 2          # (a small icon has soft edges)
        gpu.state.blend_set("NONE")
        for spot in (*found.values(), *D.edges(px, found)):
            x0, y0, x1, y1 = spot
            c = px[(y0 + y1) // 2, D.ground(px, spot, s), :3] / 255.0
            anim_bars._rects([(x0 - m, y0 - m, x1 + 1 + m, y1 + 1 + m)], (*(float(v) for v in c), 1.0))
        full = D.usual_height(found, s)
        BOXES[key] = [(rows[i], D.row_box(px, spot, s, full)) for i, spot in found.items() if i < len(rows)]
        took = time.perf_counter() - t0
        READ.update(n=READ["n"] + 1, s=READ["s"] + took, worst=max(READ["worst"], took))
    except Exception as exc:  # noqa: BLE001 - drawing must never break the panel: the plain buttons from now on
        _off(exc)


def row_at(region, x: float, y: float):
    """((kind, name, more), box) of the row's button under (x, y) of a watched panel region, or None."""
    for r, box in BOXES.get(region.as_pointer(), ()):
        if D.inside(box, x, y):
            more, (x0, y0, x1, y1) = r.more, box
            if r.side:
                cut = D.side_at(box, _scale(region))
                more, x0, x1 = (r.side[1], cut, x1) if x >= cut else (more, x0, cut - 1)
            return (r.kind, r.name, more), (x0, y0, x1, y1)
    return None


# ---------------------------------------------------------------------------
# the drag
# ---------------------------------------------------------------------------

class NoFilm:
    """What a drag is worked out and drawn with while the project has no animation: the empty one a drop would make."""
    name, fps, blocks, blocks_index = "", 25, (), 0

    def __init__(self, scene):
        self.id_data = scene


def time_line_under(window, x: float, y: float, scene, held=None):
    """(window, area, region, x, y in it) of the time line under the mouse – at (x, y) of ``window``, the one of the press –,
    also in another window that shows the same project; None = there is none. ``held``: the area it was over: that one also
    a little past the window's side, so that it scrolls there. Region None: it is folded to its header, nothing can be shown."""
    wins = list(bpy.context.window_manager.windows)
    places = [D.Win(w.as_pointer(), w.x, w.y, w.width, w.height, w.parent.as_pointer() if w.parent else None) for w in wins]
    key = D.window_under(places, window.as_pointer(), x, y)
    past = D.OVER * anim_bars.scale()
    for w in wins:
        if w.scene != scene or w.screen is None:
            continue
        gx, gy = window.x + x - w.x, window.y + y - w.y
        for area in w.screen.areas:
            if not anim_bars.is_timeline(area):
                continue
            side = past if area.as_pointer() == held and not 0 <= gx < w.width else 0.0
            if w.as_pointer() != key and not (side and key is None):
                continue
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is None:
                continue
            if region.height < D.LOW_PX * anim_bars.scale():
                if area.x <= gx < area.x + area.width and gy < area.y + area.height:
                    return w, area, None, 0.0, 0.0
                continue
            rx, ry = gx - region.x, gy - region.y
            if -side <= rx < region.width + side and 0 <= ry < region.height:
                return w, area, region, rx, ry
    return None


class AddDrag:
    """One row held: (``kind``, ``name``, ``more``) as in ``ops_key_states``."""

    def __init__(self, scene, row: tuple):
        self.scene, self.row, self.whole = scene, row, row[0] in K.WHOLE
        self.name = self._name()
        self.film = NoFilm(scene)
        self.at = None                                     # the moment under the mouse (s); None: not over a time line
        self.ghost = self.area = self.entered = None
        self._seen = None                                  # what the kept bars were read from
        self._thing = self._bars = self._rows = self._ends = None

    def _name(self) -> str:
        kind, name, _more = self.row
        if kind == "WEATHER":
            from ..core import weather
            return weather.PRESETS[name][0] if name in weather.PRESETS else name
        return name or {"HOME": "As in the CAD file", "SHOWN": "Everything shown", "TITLE": "Title card",
                        "ENDCARD": "End card", "MUSIC": "Music"}.get(kind, "")

    def _read(self, region, a) -> None:
        """The steps as they are, once – and again when they changed meanwhile (from another window)."""
        sign = (region.as_pointer(), region.height, anim_bars.is_states(self.scene), a.name,
                anim_bars._key(a) if len(a.blocks) else None)
        if sign == self._seen:
            return
        self._seen, self.at = sign, None
        s = self.scene
        self._thing = None if self.whole else K.thing_of(s, *self.row)
        if self._thing is not None and not isinstance(a, NoFilm):
            self._thing = key_states.sized(s, a, self._thing)
        self._bars = anim_bars.drag_bars(s, a) if len(a.blocks) else []
        self._rows = anim_bars.rows_now(region, s, a) if len(a.blocks) else {}
        self._ends = core.ends_of(self._bars)

    def over(self, area, region, x: float, y: float, free: bool = False) -> None:
        """The mouse is over this time line, at x, y of its region. ``free`` (Shift): any frame, no landing places."""
        a = animation.active(self.scene)
        a = self.film if a is None else a
        if self.area != area.as_pointer():
            self.leave()
            self.area, self.entered = area.as_pointer(), x
        self._read(region, a)
        view = anim_bars.View(region, int(a.fps))
        at = core.snap_key(view.seconds_of_x(x), self._ends, K.playhead(self.scene, None if isinstance(a, NoFilm) else a),
                           int(a.fps), view.px_per_s, anim_bars.scale(), free)
        if at != self.at or self.ghost is None:
            self.at = at
            self.ghost = self._ghost(a, at)
            self.ghost.film = self.film
            if region.height - (core.TOP + core.BOTTOM) * anim_bars.scale() < core.ROW_MIN * anim_bars.scale():
                self.ghost.words += f" · {D.NO_ROOM}"
        anim_bars.show_ghost(area, self.ghost, (x, y))

    def _ghost(self, a, at: float):
        if self.whole:
            return anim_bars.Ghost(self._bars, None, at, D.whole_words(*self.row, core.short(at), at * int(a.fps) < 0.5), True,
                                   self._rows)
        try:
            if self._thing is None:
                raise ReferenceError
            got = key_states.preview(self.scene, a, self._thing, at)
            return anim_bars.ghost_new(self.scene, a, self._thing, got, at, self._rows, self._bars,
                                       moves=not anim_bars.is_states(self.scene))
        except ReferenceError:                             # its camera was deleted meanwhile
            self._thing = None
            return anim_bars.Ghost(self._bars, None, at, f"'{self.name}' is not in the project any more", False, self._rows)

    def leave(self) -> None:
        """Not over a time line (any more): no ghost, and letting go does nothing."""
        if self.ghost is not None:
            anim_bars.hide_ghost()
        self.at = self.ghost = self.area = self.entered = None

    def drop(self) -> tuple[bool, str]:
        """Let go: (did something come of it, the words). One undo step, as a click on the row."""
        at = self.at
        self.leave()
        return put(self.scene, self.row, at) if at is not None else (False, "")


class Line:
    """A time line that is nowhere on the screen – area, region and its view in one –, for a drag without a mouse (the tour's
    check, the PC check, the tests): ``x_of(seconds)`` is where to hold it."""
    type = "WINDOW"

    def __init__(self, width: int = 1900, height: int = 200, px_per_frame: float = 7.0, fps: int = 25, key: int = 7):
        self.width, self.height, self.px, self.fps, self.key, self.view2d = width, height, px_per_frame, fps, key, self

    def as_pointer(self) -> int:
        return self.key

    def tag_redraw(self) -> None:
        pass

    def view_to_region(self, x: float, y: float, clip: bool = True) -> tuple:
        return 70.0 + (x - 1.0) * self.px, y

    def x_of(self, seconds: float) -> float:
        return self.view_to_region(1.0 + seconds * self.fps, 0.0)[0]


def held(scene, row: tuple, at: float, line: Line | None = None, free: bool = False) -> AddDrag:
    """A row pressed and dragged to ``at`` seconds of a ``Line``, not let go yet."""
    line, d = line or Line(), AddDrag(scene, row)
    for off in (120, 40, 0):
        d.over(line, line, line.x_of(at) + off, line.height / 2, free)
    return d


def put(scene, row: tuple, at: float = K.PLAYHEAD) -> tuple[bool, str]:
    """What the row's button does, with its undo step."""
    kind, name, more = row
    got = bpy.ops.fresing.key_add("EXEC_DEFAULT", True, kind=kind, name=name, more=more, at=at)
    return "FINISHED" in got, K.SAID.get("text", "")


# ---------------------------------------------------------------------------
# the mouse
# ---------------------------------------------------------------------------

def watched() -> bool:
    """Does the watch run? (Blender ends a modal operator by itself with a new project or a closed window.)"""
    if not WATCH["region"]:
        return False
    if any(o.bl_idname == "FRESING_OT_add_drag" for w in bpy.context.window_manager.windows for o in w.modal_operators):
        return True
    WATCH.update(region=0, held=False)
    return False


def others(window) -> list[str]:
    """The modal operators of a window that something may disturb: all but the watch while no row is held."""
    return [o.bl_idname for o in window.modal_operators if o.bl_idname != "FRESING_OT_add_drag" or WATCH["held"]]


def _hands_off() -> None:
    """The mouse pointer and the status bar as they were."""
    if not _SHOWN[0]:
        return
    space, _SHOWN[0] = bpy.data.workspaces.get(_SHOWN[0]), ""
    if space is not None:                                  # (perhaps not the one that shows now)
        space.status_text_set(None)
    for w in bpy.context.window_manager.windows:
        try:
            w.cursor_modal_restore()
        except (AttributeError, ReferenceError, RuntimeError):
            pass


class FRESING_OT_key_held(bpy.types.Operator):
    """This row is held: let it go on the time line"""

    bl_idname = "fresing.key_held"
    bl_label = "Held"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        return {"CANCELLED"}


class FRESING_OT_add_drag(bpy.types.Operator):
    """Drag a row of Add to the animation onto the time line: a see-through bar shows where it lands and what the steps
    beside it become. Shift = any frame, Esc = stop. Letting go puts it there; Ctrl+Z takes it off again"""

    bl_idname = "fresing.add_drag"
    bl_label = "Drag onto the time line"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        region = context.region
        return region is not None and region.type == "TOOLS" and not OFF[0] and region.as_pointer() in ROWS \
            and context.area is not None and context.area.type == "VIEW_3D" \
            and not (watched() and (WATCH["held"] or WATCH["region"] == region.as_pointer()))
        # (the watch of another window's panel that never heard the mouse leave ends by itself: ``_watch``)

    def invoke(self, context, event):
        """The mouse came over the panel: the watch starts, the move goes on to whatever it is for."""
        region = context.region
        self.key, self.hold, self.live = region.as_pointer(), None, 0
        self.timer = None
        self.last = event.mouse_x, event.mouse_y           # where the mouse was at the last MOVE (see ``modal``)
        WATCH.update(region=self.key, since=time.monotonic())
        self.tick = context.window_manager.event_timer_add(REST_LOOK_S, window=context.window)
        context.window_manager.modal_handler_add(self)
        if self.key not in MARKED:                         # (it was drawn while the film played)
            region.tag_redraw()
        return {"RUNNING_MODAL", "PASS_THROUGH"}

    def modal(self, context, event):
        """One event; whatever goes wrong in it, the drag and the watch are over then and nothing of them stays.

        A press or a release that waited while Blender was busy (a slow redraw) comes with the place the mouse has *now*,
        not the one it happened at: what counts is where the last move before it ended."""
        if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            self.last = event.mouse_x, event.mouse_y
        try:
            return self._drag(context, event) if self.hold is not None else self._watch(context, event)
        except ReferenceError:                             # its scene was removed meanwhile
            self._end(context)
            return {"CANCELLED", "PASS_THROUGH"}
        except Exception:
            self._end(context)
            raise

    # -- the watch: everything goes on, but a press on a row

    def _here(self, context) -> bool:
        region, (x, y) = context.region, self.last
        return region is not None and region.as_pointer() == self.key and region.type == "TOOLS" \
            and 0 <= x - region.x < region.width and 0 <= y - region.y < region.height

    def _watch(self, context, event):
        now = time.monotonic()
        if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            WATCH["since"] = now
        if WATCH["region"] != self.key or OFF[0] or now - WATCH["since"] > D.REST_S or \
                not self._here(context):
            self._end(context)
            return {"CANCELLED", "PASS_THROUGH"}
        if event.type != "LEFTMOUSE" or event.value not in {"PRESS", "DOUBLE_CLICK"} or event.ctrl or event.alt or event.oskey:
            return {"PASS_THROUGH"}
        region = context.region
        got = row_at(region, self.last[0] - region.x, self.last[1] - region.y)
        if got is None:
            return {"PASS_THROUGH"}
        self.row, self.box = got
        if ops_anim_bars.ACTIVE[0] is not None:            # another window's drag that lost its release
            ops_anim_bars._put_back(ops_anim_bars.ACTIVE[0])
        ops_anim_bars.LIVE[0] += 1
        self.live, self.moved, self.been, self.folded = ops_anim_bars.LIVE[0], False, False, False
        self.pressed = self.last
        self.hold = AddDrag(context.scene, self.row)
        WATCH["held"], HELD[0] = True, (self.key, self.row)
        region.tag_redraw()
        return {"RUNNING_MODAL"}

    # -- the drag

    def _drag(self, context, event):
        if self.live != ops_anim_bars.LIVE[0]:             # an undo, another project, a drag in another window
            self._end(context)
            return {"CANCELLED", "PASS_THROUGH"}
        kind, value = event.type, event.value
        if kind in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE", "LEFT_SHIFT", "RIGHT_SHIFT"} or \
                kind == "TIMER" and self.timer is not None:
            self._to(context, event)
            return {"RUNNING_MODAL"}
        if kind == "LEFTMOUSE" and value == "RELEASE":
            return self._let_go(context, event)
        if kind == "LEFTMOUSE" and value in {"PRESS", "DOUBLE_CLICK"}:      # the release was lost: another press
            self._end(context)
            return {"CANCELLED", "PASS_THROUGH"}
        if kind in {"ESC", "RIGHTMOUSE"} and value == "PRESS":
            self._stop(context)
            return self._go_on(context)
        return {"PASS_THROUGH"} if kind.startswith("TIMER") else {"RUNNING_MODAL"}

    def _to(self, context, event) -> None:
        t0 = time.perf_counter()
        x, y = self.last
        if not self.moved:
            far = max(abs(x - self.pressed[0]), abs(y - self.pressed[1]))
            if far < D.START_PX * anim_bars.scale():
                return
            self.moved = True
            self._show(context, False)
        got = time_line_under(context.window, x, y, context.scene, self.hold.area)
        folded = got is not None and got[2] is None
        if folded != self.folded:
            self._show(context, folded)
        if got is None or folded:
            self._no_timer(context)
            self.hold.leave()
        else:
            win, area, region, rx, ry = got
            self.been = True
            if self.hold.area == area.as_pointer():
                self._scroll(context, event, win, area, region, rx)
            self.hold.over(area, region, rx, ry, event.shift)
        took = time.perf_counter() - t0
        STATS.update(moves=STATS["moves"] + 1, s=STATS["s"] + took, worst=max(STATS["worst"], took))

    def _show(self, context, folded: bool) -> None:
        """The mouse pointer and the status bar while a row is held; ``folded``: the time line under the mouse is."""
        self.folded, _SHOWN[0] = folded, context.workspace.name
        context.window.cursor_modal_set("STOP" if folded else "HAND_CLOSED")
        context.workspace.status_text_set(D.FOLDED if folded else D.STATUS.format(name=self.hold.name))

    def _scroll(self, context, event, win, area, region, x: float) -> None:
        """Near the time line's side the frames move on under the mouse, as long as it is held there."""
        px = core.scroll_px(x, region.width, self.hold.entered, anim_bars.scale())
        if not px or px < 0 and anim_bars.View(region, 25).frame_of_x(0.0) <= -12.0:
            self._no_timer(context)
        elif self.timer is None:
            self.timer = context.window_manager.event_timer_add(ops_anim_bars.TICK_S, window=context.window)
        elif event.type == "TIMER":
            with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                bpy.ops.view2d.pan("EXEC_DEFAULT", deltax=int(round(px)), deltay=0)

    def _let_go(self, context, event):
        if self.moved:
            self._to(context, event)
        region, hold = context.region, self.hold
        at_row = region is not None and D.inside(self.box, self.last[0] - region.x, self.last[1] - region.y)
        self._no_timer(context)
        self._let(context)
        if hold.at is not None:
            self._say(*hold.drop())
        elif at_row and not self.been:                     # let go on the row: the click it is without a drag. (Back from
            self._say(*put(context.scene, self.row))       # the time line: someone who changed their mind)
        elif self.folded:
            self._say(False, D.FOLDED)
        return self._go_on(context)

    def _say(self, ok: bool, text: str) -> None:
        if text:
            self.report({"INFO"} if ok else {"WARNING"}, text)

    def _go_on(self, context):
        """After a drag: the watch again when the mouse is over the panel still, else the end. (The event was ours.)"""
        if self._here(context):
            WATCH["since"] = time.monotonic()
            return {"RUNNING_MODAL"}
        self._end(context)
        return {"CANCELLED"}

    def _stop(self, context) -> None:
        """The drag is over, nothing was written."""
        self._no_timer(context)
        hold = self.hold
        if hold is None:
            return
        self._let(context)
        if self.live == ops_anim_bars.LIVE[0]:     # (else what is drawn now is another drag's)
            hold.leave()

    def _let(self, context) -> None:
        """The row is drawn as it was, the mouse pointer and the status bar too."""
        _hands_off()
        self.hold, WATCH["held"], HELD[0] = None, False, None
        _redraw()

    def _end(self, context) -> None:
        """… and the watch too."""
        self._stop(context)
        if self.tick is not None:
            _no_timer(context, self.tick)
            self.tick = None
        if WATCH["region"] == self.key:
            WATCH["region"] = 0

    def _no_timer(self, context) -> None:
        if self.timer is not None:
            _no_timer(context, self.timer)
            self.timer = None

    def cancel(self, context) -> None:
        """Blender ends it itself (its window closes, another project is opened)."""
        self._end(context)


REST_LOOK_S = 1.0            # s between two looks whether the mouse rests


def _no_timer(context, timer) -> None:
    try:
        context.window_manager.event_timer_remove(timer)
    except (ReferenceError, RuntimeError, ValueError):     # its window is gone
        pass


@bpy.app.handlers.persistent
def _fresh(*_args) -> None:
    """Another project: its regions are new ones."""
    WATCH.update(region=0, held=False)
    HELD[0] = None
    for d in (ROWS, BOXES, MARKED):
        d.clear()
    _hands_off()


CLASSES = (FRESING_OT_add_drag, FRESING_OT_key_held)
_KEYMAPS: list = []
_DRAW = [None]


def register() -> None:
    if _DRAW[0] is None:
        _DRAW[0] = bpy.types.SpaceView3D.draw_handler_add(_read_rows, (), "TOOLS", "POST_PIXEL")
    if _fresh not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_fresh)
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_add_drag.bl_idname, "MOUSEMOVE", "ANY")))


def unregister() -> None:
    if _DRAW[0] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW[0], "TOOLS")
        _DRAW[0] = None
    if _fresh in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_fresh)
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()
    _fresh()
    if _ICONS[0] is not None:
        from bpy.utils import previews
        previews.remove(_ICONS[0])
        _ICONS[0] = None
