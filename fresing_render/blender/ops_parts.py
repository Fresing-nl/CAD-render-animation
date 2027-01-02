"""The parts library in the app (task 0859b): a part on the mouse, and the buttons of its box in 2 Structure > Parts library.

**On the mouse** (``fresing.part_add``): only a drawing until the click (``parts_put`` says where it goes, ``core/part_hand`` what is
typed). A click puts it down – one undo step –, R turns, typed text is its size (after Enter or a short pause: a half-typed
size is not drawn), L draws a line-kind from point to point, Esc stops.

**Its box** (``ui_parts``): one text, its settings, notes, what it is fixed to, what turns. A value typed or dragged there waits a
short moment (``PAUSE``) and is then ONE change with ONE undo step (``ask`` -> ``fresing.part_change``).

Nothing here is saved: the project holds the part's settings on its root (``parts.TAG``); the tool's and the box's states live in
``S`` and on the window manager.
"""
from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from mathutils import Vector

from ..core import part_hand as H
from ..core import parts as core
from . import build, drive_view as V, hover, keep_open as K, ops_parts_own as OWN, parts, parts_drives as D, parts_put as PP

PAUSE = 0.35                              # s after the last change of a field, 0.8 after the last typed letter
TYPED = 0.8
DONE = 2.5
RUNNING: dict = {"hold": None}
S: dict = {"note": {}, "anyway": {}, "ask": None, "start": None}         # note / anyway: root name -> (its text, …)
_DRAW: list = []
HINT = "Click puts it there · type a size · R turns 15°{line}"


def _quiet_scene(context) -> str:
    """Why nothing can be done now ("" = it can)."""
    from . import lock
    scene = context.scene
    if scene is None or getattr(scene, "fresing", None) is None:
        return "Open a project first"
    if lock.ON[0]:
        return lock.MESSAGE
    return "" if context.mode == "OBJECT" else "Leave the edit mode first"


class _Base:
    """What the buttons share: greyed with the reason in the Client view."""

    @classmethod
    def poll(cls, context):
        why = _quiet_scene(context)
        if why:
            cls.poll_message_set(why)
        return not why


# ---- the selected part ---------------------------------------------------------------------------------------------------

def selected(context):
    """The library part that is selected (its root), or None."""
    ob = getattr(context, "active_object", None)
    try:
        return parts.root_of(ob) if ob is not None and ob.select_get() else None
    except RuntimeError:                                                 # (not in this view layer)
        return None


_NOW: dict = {}


def now(root) -> tuple:
    """(its kind, its settings), read once per change; ``PartError`` as ``parts.kind_of``."""
    text = root[parts.TAG]
    got = _NOW.get(root.name)
    if got is None or got[0] != text:
        _NOW.clear()
        got = _NOW[root.name] = (text, parts.kind_of(root), parts.settings(root))
    return got[1], got[2]


def said(root) -> str:
    """What there is to say about it: what came of the last change, else what its kind says of its sizes."""
    got = S["note"].get(root.name)
    if got is not None and got[0] == root[parts.TAG]:
        return got[1]
    kind, s = now(root)
    return kind.notes(s)


def wanted(root):
    """The settings "Make it anyway" gives it, or None."""
    got = S["anyway"].get(root.name)
    return got[1] if got is not None and got[0] == root[parts.TAG] else None


def say(root, note: str, anyway=None) -> None:
    kind, s = now(root)
    S["note"][root.name] = (root[parts.TAG], core.say(note, kind.notes(s)))
    S["anyway"][root.name] = (root[parts.TAG], anyway)


def keep_selected(context, root) -> None:
    """Its selection again when the shape that was clicked is not there any more (a chain taken apart into its links)."""
    if selected(context) != root:
        select(context, root)


def select(context, root) -> None:
    """Only this part, its first shape active (its root is an empty nobody sees)."""
    obs = [o for o in parts.objects(root).values() if o.type == "MESH"]
    for o in list(context.selected_objects):
        o.select_set(False)
    for o in obs:
        try:
            o.select_set(True)
        except RuntimeError:
            pass
    if obs:
        context.view_layer.objects.active = obs[0]


class wait_cursor:
    """The waiting cursor while something big is worked out."""

    def __init__(self, context):
        self.win = getattr(context, "window", None)
        self.on = self.win is not None and not bpy.app.background and H.seconds(len(bpy.data.objects)) > 0.3

    def __enter__(self):
        if self.on:
            self.win.cursor_set("WAIT")

    def __exit__(self, *_exc):
        if self.on:
            self.win.cursor_set("DEFAULT")


# ---- starting ----------------------------------------------------------------------------------------------------------------

def start_key(key: str) -> str:
    """An item of the Assets window or the strip (``fresing:part:<kind>``, or ``mine:<file>`` for an own part) goes on the mouse; "" or
    why it cannot."""
    file = OWN.file_of(key)
    if file:
        try:
            start_from_window(OWN.load(file).kind, file)
        except OWN.PF.PartFileError as exc:
            return str(exc)
        return ""
    kind_id = key.rsplit(":", 1)[-1]
    if kind_id not in core.kinds():
        return "This version of the app has no such part"
    start_from_window(kind_id)
    return ""


