"""Automatic backups (task 0246): Fresing > Restore a backup…, the question at the start, Restore, Show in folder."""

from __future__ import annotations

import os
from datetime import date, datetime

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import backups as core
from . import backups

LOCKED_TEXT = "Not in the Client view (no backups are made there) – Workspace > Full access unlocks it"


def _when_text(b) -> str:
    at = datetime.fromtimestamp(b.mtime)
    if at.date() == date.today():
        return "Today " + at.strftime("%H:%M")
    return at.strftime("%a %d %b %H:%M")


class FRESING_OT_backups_window(bpy.types.Operator):
    """Shows this project's automatic backups (made every few minutes while you work) with their time and size.
    Restore puts one back: your work as it is now is kept as a backup first, so nothing is lost"""

    bl_idname = "fresing.backups_window"
    fr_form = "window"
    bl_label = "Restore a backup…"

    @classmethod
    def description(cls, context, props):
        doc = " ".join((cls.__doc__ or "").split())
        try:
            from . import workspaces
            if context.scene is not None and workspaces.locked(context.scene):
                return LOCKED_TEXT + ". " + doc
        except Exception:  # noqa: BLE001
            pass
        return doc

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=660, height=480, title="Restore a backup", confirm=None,
                                icon="FILE_BACKUP")

    def draw(self, context):
        col = self.layout.column()
        project = bpy.data.filepath
        found = backups.project_backups(project)
        on, minutes, keep_last, days = backups.settings()
        if project:
            col.label(text=f"Backups of {os.path.basename(project)}", icon="FILE_BACKUP")
        else:
            col.label(text="Backups of projects that were never saved", icon="FILE_BACKUP")
        state = (f"every {minutes} min while something changes; the last {keep_last} and one a day for {days} days "
                 "are kept" if on else "automatic backups are switched off: Fresing Settings > Backups switches "
                 "them on")
        col.label(text=state.capitalize() if not on else "Made " + state)
        if not found:
            col.separator()
            col.label(text="No backups yet.", icon="INFO")
            return
        mt = backups.saved_mtime(project)
        col.label(text=f"{len(found)} files, {core.size_text(core.total_size(found))} together")
        col.separator()
        for b in found[:40]:
            row = col.row(align=True)
            split = row.split(factor=0.27, align=True)
            newer = mt is not None and core.newer_than_saved(b, mt)
            split.label(text=_when_text(b), icon="TIME")
            rest = split.split(factor=0.38, align=True)
            rest.label(text=core.label_text(b.label))          # task 0525: why it was made
            rest.label(text=core.size_text(b.size) + ("  ·  newer than the saved project" if newer else ""))
            op = row.operator(FRESING_OT_backup_restore.bl_idname, text="Restore", icon="RECOVER_LAST")
            op.path = b.path
            op = row.operator(FRESING_OT_backup_show.bl_idname, text="", icon="FILE_FOLDER")
            op.path = b.path
        if len(found) > 40:
            col.label(text=f"… and {len(found) - 40} older ones in the folder")

    def execute(self, context):
        return {"FINISHED"}


class FRESING_OT_backup_now(bpy.types.Operator):
    """Makes a backup of the open project now, marked "saved" in the list (the timer's own backups say "automatic").
    Settings > Backups says where it goes"""

    bl_idname = "fresing.backup_now"
    bl_label = "Back up now"

    def execute(self, context):
        path = backups.make(context.scene, force=True, label=core.SAVED)
        if not path:
            self.report({"WARNING"}, "No backup made now: " + (backups._S.get("last_reason") or "unknown"))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_backup_restore(bpy.types.Operator):
    """Puts this backup back: your work as it is now is first kept as a backup itself, then the backup replaces the
    project file and opens. A project that was never saved opens as a new file in Documents\\Fresing Render\\Recovered
    projects: save it where you want with File > Save As"""

    bl_idname = "fresing.backup_restore"
    bl_label = "Restore this backup"
    bl_options = {"INTERNAL"}

    path: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, subtype="FILE_PATH",
                         description="The backup file to put back")

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self, event, title="Restore this backup?",
            message="Your work as it is now is kept as a backup first.", confirm_text="Restore")

    def execute(self, context):
        try:
            target = backups.restore(self.path)
        except Exception as exc:  # noqa: BLE001
            self.report({"ERROR"}, f"Could not restore the backup: {exc}")
            return {"CANCELLED"}
        when = datetime.fromtimestamp(os.path.getmtime(self.path)).strftime("%H:%M") if os.path.isfile(self.path) \
            else ""
        text = f"Restored the backup from {when}" if when else "Restored the backup"
        if core.RECOVERED in target:
            text += ": save it with File > Save As"
        try:
            bpy.context.scene.fresing.last_message = text
        except Exception:  # noqa: BLE001
            pass
        self.report({"INFO"}, text)
        return {"FINISHED"}


class FRESING_OT_backup_show(bpy.types.Operator):
    """Opens the folder with this project's backups in File Explorer, the backup selected"""

    bl_idname = "fresing.backup_show"
    bl_label = "Show in folder"
    bl_options = {"INTERNAL"}

    path: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, subtype="FILE_PATH",
                         description="The backup to show")

    def execute(self, context):
        from . import files
        if not os.path.exists(self.path):
            self.report({"WARNING"}, "That backup is no longer there")
            return {"CANCELLED"}
        files.show_in_folder(self.path)
        return {"FINISHED"}


