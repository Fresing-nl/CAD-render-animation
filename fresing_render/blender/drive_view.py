"""Paths in the main 3D view, changed with **no button first** (task 0846c) – for everything that goes along a line: the drives
of 4 Motion > Drive along a path, a ship's course (0839e).

* the mouse over a line or a dot says what it is; the outline of the thing stands there as it will be on its way;
* press on a point and drag it; press on the line: a new point there, dragged on; press on a speed or heading dot and drag:
  it goes along the line, the **wheel** over it changes its value;
* **X** or Delete takes the dot under the mouse away, a **right click** opens a short menu (stop here, a speed dot …);
* where the thing cannot follow the path its real way is drawn beside it, with the reason at the place.

**One undo step per edit**, pushed at its end (``ops_panels.undo_step``; no ``UNDO`` flag, task 0565). Nothing is written
before that: a drag works on a copy, Esc drops it. Nothing here is saved.

A lane gives a ``Source``
    ``SOURCES.append(MySource())`` at ``register()``. ``shown(context)`` -> the ``Line``\\ s to draw now (asked at every mouse move
    and every redraw: keep them), ``work(context, line)`` -> a ``Work`` on a copy, whose methods change the copy and give its new
    ``Line``. A refusal is a ``ValueError`` whose text is a sentence: it is said beside the mouse, the line stays as it was.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import bpy
import numpy as np

from ..core import colours as C
from . import hover as pick_hover

POINT_PX = 11                    # px: the mouse this near a dot is over it
LINE_PX = 8                      # … this near the line
CLICK_PX = 4                     # less than this between press and release = a click
WHEEL_REST = 0.8                 # s after the last notch the value is kept
BUDGET = 0.012                   # s per event for the real way while something moves

SOURCES: list = []
STATE: dict = {"hover": None, "hold": None, "mouse": (0, 0), "said": "", "bad": False, "menu": None, "tool": None}
STATS: dict = {}
_H: list = []
_KEYS: list = []


# ------------------------------------------------------------------------------------------------- what a lane gives

@dataclass
class Dot:
    """One dot. ``id`` is the source's own; ``kind`` "point" (dragged over the ground), "stop" (a point where it stands),
    "speed" / "heading" (dragged along the line, wheel = value). ``row`` = where on ``Line.way`` it sits (2.5 = between)."""
    id: tuple
    kind: str
    at: tuple                     # world x, y, z
    row: float
    label: str = ""               # always drawn beside it: "12 km/h"
    text: str = ""                # said when the mouse is over it


@dataclass
class Line:
    """A path as it is drawn. ``way`` (n, 3) in the world; ``breaks`` = rows where a new piece starts (no line to it)."""
    key: str
    way: np.ndarray
    dots: list = field(default_factory=list)
    active: bool = True           # its dots show and can be taken hold of
    title: str = ""
    breaks: tuple = ()
    real: list = field(default_factory=list)       # [(m, 3)] stretches of the real way that leave the path
    notes: list = field(default_factory=list)      # [((x, y, z), text)] beside them
    heads: bool = True            # small arrow heads along it: which way it goes
    foot: str = ""                # the line under the texts: "142 m · 36 s"
    tight: list = field(default_factory=list)      # [(m, 3)] stretches that cannot be gone: drawn red over the path (task 0879b)


class Work:
    """One edit on a copy. Every method that changes gives nothing back and leaves ``line`` new; ``ValueError`` = refused."""
    line: Line
    name = "Change a path"        # the undo step

    def move(self, dot: Dot, at) -> Dot: raise NotImplementedError              # a point to a place on the ground
    def slide(self, dot: Dot, row: float) -> Dot: raise NotImplementedError     # a dot along the line
    def turn(self, dot: Dot, notches: int, fine: bool) -> Dot: raise NotImplementedError      # the wheel
    def add(self, row: float) -> Dot: raise NotImplementedError                 # a new point on the line
    def delete(self, dot: Dot) -> None: raise NotImplementedError
    def rest(self, budget: float) -> bool: return True    # works on the real way; True = nothing left to do
    def keep(self, context) -> None: raise NotImplementedError                  # into the project (the undo step is ours)
    def ground(self, origin, direction): return None      # where the mouse meets what it moves over: (x, y, z) or None


class Source:
    def shown(self, context) -> list: return []
    def work(self, context, line: Line) -> Work: raise NotImplementedError
    def pick(self, context, line: Line, dot: Dot | None) -> None: pass          # a click: its values show in the panel
    def outline(self, context, line: Line, row: float): return None             # (k, 3) round the thing at that place
    def words(self, context, line: Line, dot: Dot | None, row: float) -> list: return []        # beside the mouse
    def menu(self, layout, context, line: Line, dot: Dot | None, row: float) -> None: pass


# ------------------------------------------------------------------------------------------------- what is under it

def _locked() -> bool:
    from . import lock
    return bool(lock.ON[0])


def _quiet(context) -> bool:
    """Nothing to take hold of now: another project state, the Client view, a film that plays."""
    scene = context.scene
    if scene is None or getattr(scene, "fresing", None) is None or _locked():
        return True
    screen = getattr(context, "screen", None)
    return bool(getattr(screen, "is_animation_playing", False)) or context.mode != "OBJECT"


def lines(context) -> list:
    """[(source, line)] shown now."""
    out = []
    for src in SOURCES:
        try:
            out += [(src, ln) for ln in src.shown(context)]
        except Exception as exc:  # noqa: BLE001 - one source less, the view goes on
            _once("the paths could not be shown", exc)
    return out


def _once(what: str, exc) -> None:
    if STATS.get(what) != str(exc):
        STATS[what] = str(exc)
        print(f"Fresing Render: {what}:", exc)


def view(context) -> tuple:
    """(window, area, region) of the main 3D view."""
    from . import ops_setup
    return ops_setup.main_view(context)


def _here(context, event):
    """The main view's region when the mouse is over its picture, else None."""
    win, area, region = view(context)
    if region is None or win != context.window:
        return None
    x, y = event.mouse_x, event.mouse_y
    if not (region.x <= x < region.x + region.width and region.y <= y < region.y + region.height):
        return None
    for r in area.regions:                                # a side panel or header over the picture
        if r.type != "WINDOW" and r.width > 1 and r.height > 1 and r.x <= x < r.x + r.width \
                and r.y <= y < r.y + r.height and r.type not in ("HUD", "XR"):
            return None
    return region


