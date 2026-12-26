"""The render server in the app (task 0878b): what its panel rows and its Settings section need – the fields, the buttons,
and what is asked in a thread (the window never waits). The drawing is ``ui_server.py``, the work ``server_link.py``, the
words ``core/server_words.py``.

**The key** is never in a project, a report, a log or a picture: what is typed stays in this module (``_TYPED``) until it is
saved, and the field itself only ever gives back dots."""

from __future__ import annotations

import json
import os
import threading
import time

import bpy
from bpy.props import BoolProperty, EnumProperty, PointerProperty, StringProperty

from ..core import queue_store as qs
from ..core import server_words as SW
from ..server.parts import OUTSIDE
from . import queue, server_link

DOTS = "\u2022" * 8
CARDS_EVERY = 10.0                                # s between two looks at which card made which frame
SIZE_EVERY = 30.0                                 # s after which what goes there is worked out again

_TYPED = {"address": None, "key": ""}             # None = as saved
_TEST = {"busy": False, "ok": None, "lines": [], "no": 0}
_SIZE = {"key": None, "at": 0.0, "busy": False, "bytes": None}
_CARDS = {"dir": "", "at": 0.0, "busy": False, "seen": {}}
_DONE: list = []                                  # (what to do with it, answer) of threads that ended

# ---------------------------------------------------------------------------------------------------------------------
# threads: they never touch Blender; a timer takes their answers
# ---------------------------------------------------------------------------------------------------------------------


def redraw() -> None:
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
    except Exception:  # noqa: BLE001 - a window that is closing
        pass


def _take():
    while _DONE:
        then, answer = _DONE.pop(0)
        then(answer)
        redraw()
    return 0.2 if _TEST["busy"] or _SIZE["busy"] or _CARDS["busy"] else None


def _in_thread(work, then) -> None:
    def run():
        try:
            answer = work()
        except Exception as exc:  # noqa: BLE001 - said as "not known"
            print("Fresing Render: the render server's panel:", type(exc).__name__, flush=True)
            answer = None
        _DONE.append((then, answer))
    if not bpy.app.timers.is_registered(_take):
        bpy.app.timers.register(_take, first_interval=0.2, persistent=True)
    threading.Thread(target=run, name="fresing-server", daemon=True).start()


# ---------------------------------------------------------------------------------------------------------------------
# the settings: address, key, test, remove
# ---------------------------------------------------------------------------------------------------------------------


def typed() -> bool:
    """Something is typed that is not saved yet."""
    return bool(_TYPED["key"]) or _TYPED["address"] not in (None, server_link.state().get("address", ""))


def app_version() -> str:
    from .. import __version__
    return __version__


def test_result() -> tuple[bool | None, list[str]]:
    """(fine / not / None = not tested, the lines) of the last test in this session."""
    if _TEST["busy"]:
        return None, ["Asking the server…"]
    return _TEST["ok"], _TEST["lines"]


def _tested(no: int, said) -> None:
    if no != _TEST["no"]:                          # removed or asked again meanwhile
        return
    ok, lines = SW.hello_lines(said or {"error": "The server could not be asked"}, app_version(), bpy.app.version_string)
    _TEST.update(busy=False, ok=ok, lines=lines)


def save_typed() -> str:
    """What was typed is saved; '' or the reason it cannot be."""
    st = server_link.state()
    address = _TYPED["address"] if _TYPED["address"] is not None else st.get("address", "")
    key = _TYPED["key"] or st.get("key", "")
    if not address.strip():
        return "Type the server's address first"
    if not key:
        return "Paste your key first: whoever set up the server gives it to you"
    try:
        server_link.save(address, key)
    except ValueError as exc:
        return str(exc)
    except OSError as exc:
        return f"It could not be saved: {exc.strerror or type(exc).__name__}"
    _TYPED.update(address=None, key="")
    return ""


def test() -> None:
    _TEST["no"] += 1
    no = _TEST["no"]
    _TEST.update(busy=True)
    server_link.state_path()                       # (looked up here: a thread asks Blender nothing)
    _in_thread(server_link.hello, lambda said: _tested(no, said))