def start_from_window(kind_id: str, file: str = "") -> None:
    """Picked in the Assets window: the window closes (it lies over the view), then the part hangs on the mouse in the main view.
    ``file``: an own part's."""
    if K.start("fresing.part_add", kind=kind_id, file=file):             # task 0927: Keep open – the window stays
        return
    S["start"] = kind_id, file
    if bpy.app.background:
        return
    from . import ops_material_picker as OM
    if OM.materials_windows():
        bpy.app.timers.register(_close_window, first_interval=0.05)
    else:
        bpy.app.timers.register(_start, first_interval=0.05)


def _close_window():
    try:
        bpy.ops.fresing.materials_close()
    except RuntimeError as exc:
        print("Fresing Render (parts library):", exc)
    bpy.app.timers.register(_start, first_interval=0.3)


def _start():
    from . import ops_setup
    (kind_id, file), S["start"] = S["start"] or ("", ""), None
    win, area, region = ops_setup.main_view()
    if not kind_id or area is None or region is None:
        return
    try:
        with bpy.context.temp_override(window=win, area=area, region=region):
            bpy.ops.fresing.part_add("INVOKE_DEFAULT", kind=kind_id, file=file)
    except RuntimeError as exc:
        print("Fresing Render (parts library):", exc)


class FRESING_OT_part_use(_Base, bpy.types.Operator):
    """Puts this part on your mouse: move over the machine in the 3D view and click where it goes. On a shaft or in a hole it takes
    the right size by itself. Type a size at any moment, R turns it, Esc stops"""
    bl_idname = "fresing.part_use"
    bl_label = "Put it in the view"
    bl_options = set()                       # nothing changes yet: the click is the undo step

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if OWN.file_of(properties.key):
            return OWN.words(OWN.file_of(properties.key)) + ". Puts it on your mouse, as you kept it: click where it goes"
        k = core.kinds().get(properties.key.rsplit(":", 1)[-1])
        return cls.__doc__ if k is None else (f"{k.label}: puts it on your mouse. Click where it goes – on a face, a shaft or a hole. "
                                              f"Type a size at any moment{', for example ' + k.tries[0] if k.tries else ''}; R turns it, Esc stops")

    def execute(self, context):
        why = start_key(self.key)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


# ---- the part on the mouse ------------------------------------------------------------------------------------------------------