def rv3d_of(area):
    return area.spaces.active.region_3d if area is not None and area.spaces.active is not None else None


def pixels(region, rv3d, P) -> np.ndarray:
    """(n, 2) region pixels of world points; nan behind the eye."""
    P = np.asarray(P, float).reshape(-1, 3)
    M = np.array(rv3d.perspective_matrix, float)
    q = P @ M[:3, :3].T + M[:3, 3]
    w = P @ M[3, :3] + M[3, 3]
    with np.errstate(divide="ignore", invalid="ignore"):
        s = (q[:, :2] / w[:, None] * 0.5 + 0.5) * (region.width, region.height)
    s[w <= 1e-6] = np.nan
    return s


def nearest(px: np.ndarray, m, breaks=()) -> tuple:
    """(row, distance in px) of the place on a drawn line nearest to the mouse ``m``; (0, inf) when none shows."""
    if len(px) < 2:
        return 0.0, math.inf
    a, d = px[:-1], np.diff(px, axis=0)
    L = (d * d).sum(1)
    t = np.clip(((np.asarray(m, float) - a) * d).sum(1) / np.where(L > 1e-12, L, 1.0), 0.0, 1.0)
    e = np.hypot(*(a + d * t[:, None] - m).T)
    e = np.where(np.isfinite(e), e, np.inf)
    for b in breaks:
        if 0 < b <= len(e):
            e[b - 1] = np.inf
    i = int(np.argmin(e))
    return i + float(t[i]), float(e[i])