def server_runs(scene) -> bool:
    """A render of this PC is on the server now."""
    return queue.is_running(scene) and goes_there(queue.current(scene)[1])


_WENT: dict = {}


def goes_there(qdir: str) -> bool:
    if not qdir:
        return False
    if qdir not in _WENT:                          # (queue.json never changes once it is there)
        if not os.path.exists(os.path.join(qdir, "queue.json")):
            return False
        if len(_WENT) > 50:
            _WENT.clear()
        _WENT[qdir] = server_link.goes_there(qdir)
    return _WENT[qdir]


def stop_tip(now: bool) -> str:
    """What Stop / Stop now end while the render is on the server."""
    if now:
        return ("Stops the job the server renders, at once: the frames its graphics cards are making now are lost, the ones "
                "that are here stay. The other jobs stay waiting. Press it a second time when the server does not answer: "
                "this PC then no longer waits for it, and the server is told at the next contact")
    return ("Every graphics card of the server finishes the frame it is making and those frames still come back, then the "
            "job stops. The other jobs stay waiting for Start queue. Render again on the stopped job's row goes on where a "
            "film stopped")


class FRESING_OT_server_test(bpy.types.Operator):
    """Saves the address and the key on this PC and asks the server what it is: how many graphics cards, how much free
    space, and whether it has your version of the app. The answer comes under the button; the app does not wait for it"""

    bl_idname = "fresing.server_test"
    bl_label = "Test the connection"

    @classmethod
    def poll(cls, context):
        return not _TEST["busy"]

    def execute(self, context):
        if typed() or not server_link.is_set_up():
            why = save_typed()
            if why:
                _TEST.update(ok=False, lines=[why])
                self.report({"WARNING"}, why)
                redraw()
                return {"CANCELLED"}
        test()
        redraw()
        return {"FINISHED"}


class FRESING_OT_server_remove(bpy.types.Operator):
    """Forgets the render server on this PC: its address and your key are deleted here, and everything renders on this PC
    again. What is still on the server is deleted there after 7 days"""

    bl_idname = "fresing.server_remove"
    bl_label = "Remove"

    def execute(self, context):
        if server_runs(context.scene):
            why = "The server renders for you now: press Stop now in 7 Render queue first"
            _TEST.update(ok=False, lines=[why])
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        try:
            server_link.forget()
        except OSError as exc:
            self.report({"WARNING"}, f"It could not be removed: {exc.strerror or type(exc).__name__}")
            return {"CANCELLED"}
        _TYPED.update(address=None, key="")
        _TEST.update(busy=False, ok=None, lines=[], no=_TEST["no"] + 1)
        self.report({"INFO"}, "The render server is removed: everything renders on this PC")
        redraw()
        return {"FINISHED"}

# ---------------------------------------------------------------------------------------------------------------------
# before a start: how much goes there
# ---------------------------------------------------------------------------------------------------------------------


def _bytes_of(blends) -> int:
    """The copies and the files outside them, each file once."""
    files = set()
    for blend in blends:
        files.add(blend)
        try:
            with open(blend + OUTSIDE, encoding="utf-8") as fh:
                rows = json.load(fh)
            files.update(f for r in rows["files"] for f in r["files"])
            files.update(r["full"] for r in rows["cache"])
        except (OSError, ValueError, KeyError, TypeError):
            pass
    total = 0
    for f in files:
        try:
            total += os.path.getsize(f)
        except OSError:
            pass
    return total


def goes_bytes(scene) -> int | None:
    """What the waiting and the rendering jobs send at most (the server may have parts of it already). None: not worked out yet, or a job's
    project has no copy yet (it is made at the start)."""
    blends = []
    for j in queue.pending(scene):                 # (the one that renders too: the line stays as it was)
        if j.status in ("WAITING", "RUNNING"):
            blends.append((queue.store_job(j.job_id) or {}).get("blend", ""))
    key = tuple(sorted(set(blends)))
    if not key or "" in key:
        return None
    if _SIZE["key"] != key or time.time() - _SIZE["at"] > SIZE_EVERY:
        if not _SIZE["busy"]:
            if _SIZE["key"] != key:
                _SIZE["bytes"] = None
            _SIZE.update(key=key, busy=True)
            _in_thread(lambda: _bytes_of(key), _sized)
    return _SIZE["bytes"] if _SIZE["key"] == key else None