class Hold:
    """What hangs on the mouse. Plain Python: the drawing reads it, Blender frees an operator by itself."""

    def __init__(self, scene, kind_id: str, s: dict | None = None, own=None):
        self.kind = core.get(kind_id)
        self.own = own                                                   # a kept part (``core/part_file.Kept``), or None
        self.name = own.name if own is not None else self.kind.label
        s = own.settings() if own is not None else s
        self.chosen = set(s or {})                                      # choices the hole pattern must keep
        self.base = self.kind.settle(s or {}).s                          # as typed or as it starts; a spot changes a copy
        self.scene = scene.name
        self.turn = 0.0
        self.typing, self.drawn, self.typed_at, self.anyway = "", "", 0.0, None
        self.note = core.say(OWN.PF.newer(own), own.note) if own is not None else ""
        self.lines = "line" in self.kind.places
        self.line = self.kind.places[0] == "line" and own is None        # (a kept pipe line has its bends: one click; L draws a new one)
        self.most = H.most_points(self.kind, self.base) if self.lines else 2
        self.points: list = []                                           # [(point, object name)]
        self.length = None                                               # m, typed after the first point
        self.next = None                                                 # where the line's next point is now
        self.next_on = ""
        self.spot = None
        self.mouse = (0, 0)
        self.busy = 0                                                    # > 0: it is being put down at this many timer ticks
        self.area = None

    # -- Keep open (task 0927)
    def carry(self) -> dict:
        """What the next one takes over: the size as typed, the turn, one click or a line."""
        return {"base": dict(self.base), "turn": self.turn, "line": self.line, "note": self.note, "anyway": self.anyway}

    def like(self, c: dict) -> None:
        for k, v in c.items():
            setattr(self, k, v)

    # -- the mouse
    def aim(self, scene, dg, o, d, exact: bool = False) -> None:
        """The mouse's ray is (``o``, ``d``) now."""
        if not self.line:
            self.spot = PP.under(scene, dg, o, d, self.kind.id, self.base, self.turn, chosen=self.chosen)
            return
        self.next, self.next_on = self._point(scene, dg, o, d, exact)
        self._through()

    def _through(self) -> None:
        pts = [p for p, _on in self.points] + ([self.next] if self.next is not None else [])
        if len(pts) > 1 and math.dist(pts[-1], pts[-2]) < 1e-6:
            pts.pop()
        self.spot = PP.line(self.kind.id, self.base, pts, self.points[0][1], self.turn) if len(pts) > 1 else None

    def _point(self, scene, dg, o, d, exact) -> tuple:
        """The line's next point: on a hole or shaft its axis (a cylinder: halfway along the pin, so its two ends lie in one plane), on a part or the ground the place itself, else along an axis."""
        a = self.points[-1][0] if self.points else None
        h = hover.look(scene, dg, o, d)
        p, on = None, h.part
        if h.kind == "flat":
            h = PP.shaft_end(bpy.data.objects.get(h.part), h) or h
        if h.part and h.kind in ("hole", "shaft"):
            ob = bpy.data.objects.get(h.part)
            lo, hi, _dia = PP._round(ob, h.face, h.origin, h.direction)
            t = (lo + hi) / 2 if hasattr(self.kind, "pins") else 0.0 if h.kind == "shaft" else hi if Vector(h.direction).dot(Vector(d)) < 0 else lo
            p = Vector(h.origin) + Vector(h.direction).normalized() * t
        elif h.part:
            _ob, _i, loc, _n = hover.cast(scene, dg, o, d)
            p = Vector(loc)
        elif a is None:
            spot = PP.under(scene, dg, o, d, self.kind.id, self.base)
            p = spot.frame.translation if spot is not None else None
        if a is not None:
            if p is not None:
                return tuple(H.at_length(a, p, self.length, True)), on
            before = None if len(self.points) < 2 else np.subtract(a, self.points[-2][0])
            q = H.line_to(a, o, d, before, exact, self.length)
            return (None if q is None else tuple(q)), ""
        return (None if p is None else tuple(p)), on

    def click(self) -> bool:
        """A click: True = put it down now; a line first takes its points."""
        if not self.line:
            return self.spot is not None
        if self.next is None:
            return False
        if self.points and math.dist(self.points[-1][0], self.next) < 1e-6:
            return len(self.points) > 1                                  # a second click on the same place ends it
        self.points.append((self.next, self.next_on))
        self.length = None
        self.next = None
        return len(self.points) >= self.most

    def enough(self) -> bool:
        """Enter: whether there is something to put down."""
        if self.line and self.length and self.points and self.next is not None:       # a typed length is a leg of its own
            return self.spot is not None
        if self.line:
            if len(self.points) > 1:                                     # what was clicked, not where the mouse is
                self.next = None
                self._through()
            return len(self.points) > 1
        return self.spot is not None

    # -- the keys
    def _command(self, what: str, char: str) -> None:
        if what == "turn":
            self.turn = (self.turn + (-15.0 if char == "R" else 15.0)) % 360.0
        elif what == "line":
            self.line, self.points, self.next, self.spot, self.length = not self.line, [], None, None, None

    def type(self, char: str) -> bool:
        what = H.key(self.typing, char, self.lines, self.kind.tries)
        if what == "text":
            self.typing += char
            self.typed_at = time.perf_counter()
        else:
            self._command(what, char)
        return bool(what)

    def back(self) -> None:
        if self.typing:
            self.typing = self.typing[:-1]
            self.typed_at = time.perf_counter()
        elif self.length:
            self.length = None
        elif self.points:
            self.points.pop()

    def rest(self) -> bool:
        """A pause while typing: after ``TYPED`` it is drawn and stays open for more ("M16 x" … "60"), after ``DONE`` it is over (R
        turns again). True = drawn anew."""
        if not self.typing:
            return False
        quiet = time.perf_counter() - self.typed_at
        if quiet > DONE:
            if self._shortcut():
                return self.take()
            self.typing = ""
            return True
        if quiet < TYPED or self.typing == self.drawn or self._shortcut():
            return False
        was = self.typing
        self.take()
        self.typing = self.drawn = was
        return True

    def _shortcut(self) -> str:
        if len(self.typing) == 1:
            what = H.key("", self.typing, self.lines)
            if what in ("line", "turn"):
                return what
        return ""

    def take(self) -> bool:
        """What was typed becomes its size. A lone shortcut still works on Enter, click or timeout."""
        shortcut = self._shortcut()
        text, self.typing, self.drawn = self.typing.strip(), "", ""
        if shortcut:
            self._command(shortcut, text)
            return True
        if not text:
            return False
        L = H.only_length(text) if self.line and self.points else None
        if L is not None:
            self.length, self.note = L * parts.MM, ""
            return True
        options = {"chosen": self.chosen} if self.kind.id == "bolt_set" else {}
        t = H.read(self.kind, text, self.base, **options)
        self.base, self.note, self.anyway = t.s, t.note, t.anyway
        return True

    # -- the words
    def rows(self) -> list:
        if self.busy:
            t = H.takes(len(bpy.data.objects), self.spot is not None and self.spot.shaft is not None)
            return ["Putting it in" + (f": {t}" if t else "")]
        s = self.spot.s if self.spot is not None else self.base
        head = f"{self.name}  {self.typing}_" if self.typing else f"{self.name}  {self.kind.text(s)}"
        where = self.spot.words if self.spot is not None else \
            ("Click where it starts" if self.line and not self.points else "Move over the machine or the floor")
        if self.line and self.points and not self.typing:
            where += " · type a length" + (" · Enter ends it" if self.most > 2 and len(self.points) > 1 else "")
            if self.most > 3:
                where += " · Backspace takes the last point back"
        return [head, where, *[t for t in (self.note, self.spot.note if self.spot is not None else "") if t]]


def put_down(context, h: Hold) -> tuple:
    """The part in the hand into the project: (its root, what there is to say). The caller pushes the undo step."""
    t0 = time.perf_counter()
    with wait_cursor(context):
        groups, more = OWN.groups_for(context.scene, h.own) if h.own is not None else (None, "")
        root, note = PP.place(context.scene, h.kind.id, h.spot, h.own.name if h.own is not None else "", groups)
        note = core.say(note, more)
        select(context, root)
        context.view_layer.update()
    H.took(len(bpy.data.objects), h.spot.shaft is not None, time.perf_counter() - t0)
    s, own = now(root)[1], None
    if h.anyway is not None:                                             # only what was typed, not what the place gave it
        diff = {k: v for k, v in h.anyway.items() if v != h.base[k] and s[k] == h.base[k]}
        own = {**s, **diff} if diff else None
    say(root, core.say(h.note, note), own)
    name = root.get(build.PROP_NAME, root.name)
    msg = f"{name}: {h.kind.text(now(root)[1])}, {h.spot.words}" + (f" · {note}" if note else "")
    context.scene.fresing.last_message = msg
    return root, msg