def find(shown, region, rv3d, m) -> tuple | None:
    """(source, line, dot or None, row) under region pixel ``m``: a dot first, then a line; the active line before others."""
    if rv3d is None:
        return None
    for src, ln in sorted(shown, key=lambda q: not q[1].active):
        if ln.active and ln.dots:
            px = pixels(region, rv3d, [d.at for d in ln.dots])
            e = np.hypot(*(px - m).T)
            e = np.where(np.isfinite(e), e, np.inf)
            # a speed or heading dot on a point: the smaller one lies on top
            e = e - np.array([0.0 if d.kind in ("point", "stop") else 2.0 for d in ln.dots])
            i = int(np.argmin(e))
            if e[i] <= POINT_PX * _scale():
                return src, ln, ln.dots[i], ln.dots[i].row
    for src, ln in sorted(shown, key=lambda q: not q[1].active):
        row, e = nearest(pixels(region, rv3d, ln.way), m, ln.breaks)
        if e <= LINE_PX * _scale():
            return src, ln, None, row
    return None


def _scale() -> float:
    return bpy.context.preferences.system.ui_scale or 1.0


def place_at(way: np.ndarray, row: float) -> tuple:
    i = int(min(max(math.floor(row), 0), len(way) - 2)) if len(way) > 1 else 0
    f = row - i
    p = way[i] + (way[min(i + 1, len(way) - 1)] - way[i]) * f
    return float(p[0]), float(p[1]), float(p[2])


def _in_area(context):
    got = STATE["hover"]
    if got is None or not STATE.get("hover_area"):
        return got
    return got if context.area and context.area.as_pointer() == STATE["hover_area"] else None


def _set_hover(got, area=None) -> None:
    was = STATE["hover"]
    same = (was is None) == (got is None) and (got is None or (was[1].key, was[2] and was[2].id, was[3])
                                               == (got[1].key, got[2] and got[2].id, got[3]))
    old = STATE.get("hover_area") if was is not None else None
    key = area.as_pointer() if got is not None and area is not None else None
    STATE.update(hover=got, hover_area=key)
    if not same or old != key:
        STATE["said"], STATE["bad"] = "", False
        from .redraw import regions
        if key:
            regions(area, "WINDOW")
        if old and old != key:
            for win in bpy.context.window_manager.windows:
                for other in win.screen.areas:
                    if other.as_pointer() == old and other.type == "VIEW_3D":
                        regions(other, "WINDOW")


def look(context, event):
    """One mouse move."""
    got = None
    if not _quiet(context) and STATE["hold"] is None and pick_hover._S.get("op") is None and not _busy():
        shown = lines(context)
        if shown:
            region = _here(context, event)
            if region is not None:
                _w, area, _r = view(context)
                STATE["mouse"] = (event.mouse_x - region.x, event.mouse_y - region.y)
                got = find(shown, region, rv3d_of(area), STATE["mouse"])
    _set_hover(got, area if got is not None else None)
    return got


def _busy() -> bool:
    """Something else holds the mouse: a drag over the ground, a path being drawn."""
    from . import ops_ground_drag
    return ops_ground_drag.RUNNING["op"] is not None or STATE.get("tool") is not None


def under(context):
    """What the mouse is over in the main view: (source, line, dot, row) or None. The app's own X and right-click menu ask this
    in their poll (which add-on key Blender looks at first is not ours to say)."""
    got = _in_area(context)
    if got is None or _quiet(context) or context.area is None or context.area != view(context)[1]:
        return None
    return got


def redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in wm.windows if wm is not None else ():
        for a in win.screen.areas:
            if a.type == "VIEW_3D":
                a.tag_redraw()


def say(text: str, bad: bool = False) -> None:
    STATE["said"], STATE["bad"] = " ".join(str(text).split()), bad


# -------------------------------------------------------------------------------------------------------- one edit

