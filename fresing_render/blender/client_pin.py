"""A PIN on the Client view (task 0733): the state in memory, the dialog that sets it, the check Unlock… asks.

**It keeps a visitor in the Client view; it protects no data.** The PIN lives in this running app only – nothing in
the project, nothing in the settings folder, no saved field – and goes when the app closes or the Client view is left.
It is kept as a salted hash (``core/client_pin.py``), never the digits; the digits are operator properties with
``SKIP_SAVE`` + ``HIDDEN`` on operators without ``REGISTER``, so they never reach Blender's operator history or the Info
area, and no message here quotes them.

Every way a person at the screen can leave the Client view (task 0733's list, one place each):

* Fresing > Unlock… (the top bar's Fresing menu, the File menu, the Workspace list) – ``fresing.client_unlock`` asks
  for the PIN (``lock.py``);
* the Workspace list and Show everything refuse a click as before (task 0449);
* "Switch to theirs" (a colleague's workspace) refuses while a PIN is on (``ops_workspace.py``);
* "Open with the app's layout" restarts the app, which would forget the PIN: it is greyed while a PIN is on
  (``app_layout.py``);
* Show all of Blender, search, the Learning hub, opening or recovering a project, New / Open / Quit are refused in the
  Client view as before; Ctrl+Z never leaves it (``workspaces._before_undo``).

Scripts, tests and the PC check call ``ops_workspace.pick(…, leave=True)`` and are not asked: the buttons ask.
"""

from __future__ import annotations

import time

import bpy
from bpy.props import StringProperty

from ..core import client_pin as C

STATE = {"salt": "", "hash": ""}
TRIES = C.Tries()
CLOCK = [time.monotonic]          # tests put their own clock here
GUIDE = "client-pin"
REOPENED = [0]                    # times a wrong entry opened its dialog again (tests)


def active() -> bool:
    """A PIN is set for the running app."""
    return bool(STATE["hash"])


def set_pin(pin: str) -> None:
    STATE["salt"], STATE["hash"] = C.make(pin)
    TRIES.passed()


def clear() -> None:
    """The PIN goes (the Client view was left, or the app starts again)."""
    STATE["salt"] = STATE["hash"] = ""
    TRIES.passed()


def waiting() -> float:
    return TRIES.left(CLOCK[0]())


def verify(pin: str) -> str:
    """"" when ``pin`` is the PIN, else the sentence that says why not (a wrong try counts; the wait says how long)."""
    now = CLOCK[0]()
    left = TRIES.left(now)
    if left > 0:
        return C.wait_text(left)
    if C.check(pin, STATE["salt"], STATE["hash"]):
        TRIES.passed()
        return ""
    TRIES.failed(now)
    left = TRIES.left(now)
    return C.wait_text(left) if left > 0 else C.WRONG


def _again(idname: str, **props) -> None:
    """Open the dialog again from a timer (OK always closes Blender's dialog; a wrong entry opens it afresh)."""
    def go():
        wm = bpy.context.window_manager
        wins = list(getattr(wm, "windows", []))
        if not wins:
            return None
        win = wins[0]
        try:
            with bpy.context.temp_override(window=win, screen=win.screen):
                getattr(bpy.ops.fresing, idname.split(".")[1])("INVOKE_DEFAULT", **props)
            REOPENED[0] += 1
        except Exception as exc:  # noqa: BLE001 - the sentence is in the status bar anyway
            print("Fresing Render: the PIN dialog could not open again:", exc)
        return None
    if bpy.app.background:
        return
    bpy.app.timers.register(go, first_interval=0.05)


def reopen_unlock(note: str) -> None:
    _again("fresing.client_unlock", note=note)


def ask_in(layout, op) -> None:
    """The PIN field of Unlock… (its ``draw``): the wait when there is one, else the field; a note in red."""
    col = layout.column(align=True)
    left = waiting()
    if getattr(op, "note", ""):
        row = col.row()
        row.alert = True
        row.label(text=op.note, icon="ERROR")
    if left > 0:
        col.label(text=C.wait_text(left), icon="TIME")
        return
    col.label(text="Type the PIN to leave:")
    col.prop(op, "pin", text="PIN")


class FRESING_OT_client_pin_set(bpy.types.Operator):
    """Locks this project in the Client view with a 4-digit PIN: Fresing > Unlock… then asks for it. The PIN keeps a
    visitor in the Client view – it protects no data. It is kept only while the app runs and goes when the Client view
    is left"""

    bl_idname = "fresing.client_pin_set"
    bl_label = "Client view with a PIN…"
    bl_options = {"UNDO", "INTERNAL"}          # never REGISTER: the digits stay out of the operator history
    fr_form = "popup"      # two password fields and a sentence – too small for a window of its own (task 0733)

    pin1: StringProperty(name="PIN", subtype="PASSWORD", maxlen=C.LENGTH, options={"SKIP_SAVE", "HIDDEN"},
                         description="Four digits (0-9)")
    pin2: StringProperty(name="Again", subtype="PASSWORD", maxlen=C.LENGTH, options={"SKIP_SAVE", "HIDDEN"},
                         description="The same four digits again")
    note: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def invoke(self, context, event):
        self.pin1 = self.pin2 = ""
        return context.window_manager.invoke_props_dialog(
            self, width=380, title="Client view with a PIN", confirm_text="Lock with this PIN")

    def draw(self, context):
        col = self.layout.column(align=True)
        col.label(text="Fresing > Unlock… will ask for this PIN. It keeps a visitor in the Client view;")
        col.label(text="it protects no data. It goes when the Client view is left or the app closes.")
        col.separator()
        if self.note:
            row = col.row()
            row.alert = True
            row.label(text=self.note, icon="ERROR")
        col.prop(self, "pin1", text="PIN (4 digits)")
        col.prop(self, "pin2", text="Again")

    def execute(self, context):
        from . import ops_workspace
        from ..core import workspaces as W
        why = C.entered(self.pin1, self.pin2)
        if why:
            self.pin1 = self.pin2 = ""
            self.report({"WARNING"}, why)
            _again("fresing.client_pin_set", note=why)
            return {"CANCELLED"}
        pin = self.pin1
        self.pin1 = self.pin2 = ""
        res = ops_workspace.pick(self, context, W.NAMES["client"])
        if "FINISHED" in res:
            set_pin(pin)
            self.report({"INFO"}, "Client view with a PIN: Fresing > Unlock… asks for it")
        return res


CLASSES = (FRESING_OT_client_pin_set,)