class FRESING_OT_part_add(_Base, bpy.types.Operator):
    """Hangs a part of the library on the mouse: click a face, a shaft or a hole and it stands there in the right size"""
    bl_idname = "fresing.part_add"
    bl_label = "Add a part"
    bl_options = {"UNDO"}

    kind: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="The kind of part (its id in the library)")
    file: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="The file of an own part, kept with Keep this part…")

    def invoke(self, context, event):
        if self.kind not in core.kinds():
            self.report({"WARNING"}, "This version of the app has no such part")
            return {"CANCELLED"}
        if RUNNING["hold"] is not None or V._busy() or V.STATE["hold"] is not None:
            self.report({"INFO"}, "Something else hangs on the mouse: click or press Esc first")
            return {"CANCELLED"}
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        try:
            own = OWN.load(self.file) if self.file else None
        except OWN.PF.PartFileError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        h = self.hold = Hold(context.scene, self.kind, own=own)
        h.area = context.area
        RUNNING["hold"] = h
        K.begin(self, context, kind=self.kind, file=self.file)
        h.like(K.carry())
        hover.watch(self)
        _draw_on()
        self.timer = context.window_manager.event_timer_add(0.05, window=context.window)
        context.window_manager.modal_handler_add(self)
        note_used(OWN.key_of(self.file) if self.file else f"fresing:part:{self.kind}")
        self._aim(context, event)
        self._status(context)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        self.report({"INFO"}, "A part is put down with the mouse in the 3D view")
        return {"CANCELLED"}

    def _status(self, context) -> None:
        h = self.hold
        text = HINT.format(line="" if not h.lines else " · L puts it on a face" if h.line else " · L draws it from point to point")
        try:
            context.workspace.status_text_set(K.words(f"{h.name}: {text}"))
        except (AttributeError, ReferenceError):
            pass

    def _aim(self, context, event) -> None:
        h = self.hold
        ray = hover._region_ray(context, event)
        if ray is None:                                                  # over a panel: nothing hangs there
            K.flush()
            if h.spot is not None:
                h.spot = None
                V.redraw()
            return
        h.mouse = (event.mouse_x - ray[0].x, event.mouse_y - ray[0].y)
        h.aim(context.scene, context.evaluated_depsgraph_get(), ray[1], ray[2], event.ctrl)
        V.redraw()

    def _end(self, context, how: set, stopped: bool = False) -> set:
        timer, self.timer = getattr(self, "timer", None), None
        if timer is not None:
            context.window_manager.event_timer_remove(timer)
        if RUNNING["hold"] is self.hold:
            RUNNING["hold"] = None
        _draw_off()
        try:
            context.workspace.status_text_set(None)
        except (AttributeError, ReferenceError):
            pass
        if stopped:
            K.stopped(self, context)
        elif how == {"FINISHED"}:
            K.put(self, context, self.hold.carry())
        else:
            K.ended(self, context)
        V.redraw()
        return how

    def cancel(self, context):
        K.ended(self, context)
        if RUNNING["hold"] is self.hold:
            RUNNING["hold"] = None
        _draw_off()

    def modal(self, context, event):
        h = self.hold
        if K.over(self):                                                 # another picture was picked in the window that stayed open
            return self._end(context, {"CANCELLED"})
        asked = hover.undo_asked(self, event)
        if asked == "key" and not event.shift and not h.busy and K.take_back():     # it was only noted: nothing of the project changes
            V.redraw()
            return {"RUNNING_MODAL"}
        if asked:
            K.undone(self, context, event, asked)
        if asked == "done" or RUNNING["hold"] is not h or context.scene is None or context.scene.name != h.scene:
            return self._end(context, {"CANCELLED"})
        if asked == "key":                                               # Ctrl+Z: it goes, and the step before it is undone
            return self._end(context, hover.passed("key"))
        try:
            return self._event(context, event)
        except parts.PartError as exc:
            self.report({"WARNING"}, str(exc))
        except Exception as exc:  # noqa: BLE001 - never a part stuck on the mouse
            import traceback
            traceback.print_exc()
            self.report({"WARNING"}, f"The part was not put down: {exc}")
        return self._end(context, {"CANCELLED"})

    def _event(self, context, event):
        h, t = self.hold, event.type
        if h.busy:
            if t == "TIMER":
                h.busy -= 1
                if not h.busy:
                    _root, msg = put_down(context, h)
                    self.report({"INFO"}, msg)
                    return self._end(context, {"FINISHED"})
            return {"RUNNING_MODAL"}
        if t == "TIMER":
            if h.rest():
                self._again(context, event)
            return {"PASS_THROUGH"}
        if t in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            if t == "MOUSEMOVE":
                K.moved(event)
                self._aim(context, event)
            return {"PASS_THROUGH"} if hover._region_ray(context, event) is None else {"RUNNING_MODAL"}
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "TRACKPADPAN", "TRACKPADZOOM"} or t.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if event.value != "PRESS":
            return {"RUNNING_MODAL"}
        if t in {"ESC", "RIGHTMOUSE"}:
            return self._end(context, {"CANCELLED"}, stopped=True)
        if t == "LEFTMOUSE":
            if hover._region_ray(context, event) is None:                # a button of the panel: not ours
                return {"PASS_THROUGH"}
            h.take()
            self._aim(context, event)
            if h.spot is not None and K.near(h.spot.frame.translation):  # onto one that only waits: that one first
                K.flush()
                self._aim(context, event)
            if h.click():
                self._go(context)
            V.redraw()
            return {"RUNNING_MODAL"}
        if t in {"RET", "NUMPAD_ENTER"}:
            if h.typing:
                h.take()
                self._again(context, event)
            elif h.enough():
                self._go(context)
            return {"RUNNING_MODAL"}
        if t == "BACK_SPACE":
            h.back()
            self._again(context, event)
            return {"RUNNING_MODAL"}
        if h.type(event.unicode):
            self._status(context)
            self._again(context, event)
        return {"RUNNING_MODAL"}

    def _again(self, context, event) -> None:
        """The same mouse, something typed or turned."""
        self._aim(context, event)
        V.redraw()

    def _go(self, context) -> None:
        """Put it down: said first (a big project takes a moment), done two ticks later, when that is on the screen."""
        h = self.hold
        if K.slow() and not h.line and h.spot.shaft is None and not h.spot.on_port:       # (what turns with a shaft goes in at once)
            pos = H.drawing(h.kind, h.spot.s)[0]
            K.later(context, f"Add {h.name}", lambda ctx: put_down(ctx, h), lambda: draw_part(h.kind, h.spot.s, h.spot.frame),
                    h.spot.frame.translation, float(np.linalg.norm(pos, axis=1).max()) + .01)
            n = self.hold = RUNNING["hold"] = Hold(context.scene, self.kind, own=h.own)
            n.like(h.carry())
            n.area, n.mouse = h.area, h.mouse
            V.redraw()
            return
        K.flush()                                                        # what waits goes before it
        h.busy = 1 if not H.takes(len(bpy.data.objects)) else 3
        if h.busy > 1:
            context.window.cursor_set("WAIT")
        V.redraw()


