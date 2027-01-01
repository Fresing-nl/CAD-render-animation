"""The buttons of driving yourself (task 0846d) and what the screen shows meanwhile: the operator that gives the keys and the
controllers (task 0846e, ``devices.py``) to ``drive_live.Live``, the key caps and numbers over the view, one take less."""

from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty, StringProperty

from ..core import colours as C
from ..core import drive_devices
from ..core import drive_models
from ..core import drive_take as T
from . import drive as DR
from . import devices as DV
from . import drive_live as L
from . import drive_view as V
from . import hover
from .ops_drive import _poll, thing_from_selection

TICK = 1.0 / 60.0
SAID_S = 4.0                                 # s: "Controller 1 is gone …" stands in the view
HELP = [("Backspace", "5 s back"), ("Enter", "keep"), ("Esc", "throw away"), ("C", "from above")]
_H: list = []
HUD: dict = {"live": None, "held": set(), "note": "", "bad": False, "area": None, "view": None}
STATS: dict = {}


# --------------------------------------------------------------------------------------------------- the screen

def rows() -> list:
    """The keys shown at the bottom: rows of (cap, what it does, pressed now)."""
    live = HUD["live"]
    if live is None:
        return []
    out = [[(cap, text, key in HUD["held"]) for key, cap, text in (live.caps() if hasattr(live, "caps") else T.caps(live.model.axes))]]
    dev = live.device
    if dev is not None and dev.current is not None:
        row = drive_devices.caps(dev.current, dev.binding, dev.raw, live.model.axes)
        out += [row] if row else []                                # (the user may have set everything to nothing)
    if live.towed is not None and live.towed.words():              # task 0884c: what hangs behind it
        out.append([(cap, text, key in HUD["held"]) for cap, text, key in live.towed.words()])
    leads = live.lead_words()
    if leads:
        row = [(str(n), f"{name} {pct:.0f} %", on) for n, name, pct, on in leads]
        out.append(row + [("R", "up", "R" in HUD["held"]), ("F", "down", "F" in HUD["held"])])
    view = HUD["view"]
    above = view is not None and view.follow.mode == T.ABOVE
    out.append([(k, "from behind" if k == "C" and above else t, False) for k, t in HELP])
    return out


def _colours() -> dict:
    from . import ui_colours
    p = ui_colours.palette()
    return {"back": hover.DARK, "cap": (1.0, 1.0, 1.0, 0.16), "on": (*C.floats(p.highlight.line), 1.0),
            "text": (1.0, 1.0, 1.0, 1.0), "dim": (0.8, 0.8, 0.8, 1.0), "ink": (0.05, 0.05, 0.05, 1.0), "bad": (1.0, 0.75, 0.25, 1.0)}


def _box(x0, y0, x1, y1, col) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    gpu.state.blend_set("ALPHA")                                  # (a drawn text switches it off)
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    sh.uniform_float("color", col)
    batch_for_shader(sh, "TRI_FAN", {"pos": [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]}).draw(sh)


def _text(x, y, size, text, col) -> float:
    import blf
    blf.size(0, size)
    blf.color(0, *col)
    blf.position(0, x, y, 0)
    blf.draw(0, text)
    return blf.dimensions(0, text)[0]


def _wide(size, text) -> float:
    import blf
    blf.size(0, size)
    return blf.dimensions(0, text)[0]


def lay_out(region_width: float, k: float, wide) -> list:
    """[[(cap, text, on, x, cap width)] …] of the rows that fit the picture, middle of each row in its middle; a row that is too
    wide goes on in the next one. ``wide(size, text)`` = px."""
    out = []
    for row in rows():
        now, w = [], 0.0
        made = []
        for cap, text, on in row:
            cw = max(wide(13 * k, cap) + 12 * k, 24 * k)
            full = cw + 6 * k + wide(13 * k, text) + 16 * k
            if now and w + full > region_width - 40 * k:
                made.append((now, w))
                now, w = [], 0.0
            now.append((cap, text, on, w, cw))
            w += full
        made.append((now, w))
        out += [[(c, t, on, x + (region_width - w) / 2, cw) for c, t, on, x, cw in now] for now, w in made]
    return out


