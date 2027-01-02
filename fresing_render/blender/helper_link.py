"""The user's own AI app and the open project (task 0781): the app's side of ``core/helper_link.py``.

Off from the start: only while Fresing Settings > General > AI apps > "Let AI apps on this PC use Fresing Render" is on
does the app open a port, on 127.0.0.1 only; never in a background Blender (queue, PC check). ``Link`` answers the door
with ``helper.session`` / ``helper.call`` – so every call goes through the tool layer's gate with the project's AI level
and the Client view as they are at that moment – and a change is a card. Everything runs on Blender's own thread, from one
timer (``_tick``). No tool is named here: a new one in ``core/helper_tools.py`` is reached as it is.
"""

from __future__ import annotations

import atexit
import contextlib
import os
import time

import bpy
from bpy.props import BoolProperty

from ..core import helper_link as core
from ..core import helper_tools as H
from ..core.settings_pages import Section

FOLDER = "fresing_ai_link"                 # in this user's settings folder
SETTING = "ai_apps"
IDLE_S, BUSY_S = 0.25, 0.05                # how often the door is looked at: nobody connected / somebody is
MAX_WAITING = 60                           # cards: an AI app that goes round in circles does not fill the list
NEW_RUN_S = 600.0                          # asked again after so long: a request of its own in the review list
S: dict = {"door": None, "error": "", "asked": "", "folder": ""}


def folder() -> str:
    if not S["folder"]:
        S["folder"] = os.environ.get("FRESING_AI_LINK_DIR") or os.path.join(bpy.utils.user_resource("CONFIG"), FOLDER)
    return S["folder"]


# ------------------------------------------------------------------------------------------------ the project's side

def _scene():
    from . import ops_setup
    win = None if bpy.app.background else ops_setup.main_view()[0]
    return win.scene if win is not None else bpy.context.scene


@contextlib.contextmanager
def _in_the_view():
    """A timer has no window: what a tool does then happens in the main window's 3D view, as a click would."""
    from . import ops_setup
    win, area, region = (None, None, None) if bpy.app.background else ops_setup.main_view()
    if win is None:
        yield
        return
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene):
        yield


def busy(scene) -> str:
    """What the app is doing that a change, a test move or a picture must not come into ("" = nothing)."""
    from . import backups, compat, ops_demo, ops_import, ops_tour, queue, review_try
    said = compat.blocked(scene) or review_try.blocked(scene)
    if said:
        return said
    job = queue.busy_job(scene)
    if job:
        return f"{job} is running"
    for kind, words in (("RENDER", "a render is running"), ("OBJECT_BAKE", "a bake is running"),
                        ("COMPOSITE", "a render is being finished")):
        if bpy.app.is_job_running(kind):
            return words
    if ops_import.running():
        return "a model is being imported"
    if ops_tour.progress_text():
        return "the Learning hub is being made"
    if ops_demo.running():
        return "the demo project is being made"
    if backups._playing():
        return "the animation is playing"
    from . import hover, ops_add_drag
    if hover.active():
        return "the user is picking something in the 3D view"
    for win in _windows():
        for op in ops_add_drag.others(win):                  # (its own watch runs all the time)
            if op.startswith(("TRANSFORM_OT_", "FRESING_OT_", "FRMAKER_OT_")):
                return "the user is working with the mouse in the app"
        ob = win.view_layer.objects.active if win.view_layer else None
        if ob is not None and ob.mode != "OBJECT":
            return "a part is open in Blender's own editing"
    return ""


def _windows() -> list:
    wm = bpy.context.window_manager
    return list(wm.windows) if wm is not None else []


def _tool(name):
    from ..core import world_tools
    from . import street_fronts
    if name == street_fronts.TOOL.name:
        return street_fronts.TOOL
    return H.BY_NAME.get(name) or world_tools.BY_NAME.get(name)


