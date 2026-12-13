"""Send a report (study 0673, PROTOTYPE on the task branch – never merged).

Help > Send a report… opens a function window (task 0282's kind): what happened (the tester's words), ticks for what
goes in, the whole report as it would be sent, and three buttons – **Make the zip and an e-mail** (the zip in
``Documents\\Fresing Render\\Reports``, shown in Explorer, plus a short e-mail draft in the PC's own mail program),
**Copy the text**, **Show the folder**. Nothing is sent by the app: the tester presses Send in his mail program.

The app's own log (``core.report.Log``) is started at the end of ``register`` (after ``winexe.output_to_file``, which
only replaces a missing stdout / stderr): Blender prints the Python errors of buttons, handlers, timers and panels
through ``sys.stderr``, so they land in ``<config>/fresing_log.txt`` and are there after a crash and a restart –
today's ``Fresing Render console.log`` is started afresh at every start (``winexe.py``).
"""

from __future__ import annotations

import datetime
import os
import platform
import sys
import tempfile
import time

import bpy
from bpy.props import BoolProperty, StringProperty

from ..core import report as core

ID = "fresing.send_report"
ADDRESS = "report@fresing.invalid"          # the owner's choice (pick page); .invalid never reaches anyone
_STATE: dict = {"log": "", "started": 0.0}


def log_path() -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), core.LOG_NAME)


def start_log() -> None:
    """Tee stdout / stderr into the app's log (once; never in a background run)."""
    if bpy.app.background or isinstance(sys.stderr, core.Log):
        return
    path = log_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    except OSError:
        return
    from . import welcome
    core.start_marker(path, welcome.version())
    sys.stdout = core.Log(sys.stdout, path, "O ")
    sys.stderr = core.Log(sys.stderr, path, "E ")
    _STATE.update(log=path, started=time.time())


def stop_log() -> None:
    for name in ("stdout", "stderr"):
        s = getattr(sys, name)
        if isinstance(s, core.Log):
            setattr(sys, name, s.orig)


def reports_folder() -> str:
    from . import tour
    return os.path.join(tour.documents_dir(), "Fresing Render", "Reports")


def _crash_folders() -> list:
    out = [tempfile.gettempdir()]
    t = bpy.app.tempdir.rstrip("\\/")
    if t:
        out.append(os.path.dirname(t))                    # Blender's session folder sits in the temp folder
    try:
        pref = bpy.context.preferences.filepaths.temporary_directory
        if pref:
            out.append(bpy.path.abspath(pref))
    except Exception:  # noqa: BLE001
        pass
    return list(dict.fromkeys(out))


def _pc() -> dict:
    from ..pccheck import runner
    gpu = ""
    try:
        import gpu as _gpu
        gpu = _gpu.platform.renderer_get()
    except Exception:  # noqa: BLE001
        gpu = runner.window_gpu()
    return {"os": platform.platform(), "cpu": runner.cpu_name(), "cores": os.cpu_count(), "ram_gb": runner.ram_gb(),
            "gpu": gpu, "driver": runner.gpu_driver() if "nvidia" in gpu.lower() else ""}


def _backups_line() -> str:
    from . import backups
    try:
        on, minutes, keep, days = backups.settings()
        found = backups.project_backups() if bpy.data.filepath else []
        last = max((b.mtime for b in found), default=0) if found else 0
    except Exception as exc:  # noqa: BLE001
        return f"could not read the backup settings ({type(exc).__name__})"
    if not on:
        return "Backups are OFF."
    when = time.strftime("%d %b %H:%M", time.localtime(last)) if last else "none yet for this project"
    return f"On, every {minutes} min, keep {keep} + one a day for {days} days; last backup of this project: {when}"


