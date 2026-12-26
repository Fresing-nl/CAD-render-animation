"""Controllers to drive with (task 0846e): the ones that are plugged in, what the user set for them, and their page in Fresing
Settings > Controllers. The sums and the file: ``core/drive_devices.py``; Windows' part: ``core/gamepad.py``.

- ``for_drive()`` -> what "Drive it yourself…" (``ops_drive_live``) hands to ``drive_live.Live.device``.
- ``SOURCES`` = what looks for devices; a new sort of device (0846f's wheel) is one more function there, a test's made-up one too
  (``made_up`` / ``pull_out``).
- The page lists every device with what each of its parts does and a bar that moves with it. Only while that page is on the
  screen a timer asks the devices, and it draws the page again only when a number changed.
"""

from __future__ import annotations

import math
import os

import bpy
from bpy.props import FloatProperty, StringProperty

from .. import winplace
from ..core import drive_devices as DD
from ..core import gamepad
from ..core.settings_pages import Page, Section
from .ui import gap, hint, wrap

PADS = gamepad.Pads()
SOURCES: list = [PADS.look]
ENV = "FRESING_DEVICES_FILE"                 # a test's own file
PAGE = "devices"
LIVE_S, IDLE_S = 1.0 / 20.0, 0.5             # s between two looks: a device is there / none
_OWN: dict = {"read": False, "own": {}, "note": ""}
_KEPT: dict = {}                             # key -> the binding in use
_SEEN: dict = {"now": None}


def path() -> str:
    return os.environ.get(ENV) or os.path.join(bpy.utils.user_resource("CONFIG"), DD.FILE_NAME)


def own() -> dict:
    """{key: ``Binding``} the user changed."""
    if not _OWN["read"]:
        _OWN["own"], _OWN["note"] = DD.load(path())
        _OWN["read"] = True
    return _OWN["own"]


def forget() -> None:
    """The file is read again (tests)."""
    _OWN.update(read=False, own={}, note="")
    _KEPT.clear()


def binding_of(device):
    key = device.key
    if key not in _KEPT:
        _KEPT[key] = own().get(key) or DD.standard(device)
    return _KEPT[key]


def change(device, binding) -> None:
    """What the user set for this sort of device, kept for every project. OSError or ValueError when it cannot be written."""
    all_ = dict(own())
    if binding is None or DD.same(binding, DD.standard(device)):
        all_.pop(device.key, None)
    else:
        all_[device.key] = binding
    DD.save(path(), all_)
    _OWN["own"] = all_
    _KEPT.clear()


DEVICES = DD.Devices(SOURCES, binding_of, winplace.app_in_front)


def for_drive() -> DD.Devices:
    """All controllers as one device, for a drive that starts now."""
    DEVICES.begin()
    return DEVICES


def made_up(raw=None, name: str = "Made-up controller") -> DD.MadeUp:
    """A controller that is not there, plugged in until ``pull_out`` (tests, the test tour, the PC check, pictures)."""
    dev = DD.MadeUp(gamepad.PARTS, dict(raw or {}), name)
    SOURCES.append(dev.look)
    return dev


def pull_out(dev) -> None:
    SOURCES[:] = [s for s in SOURCES if getattr(s, "__self__", None) is not dev]


def found() -> str:
    """What is plugged in, in words (the PC check)."""
    names = [d.name for d, _raw in DEVICES.look()]
    if names:
        return "controller found: " + ", ".join(names)
    odd = sorted({c for c in PADS.codes.values() if c not in (gamepad.OK, gamepad.NOT_THERE)})
    said = PADS.why or f"asked {PADS.said}" + (f", it answered {', '.join(str(c) for c in odd)}" if odd else "")
    return f"controller: none – skipped ({said})"


TEST_RAW = ((1.0, {}), (2.0, {"right_trigger": 1.0}), (1.2, {"right_trigger": 1.0, "left_x": -1.0}), (0.5, None))


