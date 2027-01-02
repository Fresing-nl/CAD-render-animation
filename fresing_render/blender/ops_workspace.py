"""Operators of the Workspace switcher, the function-family ticks, own workspaces and the What's next card
(task 0062)."""

from __future__ import annotations

import os
import textwrap

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import functions as F
from ..core import workspaces as W
from ..core.words import plural
from . import locations, panels, workspaces

_ITEMS: list = []            # Blender needs the strings of a dynamic enum kept alive


def _workspace_items(self, context):
    _ITEMS[:] = [(name, name + ("  (your own)" if own else ""), note) for name, note, own in workspaces.names()]
    return _ITEMS


def _report_error(op, exc) -> set:
    op.report({"ERROR"}, str(exc))
    return {"CANCELLED"}


def _lines(layout, text: str, width: int = 58, icon: str = "NONE") -> None:
    col = layout.column(align=True)
    for i, line in enumerate(textwrap.wrap(text, width) or [""]):
        col.label(text=line, icon=icon if i == 0 else ("BLANK1" if icon != "NONE" else "NONE"))


def _left_note(scene, name: str) -> str:
    """The workspace about to be left, as the note Show all of Blender writes (task 0429, hunt 10 row 17)."""
    import json
    s = scene.fresing
    return json.dumps({"name": s.ws_name or name, "data": s.ws_data, "ticks": s.ws_ticks})


def _keep_left(scene, note: str) -> None:
    """Fresing > Show > Back to the Fresing window goes back to the workspace the list left for Full access."""
    from . import quiet
    try:
        scene[quiet.KEEP] = note
    except Exception:  # noqa: BLE001 - only a convenience
        pass


def _forget_left(scene) -> None:
    from . import quiet
    if quiet.KEEP in scene:
        del scene[quiet.KEEP]


def leaves_lock(scene, name: str) -> bool:
    """Task 0449 (owner's pick P1): would picking ``name`` take this project out of the Client view's lock? Only
    Fresing > Unlock… may (it asks first)."""
    if scene is None or getattr(scene, "fresing", None) is None or not workspaces.locked(scene):
        return False
    ws = W.find(name, workspaces.library())
    return ws is None or not ws.lock


def refuse_leaving(op) -> set:
    from . import lock
    op.report({"WARNING"}, f"The Client view stays: {lock.UNLOCK} leaves the customer view (it asks first)")
    return {"CANCELLED"}


def pick(op, context, name: str, leave: bool = False) -> set:
    """Switch this project to the workspace ``name`` (Workspace list, Unlock…). Without ``leave`` a project in the
    Client view stays locked (task 0449)."""
    scene = context.scene
    if not leave and leaves_lock(scene, name):
        return refuse_leaving(op)
    wanted = W.find(name, workspaces.library())
    if wanted is not None and wanted.lock and not workspaces.locked(scene):     # task 0783: a code add-on is on
        from . import addon_guard
        why = addon_guard.refusal()
        if why:
            op.report({"WARNING"}, why)
            return {"CANCELLED"}
    before = workspaces.current(scene)
    left = _left_note(scene, before.name)           # task 0429: what Back to the Fresing window returns to
    try:
        ws = workspaces.switch(scene, name)
    except (KeyError, OSError) as exc:
        return _report_error(op, exc)
    if ws.blender_ui and not before.blender_ui:
        from . import lock
        if before.lock:
            _forget_left(scene)         # Full access unlocks the Client view: Back does not lock it again
        else:
            _keep_left(scene, left)
        lock.blender_ui(True, toolbar=True)
    elif not ws.blender_ui:
        _forget_left(scene)
    hidden = workspaces.hidden_in_use(scene)
    note = f"Workspace: {ws.name}"
    if ws.lock:
        from . import lock
        note += f" – the project is locked against changes; {lock.UNLOCK} leaves it"
    elif hidden:
        note += (f" – {plural(len(hidden), 'family', 'families')} this project uses "
                 f"{'is' if len(hidden) == 1 else 'are'} hidden (Workspace > Show what the project uses)")
    op.report({"INFO"}, note)
    return {"FINISHED"}