def draw_text() -> None:
    ctx = bpy.context
    live = HUD["live"]
    if live is None or live.ended or ctx.area != HUD["area"]:
        return
    try:
        import gpu
        region = ctx.region
        k = V._scale()
        col = _colours()
        gpu.state.blend_set("ALPHA")
        big, small = live.head()
        x, top = _left(ctx.area, region) + 20 * k, region.height - _top(ctx.area) - 50 * k
        w = max(_wide(30 * k, big), _wide(15 * k, small)) + 24 * k
        _box(x - 12 * k, top - 36 * k, x + w - 12 * k, top + 34 * k, col["back"])
        _text(x, top, 30 * k, big, col["text"])
        _text(x, top - 24 * k, 15 * k, small, col["dim"])
        line = HUD["note"] or live.said()
        if line:
            w = _wide(17 * k, line)
            y = region.height * 0.68
            _box((region.width - w) / 2 - 12 * k, y - 10 * k, (region.width + w) / 2 + 12 * k, y + 22 * k, col["back"])
            _text((region.width - w) / 2, y, 17 * k, line, col["bad"] if HUD["bad"] else col["text"])
        laid = lay_out(region.width, k, _wide)
        step = 32 * k
        y = 16 * k + step * (len(laid) - 1)
        for row in laid:
            a, b = row[0][3] - 10 * k, row[-1][3] + row[-1][4] + 6 * k + _wide(13 * k, row[-1][1]) + 10 * k
            _box(a, y - 4 * k, b, y + 28 * k, col["back"])
            for cap, text, on, x, cw in row:
                _box(x, y, x + cw, y + 24 * k, col["on"] if on else col["cap"])
                _text(x + (cw - _wide(13 * k, cap)) / 2, y + 7 * k, 13 * k, cap, col["ink"] if on else col["text"])
                _text(x + cw + 6 * k, y + 7 * k, 13 * k, text, col["text"])
            y -= step
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 - a drawing never breaks the view
        V._once("the keys could not be drawn", exc)


def _left(area, region) -> float:
    """Px of the picture that the left panel covers."""
    return sum(r.width for r in area.regions if r.type == "TOOLS" and r.width > 1 and r.x < region.x + r.width and r.x >= region.x)


def _top(area) -> float:
    return sum(r.height for r in area.regions if r.type in ("HEADER", "TOOL_HEADER") and r.height > 1)


def draw_view() -> None:
    live = HUD["live"]
    if live is None or live.ended or bpy.context.area != HUD["area"]:
        return
    try:
        for m in live.shown():
            if m.drawn:
                m.draw()
    except Exception as exc:  # noqa: BLE001
        V._once("the thing that is driven could not be drawn", exc)


class Tool:
    """What ``drive_view`` draws of it: the way so far. While it is there nothing else takes the mouse."""

    def __init__(self, live):
        self.live, self.line = live, None
        self.show()

    def show(self) -> None:
        way = self.live.line()
        self.line = V.Line("driven", way, self.live.dots() if hasattr(self.live, "dots") else [], True, "") if len(way) > 1 else None

    def words(self) -> list:
        return []


# ------------------------------------------------------------------------------------------------ the operators

def who(context) -> tuple:
    """(object, its drive or None, why not): the thing that is selected, else the picked drive's."""
    scene = context.scene
    ob, why = thing_from_selection(context)
    if ob is None:
        item = DR.active(scene)
        ob = DR.thing_of(scene, item) if item is not None else None
        return (ob, item, "") if ob is not None else (None, None, why or "Select a machine, a vehicle or a prop first")
    item = DR.active(scene)
    if item is None or item.thing != ob:
        item = next((it for it in DR.items(scene) if it.thing == ob), None)
    return ob, item, ""