def _sized(n) -> None:
    _SIZE.update(busy=False, at=time.time(), bytes=n)


def old_copy(scene, job) -> bool:
    """A waiting job of another project whose copy was made before the server was set up: nobody knows its outside files.
    (The open project's copy is made anew at every start.)"""
    if job.status != "WAITING" or queue.is_own(scene, job) or not queue.pc_mode():
        return False
    blend = (queue.store_job(job.job_id) or {}).get("blend", "")
    return not blend or not os.path.isfile(blend + OUTSIDE)

# ---------------------------------------------------------------------------------------------------------------------
# while it renders: which card makes what
# ---------------------------------------------------------------------------------------------------------------------


def _ask_log(conf: dict, qdir: str):
    from ..server.client import Refused, Server
    try:
        with open(os.path.join(qdir, "server_run.json"), encoding="utf-8") as fh:
            note = json.load(fh)
    except (OSError, ValueError):
        return qdir, ""
    if not note.get("id") or not note.get("started"):
        return qdir, ""
    until = time.time() + 5.0
    server = None
    try:
        server = Server(conf, give_up=lambda: time.time() > until)
        return qdir, server.ask("GET", f"/runs/{note['id']}/log", wait=10).get("log", "")
    except Refused:                                # away, or over meanwhile: the job's own line says it
        return qdir, ""
    finally:
        if server is not None:
            server.close()


def _logged(answer) -> None:
    _CARDS.update(busy=False, at=time.time())
    if answer and answer[0] == _CARDS["dir"]:
        SW.add_frames(_CARDS["seen"], SW.frames_by_card(answer[1]))


def cards_words(scene, job) -> str:
    """"Card 1: 14 frames, card 2: 31 frames" of the film that renders on the server."""
    qdir = queue.current(scene)[1]
    if _CARDS["dir"] != qdir:
        _CARDS.update(dir=qdir, at=0.0, seen={})
    if not _CARDS["busy"] and time.time() - _CARDS["at"] > CARDS_EVERY and server_link._online():
        _CARDS["busy"] = True
        conf = server_link.state()
        _in_thread(lambda: _ask_log(conf, qdir), _logged)
    return SW.cards_line(_CARDS["seen"].get(job.job_id), SW.frames_there(job.message))

# ---------------------------------------------------------------------------------------------------------------------
# a job the server does not take
# ---------------------------------------------------------------------------------------------------------------------


def can_come_here(scene, job) -> bool:
    """A failed job that went to the server, or whose reason is the server's."""
    if job.status != "FAILED" or not server_link.is_set_up() or not queue.may_change(scene, job):
        return False
    if SW.is_refusal(job.message):
        return True
    qdir = queue.current(scene)[1]
    return goes_there(qdir) and any(q.get("id") == job.job_id for q in queue._queued_jobs(qdir))