def note_used(key: str) -> None:
    """First in the panel's strip from now on (the user's own list, never in a project)."""
    from types import SimpleNamespace
    from . import asset_use, ui_asset_picker
    asset_use.note_used(SimpleNamespace(kind="part", key=key))
    ui_asset_picker.forget_used()


# ---- its drawing -------------------------------------------------------------------------------------------------------------------

def _draw_on() -> None:
    if bpy.app.background or _DRAW:
        return
    add = bpy.types.SpaceView3D.draw_handler_add
    _DRAW.extend((add(_draw_view, (), "WINDOW", "POST_VIEW"), add(_draw_text, (), "WINDOW", "POST_PIXEL")))


def _draw_off() -> None:
    while _DRAW:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_DRAW.pop(), "WINDOW")
        except ValueError:
            pass


def draw_part(kind, s: dict, frame, fill: float = 0.75, colour=None) -> None:
    """The drawing of a part at a place, in the app's line colour: its shape (``fill`` = how solid, 0 = only its edges) and edges."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    pos, light, edges = H.drawing(kind, s)
    col = colour or V._c()["line"]
    gpu.matrix.push()
    gpu.matrix.multiply_matrix(frame)
    try:
        gpu.state.blend_set("ALPHA")
        if fill:
            rgb = np.ones((len(pos), 4), np.float32) * fill
            rgb[:, :3] = np.minimum(1.0, light[:, None] * (0.35 + 0.65 * np.array(col[:3], np.float32)))
            gpu.state.depth_test_set("LESS_EQUAL")
            gpu.state.depth_mask_set(True)
            batch_for_shader(gpu.shader.from_builtin("SMOOTH_COLOR"), "TRIS", {"pos": pos, "color": rgb}).draw(gpu.shader.from_builtin("SMOOTH_COLOR"))
            gpu.state.depth_mask_set(False)
        gpu.state.depth_test_set("NONE" if not fill else "LESS_EQUAL")
        sh = gpu.shader.from_builtin("UNIFORM_COLOR")
        sh.uniform_float("color", (*col[:3], 0.9))
        batch_for_shader(sh, "LINES", {"pos": edges}).draw(sh)
    finally:
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
        gpu.matrix.pop()


def _mine(ctx):
    h = RUNNING["hold"]
    return h if h is not None and h.area == ctx.area else None


def _draw_view() -> None:
    ctx = bpy.context
    try:
        h = _mine(ctx)
        if h is None:
            return
        import gpu
        if h.spot is not None:
            draw_part(h.kind, h.spot.s, h.spot.frame)
        if h.line:
            pts = [p for p, _on in h.points] + ([h.next] if h.next is not None else [])
            gpu.state.blend_set("ALPHA")
            sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
            sh.uniform_float("viewportSize", (ctx.region.width, ctx.region.height))
            col = V._c()
            V._strip(sh, pts, col["hot"], 1.6)
            V._dots(pts, col["hot"], 8.0)
            gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 - a drawing never breaks the view
        V._once("the part on the mouse could not be drawn", exc)


def _draw_text() -> None:
    ctx = bpy.context
    try:
        h = _mine(ctx)
        if h is not None:
            import gpu
            gpu.state.blend_set("ALPHA")
            V.text_box(h.rows(), *h.mouse, ctx.region)
            gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001
        V._once("the part's size could not be drawn", exc)


# ---- the box: a change -----------------------------------------------------------------------------------------------------------------

def ask(root, **what) -> None:
    """A field of the box got another value: it is one change after a short rest (a dragged number would be a hundred)."""
    was = S["ask"]
    keep = dict(was["s"]) if was is not None and was["root"] == root.name else {}
    text = what.pop("text", None)
    S["ask"] = {"root": root.name, "s": {} if text is not None else {**keep, **what}, "text": text, "at": time.perf_counter()}
    if bpy.app.background:
        _asked()
    elif not bpy.app.timers.is_registered(_asked):
        bpy.app.timers.register(_asked, first_interval=0.02 if text is not None else PAUSE)


def _asked():
    a = S["ask"]
    if a is None:
        return None
    if a["text"] is None and not bpy.app.background:
        left = PAUSE - (time.perf_counter() - a["at"])
        if left > 0.01:
            return left
    S["ask"] = None
    props = {"root": a["root"], "text": a["text"] or "", "values": json.dumps(a["s"]) if a["s"] else ""}
    try:
        if bpy.app.background:
            bpy.ops.fresing.part_change(**props)
            return None
        from . import ops_setup
        win, area, region = ops_setup.main_view()
        if area is not None:
            with bpy.context.temp_override(window=win, area=area, region=region):
                bpy.ops.fresing.part_change("EXEC_DEFAULT", True, **props)
    except RuntimeError as exc:
        print("Fresing Render (parts library):", exc)
    ops_redraw()
    return None


def ops_redraw() -> None:
    from . import ops_setup
    ops_setup.redraw_all()


def change(context, root, s: dict, note: str = "", anyway=None) -> str:
    """Its new settings, with everything that sits on it; what there is to say."""
    with wait_cursor(context):
        more = D.change(context.scene, root, s)
    keep_selected(context, root)
    say(root, core.say(note, more), anyway)
    return core.say(note, more)


class _Selected(_Base):
    """A button for the selected library part."""

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        if selected(context) is None:
            cls.poll_message_set("Select a part of the library first: click it in the 3D view")
            return False
        return True

    def execute(self, context):
        root = selected(context)
        try:
            text = self.do(context, root)
        except parts.PartError as exc:
            self.report({"WARNING"}, str(exc))
            try:
                S["note"][root.name] = (root[parts.TAG], str(exc))
            except ReferenceError:
                pass
            ops_redraw()
            return {"CANCELLED"}
        if text:
            self.report({"INFO"}, text)
            context.scene.fresing.last_message = text
        ops_redraw()
        return {"FINISHED"}


class FRESING_OT_part_change(_Base, bpy.types.Operator):
    """Gives a part of the library another size: its place, joints, look and stickers stay"""
    bl_idname = "fresing.part_change"
    bl_label = "Resize the part"
    bl_options = {"UNDO", "INTERNAL"}

    root: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    text: StringProperty(options={"SKIP_SAVE"}, name="Size", description="As typed in the box: \"400 x 100\"")
    values: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        root = context.scene.objects.get(self.root) if self.root else selected(context)
        if not parts.is_part(root):
            self.report({"WARNING"}, "Select a part of the library first")
            return {"CANCELLED"}
        try:
            kind, s = now(root)
            t = H.read(kind, self.text, s) if self.text.strip() else kind.with_(s, **json.loads(self.values)) if self.values else None
            if t is None:
                return {"CANCELLED"}
            if t.s == s and not parts.is_old(root):                      # nothing to draw: only said
                say(root, t.note, t.anyway)
                return {"CANCELLED"}
            text = change(context, root, t.s, t.note, t.anyway)
        except parts.PartError as exc:
            S["note"][root.name] = (root[parts.TAG], str(exc))
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if text:
            self.report({"INFO"}, text)
        return {"FINISHED"}


class FRESING_OT_part_anyway(_Selected, bpy.types.Operator):
    """The size you typed does not exist as a standard one, so the nearest was taken. This makes the part in your own size after all"""
    bl_idname = "fresing.part_anyway"
    bl_label = "Make it anyway"
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        if wanted(selected(context)) is None:
            cls.poll_message_set("The size it has is the one you typed")
            return False
        return True

    def do(self, context, root):
        return change(context, root, wanted(root))


class FRESING_OT_part_new_shape(_Selected, bpy.types.Operator):
    """This part was made with an older version of the app, which draws it better today. This gives it today's shape: same settings,
    same place, joints and look"""
    bl_idname = "fresing.part_new_shape"
    bl_label = "Take the new shape"
    bl_options = {"UNDO"}

    @classmethod
    def description(cls, context, _properties):
        root = selected(context)
        words = OWN.new_shape(root) if root is not None else ""
        return cls.__doc__ + (f". {words}" if words else "")

    def do(self, context, root):
        words = OWN.new_shape(root)
        return core.say(words, change(context, root, {}))


class FRESING_OT_part_turn(_Selected, bpy.types.Operator):
    """Makes the part turn: its joints in one click (a gear pair turns together, a chain runs round). Then drag its value in 4 Motion >
    Joints, or animate it. Press again to take the joints away"""
    bl_idname = "fresing.part_turn"
    bl_label = "Make it turn"
    bl_options = {"UNDO"}

    def do(self, context, root):
        scene = context.scene
        with wait_cursor(context):
            if parts.turns(scene, root):
                if D.track_of(scene, root) is not None:
                    D.change(scene, root, {"apart": False})              # one chain again, no loose links
                parts.turn(scene, root, False)
                keep_selected(context, root)
                return "It stands still: its joints are gone"
            note = D.run(scene, root) if D.can_run(root) else parts.turn(scene, root)
        keep_selected(context, root)
        first = parts.turns(scene, root)
        say(root, note or "")
        return core.say(note or "", f"It turns: drag '{first[0]}' in 4 Motion > Joints" if first else "")


class FRESING_OT_part_let_go(_Selected, bpy.types.Operator):
    """Fixed to a part of the machine, it moves along with it. This lets it go: it stays where it is now, free"""
    bl_idname = "fresing.part_let_go"
    bl_label = "Let go"
    bl_options = {"UNDO"}

    def do(self, context, root):
        on = parts.host(root)
        if on is None:
            raise parts.PartError("It is not fixed to anything")
        with wait_cursor(context):
            parts.let_go(context.scene, root)
        return f"Free of '{on.get(build.PROP_NAME, on.name)}'"


class FRESING_OT_part_remove(_Selected, bpy.types.Operator):
    """Takes this part out of the project, with its joints. What sits on it stays where it is"""
    bl_idname = "fresing.part_remove"
    bl_label = "Remove"
    bl_options = {"UNDO"}

    def do(self, context, root):
        from . import logic
        name = root.get(build.PROP_NAME, root.name)
        with wait_cursor(context):
            D.remove(context.scene, root)
            logic.drop_tree_cache()
            logic.rebuild_tree(context.scene)
        return f"'{name}' is gone"


class FRESING_OT_part_note(bpy.types.Operator):
    """What there is to say about this part"""
    bl_idname = "fresing.part_note"
    bl_label = "About its size"
    bl_options = {"INTERNAL"}

    text: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return properties.text or cls.__doc__

    def execute(self, context):
        self.report({"INFO"}, self.text or "Nothing to say: this size exists")
        return {"FINISHED"}


# ---- clicks on the machine: fix it, a cylinder ----------------------------------------------------------------------------------------------

class _Clicks(_Selected):
    """Clicks on parts of the machine for the selected part."""
    PROMPTS: tuple = ()

    def invoke(self, context, _event):
        from . import ops_setup
        win, area, region = ops_setup.main_view(context)
        if area is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:             # pressed in the panel: it runs in the view
            with context.temp_override(window=win, area=area, region=region):
                r = getattr(bpy.ops.fresing, self.bl_idname.split(".")[1])("INVOKE_DEFAULT", True)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        self.got = []
        self.mine = selected(context).name
        root = selected(context)
        hover.start(context, self, self.PROMPTS[0], refuse=lambda ob, *_a: "that is the part itself" if parts.root_of(ob) == root else "")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)
        if asked:
            hover.end(self, context)
            return hover.passed(asked)
        hover.on_event(self, context, event)
        if event.value == "PRESS" and event.type in {"ESC", "RIGHTMOUSE"}:
            hover.end(self, context)
            return {"CANCELLED"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            hit = hover.pick(context, event)
            if hit is None:
                return {"PASS_THROUGH"} if hover._region_ray(context, event) is None else {"RUNNING_MODAL"}
            root = context.scene.objects.get(self.mine)
            if root is None or parts.root_of(hit[0]) == root:
                return {"RUNNING_MODAL"}
            self.got.append(hit[0])
            if len(self.got) < len(self.PROMPTS):
                hover.prompt(context, self.PROMPTS[len(self.got)])
                return {"RUNNING_MODAL"}
            hover.end(self, context)
            return _Selected.execute(self, context)
        return {"PASS_THROUGH"}


class FRESING_OT_part_fix(_Clicks, bpy.types.Operator):
    """Click a part of the machine: this part is fixed to it where it stands now and moves along with it from then on"""
    bl_idname = "fresing.part_fix"
    bl_label = "Fix it to…"
    bl_options = {"UNDO"}
    PROMPTS = ("Click the part of the machine it is fixed to",)

    def do(self, context, root):
        if not getattr(self, "got", None):
            raise parts.PartError("Click a part of a machine to fix it to")
        on = self.got[0]
        with wait_cursor(context):
            parts.attach(context.scene, root, on)
        return f"Fixed to '{on.get(build.PROP_NAME, on.name)}'"


class FRESING_OT_part_cylinder(_Clicks, bpy.types.Operator):
    """Drawn from pin to pin: click the part its foot sits on, then the part its rod pushes. From then on it stays between them and
    grows and shrinks as the machine moves (4 Motion > Cylinders)"""
    bl_idname = "fresing.part_cylinder"
    bl_label = "Let it push…"
    bl_options = {"UNDO"}
    PROMPTS = ("1 of 2: click the part its foot sits on", "2 of 2: click the part its rod pushes")

    def do(self, context, root):
        if len(getattr(self, "got", ())) < 2:
            raise parts.PartError("Click the two parts it sits between")
        with wait_cursor(context):
            note = D.cylinder(context.scene, root, *self.got)
        say(root, note)
        return core.say("It pushes now: move the machine and it follows", note)


# ---- the box's fields ----------------------------------------------------------------------------------------------------------------------------

def _value(kind_id: str, key: str):
    """The value a field shows: what was just typed or dragged, else the selected part's."""
    root = selected(bpy.context)
    if root is not None:
        try:
            kind, s = now(root)
        except parts.PartError:
            kind = None
        if kind is not None and kind.id == kind_id:
            a = S["ask"]
            return a["s"][key] if a is not None and a["root"] == root.name and key in a["s"] else s[key]
    return core.get(kind_id).start[key]