class FRESING_OT_workspace_pick(bpy.types.Operator):
    """Picks the workspace of this project: which functions the side panel shows. Nothing is deleted or switched
    off – hidden functions keep their settings and keep working in renders. Tick single families on or off below"""

    bl_idname = "fresing.workspace_pick"
    bl_label = "Workspace"
    bl_property = "name"
    bl_options = {"UNDO"}         # task 0332 (0328 row 28): no redo panel offering the choice again

    name: EnumProperty(name="Workspace", items=_workspace_items,
                       description="The workspace this project uses from now on")

    def invoke(self, context, event):
        # task 0449: a click never leaves the Client view (the list there does not offer it either); a script may
        return pick(self, context, self.name)

    def execute(self, context):
        return pick(self, context, self.name, leave=True)


class FRESING_OT_workspace_default(bpy.types.Operator):
    """Sets the workspace every new project starts in (kept in the preferences). A project from before
    workspaces opens in it too, with everything it uses shown"""

    bl_idname = "fresing.workspace_default"
    bl_label = "Workspace for new projects"
    bl_property = "name"

    name: EnumProperty(name="Workspace", items=_workspace_items,
                       description="The workspace new projects start in")
    current: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"},
                          description="Use the workspace of the open project")

    def execute(self, context):
        from . import prefs
        p = prefs.get()
        if p is None:
            self.report({"WARNING"}, "The Fresing Render preferences are not available")
            return {"CANCELLED"}
        name = workspaces.name_of(context.scene) if self.current else self.name
        p.default_workspace = name
        try:
            context.preferences.is_dirty = True          # saved with the preferences when the app closes
        except (AttributeError, TypeError):
            pass
        self.report({"INFO"}, f"New projects start in the workspace '{name}'")
        panels.redraw()
        return {"FINISHED"}