def test_check(scene, item) -> dict:
    """A made-up controller drives the drive's thing, is pulled out on the way, the arrow keys go on; nothing of the project
    changes (the test tour, the PC check). The user's own choices and a real controller stay out of it."""
    from . import drive_live as L
    dev = DD.MadeUp(gamepad.PARTS, {})
    dev.raw = still = {p.name: 0.0 for p in dev.parts}
    live = L.Live(scene, item=item)
    try:
        live.device = DD.Devices([dev.look])
        dt, got, h = 1.0 / 60.0, {}, live.rec.state.heading
        for i, (seconds, raw) in enumerate(TEST_RAW):
            dev.raw = None if raw is None else {**still, **raw}
            for _ in range(int(round(seconds / dt))):
                live.tick((), (), dt)
            if i == 0:
                got["waited"] = live.waiting and live.seconds == 0.0
            elif i == 2:
                got.update(metres=live.metres, turned=math.degrees(live.rec.state.heading - h))
        got["gone"] = live.keys.lost and live.controls.axes() == (0.0,) * 4
        way = live.metres
        L.drive_with(live, ((1.5, ("UP",)),))
        got["keys"] = live.metres - way
        got["as_driven"] = live.take()[0].as_driven
        return got
    finally:
        live.close()


# ------------------------------------------------------------------------------------------------ the page

def _numbers(there) -> tuple:
    return tuple((d.id, tuple(sorted((n, round(float(v) * 50.0)) for n, v in raw.items()))) for d, raw in there)


def _on_screen() -> list:
    """The areas that show the page now."""
    from . import ops_settings, ui_settings
    if ui_settings.current() != PAGE:
        return []
    return [a for a in (ops_settings.settings_area(w) for w in ops_settings.settings_windows()) if a is not None]


def _tick():
    from . import ui_settings
    try:
        areas = _on_screen()
    except (AttributeError, ReferenceError, RuntimeError):
        areas = []
    if not areas:
        return None
    there = DEVICES.look()
    now = _numbers(there)
    if now != _SEEN["now"]:
        _SEEN["now"] = now
        for a in areas:                                            # the page alone, not the 3D view behind it
            for r in a.regions:
                if r.type == ui_settings.REGION:
                    r.tag_redraw()
    return LIVE_S if there else IDLE_S


def draw_page(layout, context, _prefs) -> None:
    if not bpy.app.background and not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=LIVE_S)
    there = DEVICES.look()
    _SEEN["now"] = _numbers(there)
    own()
    hint(layout, context, "For Drive it yourself… (4 Motion > Drive along a path). The arrow keys always work too.")
    if _OWN["note"]:
        wrap(layout, context, _OWN["note"], icon="ERROR", alert=True)
    gap(layout)
    if not there:
        layout.label(text="No controller is plugged in", icon="INFO")
        hint(layout, context, PADS.why or "Plug one in or switch it on: it shows here by itself, within two seconds. "
                                         "A steering wheel or a flight stick is not read yet.")
        return
    for i, (dev, raw) in enumerate(there):
        if i:
            gap(layout)
        _device(layout.box(), context, dev, raw)
    if len({d.key for d, _r in there}) < len(there):
        hint(layout, context, "Controllers of one sort share these choices. The one you touch drives.")


def _device(box, context, dev, raw) -> None:
    b = binding_of(dev)
    head = box.row()
    head.label(text=dev.name, icon="CHECKMARK")
    sub = head.row()
    sub.enabled = not DD.same(b, DD.standard(dev))
    sub.operator("fresing.settings_device_reset", text="Reset", icon="LOOP_BACK").key = dev.key
    titles = dict(DD.halves(dev.parts))
    col = box.column(align=True)
    for f, title in DD.FUNCTIONS:
        row = col.split(factor=0.34, align=True)
        row.label(text=title)
        half = DD.used(b, f)
        rest = row.split(factor=0.62, align=True)
        op = rest.operator("fresing.settings_device_use", text=titles.get(half, half[:-1]) or "Nothing", icon="DOWNARROW_HLT")
        op.key, op.function = dev.key, f
        rest.progress(text="", factor=DD.level(b, f, raw), type="BAR")
    row = box.row(align=True)
    row.enabled = DD.has_stick(b, dev.parts)
    row.label(text=f"Dead zone of the sticks: {100.0 * DD.dead_zone(b, dev.parts):.0f} %")
    for icon, by in (("REMOVE", -DD.DEAD_STEP), ("ADD", DD.DEAD_STEP)):
        op = row.operator("fresing.settings_device_dead", text="", icon=icon)
        op.key, op.by = dev.key, by
    box.label(text="You move: " + (", ".join(DD.moved(dev.parts, raw)) or "nothing"), icon="DOT")