def _give(kind_id: str, key: str, value) -> None:
    from . import lock
    root = selected(bpy.context)
    if root is None or lock.ON[0]:
        return
    try:
        if now(root)[0].id == kind_id and now(root)[1][key] != value:
            ask(root, **{key: value})
    except parts.PartError:
        pass


def _field(kind, f):
    """The Blender property of one setting, or None when it is no number, choice, tick or text."""
    tip = f.tip or f"{f.label} of the {kind.label.lower()}"
    if f.lo is not None:
        u = {"mm": " (mm)", "deg": " (°)"}.get(f.unit, "")
        table = f.table or kind.table(f.key, kind.settle(kind.start).s)
        if table:
            tip += ". A size that exists: the nearest one is taken"
        kw = {"name": f.label + u, "description": tip, "get": lambda _s: _value(kind.id, f.key), "set": lambda _s, v: _give(kind.id, f.key, v)}
        if f.whole:
            return IntProperty(min=math.ceil(f.lo), max=math.floor(f.hi), **kw)
        kw["get"] = lambda _s: float(_value(kind.id, f.key))
        kw["set"] = lambda _s, v: _give(kind.id, f.key, round(float(v), 3))
        fine = any(abs(x * 10 - round(x * 10)) > 1e-6 for x in f.table)
        return FloatProperty(min=f.lo, max=f.hi, step=max(1, int(f.step * 100)), precision=2 if fine else 1, **kw)
    if f.choices:
        keys = [c[0] for c in f.choices]
        return EnumProperty(name=f.label, description=tip, items=[(str(k), w, f"{f.label}: {w}", i) for i, (k, w) in enumerate(f.choices)],
                            get=lambda _s: keys.index(_value(kind.id, f.key)), set=lambda _s, i: _give(kind.id, f.key, keys[i]))
    if isinstance(kind.start[f.key], bool) and f.key != "apart":         # (a chain's loose links: "Make it turn" sets it)
        return BoolProperty(name=f.label, description=tip, get=lambda _s: bool(_value(kind.id, f.key)), set=lambda _s, v: _give(kind.id, f.key, bool(v)))
    if isinstance(kind.start[f.key], str):                              # words the kind reads itself: colours from the top
        return StringProperty(name=f.label, description=tip + ". Type the words and press Enter",
                              get=lambda _s: str(_value(kind.id, f.key)), set=lambda _s, v: _give(kind.id, f.key, v))
    return None


