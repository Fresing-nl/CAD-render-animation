"""Add-on preferences: default template, rule set, update checks, backups … (the folders: locations.py). Task 0585f: a
feature declares its own preferences in its module (``PREFS``), put on the class by ``gather`` before it is registered."""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from ..core import places

ADDON_ID = __package__.rsplit(".", 1)[0]


def _side_lines_changed(self, context):
    from . import side_look
    side_look.reset()


class FRESING_AP_prefs(bpy.types.AddonPreferences):
    bl_idname = ADDON_ID

    library_path: StringProperty(
        name="Shared library (before 0272)", subtype="DIR_PATH", options={"HIDDEN"},
        description="The one library folder of versions before task 0272. At the first start of a newer version it "
                    "becomes your own (Mine) folder for every kind in Fresing Settings > Locations; it is not used "
                    "after that")
    default_template: StringProperty(
        name="Default template", subtype="FILE_PATH",
        description="Template (.json) applied to every new import: rules, groups, paint schemes, background")
    default_rule_set: StringProperty(
        name="Default rule set", default="Standard",
        description="The rule set every new project starts with (3 Looks). A default template that names "
                    "a rule set wins over this")

    check_updates: BoolProperty(
        name="Check for updates at start-up", default=True,
        description="Look on GitHub for a newer Fresing Render a few seconds after the app starts. When there "
                    "is one, the Fresing tab shows \"Update available\" with what's new and an Update now button. "
                    "Needs Blender's online access (System > Network)")

    # ---- the side panel (task 0062) ----
    keep_sections: BoolProperty(
        name="Keep sections as I left them", default=False,
        description=f"Off: sections 1 to {len(places.SECTIONS)} start folded every time the app starts or a project opens, so the side "
                    "panel is calm and each title shows its state. On: a project opens with the sections and "
                    "sub-panels that were open when it was saved")
    side_one_open: BoolProperty(                    # task 0481a (owner's pick 4 Dec 2026)
        name="One function open at a time", default=True,
        description="Opening a function of a step folds the other functions of that step, so the panel stays short. "
                    "Ctrl+click a title still keeps several open. Off: each function stays open until you fold it")
    side_lines: BoolProperty(                       # task 0481a: the safe way back (a slow PC, a broken driver)
        name="Lines and shaded rows", default=True, update=_side_lines_changed,
        description="Steps on a lighter bar with a line in the app colour, functions on darker rows, an open function "
                    "with the line down its left. Off: steps in plain boxes, the same arrows and frames – for a slow PC "
                    "or a graphics driver that draws it wrong")
    keep_howto: BoolProperty(
        name="Keep How it works open", default=False,
        description="The numbered how-to of a function folds away by itself once the project has one (a cut, a "
                    "cylinder, a cable). Tick this to keep every How it works open")
    knows_ctrl_click: BoolProperty(
        default=False, options={"HIDDEN"},
        description="You have used Ctrl+click on a section title: the grey hint about it is no longer shown")

    # Task 0585f: the General, Look and Lessons pages' preferences are declared in their feature modules (``PREFS``,
    # gathered onto this class by ``gather`` below): view_nav, import_settings, own_gear, hover, project_name,
    # workspaces, modes, app_colour, joint_show, part_show, highlight, lesson. Same names, same settings file.

    lifting_understood: BoolProperty(
        name="Lifting plans: planning aid understood", default=False,
        description="You ticked 'I understand' the first time you opened 8 Lifting plan: the app checks a lifting plan "
                    "against the data entered in it, not against the real equipment, ground or load")

    # ---- automatic backups (task 0246) ----
    backups_on: BoolProperty(
        name="Make automatic backups", default=True,
        description="Saves a copy of the open project every few minutes while you work, in a folder Backups next to "
                    "the project (a project never saved: Documents\\Fresing Render\\Backups\\Unsaved projects). "
                    "Fresing > Restore a backup… puts one back. Untick it for none, e.g. on a very big project")
    backup_minutes: IntProperty(
        name="Every (minutes)", default=5, min=1, max=30,
        description="How often a backup is made while something changes. Nothing changed: no new file. Saving the "
                    "project yourself starts the time again")
    backup_keep: IntProperty(
        name="Keep the last", default=5, min=1, max=50,
        description="How many of the newest backups are kept; older ones are deleted, except one a day (below)")
    backup_days: IntProperty(
        name="One a day for (days)", default=7, min=0, max=60,
        description="Also keeps the newest backup of each of these last days (today counts as one). 0: only the "
                    "last backups above")

    backup_folder: StringProperty(
        name="Backup folder", default="", subtype="DIR_PATH",
        description="Task 0525: where the backups go instead of the Backups folder next to the project, for example a "
                    "folder on a company share. Each project gets a folder of its own inside it; a project never saved "
                    "keeps its backups on this PC (Documents). Empty: the usual place. A folder that cannot be reached: the backups go to the usual place, with one line saying so")

    # ---- the Fresing assets pack (task 0357) ----
    assets_use: BoolProperty(
        name="Use the Fresing assets pack for new projects", default=True,
        description="Use the Fresing assets pack for new projects: new projects get Fresing's own looks from the pack. "
                    "Untick it for a slow PC or for testing – new projects then use the app's built-in looks. "
                    "Projects you open keep the looks they were made with")

    left_folded: BoolProperty(
        name="Left panel folded", default=False, options={"HIDDEN"},
        description="The left panel is folded to its narrow strip (Live preview, Build & play, Fresing Settings, the unfold "
                    "button)")
    left_width: IntProperty(
        name="Left panel width", default=240, min=120, max=600, options={"HIDDEN"},
        description="How wide the left panel opens again after it was folded (pixels at UI scale 1)")
    next_folded: BoolProperty(
        name="What's next folded", default=False, options={"HIDDEN"},
        description="What's next and Next to learn on the left panel are folded to their title row")
    make_open: BoolProperty(
        name="Make list open", default=False, options={"HIDDEN"},
        description="Make at the top of the Fresing panel shows the labelled list instead of the row of icons")

    live_preview: BoolProperty(
        name="Live preview was on", default=False, options={"HIDDEN"},
        description="Remembers the last choice of the Live preview button (top left), so the Learning hub and "
                    "the demo project open with it on or off as you left it")

    settings_tab: StringProperty(
        name="Settings tab", default="general", options={"HIDDEN"},
        description="The tab the Fresing Settings window opened on last time (it opens there again)")

    key_changes: StringProperty(
        name="Changed keys", default="", options={"HIDDEN"},
        description="Fresing's own keys you gave another key in Fresing Settings > Keys (task 0295: kept in the "
                    "settings file)")

    window_places: StringProperty(
        name="Window places", default="", options={"HIDDEN"},
        description="Where the app's own windows were and how big (Make, Fresing Settings, the function windows), "
                    "so each opens there again (task 0282: kept in the settings file)")

    # task 0553b: the level a click picks – with the user, every project, after a restart (settings_store keeps it)
    pick_level: EnumProperty(
        name="Pick", default="L1",
        description="What a click on the model selects: the part, its sub-assembly, level 1 / 2 / 3 under the model's "
                    "top, or the whole model. Click the same part again to go one level deeper. Page Up / Page Down "
                    "go one level up / down (Fn + Up / Down on many compact and laptop keyboards)",
        items=[("PART", "Part", "A click selects the one part under the pointer", 0),
               ("SUB", "Sub", "A click selects the sub-assembly the part is in", 1),
               ("L1", "1", "A click selects the first level under the model's top", 2),
               ("L2", "2", "A click selects the second level under the model's top", 3),
               ("L3", "3", "A click selects the third level under the model's top", 4),
               ("TOP", "Top", "A click selects the whole model", 5)])

    def draw(self, context):
        """Task 0271: the settings live in the Fresing Settings window; this page only points there (the
        properties stay here, so old projects, scripts and saved preferences keep working)."""
        layout = self.layout
        layout.label(text="Fresing Render's settings are in their own window: Fresing > Settings…", icon="INFO")
        row = layout.row()
        row.scale_y = 1.3
        row.operator("fresing.settings", text="Open Fresing Settings", icon="PREFERENCES")