class Hold:
    """A dot in the hand (``mode`` "point" over the ground, "line" along the line, "wheel"). Plain Python: the drawing reads
    it, and Blender frees an operator by itself."""

    def __init__(self, context, src, line, dot, row, mode: str):
        self.src, self.mode, self.row = src, mode, row
        self.area = view(context)[1]
        self.work = src.work(context, line)
        self.dot = dot
        self.changed = False
        self.pressed = None
        self.off = np.zeros(2)                             # the dot against the ground under the press
        self.at = time.perf_counter()

    @property
    def line(self) -> Line:
        return self.work.line

    def _do(self, fn, *args) -> bool:
        try:
            got = fn(*args)
        except ValueError as exc:
            say(exc, bad=True)
            return False
        if got is not None:
            self.dot, self.row = got, got.row
        self.changed = True
        say("")
        return True

    def to(self, region, m) -> None:
        """The mouse went to region pixel ``m``."""
        rv3d = rv3d_of(self.area)
        if rv3d is None:
            return
        if self.mode == "point":
            from bpy_extras import view3d_utils
            o = view3d_utils.region_2d_to_origin_3d(region, rv3d, m)
            v = view3d_utils.region_2d_to_vector_3d(region, rv3d, m)
            g = self.work.ground(np.array(o, float), np.array(v, float))
            if g is not None:
                self._do(self.work.move, self.dot, (g[0] + self.off[0], g[1] + self.off[1], g[2]))
        else:
            row, _e = nearest(pixels(region, rv3d, self.line.way), m, self.line.breaks)
            self._do(self.work.slide, self.dot, row)

    def notch(self, n: int, fine: bool) -> None:
        self.at = time.perf_counter()
        self._do(self.work.turn, self.dot, n, fine)

    def keep(self, context) -> bool:
        """Into the project with one undo step; False = there was nothing to keep."""
        if not self.changed:
            return False
        from .ops_panels import undo_step
        self.work.keep(context)
        undo_step(self.work.name)
        return True


def edit(context, src, line, change, name: str = "") -> bool:
    """One edit at once (X, the menu, the panel): ``change(work)``, kept with its undo step. A refusal is said."""
    try:
        w = src.work(context, line)
        change(w)
        if name:
            w.name = name
        w.keep(context)
    except ValueError as exc:
        say(exc, bad=True)
        redraw()
        return False
    from .ops_panels import undo_step
    undo_step(w.name)
    STATE["hover"] = None
    say("")
    redraw()
    return True


# ------------------------------------------------------------------------------------ the operators the keymap starts

class FRESING_OT_path_hover(bpy.types.Operator):
    """Says what the path under the mouse is and what a press on it does"""
    bl_idname = "fresing.path_hover"
    bl_label = "Path under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return bool(SOURCES) and getattr(context.scene, "fresing", None) is not None

    def invoke(self, context, event):
        try:
            look(context, event)
        except Exception as exc:  # noqa: BLE001 - a mouse move never stops the app
            _once("the path under the mouse was not found", exc)
        return {"PASS_THROUGH"}


class _Held:
    """What the two modals share."""

    def _start(self, context, h):
        self.h = h
        pick_hover.watch(self)
        STATE["hold"] = h
        STATE["hover"] = None
        self._timer = context.window_manager.event_timer_add(0.05, window=context.window)
        context.window_manager.modal_handler_add(self)
        redraw()
        return {"RUNNING_MODAL"}

    def _end(self, context, how: set) -> set:
        timer, self._timer = self._timer, None
        if timer is not None:
            context.window_manager.event_timer_remove(timer)
        if STATE["hold"] is self.h:
            STATE.update(hold=None, hover=None)
        redraw()
        return how

    def _keep(self, context, out: set) -> set:
        h = self.h
        try:
            h.keep(context)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
        return self._end(context, out)

    def cancel(self, context):
        if STATE["hold"] is self.h:
            STATE.update(hold=None, hover=None)

    def _gone(self, event) -> str:
        asked = pick_hover.undo_asked(self, event)
        if asked != "done" and STATE["hold"] is not self.h:
            return "done"
        try:
            self.h.area.spaces.active.region_3d
        except (ReferenceError, AttributeError):
            return "done"
        return asked