def fields(kind) -> list:
    """The settings of a kind the fold shows, in order."""
    cls = _GROUPS.get(kind.id)
    return [] if cls is None else [f.key for f in kind.fields if f.key in cls.__annotations__]


_GROUPS: dict = {}


def _text_get(_self) -> str:
    root = selected(bpy.context)
    if root is None:
        return ""
    try:
        kind, s = now(root)
    except parts.PartError:
        return ""
    return kind.text(s)


def _text_set(_self, value: str) -> None:
    from . import lock
    root = selected(bpy.context)
    if root is not None and value.strip() and not lock.ON[0] and value != _text_get(None):
        ask(root, text=value)


def _forget(*_args) -> None:
    """Another project, an undo: nothing kept that names a part of before."""
    S.update(note={}, anyway={}, ask=None)
    _NOW.clear()


def _on_load(*_args) -> None:
    _forget()
    RUNNING["hold"] = None
    _draw_off()


CLASSES = (FRESING_OT_part_use, FRESING_OT_part_add, FRESING_OT_part_change, FRESING_OT_part_anyway, FRESING_OT_part_new_shape,
           FRESING_OT_part_turn, FRESING_OT_part_let_go, FRESING_OT_part_fix, FRESING_OT_part_cylinder, FRESING_OT_part_remove,
           FRESING_OT_part_note)