def draw_general(layout, p) -> None:
    """Settings > General (task 0271): template, rule set, workspace for new projects, hover, library folder.
    Task 0283: a line that the settings are kept by themselves, and a note when the settings file was damaged."""
    col = layout.column()
    try:
        from . import settings_store
        for note in settings_store.notes():
            row = col.row()
            row.alert = True
            row.label(text=note, icon="ERROR")
    except Exception:  # noqa: BLE001 - never break the settings page
        pass
    hint = col.row()
    hint.active = False
    hint.label(text="Your settings are kept for you: nothing to save", icon="CHECKMARK")
    col.separator()
    col.label(text="Folders for models, logos, rule sets …", icon="FILE_FOLDER")
    col.operator("fresing.settings_tab", text="Locations", icon="FILE_FOLDER").tab = "locations"
    col.separator()
    col.prop(p, "default_template")
    row = col.row(align=True)
    row.label(text="Default rule set")
    row.operator_menu_enum("fresing.rule_set_default", "name", text=p.default_rule_set or "Standard", icon="FILTER")
    col.prop(p, "ask_colleague_workspace")                  # task 0333
    row = col.row(align=True)
    row.label(text="Workspace for new projects")
    row.operator_menu_enum("fresing.workspace_default", "name", text=p.default_workspace or "Essentials (not chosen yet)",
                           icon="WORKSPACE")
    col.separator()
    row = col.row(align=True)
    row.label(text="Name of a new project")
    row.prop(p, "new_project_name", text="")
    col.separator()
    col.prop(p, "hover_highlight")