class FRESING_OT_path_grab(_Held, bpy.types.Operator):
    """Press on a path's dot and drag it; press on the line for a new point there"""
    bl_idname = "fresing.path_grab"
    bl_label = "Drag a path's dot"
    bl_options = set()                       # no UNDO: the end pushes its own step (task 0565)

    @classmethod
    def poll(cls, context):
        return under(context) is not None

    def invoke(self, context, event):
        try:
            got = look(context, event)               # (a press without a move before it: a tablet, a new view)
            if got is None:
                return {"PASS_THROUGH"}
            src, line, dot, row = got
            if not line.active:                      # another path: a click picks it
                src.pick(context, line, None)
                redraw()
                return {"FINISHED"}
            # A section slides like a speed key. Ship turns and holds stay at their ground position.
            slide = dot is not None and dot.kind in ("speed", "heading") and dot.id[:1] not in (("turn",), ("stand",))
            h = Hold(context, src, line, dot, row, "line" if slide else "point")
            h.pressed = (event.mouse_x, event.mouse_y)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        except Exception as exc:  # noqa: BLE001 - then the click is somebody else's
            _once("the path was not taken hold of", exc)
            return {"PASS_THROUGH"}
        return self._start(context, h)

    def modal(self, context, event):
        h, t = self.h, event.type
        gone = self._gone(event)
        if gone:
            return self._end(context, pick_hover.passed(gone))
        if event.value == "PRESS" and t in {"ESC", "RIGHTMOUSE"}:
            return self._end(context, {"CANCELLED"})
        region = next((r for r in h.area.regions if r.type == "WINDOW"), None)
        m = (event.mouse_x - region.x, event.mouse_y - region.y)
        if t == "LEFTMOUSE" and event.value == "RELEASE":
            if not h.changed:                        # a click: its values show in the panel
                line = h.line
                h.src.pick(context, line, h.dot)
                return self._end(context, {"FINISHED"})
            h.src.pick(context, h.line, h.dot)
            return self._keep(context, {"FINISHED"})
        if t in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            STATE["mouse"] = m
            if not h.changed and math.dist(h.pressed, (event.mouse_x, event.mouse_y)) < CLICK_PX * _scale():
                return {"RUNNING_MODAL"}
            if t == "MOUSEMOVE":
                if h.dot is None:                    # pressed on the line: a new point, dragged on
                    if not h._do(h.work.add, h.row):
                        return {"RUNNING_MODAL"}
                h.to(region, m)
                redraw()
        if t == "TIMER" and h.changed and not h.work.rest(BUDGET):
            redraw()
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM"} or t.startswith("NDOF"):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}


class FRESING_OT_path_wheel(_Held, bpy.types.Operator):
    """The mouse wheel over a path's dot changes its value: a speed, an angle, how long it stands"""
    bl_idname = "fresing.path_wheel"
    bl_label = "Turn a path's dot"
    bl_options = set()                       # no UNDO: its end pushes one step for all the notches

    @classmethod
    def poll(cls, context):
        got = under(context)
        return got is not None and got[2] is not None and got[2].kind != "point"

    def invoke(self, context, event):
        src, line, dot, row = under(context)
        try:
            h = Hold(context, src, line, dot, row, "wheel")
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        h.pressed = (event.mouse_x, event.mouse_y)
        h.notch(1 if event.type == "WHEELUPMOUSE" else -1, event.shift)
        return self._start(context, h)

    def modal(self, context, event):
        h, t = self.h, event.type
        gone = self._gone(event)
        if gone == "done":
            return self._end(context, {"CANCELLED"})
        if gone == "key":                            # Ctrl+Z right after the wheel: the notches are one step, taken back by it
            return self._keep(context, {"FINISHED", "PASS_THROUGH"})
        if t == "ESC" and event.value == "PRESS":
            return self._end(context, {"CANCELLED"})
        if t in {"WHEELUPMOUSE", "WHEELDOWNMOUSE"}:
            h.notch(1 if t == "WHEELUPMOUSE" else -1, event.shift)
            redraw()
            return {"RUNNING_MODAL"}
        if t == "TIMER":
            if not h.work.rest(BUDGET):
                redraw()
            if time.perf_counter() - h.at > WHEEL_REST:
                return self._keep(context, {"FINISHED"})
            return {"PASS_THROUGH"}
        if t in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"} and math.dist(h.pressed, (event.mouse_x, event.mouse_y)) \
                <= POINT_PX * _scale() or event.value in {"RELEASE", "NOTHING"} and t not in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            return {"PASS_THROUGH"}
        return self._keep(context, {"FINISHED", "PASS_THROUGH"})