def _device_of(op, key: str):
    dev = next((d for d, _raw in DEVICES.look() if d.key == key), None)
    if dev is None:
        op.report({"WARNING"}, "That controller is no longer plugged in")
    return dev


def _change(op, dev, binding) -> set:
    try:
        change(dev, binding)
    except (OSError, ValueError) as exc:
        op.report({"ERROR"}, f"Your choice could not be kept: {exc}")
        return {"CANCELLED"}
    from . import ops_setup
    ops_setup.redraw_all()
    return {"FINISHED"}


class FRESING_OT_settings_device_use(bpy.types.Operator):
    """Pick which stick, trigger or button does this. The bar beside it moves when you press it. Your choice is kept on this PC, for
    every project"""

    bl_idname = "fresing.settings_device_use"
    bl_label = "What does this"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The sort of controller")
    function: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="What it does, such as go+")
    half: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The part and its direction, such as left_x-; - for nothing")

    def invoke(self, context, event):
        dev = _device_of(self, self.key)
        if dev is None:
            return {"CANCELLED"}
        key, function = self.key, self.function
        entries = [("-", "Nothing"), *DD.halves(dev.parts, function)]

        def draw(menu, _ctx):
            menu.layout.operator_context = "EXEC_DEFAULT"
            for half, title in entries:
                op = menu.layout.operator("fresing.settings_device_use", text=title)
                op.key, op.function, op.half = key, function, half
        context.window_manager.popup_menu(draw, title=DD.TITLES.get(function, function))
        return {"FINISHED"}

    def execute(self, context):
        dev = _device_of(self, self.key)
        if dev is None:
            return {"CANCELLED"}
        try:
            new = DD.put(binding_of(dev), self.function, "" if self.half == "-" else self.half, dev.parts)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return _change(self, dev, new)


class FRESING_OT_settings_device_dead(bpy.types.Operator):
    """How far a stick moves before it counts. Make it larger when the vehicle creeps or turns while you hold nothing"""

    bl_idname = "fresing.settings_device_dead"
    bl_label = "Dead zone"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The sort of controller")
    by: FloatProperty(default=DD.DEAD_STEP, options={"HIDDEN", "SKIP_SAVE"}, description="How much larger, as a share of the stick's way")

    def execute(self, context):
        dev = _device_of(self, self.key)
        if dev is None:
            return {"CANCELLED"}
        b = binding_of(dev)
        return _change(self, dev, DD.with_dead_zone(b, dev.parts, DD.dead_zone(b, dev.parts) + self.by))


class FRESING_OT_settings_device_reset(bpy.types.Operator):
    """Everything on this sort of controller does what it did when you first plugged it in"""

    bl_idname = "fresing.settings_device_reset"
    bl_label = "Reset"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The sort of controller")

    def execute(self, context):
        dev = _device_of(self, self.key)
        return {"CANCELLED"} if dev is None else _change(self, dev, None)


SETTINGS_PAGES = (Page(PAGE, "Controllers", "AUTO", 95, needs_prefs=False),)
SETTINGS_SECTIONS = (Section(PAGE, "devices", 10, draw_page),)
CLASSES = (FRESING_OT_settings_device_use, FRESING_OT_settings_device_dead, FRESING_OT_settings_device_reset)