def draw_side_panel(layout, p) -> None:
    """Settings > Side panel (task 0271): how sections and How it works open."""
    col = layout.column()
    col.prop(p, "keep_sections")
    col.prop(p, "keep_howto")


def draw_backups(layout, p) -> None:
    """The "Backups" box of the preferences (task 0246): the switch, the three numbers, the folder's size."""
    box = layout.box()
    box.label(text="Automatic backups", icon="FILE_BACKUP")
    box.prop(p, "backups_on")
    row = box.column(align=True)
    row.active = p.backups_on
    row.prop(p, "backup_minutes")
    row.prop(p, "backup_keep")
    row.prop(p, "backup_days")
    box.prop(p, "backup_folder")
    box.operator("fresing.backup_now", text="Back up now", icon="FILE_BACKUP")
    try:
        from ..core import backups as core
        from . import backups, ui
        found = backups.project_backups()
        project = backups.project_file()
        base = backups.custom_base()
        if project and base:                          # task 0706 (0668 E 6): the picked folder, not "next to"
            where = "the backup folder you picked"
        elif project:
            where = "the Backups folder next to this project"
        else:
            where = "Unsaved projects in Documents (on this PC)"
        box.label(text=f"{len(found)} backups of this project: {core.size_text(core.total_size(found))}")
        sub = box.row()
        sub.active = False
        sub.label(text=f"In {where}. Fresing > Restore a backup… puts one back")
        folder = backups.shown_folder(project)        # task 0706 (E 4): no probe, no folder made on drawing
        if folder:
            ui.wrap(box, bpy.context, f"Backups go to: {folder}", icon="FILE_FOLDER")
            if os.path.isdir(folder):
                box.operator("fresing.open_file", text="Open folder", icon="FILE_FOLDER").path = folder
            else:
                ui.hint(box, bpy.context, "The folder is made with the first backup")
    except Exception:  # noqa: BLE001 - never break the preferences
        pass