class FRESING_OT_workspace_star(bpy.types.Operator):
    """Stars this workspace: it moves to the top of the Workspace drop-down, above the line. Press the star again to
    take it away. Kept for you, also over a restart"""

    bl_idname = "fresing.workspace_star"
    bl_label = "Star a workspace"

    name: StringProperty(options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        name = properties.name
        if workspaces.starred(name):
            return f"Takes the star away from '{name}': it goes back to its place under the line"
        return (f"Stars '{name}': it moves to the top of the Workspace drop-down, above the line. Kept for you, also "
                "over a restart")

    def execute(self, context):
        if not self.name:
            return {"CANCELLED"}
        on = workspaces.toggle_star(self.name)
        self.report({"INFO"}, f"'{self.name}' {'starred: on top of the list' if on else 'no longer starred'}")
        panels.redraw()
        return {"FINISHED"}


def menu_rows(scene) -> tuple:
    """(top, rest) of the Workspace drop-down for this project. Task 0449 (owner's pick P1): in the Client view only
    the workspaces that keep the lock – no Full access, no other workspace; Unlock… is the way out."""
    top, rest = workspaces.menu()
    if workspaces.locked(scene):
        top = [r for r in top if not leaves_lock(scene, r[0])]
        rest = [r for r in rest if not leaves_lock(scene, r[0])]
    return top, rest


class FRESING_MT_workspaces(bpy.types.Menu):
    """The Workspace drop-down (task 0294): the workspace for new projects and the starred ones on top, a line, then
    the others; a star beside each"""

    bl_idname = "FRESING_MT_workspaces"
    bl_label = "Workspace"
    bl_description = ("Picks the workspace of this project: which functions the side panel shows. The star beside "
                      "a workspace puts it on top of this list")

    def draw(self, context):
        layout = self.layout
        cur = workspaces.name_of(context.scene)
        new = workspaces.default_name()
        top, rest = menu_rows(context.scene)
        locked = workspaces.locked(context.scene)
        layout.operator_context = "INVOKE_DEFAULT"
        col = layout.column(align=True)
        for i, part in enumerate((top, rest)):
            if i and top and rest:
                col.separator()
            for name, _note, own in part:
                row = col.row(align=True)
                label = name + ("  (your own)" if own else "") + ("  · new projects" if name == new else "")
                # task 0321: each workspace its own icon; the one in use a tick
                op = row.operator("fresing.workspace_pick", text=label,
                                  icon="CHECKMARK" if name == cur else workspaces.icon_of(name))
                op.name = name
                if name == W.NAMES["client"] and not locked:       # task 0733: the optional PIN, directly under Client view
                    col.operator("fresing.client_pin_set", text="Client view with a PIN…", icon="LOCKED")
                star = row.operator("fresing.workspace_star", text="",
                                    icon="SOLO_ON" if workspaces.starred(name) else "SOLO_OFF", emboss=False)
                star.name = name
        if locked:
            layout.separator()
            layout.operator("fresing.client_unlock", text="Unlock…", icon="UNLOCKED")
            return
        if (workspaces.THEIRS and workspaces.THEIRS.get("scene") == context.scene.name
                and not workspaces._look_only()):      # task 0429 (hunt 10 row 24): a newer project is look-only   # task 0391 (hunt 9 row 22)
            layout.separator()
            layout.operator("fresing.workspace_theirs",
                            text=f"Switch to theirs: {workspaces.THEIRS.get('theirs', '')}", icon="WORKSPACE")


class FRESING_OT_family_toggle(bpy.types.Operator):
    """Shows or hides this family of functions in the side panel, for this project. Hiding never deletes or
    switches off anything: what is set up stays in the project and keeps working in renders. A family the
    project uses asks first"""

    bl_idname = "fresing.family_toggle"
    fr_form = "popup"                 # a question: hide a family the project uses
    bl_label = "Show or hide a function family"
    bl_options = {"UNDO"}         # task 0332 (0328 row 28): no redo panel offering the choice again

    family: StringProperty(options={"SKIP_SAVE"})
    warning: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        fam = properties.family
        if fam not in F.FAMILIES:
            return cls.__doc__
        on = workspaces.family_on(context.scene, fam)
        return (f"{'Hides' if on else 'Shows'} {W.family_title(fam)} in the side panel, for this project: "
                f"{W.family_note(fam)}. Hiding never deletes or switches off anything; a family the project "
                "uses asks first")

    def invoke(self, context, event):
        scene = context.scene
        if self.family not in F.FAMILIES or self.family in F.ALWAYS:
            return {"CANCELLED"}
        if workspaces.family_on(scene, self.family):
            uses = workspaces.in_use(scene).get(self.family, [])
            if uses:
                self.warning = W.hide_warning(self.family, uses)
                return context.window_manager.invoke_props_dialog(
                    self, width=440, title=f"Hide {W.family_title(self.family)}?", confirm_text="Hide anyway")
        return self.execute(context)

    def draw(self, context):
        _lines(self.layout, self.warning, icon="INFO")

    def execute(self, context):
        scene = context.scene
        if self.family not in F.FAMILIES or self.family in F.ALWAYS:
            return {"CANCELLED"}
        on = not workspaces.family_on(scene, self.family)
        workspaces.set_tick(scene, self.family, on)
        self.report({"INFO"}, f"{W.family_title(self.family)}: {'shown' if on else 'hidden (its work stays)'}")
        return {"FINISHED"}


class FRESING_OT_workspace_show_used(bpy.types.Operator):
    """Shows every family of functions this project uses but does not show now (joints, a CNC machine, cables
    … that are set up in it)"""

    bl_idname = "fresing.workspace_show_used"
    bl_label = "Show what the project uses"
    bl_options = {"UNDO"}         # task 0332 (0328 row 28): no redo panel offering the choice again

    def execute(self, context):
        shown = workspaces.show_used(context.scene)
        if shown:
            self.report({"INFO"}, "Shown: " + ", ".join(W.family_title(f) for f in shown))
        else:
            self.report({"INFO"}, "Everything this project uses is shown already")
        return {"FINISHED"}


class FRESING_OT_workspace_all(bpy.types.Operator):
    """Shows every function again: switches this project to the workspace All functions"""

    bl_idname = "fresing.workspace_all"
    bl_label = "Show everything"
    bl_options = {"UNDO"}         # task 0332 (0328 row 28): no redo panel offering the choice again

    def invoke(self, context, event):
        if leaves_lock(context.scene, W.DEFAULT):     # task 0449: the Client view stays
            return refuse_leaving(self)
        return self.execute(context)

    def execute(self, context):
        workspaces.switch(context.scene, W.DEFAULT)
        self.report({"INFO"}, "Every function is shown (workspace All functions)")
        return {"FINISHED"}


class FRESING_OT_workspace_save(bpy.types.Operator):
    """Saves what the side panel shows now as a workspace of your own: one file in a Workspaces folder (Fresing
    Settings > Locations). A colleague gets it by copying that file into their own folder, or through a shared
    folder. Saving under the name of one of your own workspaces replaces it"""

    bl_idname = "fresing.workspace_save"
    fr_form = "window"
    bl_label = "Save as my own workspace"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Name", description="The name of your workspace, for example \"Offshore cranes\"")
    note: StringProperty(name="Note", description="A line that says what this workspace is for (optional)")
    where: EnumProperty(name="Save in", items=locations.where_items("workspaces"),
                        description="The folder the workspace goes into: your own folders first, then the company's "
                                    "or department's folders you may write to (Fresing Settings > Locations)")

    def invoke(self, context, event):
        cur = workspaces.name_of(context.scene)
        self.name = cur if workspaces.is_own(cur) else ""
        from . import form_window
        return form_window.open(self, context, width=440, height=280, title="Save as my own workspace",
                                confirm="Save", icon="WORKSPACE")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        layout.prop(self, "note")
        name = W.clean_name(self.name)
        if name and workspaces.is_own(name):
            _lines(layout, f"You have a workspace called '{name}' already: saving replaces it.", icon="ERROR")
        elif name and W.key_of(name):
            _lines(layout, f"'{name}' is the name of a built-in workspace: yours will be used instead of it.",
                   icon="INFO")
        if len(locations.save_choices("workspaces")) > 1:
            layout.prop(self, "where")
        else:
            path, _shared, problem = workspaces.folder()
            _lines(layout, problem or "It goes into: " + path, icon="ERROR" if problem else "FILE_FOLDER")

    def execute(self, context):
        try:
            path = workspaces.save_own(context.scene, self.name, self.note, where=locations.where_value(self.where))
        except (ValueError, OSError) as exc:
            return _report_error(self, exc)
        self.report({"INFO"}, f"Workspace '{W.clean_name(self.name)}' saved: {os.path.basename(path)}")
        return {"FINISHED"}