class Link(core.App):
    """The open project, as the door asks for it."""

    def __init__(self):
        self.hidden = False
        self.sessions: dict = {}                              # connection -> {"ses", "there", "t"}
        self.seen: tuple | None = None                        # the project and its level at the last round (``tidy``)
        self.last: dict = {}                                  # an AI app's name -> the project it was answered about

    # ---------------------------------------------------------------- the gate
    def gate(self, name: str) -> str:
        from . import ai_level
        return H.allowed(_tool(name) or name, ai_level.of_project(), False).why

    def pictures(self) -> bool:
        from . import ai_level
        return ai_level.of_project() == H.PICTURES

    def tools(self) -> dict:
        from . import ai_level, workspaces
        level = ai_level.of_project()
        from ..core import world_tools
        from . import world_ai
        scene = _scene()
        locked = bool(workspaces.locked(scene))
        there = H.offered(level, locked)
        world = world_tools.offered(level, locked, level != H.NO_AI and world_ai.available(scene))
        instructions = H.SYSTEM
        if world:
            from . import street_fronts
            there = [*there, *world]
            if level == H.PICTURES and not locked:
                there.append(street_fronts.TOOL)
            instructions += "\n" + world_tools.SYSTEM + "\n" + world_ai.UNTRUSTED
            if scene.fresing.world_hide_model:
                there = [t for t in there if t.name not in ("view_picture", "film_still")]
        return {"tools": [dict(t.for_client(), annotations={"readOnlyHint": t.kind != H.CHANGE}) for t in there],
                "instructions": instructions, "why": "" if there else self.gate("")}

    def project(self) -> str:
        from . import helper
        return f"{os.getpid()}-{helper._OPENED[0]}"

    def knows(self, who: int, client: str, project: str) -> None:
        if project:
            self._note(client, project)

    def _note(self, client: str, project: str) -> None:
        self.last.pop(client, None)
        self.last[client] = project
        while len(self.last) > 50:
            del self.last[next(iter(self.last))]

    # ---------------------------------------------------------------- a call
    def _session(self, who: int, client: str, scene) -> dict:
        from . import helper
        kept, now = self.sessions.get(who), time.monotonic()
        there, now_open = (helper._OPENED[0], scene.session_uid), self.project()
        # (without a session: a new connection, yet the same AI app may still speak of the project before)
        if kept is not None and kept["there"][0] != there[0] or kept is None and self.last.get(client, now_open) != now_open:
            self.sessions.pop(who, None)
            self._note(client, now_open)
            raise H.Refused("Another project is open in Fresing Render now. What you know is about the one before: look "
                            "again first (parts, joints, names), then go on with this one.")
        if kept is None or kept["there"] != there or now - kept["t"] > NEW_RUN_S:
            run = H.Run(f"asked at {time.strftime('%H:%M')}", helper=f"mcp:{client}")
            kept = self.sessions[who] = {"ses": helper.session(scene, run), "there": there, "t": now}
        kept["t"] = now
        self._note(client, now_open)
        return kept

    def call(self, who: int, client: str, name: str, args: dict) -> tuple:
        out = self._call(who, client, name, args)
        tool = _tool(name)
        made = tool is not None and tool.kind == H.CHANGE and out.get("state") == core.WAITING
        return out, str(out.get("card") or "") if made else ""        # (card_state only tells of one)

    def _call(self, who: int, client: str, name: str, args: dict) -> dict:
        from . import ai_level, helper
        from . import review_proposals as P
        S["asked"] = f"{_by(client)}, {time.strftime('%H:%M')}"
        try:
            no = self.gate(name)                              # before anything of the project is said or read
            if no:
                return {"refused": no}
            scene = _scene()
            if scene is None:
                return {"refused": "No project is open in Fresing Render."}
            ses = self._session(who, client, scene)["ses"]
            tool = _tool(name)
            if name in ("view_picture", "film_still") and scene.fresing.world_hide_model:
                from . import world_ai
                if world_ai.available(scene):
                    return {"refused": "Hide my model is on. Use world_look for the place."}
            from . import street_fronts
            if tool is street_fronts.TOOL:
                inbox = street_fronts.ACTIVE[0]
                if not inbox:
                    raise H.Refused("Ask the user to allow this street check first.")
                # A temporary draft while the street operator owns the mouse. Never writes the project.
                return inbox.receive(scene, args)
            if tool.kind != H.READ or tool.level == H.PICTURES:
                doing = busy(scene)
                if doing:
                    return {"refused": f"Fresing Render is busy: {doing}. Nothing changed; try this again when that is "
                                       "done."}
            if tool.kind == H.CHANGE and len(P.waiting()) >= MAX_WAITING:
                return {"refused": f"{MAX_WAITING} changes wait for the user already. Tell the user to look at them (Review > "
                                   "Proposed), and propose nothing more until then."}
            ses.ai_level = ai_level.of_project()
            with _in_the_view():
                try:
                    out = helper.call(ses, name, args)
                finally:
                    ses.log.clear()                           # nobody reads it here: no answer is kept, a picture least of all
                if out.get("state") == core.WAITING:
                    _show(scene, out.get("card", ""))
            return out
        except H.Refused as exc:
            return {"refused": str(exc)}
        except Exception as exc:  # noqa: BLE001 - said to the AI app; the app goes on
            print(f"Fresing Render (AI link): {name}: {exc!r}")
            return {"refused": f"{name} could not be done."}

    # ---------------------------------------------------------------- its card
    def card(self, card: str) -> dict | None:
        from . import review_proposals as P
        if card not in P.S["cards"]:
            return None
        out = P.Sink(_scene()).state(card)
        said = P.S["cards"][card]["said"]
        return dict(out, why=said) if said and out["state"] == P.SKIPPED else out

    def take_down(self, card: str, client: str) -> None:
        from . import review_proposals as P
        with _in_the_view():
            P.take_down(_scene(), card, f"{_by(client)} does not wait for this any more")

    def gone(self, who: int) -> None:
        self.sessions.pop(who, None)
        if not self.sessions:
            _forget_parts()

    def tidy(self) -> bool:
        """What was kept of the project goes as soon as another project is open, the level went down, or nothing was asked
        for ten minutes. True: less may be shown now than a moment ago."""
        from . import ai_level
        now = (self.project(), H.AI_LEVELS.index(ai_level.of_project()))
        was, self.seen = self.seen, now
        less = was is not None and (now[0] != was[0] or now[1] < was[1])
        from . import world_ai
        scene = _scene()
        hidden = bool(scene and scene.fresing.world_hide_model and world_ai.available(scene))
        less = less or (was is not None and hidden and not self.hidden)
        self.hidden = hidden
        old = time.monotonic() - NEW_RUN_S
        for who in [w for w, k in self.sessions.items() if less or k["t"] < old]:
            del self.sessions[who]
        if less:
            from . import street_fronts
            if street_fronts.ACTIVE[0]:
                street_fronts.ACTIVE[0].stop()
            _forget_parts()
        return less


