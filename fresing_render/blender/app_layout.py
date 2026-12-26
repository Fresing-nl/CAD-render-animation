"""Started without the Fresing Render layout (task 0563).

Blender 5.2.3's crash box on Windows ("Blender has stopped working" – Restart / View Crash Log / Close,
``BLI_windows_exception_show_dialog`` in Blender's ``source/blender/blenlib/intern/system_win32.cc``) starts Blender
again with **Restart**: ``blender-launcher.exe`` (or the program that crashed) with only the last project file as its
argument – never ``--app-template fresing_render``. The extension then loads (it is on in the user's preferences) but
the app template does not: Blender's own start, a cube, Blender's splash.

The app notices it here: when the extension runs in **the app's own Blender** (Install.bat's install folder – the one
``appicon.install_dir`` finds by its ``installed.txt``; ``blender.exe`` and ``Fresing Render.exe`` both live in it)
and the start has no app template, the left panel shows "Started without the Fresing Render layout" with **Open
Fresing Render**, which closes this window and starts the app again with its layout (``updates.build_restart``). A
plain Blender where someone installed the extension by hand shows nothing. ``quiet.template()`` asks ``wanted()`` too,
so New project in such a start opens the Fresing start, not the cube.

**After a crash the app presses the button itself** (task 0821, ``_look``): a start without the layout, Blender's crash
file of the last ``RECENT_S`` seconds in its temp folder, nothing changed yet. Once per crash – the crash file's name and
time are written down (``fresing_crash_start.json`` in the settings folder) *before* the app is started, and when they
cannot be written it is not started – and not when the last time was less than ``AGAIN_S`` ago (a project that stops the
app at every opening): then the button is there as before. The start question about a backup comes in the app that is
opened: this start asks nothing and passes the crashed session on (``backups.pass_on_session``).

Never in a background run. ``FRESING_APP_LAYOUT_DRY`` set: the button only works out its command (tests, the PC
check) and keeps it in ``STATE`` – nothing is closed or started.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import bpy

TEMPLATE = "fresing_render"
LINE = "Started without the Fresing Render layout"
TITLE = "App layout missing"           # the panel's title row (LINE is cut off there at the default width)
BUTTON = "Open Fresing Render"
DRY_ENV = "FRESING_APP_LAYOUT_DRY"
RECENT_S = 600.0                    # a crash file this old at most: Restart was pressed after that crash
AGAIN_S = 120.0                     # the app opened by itself less than this ago and stopped again: not a second time
LOOKS = 20                          # looks, 0.25 s apart, for the window of this start
KEPT = "fresing_crash_start.json"
STATE: dict = {"command": [], "starts": 0, "auto": "", "looks": 0}   # auto: "" not looked yet, "no", "yes"
_FOLDER: dict = {}                  # binary path -> the install folder ('' = not the app's own Blender), per session


# ---------------------------------------------------------------------------
# the rule (plain: tested without a window)
# ---------------------------------------------------------------------------

def app_folder(binary_path: str) -> str:
    """The install folder when ``binary_path`` is the app's own Blender ('' for any other Blender). Kept per session:
    the panel asks at every redraw."""
    if binary_path not in _FOLDER:
        from .. import appicon
        try:
            _FOLDER[binary_path] = appicon.install_dir(binary_path)
        except Exception:  # noqa: BLE001 - never disturb a redraw
            _FOLDER[binary_path] = ""
    return _FOLDER[binary_path]


def missing(binary_path: str, template: str, background: bool, template_installed: bool) -> bool:
    """Did the app's own Blender start without the app's layout? (The one rule of task 0563.)"""
    return (not background and template != TEMPLATE and template_installed and bool(app_folder(binary_path)))


def own_template(binary_path: str, template_installed: bool) -> bool:
    """Should a fresh start (New project) use the app template? Yes in the app's own Blender with the template
    installed – also when this start lost it; never in a plain Blender with the extension."""
    return template_installed and bool(app_folder(binary_path))


def _installed() -> bool:
    try:
        from . import updates
        return bool(updates.template_dir())
    except Exception:  # noqa: BLE001
        return False


def _current_template() -> str:
    try:
        return bpy.context.preferences.app_template or ""
    except AttributeError:
        return ""


def started_without() -> bool:
    """This window session: the app's own Blender without the app's layout."""
    return missing(bpy.app.binary_path, _current_template(), bool(bpy.app.background), _installed())


def wanted_template() -> str:
    """The app template a fresh start should use: the one in use, else the app's own in the app's own Blender."""
    cur = _current_template()
    if cur:
        return cur
    return TEMPLATE if own_template(bpy.app.binary_path, _installed()) else ""


def command(project: str = "") -> list:
    """How Open Fresing Render starts the app again: the app's program (``Fresing Render.exe`` / the launcher on
    Windows, as Update now's restart), the app template, the open project."""
    from . import updates
    return updates.build_restart(bpy.app.binary_path, TEMPLATE, project, sys.platform == "win32")