class FRESING_OT_server_here(bpy.types.Operator):
    """Renders this one job on this PC, now. "Render on" stays as it is for the other jobs. A film goes on where the
    server stopped: the frames that came back are kept"""

    bl_idname = "fresing.server_here"
    fr_try_gate = "starts a render"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Render it on this PC"

    job_id: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        job = next((j for j in s.queue if j.job_id == self.job_id), None)
        if job is None:
            return {"CANCELLED"}
        if not queue.may_change(scene, job):
            self.report({"INFO"}, queue.CLIENT_WORDS)
            return {"CANCELLED"}
        if queue.is_running(scene):
            msg = "A render is still going: press this again when it is done"
            s.last_message = msg
            self.report({"INFO"}, msg)
            return {"CANCELLED"}
        jid = job.job_id
        try:
            if not queue.again(scene, jid):
                return {"CANCELLED"}
            with server_link.here():
                queue.start(context, only={jid})
        except (qs.Busy, RuntimeError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        msg = "Rendering this job on this PC, in the background – only this one starts"
        s.last_message = msg
        self.report({"INFO"}, msg)
        queue.redraw()
        return {"FINISHED"}


def project_file(job) -> str:
    """The saved project a job of another project belongs to ('' when it is not there)."""
    path = (queue.store_job(job.job_id) or {}).get("project", "") or job.project
    return path if path and os.path.isfile(path) else ""


class FRESING_OT_server_open_project(bpy.types.Operator):
    """Opens the project this job belongs to, so its files can be collected for the server. With unsaved work in the open
    project Blender asks first"""

    bl_idname = "fresing.server_open_project"
    bl_label = "Open its project"

    job_id: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        job = next((j for j in context.scene.fresing.queue if j.job_id == self.job_id), None)
        path = project_file(job) if job is not None else ""
        if not path:
            self.report({"WARNING"}, "The project of this job is not there any more")
            return {"CANCELLED"}
        bpy.ops.wm.open_mainfile("INVOKE_DEFAULT", filepath=path, display_file_selector=False)
        return {"FINISHED"}

# ---------------------------------------------------------------------------------------------------------------------
# the fields: each reads and writes the user's own file, nothing is stored in a project
# ---------------------------------------------------------------------------------------------------------------------


def _address_get(self):
    return _TYPED["address"] if _TYPED["address"] is not None else server_link.state().get("address", "")


def _address_set(self, value):
    _TYPED["address"] = value.strip()


def _key_get(self):
    return DOTS if _TYPED["key"] else ""


def _key_set(self, value):
    value = value.strip()
    if "\u2022" not in value:                      # (the dots given back as they were: the key that was typed stays)
        _TYPED["key"] = value


def _on_get(self):
    return int(server_link.is_on())


def _keep(change) -> None:
    try:
        change()
    except OSError as exc:
        print("Fresing Render: the render server's settings could not be written:", exc.strerror, flush=True)
    redraw()


def _on_set(self, value):
    _keep(lambda: server_link.set_on(value == 1))


def _forget_get(self):
    return bool(server_link.state().get("forget"))


def _forget_set(self, value):
    _keep(lambda: server_link.set_forget(value))


class FRServer(bpy.types.PropertyGroup):
    """The render server's fields: ``<config>/fresing_server.json`` (blender/server_link.py)."""

    address: StringProperty(
        name="Address", get=_address_get, set=_address_set, options={"SKIP_SAVE"},
        description="The render server's address in your own network or VPN, as whoever set it up gave it to you: a number "
                    "or a name, with :8789 behind it if needed. A public address is refused. Test the connection saves it")
    key: StringProperty(
        name="Key", subtype="PASSWORD", get=_key_get, set=_key_set, options={"SKIP_SAVE"},
        description="Your own key for the render server: paste it here. Test the connection saves it on this PC; it is "
                    "never shown again. Paste a new one to change it")
    render_on: EnumProperty(
        name="Render on", get=_on_get, set=_on_set, options={"SKIP_SAVE"},
        items=(("PC", "This PC", "The next start renders on this PC"),
               ("SERVER", "The server", "The next start sends the waiting projects and the files they use to your render "
                                        "server; every finished frame comes back at once. This PC's graphics card limits "
                                        "do not count there")),
        description="Where the next Start queue, Render animation, Time test or Render again renders. A render that is "
                    "going stays where it is")
    forget: BoolProperty(
        name="Delete it there at once when it is done", get=_forget_get, set=_forget_set, options={"SKIP_SAVE"},
        description="The server also deletes the project's files as soon as everything is back on this PC. Off: they stay "
                    "there until 7 days after their last use, so the next render of this project sends only what changed")


def fields(context=None):
    return getattr((context or bpy.context).window_manager, "fresing_server", None)


CLASSES = (FRServer, FRESING_OT_server_test, FRESING_OT_server_remove, FRESING_OT_server_here,
           FRESING_OT_server_open_project)


def register() -> None:
    bpy.types.WindowManager.fresing_server = PointerProperty(type=FRServer)


def unregister() -> None:
    try:
        del bpy.types.WindowManager.fresing_server
    except AttributeError:
        pass
    if bpy.app.timers.is_registered(_take):
        bpy.app.timers.unregister(_take)