class FRESING_OT_path_delete(bpy.types.Operator):
    """Takes the path's dot under the mouse away"""
    bl_idname = "fresing.path_delete"
    bl_label = "Delete a path's dot"
    bl_options = set()                       # ``edit`` pushes the step

    @classmethod
    def poll(cls, context):
        got = under(context)
        return got is not None and got[2] is not None

    def invoke(self, context, _event):
        src, line, dot, _row = under(context)
        return {"FINISHED"} if edit(context, src, line, lambda w: w.delete(dot), "Delete a dot") else {"CANCELLED"}


class FRESING_OT_path_menu(bpy.types.Operator):
    """What can be done at this place of the path: stop here, a speed dot, delete"""
    bl_idname = "fresing.path_menu"
    bl_label = "Path"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        got = under(context)
        return got is not None and got[1].active

    def invoke(self, context, _event):
        src, line, dot, row = STATE["menu"] = under(context)

        def draw(menu, ctx):
            menu.layout.operator_context = "EXEC_DEFAULT"
            src.menu(menu.layout, ctx, line, dot, row)
        context.window_manager.popup_menu(draw, title=(dot.text if dot is not None else "") or line.title or "Path")
        return {"FINISHED"}


# ------------------------------------------------------------------------------------------------------ the drawing

def _c() -> dict:
    """The drawing's colours: the app's line, the highlight, and two of its own that read on any ground."""
    from ..core import ui_colours as U
    from . import ui_colours
    p = ui_colours.palette()
    g = p.ground
    return {"line": C.floats(p.app.line), "hot": C.floats(p.highlight.line),
            "real": U.pick(g, (1.0, 0.55, 0.1), (0.85, 0.35, 0.0)), "stop": U.pick(g, (1.0, 0.35, 0.3), (0.8, 0.1, 0.1)),
            "speed": U.pick(g, (0.35, 0.9, 0.5), (0.0, 0.5, 0.2)), "heading": U.pick(g, (0.95, 0.85, 0.3), (0.6, 0.45, 0.0))}


def _strip(sh, pts, col, width, alpha=1.0) -> None:
    from gpu_extras.batch import batch_for_shader
    pts = np.asarray(pts, np.float32)
    if len(pts) < 2:
        return
    b = batch_for_shader(sh, "LINE_STRIP", {"pos": pts})
    for w, c in ((width + 2.5, (0.0, 0.0, 0.0, 0.4 * alpha)), (width, (*col, alpha))):
        sh.uniform_float("lineWidth", w * _scale())
        sh.uniform_float("color", c)
        b.draw(sh)


def _dots(pts, col, size) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    if not len(pts):
        return
    sh = gpu.shader.from_builtin("POINT_UNIFORM_COLOR")
    b = batch_for_shader(sh, "POINTS", {"pos": np.asarray(pts, np.float32)})
    for w, c in ((size + 4.0, (0.0, 0.0, 0.0, 0.8)), (size, (*col, 1.0))):
        gpu.state.point_size_set(w * _scale())
        sh.uniform_float("color", c)
        b.draw(sh)
    gpu.state.point_size_set(1.0)


def _now(context) -> tuple:
    """([(source, line)], held) as it is drawn now: the one in the hand instead of the project's."""
    h = STATE["hold"]
    shown = lines(context)
    if h is not None:
        shown = [(s, ln) for s, ln in shown if ln.key != h.line.key] + [(h.src, h.line)]
    tool = STATE.get("tool")
    if tool is not None and tool.line is not None:
        shown.append((None, tool.line))
    return shown, h


def _drawn(context) -> bool:
    scene = context.scene
    if not (SOURCES or STATE.get("tool")) or scene is None or getattr(scene, "fresing", None) is None or _locked():
        return False
    if context.area is None or context.area != view(context)[1]:
        return False
    sp = context.space_data
    return bool(sp is None or sp.overlay.show_overlays)