class FRESING_OT_workspace_rename(bpy.types.Operator):
    """Gives your own workspace another name (its file in your Workspaces folder is renamed). Other projects that
    use it keep their own copy under the old name"""

    bl_idname = "fresing.workspace_rename"
    fr_form = "window"
    bl_label = "Rename my workspace"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="New name", description="The new name of this workspace")

    @classmethod
    def poll(cls, context):
        if not workspaces.is_own(workspaces.name_of(context.scene)):
            cls.poll_message_set("Only a workspace of your own can be renamed: the built-in ones are fixed")
            return False
        return True

    def invoke(self, context, event):
        self.name = workspaces.name_of(context.scene)
        from . import form_window
        return form_window.open(self, context, width=400, height=150, title="Rename my workspace",
                                confirm="Rename", icon="GREASEPENCIL")

    def execute(self, context):
        old = workspaces.name_of(context.scene)
        try:
            workspaces.rename_own(context.scene, old, self.name)
        except (ValueError, OSError) as exc:
            return _report_error(self, exc)
        self.report({"INFO"}, f"Workspace '{old}' is now '{W.clean_name(self.name)}'")
        return {"FINISHED"}


class FRESING_OT_workspace_delete(bpy.types.Operator):
    """Deletes the file of your own workspace from your Workspaces folder. This project keeps showing what it
    shows now until you pick another workspace; other projects that use it keep their own copy"""

    bl_idname = "fresing.workspace_delete"
    bl_label = "Delete my workspace"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not workspaces.is_own(workspaces.name_of(context.scene)):
            cls.poll_message_set("Only a workspace of your own can be deleted: the built-in ones are fixed")
            return False
        return True

    def invoke(self, context, event):
        name = workspaces.name_of(context.scene)
        return context.window_manager.invoke_confirm(
            self, event, title=f"Delete the workspace '{name}'?",
            message="Its file is deleted from your Workspaces folder. Projects keep their own copy.",
            confirm_text="Delete", icon="WARNING")

    def execute(self, context):
        name = workspaces.name_of(context.scene)
        try:
            workspaces.delete_own(context.scene, name)
        except OSError as exc:
            return _report_error(self, exc)
        self.report({"INFO"}, f"Workspace '{name}' deleted from your Workspaces folder")
        return {"FINISHED"}


class FRESING_OT_workspace_refresh(bpy.types.Operator):
    """Reads your Workspaces folders again (Fresing Settings > Locations): a workspace file a colleague sent you
    shows up in the list after you copied it there"""

    bl_idname = "fresing.workspace_refresh"
    bl_label = "Refresh"

    def execute(self, context):
        locations.look_again()                    # task 0272: a folder made or brought back meanwhile is seen
        found = workspaces.library(force=True)
        self.report({"INFO"}, f"{plural(len(found), 'workspace')} of your own in your Workspaces folders")
        panels.redraw()
        return {"FINISHED"}