def _forget_parts() -> None:
    from . import helper
    helper._PARTS.update(key=None, rows=None, objs=None)


def _by(client: str) -> str:
    from . import review_proposals as P
    return P.by(f"mcp:{client}")


def _show(scene, card: str) -> None:
    """The card opens over the model, unless the user is at another one or at the review's motions."""
    from . import review_marks
    from . import review_proposals as P
    if bpy.app.background or P.S["open"] or review_marks.S["on"]:
        return
    try:
        P.open_card(scene, card)
    except Exception as exc:  # noqa: BLE001 - it stands in the list all the same
        print("Fresing Render (AI link): the card did not open:", exc)


# ------------------------------------------------------------------------------------------------ open and close

def is_open() -> bool:
    return S["door"] is not None


def start() -> str:
    """Opens the link; returns why not, "" when it is open."""
    from . import addon_guard, welcome
    if S["door"] is not None:
        return ""
    door = core.Door(folder(), Link(), welcome.version())
    try:
        door.start()
    except OSError as exc:
        S["error"] = f"The link could not be opened on this PC: {exc.strerror or exc}"
        print("Fresing Render (AI link):", S["error"])
        return S["error"]
    S.update(door=door, error="", port=door.port)
    addon_guard.own_port(door.port)                           # not a stranger's port (task 0783)
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=BUSY_S, persistent=True)
    return ""