def launch(cmd: list) -> None:
    kwargs = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    if sys.platform == "win32":
        from .. import update_helper
        flags = update_helper.CREATE_NEW_PROCESS_GROUP
        try:
            subprocess.Popen(cmd, creationflags=flags | update_helper.CREATE_BREAKAWAY_FROM_JOB, **kwargs)
        except OSError:
            subprocess.Popen(cmd, creationflags=flags, **kwargs)
    else:
        subprocess.Popen(cmd, start_new_session=True, **kwargs)


# ---------------------------------------------------------------------------
# the button
# ---------------------------------------------------------------------------

SAVE_ITEMS = (("SAVE", "Save and open", "Saves your changes first"),
              ("DONT_SAVE", "Open without saving", "Leaves the unsaved changes out"))


def _restart(context, save: str) -> str:
    """Save (or not), start the app again, close this window. '' or what went wrong."""
    from . import updates
    dirty = updates.project_dirty()
    if save == "SAVE" and dirty:
        if not bpy.data.filepath:
            return "This project has never been saved: save it first (File > Save As…), then press Open Fresing Render"
        err = updates.save_project(context)
        if err:
            return err.replace("Update now", BUTTON)
    elif save == "DONT_SAVE" and dirty:
        try:
            from . import backups
            backups.keep_unsaved_work(context.scene)
        except Exception as exc:  # noqa: BLE001 - a backup that fails must not stop the restart
            print("Fresing Render: no backup copy before the restart:", exc)
    cmd = command(bpy.data.filepath)
    STATE["command"] = list(cmd)
    if os.environ.get(DRY_ENV) or bpy.app.background:
        return ""
    launch(cmd)
    STATE["starts"] += 1
    print("Fresing Render: starting again with its layout:", " ".join(cmd))
    if save == "SAVE" and dirty:                     # Blender counts the save only after its event loop ran again
        bpy.app.timers.register(lambda: (updates.quit_app(bpy.context) and None), first_interval=0.5)
    else:
        updates.quit_app(context, ask=False)
    return ""