def draw_updates(layout, p) -> None:
    """The "Updates" box of the preferences: switch, Check now, address, last result."""
    from .. import __version__
    from . import updates
    box = layout.box()
    box.label(text=f"Updates – installed version {__version__}", icon="FILE_REFRESH")
    row = box.row()
    row.prop(p, "check_updates")
    row.operator("fresing.update_check", text="Check now", icon="FILE_REFRESH")
    if not bpy.app.online_access:                   # task 0520 (P8): a button instead of where the switch is
        from . import online
        online.draw(box, bpy.context)
    url, source = updates.index_url()
    box.label(text=f"Update address: {url or 'set, but cannot be read'}" + ("" if source == "GitHub" else f"  (from {source})"))
    state = updates._check.get("state")
    if state == "available":
        box.label(text=f"Update available: {updates._check.get('version')} – Update now in the Fresing tab",
                  icon="IMPORT")
    elif state == "none":
        box.label(text="You have the newest version", icon="CHECKMARK")
    elif state == "error":
        box.label(text="Last check: " + updates._check.get("message", ""), icon="ERROR")


def get() -> FRESING_AP_prefs | None:
    addon = bpy.context.preferences.addons.get(ADDON_ID)
    return addon.preferences if addon else None


def default_template_path() -> str:
    p = get()
    if p and p.default_template:
        path = bpy.path.abspath(p.default_template)
        if os.path.isfile(path):
            return path
    return ""


def library_dir(sub: str = "") -> str:
    """The first readable folder of a kind, named by its old sub-folder ("Templates", "HDRI" …) – task 0272: through
    Fresing Settings > Locations; kept for older callers."""
    from ..core import locations as L
    from . import locations
    k = L.BY_SUB.get(sub.casefold()) if sub else None
    return locations.first_path(k.key) if k else ""


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: preferences declared in their feature's own module. A module of blender/ with a line ``PREFS = {...}``
# (name -> a bpy.props property; its update function defined ABOVE the dict) gets those settings on FRESING_AP_prefs
# before the class is registered – same names, same settings file (settings_store reads the registered class, and
# writes the file sorted). ``gather`` is called by registry.classes() once every module with CLASSES is imported.
# A PREFS module never imports prefs at its top (it is imported by gather while prefs is being used).
# ---------------------------------------------------------------------------------------------------------------------

import importlib  # noqa: E402

PREFS_LINE = r"^PREFS\s*[:=]"
OWN = frozenset(FRESING_AP_prefs.__annotations__)          # the names declared in this file
FROM: dict = {}                                              # name -> the module that declares it (after gather)


def prefs_modules() -> list:
    """The modules of blender/ whose text has a line ``PREFS =`` (the registry's one read of the texts)."""
    from . import registry
    return [n for n in registry.declaring(PREFS_LINE, word="PREFS") if n != "prefs"]


def gather(cls=None, modules=None, package: str | None = None) -> dict:
    """Put every module's ``PREFS`` on ``cls`` (FRESING_AP_prefs), before it is registered; {name: module}. Called
    again: nothing changes. A name declared twice (two modules, or a module and this file) and a module with a line
    ``PREFS =`` but no dict after its import stop the start with a plain sentence."""
    cls = cls or FRESING_AP_prefs
    package = package or __package__
    own = frozenset(OWN) if cls is FRESING_AP_prefs else frozenset()
    seen = FROM if cls is FRESING_AP_prefs else {}
    ann = cls.__dict__.get("__annotations__")
    if ann is None:
        ann = {}
        cls.__annotations__ = ann
    for name in (prefs_modules() if modules is None else modules):
        mod = importlib.import_module(f"{package}.{name}")
        got = getattr(mod, "PREFS", None)
        if not isinstance(got, dict):
            raise RuntimeError(f"Fresing preferences: {name}.py has a line PREFS = but no PREFS dict after its import "
                               "(does it import prefs at its top?)")
        for key, prop in got.items():
            owner = seen.get(key)
            if key in own or (owner and owner != name):
                raise RuntimeError(f"Fresing preferences: {key!r} is declared twice ({owner or 'prefs'}.py and "
                                   f"{name}.py) – give one another name")
            seen[key] = name
            ann[key] = prop
    return dict(seen)


CLASSES = (FRESING_AP_prefs,)