class FRESING_OT_backup_offer(bpy.types.Operator):
    """Asked when a project opens and one of its backups is newer than the saved file (Blender or the PC stopped
    before you saved), or at the start for work that was never saved – and, after the app stopped suddenly, for the
    project that was open then. One question: Open puts the chosen backup back; Cancel keeps things as they are (the
    backups stay in Fresing > Restore a backup…)"""

    bl_idname = "fresing.backup_offer"
    fr_form = "popup"                 # a question when a project opens: Open the backup or not
    bl_label = "A newer backup"
    bl_options = {"INTERNAL"}

    path: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, subtype="FILE_PATH",
                         description="The backup this question is about (work never saved, or the open project's)")
    project: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, subtype="FILE_PATH",
                            description="Task 0448: the project that was open when the app stopped (no project open "
                                        "now)")
    project_backup: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, subtype="FILE_PATH",
                                   description="Task 0448: that project's backup, newer than its saved file")
    choice: EnumProperty(name="Open", options={"SKIP_SAVE"},
                         items=[("PROJECT", "The project with its backup",
                                 "Opens the project that was open when the app stopped, with its newer backup (the "
                                 "saved file is kept as a backup first)"),
                                ("UNSAVED", "The work that was never saved",
                                 "Opens the backup of a project that was never saved as a new file: save it with "
                                 "File > Save As")])

    @staticmethod
    def _read(path):
        try:
            st = os.stat(path)
        except (OSError, TypeError, ValueError):
            return None
        got = core.parse_any(os.path.basename(path))            # task 0291: an unsaved project's backup has its name
        when = (got[1] if got else None) or datetime.fromtimestamp(st.st_mtime)
        return core.Backup(path, when, st.st_size, st.st_mtime)

    def _backup(self):
        return self._read(self.path) if self.path else None

    def _project_backup(self):
        return self._read(self.project_backup) if self.project and self.project_backup else None

    def invoke(self, context, event):
        b, pb = self._backup(), self._project_backup()
        if b is None and pb is None:
            return {"CANCELLED"}
        self.choice = "PROJECT" if pb is not None else "UNSAVED"
        if pb is not None:
            title = "Work that was not saved"
        else:
            title = "A newer backup" if bpy.data.filepath else "Work that was never saved"
        return context.window_manager.invoke_props_dialog(self, width=560, title=title,
                                                          confirm_text="Open the backup")

    def draw(self, context):
        b, pb = self._backup(), self._project_backup()
        col = self.layout.column()
        if b is None and pb is None:
            col.label(text="The backup is no longer there.")
            return
        project = bpy.data.filepath
        if pb is not None:                       # task 0448: after a sudden stop, at the start – one question
            name = os.path.basename(self.project)
            col.label(text=f"Fresing Render stopped while {name} was open.", icon="ERROR")
            col.label(text=core.offer_text(pb, backups.saved_mtime(self.project)), icon="FILE_BACKUP")
            if b is not None:
                col.label(text=core.offer_text(b, None), icon="FILE_BACKUP")
                col.separator()
                col.prop(self, "choice", expand=True)
                col.label(text="The other one stays in Fresing > Restore a backup…")
            else:
                col.label(text="Open the backup: the project opens with it (the saved one is kept as a backup).")
            col.label(text="Cancel: open nothing now. The backups stay in Fresing > Restore a backup….")
            return
        col.label(text=core.offer_text(b, backups.saved_mtime(project) if project else None), icon="FILE_BACKUP")
        if project:
            col.label(text="Open the backup: it replaces the saved project (the saved one is kept as a backup).")
            col.label(text="Cancel: keep the saved project. The backup stays in Fresing > Restore a backup…")
        else:
            col.label(text="Open the backup: it opens as a new file; save it with File > Save As.")
            col.label(text="Cancel: not now. It stays in Fresing > Restore a backup… while no project is open.")

    def _handled(self, names) -> None:
        names = [n for n in names if n]
        if names:
            try:
                core.mark_handled(backups.state_path(), names)
            except OSError:
                pass

    def execute(self, context):
        pb = self._project_backup()
        take_project = pb is not None and (self.choice == "PROJECT" or self._backup() is None)
        self._handled([self.path] if take_project else ([self.project_backup] if pb is not None else []))
        try:
            if take_project:
                backups.restore_project(self.project, self.project_backup)
            else:
                backups.restore(self.path)
        except Exception as exc:  # noqa: BLE001
            self.report({"ERROR"}, f"Could not open the backup: {exc}")
            return {"CANCELLED"}
        return {"FINISHED"}

    def cancel(self, context):
        if not bpy.data.filepath:                # turned down: neither is asked again (both stay in Restore …)
            self._handled([self.path, self.project_backup if self.project else ""])


CLASSES = (FRESING_OT_backups_window, FRESING_OT_backup_now, FRESING_OT_backup_restore, FRESING_OT_backup_show, FRESING_OT_backup_offer)


def register() -> None:
    backups.register()


def unregister() -> None:
    backups.unregister()