class FRESING_OT_workspace_folder(bpy.types.Operator):
    """Opens the folder with your own workspace files in Explorer: one .json file per workspace. Copy a file
    to a colleague's folder to share it"""

    bl_idname = "fresing.workspace_folder"
    bl_label = "Show in folder"

    def execute(self, context):
        from . import files
        path, _shared, problem = workspaces.folder(fresh=True)
        if problem:
            self.report({"WARNING"}, problem)
            return {"CANCELLED"}
        try:
            os.makedirs(path, exist_ok=True)
            files.open_path(path)
        except OSError as exc:
            return _report_error(self, exc)
        return {"FINISHED"}


class FRESING_OT_next_hide(bpy.types.Operator):
    """Hides the What's next card in this project (it also goes away by itself after the first render)"""

    bl_idname = "fresing.next_hide"
    bl_label = "Hide What's next"

    def execute(self, context):
        context.scene.fresing.next_hidden = True
        panels.redraw()
        return {"FINISHED"}


class FRESING_OT_next_go(bpy.types.Operator):
    """Opens the section of the side panel where the next step is"""

    bl_idname = "fresing.next_go"
    bl_label = "Open that section"

    panel: StringProperty(options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        from ..core import places
        try:
            return f"Opens {places.where(properties.panel)} in the side panel, with the sections above it"
        except KeyError:
            return "Opens the part of the side panel where the next step is"

    def execute(self, context):
        if self.panel not in panels.PARENT:
            return {"CANCELLED"}
        panels.open_to(self.panel)
        return {"FINISHED"}


def _dont_show_changed(self, _context):
    try:
        from . import prefs
        prefs.get().ask_colleague_workspace = not self.dont_show
    except Exception:  # noqa: BLE001
        pass


class FRESING_OT_colleague_workspace(bpy.types.Operator):
    """Says that a colleague's project was opened in your own workspace, and lets you switch to theirs"""

    bl_idname = "fresing.colleague_workspace"
    fr_form = "popup"                 # a notice when a colleague's project opens: OK or Switch to theirs (task 0333)
    bl_label = "A colleague's project"
    bl_options = {"INTERNAL"}

    dont_show: BoolProperty(name="Don't show this again", default=False, update=_dont_show_changed,
                            description="Opens such projects in your workspace without this window. You can turn it "
                                        "on again in Fresing Settings > General")

    def invoke(self, context, event):
        if not workspaces.THEIRS:
            return {"CANCELLED"}
        return context.window_manager.invoke_popup(self, width=420)     # task 0391: one Close button, no OK / Cancel pair

    def draw(self, context):
        t = workspaces.THEIRS
        _lines(self.layout, workspaces.colleague_text(t.get("who", ""), t.get("theirs", ""), t.get("mine", "")))
        self.layout.label(text="You can switch later: Workspace list > Switch to theirs.")
        self.layout.prop(self, "dont_show")
        row = self.layout.row()
        row.operator("fresing.workspace_theirs", text="Switch to theirs", icon="WORKSPACE")
        row.operator("fresing.colleague_close", text="Close")

    def execute(self, context):
        return {"FINISHED"}


class FRESING_OT_colleague_close(bpy.types.Operator):
    """Closes the note about a colleague's project; nothing changes"""

    bl_idname = "fresing.colleague_close"
    bl_label = "Close"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        return {"FINISHED"}


class FRESING_OT_workspace_theirs(bpy.types.Operator):
    """Puts the project back in the workspace the person who saved it last was using"""

    bl_idname = "fresing.workspace_theirs"
    bl_label = "Switch to theirs"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from . import client_pin
        if client_pin.active() and workspaces.locked(context.scene):    # task 0733: only Unlock… asks for the PIN
            self.report({"WARNING"}, "The Client view has a PIN: Fresing > Unlock… leaves it")
            return {"CANCELLED"}
        if not workspaces.switch_to_theirs(context.scene):
            self.report({"INFO"}, "There is no other workspace to go back to")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Back in '{workspaces.name_of(context.scene)}'")
        return {"FINISHED"}


CLASSES = (FRESING_OT_colleague_workspace, FRESING_OT_colleague_close, FRESING_OT_workspace_theirs, FRESING_OT_workspace_pick, FRESING_OT_workspace_default, FRESING_OT_workspace_star, FRESING_MT_workspaces,
           FRESING_OT_family_toggle,
           FRESING_OT_workspace_show_used, FRESING_OT_workspace_all, FRESING_OT_workspace_save,
           FRESING_OT_workspace_rename, FRESING_OT_workspace_delete, FRESING_OT_workspace_refresh,
           FRESING_OT_workspace_folder, FRESING_OT_next_hide, FRESING_OT_next_go)