def register() -> None:
    wm = bpy.types.WindowManager
    wm.fr_part_text = StringProperty(name="Size", get=_text_get, set=_text_set,
                                     description="Its size in words, as you would write it: \"400 x 100\", \"M16 x 60\", \"DN 200\", \"HEB 200 x 3000\". "
                                                 "Press Enter. mm, or with a unit: 2,5 m, 4\"")
    for kind in core.kinds().values():                                   # a group of real fields per kind: its own names, tips and limits
        note = {f.key: _field(kind, f) for f in kind.fields}
        cls = type(f"FRPart_{kind.id}", (bpy.types.PropertyGroup,), {"__annotations__": {k: v for k, v in note.items() if v is not None}})
        bpy.utils.register_class(cls)
        _GROUPS[kind.id] = cls
        setattr(wm, f"fr_part_{kind.id}", PointerProperty(type=cls))
    for name, fn in (("load_post", _on_load), ("undo_post", _forget), ("redo_post", _forget)):
        h = getattr(bpy.app.handlers, name)
        if fn not in h:
            h.append(bpy.app.handlers.persistent(fn))


def unregister() -> None:
    _on_load()
    for name, fn in (("load_post", _on_load), ("undo_post", _forget), ("redo_post", _forget)):
        h = getattr(bpy.app.handlers, name)
        if fn in h:
            h.remove(fn)
    for fn in (_asked, _start, _close_window):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)
    wm = bpy.types.WindowManager
    for kind_id, cls in _GROUPS.items():
        delattr(wm, f"fr_part_{kind_id}")
        bpy.utils.unregister_class(cls)
    _GROUPS.clear()
    if hasattr(wm, "fr_part_text"):
        del wm.fr_part_text