def draw_view() -> None:
    ctx = bpy.context
    try:
        if not _drawn(ctx):
            return
        shown, h = _now(ctx)
        if not shown:
            return
        import gpu
        col = _c()
        region = ctx.region
        sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
        sh.uniform_float("viewportSize", (region.width, region.height))
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        over = _in_area(ctx)
        for src, ln in shown:
            cut = [0, *[b for b in ln.breaks if 0 < b < len(ln.way)], len(ln.way)]
            for a, b in zip(cut[:-1], cut[1:]):
                _strip(sh, ln.way[a:b], col["line"], 2.0 if ln.active else 1.2, 1.0 if ln.active else 0.55)
            for r in ln.real:
                _strip(sh, r, col["real"], 2.0)
            for r in ln.tight:
                _strip(sh, r, col["stop"], 4.0)
            for arrow in arrows(ln):
                _strip(sh, arrow, col["line"], 1.6, 1.0 if ln.active else 0.55)
            if not ln.active:
                continue
            for kind, size in (("point", 8.0), ("stop", 10.0), ("heading", 7.0), ("speed", 7.0)):
                c = col["line"] if kind == "point" else col[kind]
                _dots([d.at for d in ln.dots if d.kind == kind], c, size)
            hot = h.dot if h is not None and h.line is ln else (over[2] if over is not None and over[1].key == ln.key else None)
            if hot is not None:
                _dots([hot.at], col["hot"], 11.0)
        at = (h.src, h.line, h.row) if h is not None and h.changed else (over[0], over[1], over[3]) if over is not None else None
        if at is not None and at[1].active and at[0] is not None:
            ring = at[0].outline(ctx, at[1], at[2])
            if ring is not None and len(ring):
                _strip(sh, ring, col["hot"], 1.6)
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 – a drawing never breaks the view
        _once("the paths could not be drawn", exc)


def arrows(ln: Line, most: int = 24) -> list:
    """Small arrow heads along the line: which way it goes. World points (3, 3) each."""
    if len(ln.way) < 3 or not ln.heads:
        return []
    d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(ln.way, axis=0), axis=1))]
    if d[-1] <= 0:
        return []
    gap = max(d[-1] / most, min(3.0, d[-1] / 3.0))
    out = []
    for s in np.arange(0.5 * gap, d[-1], gap):
        i = min(int(np.searchsorted(d, s)), len(d) - 1)
        a, b = ln.way[i - 1], ln.way[i]
        v = b - a
        L = float(np.linalg.norm(v))
        if L < 1e-9 or i in ln.breaks:
            continue
        v = v / L * min(0.12 * gap, 0.5)
        n = np.array([-v[1], v[0], 0.0]) * 0.6
        out.append(np.stack([b - v + n, b, b - v - n]))
    return out


def text_box(rows, x: float, y: float, region, bad: bool = False) -> None:
    """A dark box with ``rows`` of text beside region pixel (x, y), kept inside the picture."""
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    rows = [t for t in rows if t]
    if not rows:
        return
    k = _scale()
    blf.size(0, 13 * k)
    pad, step = 6 * k, 18 * k
    w, h = max(blf.dimensions(0, t)[0] for t in rows), step * len(rows)
    x = max(pad, min(x + 20 * k, region.width - w - 2 * pad))
    y = y - 26 * k
    if y - h < pad:
        y += h + 42 * k
    box = [(x - pad, y + step * 0.8), (x + w + pad, y + step * 0.8), (x + w + pad, y - h + step * 0.6),
           (x - pad, y - h + step * 0.6)]
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    flat.uniform_float("color", pick_hover.DARK)
    batch_for_shader(flat, "TRI_FAN", {"pos": box}).draw(flat)
    for i, t in enumerate(rows):
        blf.color(0, *((1.0, 0.75, 0.25, 1.0) if bad and i == 0 else (1.0, 1.0, 1.0, 1.0)))
        blf.position(0, x, y - i * step, 0)
        blf.draw(0, t)


def beside(context) -> list:
    """What the box beside the mouse says now."""
    h, over, tool = STATE["hold"], _in_area(context), STATE.get("tool")
    said = [STATE["said"]] if STATE["said"] else []
    if tool is not None:
        return [*said, *tool.words()]
    if h is not None:
        return [*said, *(h.src.words(context, h.line, h.dot, h.row) if h.changed or h.dot is not None else [])]
    if over is not None:
        return [*said, *(over[0].words(context, over[1], over[2], over[3]) if over[1].active
                         else [over[1].title, "Click to pick this path"])]
    return []