def place_of(context, here: bool) -> tuple:
    """(drive, (piece, place)) where it is driven again: the place clicked with the right mouse button, or the picked dot."""
    scene = context.scene
    if here:
        at, V.STATE["menu"] = V.STATE["menu"], None
        if at is None:
            raise ValueError("Right-click a path in the view first")
        src, line, dot, row = at
        from . import drive_dots as DD
        item = src._item(context, line)
        if dot is None:
            return item, DD.at_of(line, row)
        got = dot.id
    else:
        item = DR.active(scene)
        got = DR.picked(item) if item is not None else None
        if got is None:
            raise ValueError("Click a dot of the path first")
    what, i, k = got
    if what == "point":
        return item, (i, float(k))
    return item, (i, float(getattr(DR.read(item).pieces[i], DR.KEYS[what])[k, 0]))


class FRESING_OT_drive_live(bpy.types.Operator):
    """Drive the selected machine, vehicle or prop yourself with the arrow keys or a game controller; the view goes with it. Enter
    keeps the drive as a take, Esc throws it away. The keys are shown on the screen"""

    bl_idname = "fresing.drive_live"
    bl_label = "Drive it yourself"
    bl_options = set()                       # no UNDO: its end pushes one step (task 0565)

    kind: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The kind of vehicle it drives as")
    preset: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The vehicle of that kind")
    again: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Drives a stretch of the picked drive again")
    here: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="From the place clicked with the right mouse button")

    @classmethod
    def description(cls, context, properties):
        if properties.again:
            return ("Drive on yourself from this place, as fast as it goes there. End beside the old path and it goes on along it; "
                    "else the drive ends where you stop. It is kept as a new take")
        return " ".join(cls.__doc__.split())

    @classmethod
    def poll(cls, context):
        return _poll(cls, context)

    def invoke(self, context, event):
        if V.STATE["tool"] is not None or V.STATE["hold"] is not None or L.RUN["live"] is not None:
            return {"CANCELLED"}
        scene, again = context.scene, None
        menu = V.STATE["menu"]
        try:
            if self.again:
                item, again = place_of(context, self.here)
                ob, why = DR.thing_of(scene, item), DR.problem(scene, item)
            else:
                ob, item, why = who(context)
        except ValueError as exc:
            ob, item, why = None, None, str(exc)
        if ob is None or why:
            self.report({"WARNING"}, why or "Select a machine, a vehicle or a prop first")
            return {"CANCELLED"}
        if item is None and not self.kind:
            self.kind = DR.says_kind(scene, ob)                   # a machine on track sets is not asked how it drives
            if not self.kind:
                return self._ask(context)
        win, area, region = V.view(context)
        if area is None or region is None:
            self.report({"WARNING"}, "Open a 3D view first")
            return {"CANCELLED"}
        if context.area != area or context.region != region:       # pressed in a panel: it runs in the view
            V.STATE["menu"] = menu
            with context.temp_override(window=win, area=area, region=region):
                r = bpy.ops.fresing.drive_live("INVOKE_DEFAULT", kind=self.kind, preset=self.preset, again=self.again, here=self.here)
            return {"FINISHED"} if "FINISHED" in r else {"CANCELLED"}
        screen = context.screen
        if screen is not None and screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        name = item.name if item is not None else ""
        if DR.still(scene):                                       # (a step of its own: Esc leaves the animation off)
            from .ops_panels import undo_step
            undo_step("Stop animation")
            self.report({"INFO"}, "The built animation was taken off. Build & play builds it again")
        kind = self.kind if item is None else DR.read(item).kind
        if kind in DR.BEFORE:                                     # task 0843b: the model becomes a vessel, a step of its own
            try:
                made = DR.BEFORE[kind](scene, ob, self.preset)
            except (ValueError, RuntimeError) as exc:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
            if made:
                from .ops_panels import undo_step
                undo_step("Make it a vessel")
        try:
            live = L.Live(scene, ob, DR.get(scene, name), self.kind if item is None else "", self.preset if item is None else "", again)
        except (ValueError, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return self._start(context, live, area)

    def _ask(self, context):
        def draw(menu, _ctx):
            menu.layout.operator_context = "INVOKE_DEFAULT"
            for kind, preset, title in L.kinds(context.scene):
                op = menu.layout.operator("fresing.drive_live", text=title)
                op.kind, op.preset = kind, preset
        if len(drive_models.kinds()) < 2:
            self.kind = drive_models.kinds()[0]
            return self.invoke(context, None)
        context.window_manager.popup_menu(draw, title="Drives as", icon="AUTO")
        return {"CANCELLED"}

    def _start(self, context, live, area):
        self.live, self.area = live, area
        live.device = DV.for_drive()
        self.dev, self.until = "", 0.0
        self.held, self.pressed = set(), []
        self.round = None
        self.count, self.busy, self.t0 = 0, 0.0, time.perf_counter()
        self.at = self.t0
        L.RUN["live"] = live
        V._forget()
        self.tool = V.STATE["tool"] = Tool(live)
        self.view = L.View(area, live)
        HUD.update(live=live, held=self.held, note="", bad=False, area=area, view=self.view)
        hover.watch(self)
        sp = bpy.types.SpaceView3D
        if not _H:
            _H.append(sp.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
            _H.append(sp.draw_handler_add(draw_text, (), "WINDOW", "POST_PIXEL"))
        self.timer = context.window_manager.event_timer_add(TICK, window=context.window)
        context.window_manager.modal_handler_add(self)
        V.redraw()
        return {"RUNNING_MODAL"}

    def _end(self, context, how):
        """The view, the drawing and – unless it was kept – the thing as they were."""
        s = time.perf_counter() - self.t0
        STATS.update(pictures=self.count, seconds=s, tick_ms=1000.0 * self.busy / max(self.count, 1), **L.STATS)
        timer, self.timer = self.timer, None
        if timer is not None:
            context.window_manager.event_timer_remove(timer)
        while _H:
            bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
        try:
            self.live.close()
        except ReferenceError:                                    # (another project meanwhile)
            pass
        if L.RUN["live"] is self.live:
            L.RUN["live"] = None
        self.view.close()
        HUD.update(live=None, held=set(), note="", bad=False, area=None, view=None)
        if V.STATE["tool"] is self.tool:
            V.STATE["tool"] = None
        V.redraw()
        return how

    def cancel(self, context):
        self._end(context, {"CANCELLED"})

    def modal(self, context, event):
        if self.live.ended or hover.undo_asked(self, event) == "done" or V.STATE["tool"] is not self.tool:
            return self._end(context, {"CANCELLED"})
        try:
            return self._event(context, event)
        except ReferenceError:
            return self._end(context, {"CANCELLED"})
        except Exception as exc:  # noqa: BLE001 - nothing of the project was changed
            print("Fresing Render (drive it yourself):", exc)
            self.report({"WARNING"}, f"The drive stopped: {exc}")
            return self._end(context, {"CANCELLED"})

    def _say(self, text: str = "", bad: bool = False) -> None:
        self.until = 0.0
        HUD.update(note=text, bad=bad)

    def _device(self, now: float) -> None:
        """A controller that comes, goes or is taken over by another is said for a few seconds; the drive goes on."""
        name = self.live.device.name
        if name != self.dev:
            if not name:
                self._say(f"{self.dev} is gone: the arrow keys go on", bad=True)
            elif self.dev or self.live.seconds > 0.0:
                self._say(f"{name} drives")
            self.dev, self.until = name, now + SAID_S
        elif self.until and now > self.until:
            self._say()

    def _event(self, context, event):
        t, live = event.type, self.live
        self.held.discard("SHIFT")                                # either one, and let go in another window too
        if event.shift:
            self.held.add("SHIFT")
        if t == "TIMER":
            self._tick()
            return {"PASS_THROUGH"}
        if t == "WINDOW_DEACTIVATE":                              # another program: no key stays down
            self.held.clear()
            return {"PASS_THROUGH"}
        press = event.value == "PRESS"
        if t in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            if self.round is not None:
                self.view.follow.look(event.mouse_x - self.round[0], self.round[1] - event.mouse_y)
                self.round = (event.mouse_x, event.mouse_y)
                self._picture()
                return {"RUNNING_MODAL"}
            return {"PASS_THROUGH"}
        if t == "MIDDLEMOUSE":
            self.round = (event.mouse_x, event.mouse_y) if press else None
            return {"RUNNING_MODAL"}
        if t in {"WHEELUPMOUSE", "WHEELDOWNMOUSE"} and press:
            self.view.follow.nearer(1 if t == "WHEELUPMOUSE" else -1)
            self._picture()
            return {"RUNNING_MODAL"}
        if press and (event.ctrl or event.alt or event.oskey):
            if t in {"Z", "Y"}:
                self._say("Backspace goes 5 s back. Enter keeps the drive, Esc throws it away – then Ctrl+Z")
            elif t == "S":
                self._say("Press Enter or Esc first, then save")
            return {"RUNNING_MODAL"}
        if t in {"LEFT_SHIFT", "RIGHT_SHIFT"}:
            return {"RUNNING_MODAL"}
        if t in T.EVENTS:
            key = T.EVENTS[t]
            if press and not event.is_repeat:
                self.held.add(key)
                self.pressed.append(key)
                self._say()
            elif event.value == "RELEASE":
                self.held.discard(key)
            return {"RUNNING_MODAL"}
        if not press or event.is_repeat:
            return {"RUNNING_MODAL"}
        if t == "ESC":
            return self._end(context, {"CANCELLED"})
        if t in {"RET", "NUMPAD_ENTER"}:
            return self._keep(context)
        if t == "BACK_SPACE":
            live.back()
            self._say("5 s back" if live.seconds > 0 else "Back at the start")
            self._picture()
        elif t == "C":
            f = self.view.follow
            f.set(T.BEHIND if f.mode == T.ABOVE else T.ABOVE)
            self._picture()
        elif t in T.DIGITS:
            live.pick_lead(T.DIGITS.index(t))
        elif t == "U" and live.towed is not None:
            self._say(live.towed.let_go())
            self.until = time.perf_counter() + SAID_S
        return {"RUNNING_MODAL"}

    def _picture(self, dt: float = 0.0) -> None:
        self.view.tick(self.live, dt)
        self.tool.show()
        self.area.tag_redraw()

    def _tick(self) -> None:
        now = time.perf_counter()
        dt, self.at = now - self.at, now
        pressed, self.pressed = self.pressed, []
        self.live.tick(self.held, pressed, dt)
        self._device(now)
        if self.live.towed is not None:
            text, bad = self.live.towed.told()
            if text and text != HUD["note"]:
                self._say(text, bad)
            if text:
                self.until = now + (0.5 if bad else SAID_S)
        self._picture(dt)
        self.count += 1
        self.busy += time.perf_counter() - now

    def _keep(self, context):
        try:
            item, words = self.live.keep()
        except (ValueError, RuntimeError) as exc:
            if not self.live.ended:                               # it never moved: it goes on
                self._say(str(exc), bad=True)
                return {"RUNNING_MODAL"}
            self.report({"WARNING"}, str(exc))
            return self._end(context, {"CANCELLED"})
        from . import panels
        from .ops_panels import undo_step
        undo_step("Drive it yourself")
        panels.open_to("FRESING_PT_drive")
        self.report({"INFO"}, words)
        return self._end(context, {"FINISHED"})


class FRESING_OT_drive_take_remove(bpy.types.Operator):
    """Removes the picked take. The other takes stay; the last one goes with its drive"""

    bl_idname = "fresing.drive_take_remove"
    bl_label = "Remove take"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context, need=True)

    def execute(self, context):
        item = DR.active(context.scene)
        DR.remove_take(context.scene, item, DR.take_index(item))
        V.redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_drive_live, FRESING_OT_drive_take_remove)