class FRESING_OT_open_app_layout(bpy.types.Operator):
    """Closes this window and starts Fresing Render again with its own layout and start screen (the project that is
    open opens again). With unsaved changes it asks first: save them or not"""

    bl_idname = "fresing.open_app_layout"
    fr_client_view = "back to the app's layout – asks to save first (task 0563)"
    fr_form = "popup"                 # a question before the app closes to start again with its layout: save or not (task 0563)
    bl_label = BUTTON

    save: bpy.props.EnumProperty(
        name="Unsaved changes", items=SAVE_ITEMS, default="SAVE", options={"SKIP_SAVE"},
        description="What happens to unsaved changes: saved first, or left out")

    @classmethod
    def poll(cls, context):
        # task 0733: starting again forgets the PIN – with one on, the Client view is left through Unlock… only
        from . import client_pin
        if client_pin.active():
            cls.poll_message_set("The Client view has a PIN: Fresing > Unlock… leaves it first")
            return False
        return True

    def invoke(self, context, event):
        from . import updates
        if updates.project_dirty() and not os.environ.get(DRY_ENV):
            return context.window_manager.invoke_popup(self, width=updates.BOX_WIDTH)
        return self.execute(context)

    def draw(self, context):
        layout = self.layout
        layout.label(text=BUTTON, icon="FILE_REFRESH")
        saved = bool(bpy.data.filepath)
        col = layout.column(align=True)
        col.label(text="Fresing Render closes and opens again with its layout. This project has unsaved changes.")
        if saved:
            col.label(text="Save and open: your changes are saved first; the project opens again.")
        else:
            col.label(text="It has never been saved: Save As first (File > Save As…), or open without saving.")
        col.label(text="Without saving, the changes since the last save are left out (a backup copy is kept when "
                       "backups are on).")
        layout.separator()
        row = layout.row()
        row.scale_y = 1.3
        row.operator_context = "EXEC_DEFAULT"
        if saved:
            row.operator(self.bl_idname, text="Save and open", icon="FILE_TICK", depress=True).save = "SAVE"
        row.operator(self.bl_idname, text="Open without saving", icon="FILE_REFRESH").save = "DONT_SAVE"
        row.operator("fresing.update_box_cancel", text="Cancel")

    def execute(self, context):
        err = _restart(context, self.save)
        if err:
            self.report({"ERROR"}, err)
            return {"CANCELLED"}
        if os.environ.get(DRY_ENV) or bpy.app.background:
            self.report({"INFO"}, "Would start: " + " ".join(STATE["command"]))
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# after a crash: by itself (task 0821)
# ---------------------------------------------------------------------------

def _kept_path() -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), KEPT)


def crash_to_use(tempdir: str, kept: dict, now: float) -> str:
    """The key of the crash this start comes from, when the app may open by itself for it ('' = leave it to the button).
    Plain: tested without a window."""
    from ..core import backups as core
    got = core.latest_crash(tempdir, now, RECENT_S)
    if got is None or got[0] == kept.get("crash"):
        return ""
    at = kept.get("at")
    if isinstance(at, (int, float)) and 0 <= now - at < AGAIN_S:
        return ""
    return got[0]


def _read_kept() -> dict:
    try:
        with open(_kept_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_kept(key: str, now: float) -> bool:
    try:
        path = _kept_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"crash": key, "at": now}, f)
        os.replace(path + ".tmp", path)
        return True
    except OSError as exc:
        print("Fresing Render: not opened again by itself:", exc)
        return False


def opening() -> bool:
    """This start is still finding out whether it opens the app again by itself, or is doing so."""
    return STATE["auto"] == "yes" or bpy.app.timers.is_registered(_look)


def _look():
    """Shortly after the start: does this start come from a crash? Then open the app with its layout."""
    from . import backups, updates
    try:
        wm = bpy.context.window_manager
        if wm is None or not wm.windows:
            STATE["looks"] += 1
            return 0.25 if STATE["looks"] < LOOKS else None
        STATE["auto"] = "no"
        if not started_without():
            return None
        now = time.time()
        key = crash_to_use(backups.temp_base(), _read_kept(), now)
        if not key or updates.project_dirty() or not _write_kept(key, now):
            return None
        STATE["auto"] = "yes"
        print("Fresing Render: started by Blender's Restart after a crash – opening the app with its layout")
        if not os.environ.get(DRY_ENV):
            backups.pass_on_session()
        err = _restart(bpy.context, "DONT_SAVE")
        if err or os.environ.get(DRY_ENV):
            STATE["auto"] = "no"
            backups.keep_session()
    except Exception as exc:  # noqa: BLE001 - the button is still there
        STATE["auto"] = "no"
        backups.keep_session()
        print("Fresing Render: the app was not opened again by itself:", exc)
    return None


def register() -> None:
    if bpy.app.background or STATE["auto"] or bpy.app.timers.is_registered(_look):
        return                      # once per start
    bpy.app.timers.register(_look, first_interval=0.5, persistent=True)      # (the project of the command line loads first)


def unregister() -> None:
    if bpy.app.timers.is_registered(_look):
        bpy.app.timers.unregister(_look)


CLASSES = (FRESING_OT_open_app_layout,)