def with_room(boxes) -> list:
    """Which of these texts (x, y, wide, high) are drawn: none over another, the first ones win (task 0884c: a driven way has a speed every metre)."""
    kept = []
    for i, (x, y, w, h) in enumerate(boxes):
        if all(x + w <= a or a + c <= x or y + h <= b or b + d <= y for a, b, c, d in (boxes[k] for k in kept)):
            kept.append(i)
    return kept


def draw_text() -> None:
    ctx = bpy.context
    try:
        if not _drawn(ctx):
            return
        shown, _h = _now(ctx)
        region, rv3d = ctx.region, ctx.region_data
        if not shown or rv3d is None:
            return
        import blf
        import gpu
        gpu.state.blend_set("ALPHA")
        col = _c()
        k = _scale()
        blf.size(0, 12 * k)
        for _src, ln in shown:
            if not ln.active:
                continue
            dots = sorted((d for d in ln.dots if d.label), key=lambda d: d.kind == "speed")            # stops first: they keep their room
            tags = [(at, text, col["real"]) for at, text in ln.notes] \
                + [(d.at, d.label, col[d.kind] if d.kind in col else (1.0, 1.0, 1.0)) for d in dots]
            if not tags:
                continue
            px = pixels(region, rv3d, [t[0] for t in tags])
            seen = [(x + 9 * k, y + 7 * k, text, c) for (x, y), (_at, text, c) in zip(px, tags)
                    if math.isfinite(x) and -50 < x < region.width and 0 < y < region.height]
            blf.enable(0, blf.SHADOW)
            blf.shadow(0, 5, 0.0, 0.0, 0.0, 0.9)
            for i in with_room([(x, y, blf.dimensions(0, text)[0], 13 * k) for x, y, text, _c in seen]):
                x, y, text, c = seen[i]
                blf.color(0, *c, 1.0)
                blf.position(0, x, y, 0)
                blf.draw(0, text)
            blf.disable(0, blf.SHADOW)
        text_box(beside(ctx), *STATE["mouse"], region, STATE["bad"])
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001
        _once("the paths' texts could not be drawn", exc)


# ---------------------------------------------------------------------------------------------------- the registering

CLASSES = (FRESING_OT_path_hover, FRESING_OT_path_grab, FRESING_OT_path_wheel, FRESING_OT_path_delete, FRESING_OT_path_menu)


@bpy.app.handlers.persistent
def _forget(_d=None):
    STATE.update(hover=None, hover_area=None, hold=None, said="", bad=False, menu=None, tool=None)


def register():
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre):
        if _forget not in lst:
            lst.append(_forget)
    if bpy.app.background:
        return
    V = bpy.types.SpaceView3D
    _H.append(V.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    _H.append(V.draw_handler_add(draw_text, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:
        return
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    _KEYS.append((km, km.keymap_items.new(FRESING_OT_path_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    for key, value, op in (("LEFTMOUSE", "PRESS", FRESING_OT_path_grab), ("LEFTMOUSE", "DOUBLE_CLICK", FRESING_OT_path_grab),
                           ("WHEELUPMOUSE", "PRESS", FRESING_OT_path_wheel),
                           ("WHEELDOWNMOUSE", "PRESS", FRESING_OT_path_wheel)):
        _KEYS.append((km, km.keymap_items.new(op.bl_idname, key, value, head=True, shift=-1 if "WHEEL" in key else 0)))
    # beside the app's own X (Remove) and right-click menu: over a dot these, else theirs (``under``)
    km = kc.keymaps.new(name="Object Mode", space_type="EMPTY")
    for key, op in (("X", FRESING_OT_path_delete), ("DEL", FRESING_OT_path_delete), ("RIGHTMOUSE", FRESING_OT_path_menu)):
        _KEYS.append((km, km.keymap_items.new(op.bl_idname, key, "PRESS")))


def unregister():
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        try:
            h = _H.pop()
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre):
        if _forget in lst:
            lst.remove(_forget)