def stop() -> None:
    """Closes the port; its file goes. Cards that wait stay for the user."""
    from . import addon_guard
    from . import street_fronts
    if street_fronts.ACTIVE[0]:
        street_fronts.ACTIVE[0].stop()
    door, S["door"] = S["door"], None
    if door is not None:
        port = door.port
        door.stop()
        addon_guard.own_port(port, False)
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)


def _at_exit() -> None:
    door, S["door"] = S["door"], None
    try:
        if door is not None:
            door.stop()
    except Exception:  # noqa: BLE001 - Python is ending
        pass


def _tick():
    door = S["door"]
    if door is None:
        return None
    before = door.clients()
    try:
        if door.app.tidy():
            door.forget()
        door.poll()
    except Exception as exc:  # noqa: BLE001 - one bad round never ends the link, and never the app
        print(f"Fresing Render (AI link): {exc!r}")
    if door.clients() != before:
        from . import ops_setup
        ops_setup.redraw_all()                                # Settings names who is connected
    return BUSY_S if door.conns else IDLE_S


def used() -> None:
    """The user's mouse or keys in this app (``fresing.presence``)."""
    if S["door"] is not None:
        S["door"].used()


def wanted() -> bool:
    from . import prefs
    p = prefs.get()
    return bool(p is not None and getattr(p, SETTING, False))


def follow() -> None:
    """The setting decides: open it, or close it."""
    if wanted() and not bpy.app.background:
        start()
    else:
        stop()
        S["error"] = ""


def _changed(self, context) -> None:
    follow()


PREFS = {
    SETTING: BoolProperty(
        name="Let AI apps on this PC use Fresing Render", default=False, update=_changed,
        description="Lets an AI app on this PC, such as Claude Desktop, look at the open project and propose changes. Each "
                    "change waits on a card for your Accept. Off: the app opens no connection at all"),
}


def state_line() -> tuple:
    """(what the link does now, is it a problem) for Settings."""
    if S["error"]:
        return S["error"], True
    if S["door"] is None:
        return "Off: nothing can connect", False
    names = sorted({_by(c) for c in S["door"].clients()})
    if names:
        return f"Connected: {', '.join(names)}" + (f" (last asked: {S['asked']})" if S["asked"] else ""), False
    return "On: no AI app is connected", False


def draw_settings(layout, context, p) -> None:
    """Settings > General > AI apps: the switch, what it does now, and what AI may see of the open project."""
    from . import ai_level, ui, workspaces
    from ..core import ai_level as L
    col = layout.column()
    col.label(text="AI apps", icon="COMMUNITY")
    col.prop(p, SETTING)
    said, bad = state_line()
    ui.wrap(col, context, said, icon="ERROR" if bad else "INFO", alert=bad)
    row = col.row()
    row.enabled = not workspaces.locked(context.scene)
    row.operator("fresing.ai_level", text=f"This project: {H.AI_LEVEL_WORDS[ai_level.of_project()]}…")
    ui.hint(col, context, L.line(*ai_level.choices()))


SETTINGS_SECTIONS = (Section("general", "ai_apps", 90, draw_settings),)


def _first():
    follow()
    return None


def register() -> None:
    atexit.unregister(_at_exit)
    atexit.register(_at_exit)
    if not bpy.app.background:                                # (the settings file is read while the app starts)
        bpy.app.timers.register(_first, first_interval=1.0, persistent=True)


def unregister() -> None:
    if bpy.app.timers.is_registered(_first):
        bpy.app.timers.unregister(_first)
    stop()
    atexit.unregister(_at_exit)
