"""Settings > Assets > Libraries by address – the buttons (task 0506).

+ Add a library… asks for a name and an address in a function window; the address is checked in a helper thread (its
``_asset-library-meta.json`` read with a 10 s time-out and the app's User-Agent) and only a real library is added. The
check's answer shows in the box (``STATE``); a failed check keeps what was typed for the next try. Remove asks once.
None of these is in ``lock.ALLOWED``: in the Client view the box is facts only.
"""

from __future__ import annotations

import queue
import threading

import bpy
from bpy.props import BoolProperty, StringProperty

from ..core import libraries as core
from . import libraries

STATE: dict = {"state": "idle", "text": "", "ok": None, "name": "", "url": "", "thread": None}
_ANSWERS: queue.Queue = queue.Queue()
POLL = 0.2


def reset() -> None:
    STATE.update(state="idle", text="", ok=None, name="", url="", thread=None)


def _redraw() -> None:
    for win in getattr(bpy.context.window_manager, "windows", ()):
        for area in win.screen.areas:
            area.tag_redraw()


def _check(name: str, url: str, version: str, pol: dict | None = None) -> None:
    try:
        found = core.probe(url, version, policy=pol)
        _ANSWERS.put((name, url, found, ""))
    except (ValueError, OSError, core.NotALibrary) as exc:
        _ANSWERS.put((name, url, None, str(exc)))
    except Exception as exc:  # noqa: BLE001 - a helper thread never raises into nothing
        _ANSWERS.put((name, url, None, f"The address could not be checked ({exc.__class__.__name__})."))


def finish(name: str, url: str, found, error: str) -> None:
    """The check's answer (in Blender's thread): add the library, or say why not."""
    STATE["thread"] = None
    if found is None:
        STATE.update(state="done", ok=False, text=error)
        return
    try:
        libraries.add(name, found.url)
    except (ValueError, OSError) as exc:
        STATE.update(state="done", ok=False, text=str(exc))
        return
    count = f"{found.count} asset{'' if found.count == 1 else 's'}" if found.count is not None else "its assets"
    STATE.update(state="done", ok=True, name="", url="",
                 text=f"Added \"{name}\": {count}. The pictures come in the background; an asset downloads when you "
                      "use it.")


def _poll():
    try:
        name, url, found, error = _ANSWERS.get_nowait()
    except queue.Empty:
        return POLL if STATE["state"] == "checking" else None
    finish(name, url, found, error)
    _redraw()
    return None


def start_check(name: str, url: str) -> str:
    """Check the address in a helper thread; '' when started, else the plain reason it cannot start."""
    if STATE["state"] == "checking":
        t = STATE.get("thread")
        if t is not None and t.is_alive():
            return "Still checking the last address – a moment."
        try:                                        # the timer was lost (a project opened meanwhile): take the answer
            finish(*_ANSWERS.get_nowait())
        except queue.Empty:
            reset()
    if not libraries.policy()["user_addresses"]:
        return core.COMPANY_ONLY                       # task 0507: the company switch – nothing is asked
    if not libraries.online():
        return ("Online access is off, so the address cannot be checked. Allow online access (Fresing Settings > "
                "Updates) and try again.")
    try:
        url, note = core.normalise(url)
        name = core.check_name(name, libraries.state()["libraries"])
        data = libraries.state()
        if any(x["url"] == url for x in data["libraries"]):
            core.add(data, name, url)                  # raises "already in the list as …"
    except ValueError as exc:
        return str(exc)
    STATE.update(state="checking", ok=None, name=name, url=url,
                 text=f"Checking {url} …" + (f" ({note})" if note else ""))
    t = threading.Thread(target=_check, args=(name, url, libraries._version(), libraries.policy()), daemon=True,
                         name="fresing-library-check")
    STATE["thread"] = t
    t.start()
    if not bpy.app.timers.is_registered(_poll):
        bpy.app.timers.register(_poll, first_interval=POLL, persistent=True)   # survives opening a project
    return ""


def wait(timeout: float = 15.0) -> None:
    """Tests and the PC check: wait for the check and take its answer."""
    t = STATE.get("thread")
    if t is not None:
        t.join(timeout)
    try:
        finish(*_ANSWERS.get(timeout=1.0))
    except queue.Empty:
        pass


class FRESING_OT_library_add(bpy.types.Operator):
    """Adds an asset library a company, a supplier or a partner offers by its address. Type a name and paste the
    address; the app checks that a library is there before it adds it. Its pictures come in the background, an asset
    downloads when you use it"""

    bl_idname = "fresing.library_add"
    fr_form = "window"
    bl_label = "Add a library"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Name", description="The library's name in the list and in the picker, e.g. 'Our "
                                                  "supplier's machines'")
    url: StringProperty(name="Address", description="The library's web address, e.g. https://example.com/assets/ – "
                                                    "the folder that holds its _asset-library-meta.json")

    def invoke(self, context, event):
        if not self.name and not self.url:
            self.name, self.url = STATE.get("name") or "", STATE.get("url") or ""
        from . import form_window
        return form_window.open(self, context, width=460, height=230, title="Add a library", confirm="Add",
                                icon="ADD")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        layout.prop(self, "url")
        layout.label(text="The address must start with https:// (http:// only inside your company).")

    def execute(self, context):
        why = start_check(self.name, self.url)
        if why:
            self.report({"ERROR"}, why)
            return {"CANCELLED"}
        self.report({"INFO"}, STATE["text"])
        return {"FINISHED"}


class FRESING_OT_library_remove(bpy.types.Operator):
    """Takes this library off the list. What it downloaded stays on this PC in Blender's cache, and copies you kept in
    your own folders never go. Add it again with + Add a library…"""

    bl_idname = "fresing.library_remove"
    bl_label = "Remove the library"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Library", options={"SKIP_SAVE"})

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event, title=f"Remove \"{self.name}\"?",
                                                     message="Its downloads stay on this PC.", confirm_text="Remove")

    def execute(self, context):
        if not any(x["name"] == self.name for x in libraries.state()["libraries"]):
            self.report({"ERROR"}, f"There is no library called \"{self.name}\".")
            return {"CANCELLED"}
        try:
            libraries.remove(self.name)
        except OSError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        STATE.update(state="done", ok=True, text=f"Removed \"{self.name}\".")
        self.report({"INFO"}, f"Removed \"{self.name}\"")
        return {"FINISHED"}


class FRESING_OT_library_switch(bpy.types.Operator):
    """Switches this library on or off. Off: it is left out of the picker and Blender fetches nothing for it; what it
    downloaded stays on this PC"""

    bl_idname = "fresing.library_switch"
    bl_label = "Library on / off"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Library", options={"SKIP_SAVE"})
    on: BoolProperty(name="On", options={"SKIP_SAVE"})

    def execute(self, context):
        if not any(x["name"] == self.name for x in libraries.state()["libraries"]):
            self.report({"ERROR"}, f"There is no library called \"{self.name}\".")
            return {"CANCELLED"}
        try:
            libraries.set_on(self.name, self.on)
        except OSError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


CLASSES = (FRESING_OT_library_add, FRESING_OT_library_remove, FRESING_OT_library_switch)