def _pccheck() -> str:
    from ..pccheck import runner
    try:
        with open(os.path.join(runner.history_dir(), "last_run.txt"), encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _hub() -> str:
    from . import tour, welcome
    try:
        folder, version = tour.default_folder(), welcome.version()
        data = tour.load_results(folder, version)
        if not data.get("stops"):
            return ""
        return tour.results_text(version, data, "")
    except Exception:  # noqa: BLE001
        return ""


def gather(note: str = "") -> tuple[dict, list]:
    """(info for ``core.report_text``, the secrets of this PC and project)."""
    from . import welcome
    names = [o.name for o in bpy.data.objects][:50000] + [c.name for c in bpy.data.collections]
    secrets = core.secrets_here(bpy.data.filepath, names)
    crash = {}
    since = time.time() - 14 * 86400                          # prototype: the build task ties it to the session marker
    found = core.crash_files(_crash_folders(), since)
    if found:
        try:
            with open(found[0], encoding="utf-8", errors="replace") as fh:
                crash = {"text": fh.read(), "when": time.strftime("%d %b %H:%M",
                                                                  time.localtime(os.path.getmtime(found[0])))}
        except OSError:
            pass
    info = {"version": welcome.version(), "blender": bpy.app.version_string, "pc": _pc(), "note": note,
            "log": core.read_log(_STATE["log"] or log_path()), "crash": crash, "backups": _backups_line(),
            "pccheck": _pccheck(), "hub": _hub(),
            "made": datetime.datetime.now().strftime("%d %b %Y %H:%M")}
    return info, secrets


def _ticks(values: dict) -> dict:
    return {k: bool(values.get(f"tick_{k}", on)) for k, _w, on in core.PARTS}


def _values(context) -> dict:
    from . import form_window
    return form_window.values(ID, context) or {}


def text_now(context) -> str:
    v = _values(context)
    info, secrets = gather(v.get("note", ""))
    return core.report_text(info, _ticks(v), secrets)


_PREVIEW: dict = {"key": None, "text": ""}


def _preview(context) -> str:
    """The report as the window shows it: worked out again only when a tick or the note changed (a draw must stay
    cheap; reading the log and the crash folder is a few ms)."""
    v = _values(context)
    key = tuple(sorted(v.items()))
    if key != _PREVIEW["key"]:
        _PREVIEW.update(key=key, text=text_now(context))
    return _PREVIEW["text"]


def _props():
    ann = {"note": StringProperty(name="What happened", default="",
                                  description="In your own words: what you did, what you expected and what happened. "
                                              "Do not write confidential names")}
    for key, words, on in core.PARTS:
        ann[f"tick_{key}"] = BoolProperty(name=words, default=on, description=f"Put this in the report: {words}")
    return ann


class FRESING_OT_send_report(bpy.types.Operator):
    """Make a report for Fresing when something went wrong: you read everything it holds, tick what goes in, then
    make a zip and an e-mail you send yourself. Nothing is sent by the app"""

    bl_idname = ID
    bl_label = "Send a report…"
    bl_options = {"INTERNAL"}
    fr_form = "window"
    fr_client_view = "only opens a window and writes a file the user chooses to send (study 0673 prototype)"
    __annotations__ = _props()

    def invoke(self, context, event):
        from . import form_window
        _PREVIEW["key"] = None
        return form_window.open(self, context, width=720, height=760, title="Send a report to Fresing",
                                confirm=None, icon="HELP")

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        layout = self.layout
        col = layout.column()
        col.label(text="This report helps Fresing find what went wrong. You see everything it holds;")
        col.label(text="nothing is sent until you press Send in your own mail program.")
        layout.prop(self, "note", text="")
        box = layout.box()
        box.label(text="What goes in:")
        for key, _words, _on in core.PARTS:
            box.prop(self, f"tick_{key}")
        row = layout.row(align=True)
        row.scale_y = 1.4
        row.operator("fresing.report_send", text="Make the zip and an e-mail", icon="EXPORT")
        row.operator("fresing.report_copy", text="Copy the text", icon="COPYDOWN")
        row.operator("fresing.report_folder", text="Show the folder", icon="FILE_FOLDER")
        layout.label(text="The report, word for word:")
        out = layout.box().column(align=True)
        out.scale_y = 0.8
        for line in _preview(context).splitlines()[:400]:
            out.label(text=line[:140] if line.strip() else " ")


class FRESING_OT_report_copy(bpy.types.Operator):
    """Copy the report's text, to paste it into an e-mail or a message"""

    bl_idname = "fresing.report_copy"
    bl_label = "Copy the report"
    bl_options = {"INTERNAL"}
    fr_client_view = "copies text (study 0673 prototype)"

    def execute(self, context):
        context.window_manager.clipboard = text_now(context)
        self.report({"INFO"}, "Report copied: paste it into an e-mail (Ctrl+V)")
        return {"FINISHED"}


def make_zip(context, open_mail: bool = True) -> tuple[str, int]:
    """The zip (report.txt + the ticked picture / project), Explorer on it, and the short e-mail draft."""
    v = _values(context)
    info, secrets = gather(v.get("note", ""))
    ticks = _ticks(v)
    folder = reports_folder()
    os.makedirs(folder, exist_ok=True)
    name = core.zip_name()
    stem = os.path.splitext(name)[0]
    extras = {}
    if ticks.get("screenshot"):
        shot = os.path.join(folder, stem + " window.png")
        try:
            win = bpy.context.window_manager.windows[0]
            with context.temp_override(window=win, screen=win.screen, area=win.screen.areas[0]):
                bpy.ops.screen.screenshot(filepath=shot, check_existing=False)
            extras["window.png"] = shot
            info["screenshot"] = "window.png"
        except Exception as exc:  # noqa: BLE001
            info["screenshot"] = f"(could not be made: {type(exc).__name__})"
    if ticks.get("project") and bpy.data.filepath:
        copy = os.path.join(tempfile.gettempdir(), stem + " project.blend")
        bpy.ops.wm.save_as_mainfile(filepath=copy, copy=True, compress=True)
        extras["project.blend"] = copy
        info["project"] = f"project.blend ({os.path.getsize(copy) // 1024:,} KB)"
    text = core.report_text(info, ticks, secrets)
    path = os.path.join(folder, name)
    size = core.bundle(path, text, extras)
    if "project.blend" in extras:
        try:
            os.remove(extras["project.blend"])
        except OSError:
            pass
    if open_mail and not bpy.app.background:
        from . import files
        files.show_in_folder(path)
        link = core.mailto(ADDRESS, f"Fresing Render {info['version']} report",
                           core.mail_body(info["version"], name, v.get("note", ""), secrets))
        bpy.ops.wm.url_open(url=link)
    return path, size


class FRESING_OT_report_send(bpy.types.Operator):
    """Make the report as a zip in Documents > Fresing Render > Reports, show it in Explorer and open an e-mail to
    Fresing in your mail program: drag the zip into it and press Send there"""

    bl_idname = "fresing.report_send"
    bl_label = "Make the zip and an e-mail"
    bl_options = {"INTERNAL"}
    fr_client_view = "writes a zip the user chooses to send (study 0673 prototype)"

    def execute(self, context):
        try:
            path, size = make_zip(context)
        except OSError as exc:
            self.report({"ERROR"}, f"The zip could not be made: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{os.path.basename(path)} made ({max(1, size // 1024)} KB): drag it into the e-mail")
        return {"FINISHED"}


class FRESING_OT_report_folder(bpy.types.Operator):
    """Show the folder with the reports made so far"""

    bl_idname = "fresing.report_folder"
    bl_label = "Show the reports folder"
    bl_options = {"INTERNAL"}
    fr_client_view = "opens a folder (study 0673 prototype)"

    def execute(self, context):
        from . import files
        os.makedirs(reports_folder(), exist_ok=True)
        files.open_path(reports_folder())
        return {"FINISHED"}


def _draw_help(self, context):
    self.layout.operator(ID, text="Send a report…", icon="HELP")


CLASSES = (FRESING_OT_send_report, FRESING_OT_report_copy, FRESING_OT_report_send, FRESING_OT_report_folder)


def register() -> None:
    bpy.types.TOPBAR_MT_help.remove(_draw_help)
    bpy.types.TOPBAR_MT_help.prepend(_draw_help)
    start_log()


def unregister() -> None:
    bpy.types.TOPBAR_MT_help.remove(_draw_help)
    stop_log()
