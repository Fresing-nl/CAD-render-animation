"""Add-on preferences: default template, rule set and workspace, update checks, … (the folders: locations.py)."""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatVectorProperty, IntProperty, StringProperty

from ..core import places

ADDON_ID = __package__.rsplit(".", 1)[0]


def _colour_changed(self, context):
    from . import app_colour
    app_colour.on_change(self, context)


def _look_changed(self, context):
    from . import modes
    modes.on_change(self, context)


def _side_lines_changed(self, context):
    from . import side_look
    side_look.reset()


def _arrow_changed(self, context):
    from . import joint_show
    joint_show.redraw()


def _part_show_changed(self, context):
    from . import part_show
    part_show.restyle()


def _part_show_look(kind):
    """Task 0476a: one drop-down per kind of list (Fresing Settings > Colours > Show a row's parts): the five looks
    (+ Selection for Structure), the owner's standard as default, the tooltip naming its lists."""
    from ..core import part_show as P
    k = P.BY_KEY[kind]
    items = [(key, title, tip) for key, title, tip in P.LOOKS]
    if k.selection:
        items.insert(0, P.SELECTION_LOOK)
    return EnumProperty(
        name=k.name, default=k.standard, update=_part_show_changed, items=items,
        description=f"How a click on a row of {k.lists} shows its parts in the 3D view – a picture over the view, "
                    "never a selection. Kept for you, never in a project")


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

    own_gear_keep: EnumProperty(
        name="Own lifting gear: keep it with", default="ONCE",
        items=[("ONCE", "Use once", "Make lifting gear's first, blue button is Use once: a new item is kept in the "
                                    "project you work on"),
               ("SAVE", "Save to my library", "Make lifting gear's first, blue button is Save to my library: a new "
                                              "item is saved in your Lifting equipment folder")],
        description="Which of Make lifting gear's two Keep buttons comes first and blue (task 0606: Use once unless "
                    "you change it here)")
    check_updates: BoolProperty(
        name="Check for updates at start-up", default=True,
        description="Look on GitHub for a newer Fresing Render a few seconds after the app starts. When there "
                    "is one, the Fresing tab shows \"Update available\" with what's new and an Update now button. "
                    "Needs Blender's online access (System > Network)")

    # ---- the side panel (task 0062) ----
    default_workspace: StringProperty(
        name="Workspace for new projects", default="",
        description="The workspace a new project starts in, and the one a project from before workspaces opens in "
                    "(with everything it uses shown). Empty: not chosen yet – new projects start in Essentials. "
                    "Pick it in the Fresing tab: Workspace > Use for new projects")
    ask_colleague_workspace: BoolProperty(
        name="Say when a colleague's project opens in my workspace", default=True,
        description="A project that someone else saved in another workspace opens in your own workspace. With this "
                    "on, a small window says so and offers 'Switch to theirs'. Off: it opens in yours without the "
                    "window")
    workspace_stars: StringProperty(
        default="", options={"HIDDEN"},
        description="Task 0294: the workspaces you starred, in the order you starred them – they sit at the top of "
                    "the Workspace drop-down")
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
    lesson_button: EnumProperty(
        name="Button", default="C",
        description="How a lesson shows the button to press. Try both and keep the one you find clearer",
        items=[("C", "Spotlight", "The rest of the side panel is dimmed, the button stays clear with a thin outline"),
               ("D", "Bar and tint", "A bar on the button's left edge and the button tinted, breathing slowly")])
    lesson_section: EnumProperty(
        name="Folded section", default="5",
        description="How a lesson shows a folded section or sub-panel that must be opened",
        items=[("5", "Title in colour", "The title in the colour and a fold arrow that nods slowly"),
               ("4", "Bar", "A bar on the left edge of the title row")])
    lesson_part: EnumProperty(
        name="Part", default="3",
        description="How a lesson shows the part to click in the 3D view",
        items=[("3", "Rest faded", "Everything else is faded, the part stays clear in its own colour"),
               ("1", "Glow", "The part is covered in a see-through glow that breathes slowly")])
    lesson_play_on: BoolProperty(
        name="Play on", default=False,
        description="Show me goes on to the next step by itself after a short pause, instead of waiting for Next. "
                    "Remembered for your next lessons")
    lesson_colour: FloatVectorProperty(
        name="Highlight colour", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0, default=(0.278, 0.608, 0.161),
        update=_colour_changed,
        description="The highlight colour when it is not the app colour: a joint's parts in the view and the lesson "
                    "highlight. Click to pick any colour (task 0477a: Fresing Settings > Look; it keeps its old "
                    "name, so an older settings file keeps your lesson colour)")

    # ---- the look (task 0549b): Dark · Fresing Light · Follow Windows; per user, never in a project ----
    look_mode: EnumProperty(
        name="Look", default="DARK", update=_look_changed,
        items=[("DARK", "Dark", "Dark panels with light text – the standard, as Blender looks"),
               ("FRESING_LIGHT", "Fresing Light", "Light panels with black text – Blender Light with a lighter side "
                                                  "panel"),
               ("FOLLOW", "Follow Windows", "Light while Windows' apps are light, dark while they are dark; the app "
                                            "looks again every 10 seconds")],
        description="How the app looks: Dark, Fresing Light, or Follow Windows' own light / dark setting. Fresing "
                    "Settings > Look or Fresing > Look. Kept for you, never in a project")
    # ---- colours (task 0477a): kept per user in the settings file, never in a project ----
    app_colour: FloatVectorProperty(
        name="App colour", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0, default=(0.278, 0.608, 0.161),
        update=_colour_changed,
        description="The app's colour: menus, the main button of each section, ticked boxes, the picked list row, the "
                    "section tabs and Make's icons. Click to pick any colour; the app works out a darker shade for "
                    "buttons with white text and a lighter one for lines on the dark panel")
    highlight_same: BoolProperty(
        name="Highlight in the app colour", default=True, update=_colour_changed,
        description="On: a joint's parts in the view and the lesson highlight show in the app colour. Off: pick a "
                    "highlight colour of its own below – e.g. one that stands out from your models' paint")
    # ---- joint arrows (task 0502): how a clicked joint's arrow is drawn in the view; per user, never in a project ----
    joint_arrow_slide: EnumProperty(
        name="Slide joint", default="LIMITS", update=_arrow_changed,
        description="How a clicked slide joint's arrow looks in the view. The arrow follows the joint's value live",
        items=[("LIMITS", "Both ways + limits", "A straight arrow with heads at both ends, a short bar at the lowest and "
                "the highest limit and a dot where the joint is now. Without limits: the two-way arrow round now"),
               ("LINE", "Line arrow", "A thin arrow along the axis, as before task 0502"),
               ("SOLID", "Solid 3D arrow", "A shaded shaft and cone from where the joint is now, like a CAD move "
                "handle"),
               ("BAR", "Travel bar", "A rail from the lowest to the highest limit, filled up to where the joint is "
                "now, a mark at now and a + at the positive end. Without limits: the two-way arrow")])
    joint_arrow_rotate: EnumProperty(
        name="Rotate joint", default="LIMITS", update=_arrow_changed,
        description="How a clicked rotate joint's arrow looks in the view. The arrow follows the joint's value live",
        items=[("LIMITS", "Curved + limits", "A three-quarter curved arrow round the axis, its head the positive way, "
                "a small cross at the pivot, a see-through wedge from the lowest to the highest angle and a line at "
                "the angle now. Without limits: the curved arrow alone"),
               ("CURVED", "Curved arrow", "The curved arrow round the axis and the cross at the pivot, no range"),
               ("RING", "Axis arrow + ring", "A straight arrow along the axis with a ring round it, as before task "
                "0502"),
               ("SOLID", "Solid curved arrow", "A shaded band with a head round the axis, like a CAD turn handle")])
    joint_arrow_edge: BoolProperty(
        name="Dark edge round it", default=True, update=_arrow_changed,
        description="A thin dark rim under every line and shape of the arrow, so the yellow arrow reads on yellow and "
                    "green paint. Untick it for the bare yellow")
    joint_arrow_behind: EnumProperty(
        name="Where it passes behind parts", default="FAINT", update=_arrow_changed,
        description="How the arrow looks where a part is in front of it",
        items=[("FAINT", "Fainter", "Full strength where nothing is in front of it, about a third where a part is in "
                "front: you see where the axis runs through the model"),
               ("OVER", "Over all", "Drawn over everything at full strength, as before task 0502")])
    joint_arrow_label: EnumProperty(
        name="Label beside it", default="NAME_VALUE", update=_arrow_changed,
        description="A small dark box near the arrow's tip with the joint's name and its value",
        items=[("NAME_VALUE", "Name + value", "\"Boom · 35.0°\", \"Trolley · 300.0 mm\" – the value as the joint's "
                "panel shows it, live"),
               ("NONE", "None", "No label")])
    joint_arrow_size: EnumProperty(
        name="Size", default="AUTO", update=_arrow_changed,
        description="How big the arrow is drawn",
        items=[("AUTO", "Auto", "About a third of the moved parts' size"),
               ("SMALL", "Small", "60 % of Auto"),
               ("LARGE", "Large", "160 % of Auto")])
    # ---- show a row's parts (task 0476a): the look per kind of list; per user, never in a project ----
    part_show_structure: _part_show_look("structure")
    part_show_groups: _part_show_look("groups")
    part_show_welds: _part_show_look("welds")
    part_show_joints: _part_show_look("joints")
    part_show_lead: _part_show_look("lead")
    part_show_cables: _part_show_look("cables")
    part_show_cuts: _part_show_look("cuts")
    part_show_lifting: _part_show_look("lifting")
    part_show_visibility: _part_show_look("visibility")
    part_show_single: _part_show_look("single")
    import_ask: BoolProperty(                                   # task 0342
        name="Ask for import settings at each import", default=True,
        description="On: the import settings window opens after you pick or drop a STEP file (paint, part size, bolts, "
                    "sub-assemblies, floor). Off: the file comes in with the settings you saved with \"Use these next "
                    "time without asking\" – a model update or Import again with the model's own settings")
    import_saved: StringProperty(                               # task 0342: the saved choices (JSON), never per file
        name="Saved import settings", default="", options={"HIDDEN"},
        description="The import settings saved with \"Use these next time without asking\": finish, paint look, welds, "
                    "detail, up axis, part size, bolts, floor")
    hover_highlight: BoolProperty(
        name="Highlight what is under the mouse when picking", default=True,
        description="While you click on the model to pick something (an axis for a joint, a cylinder's pins, the sharp "
                    "spot, a label's point, a decal, a trail point, the CNC zero, a nozzle, a tool-changer pocket), the "
                    "face a click would use lights up in magenta with a short note, before you click. Switch it off "
                    "if it ever gets in the way; the clicks work the same")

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
                    "folder on a company share. Each project gets a folder of its own inside it. Empty: the usual "
                    "place. A folder that cannot be reached: the backups go to the usual place, with one line saying so")

    # ---- moving the 3D view (task 0525, 0564) ----
    view_pointer: BoolProperty(
        name="Turn and zoom around the point under the pointer", default=True,
        description="The wheel and the middle-mouse drag zoom and turn around the point under the mouse pointer, and "
                    "the view keeps going into a part instead of stopping in front of it (the app's own way). Off: "
                    "Blender's own way, around the middle of the view")

    # ---- the Fresing assets pack (task 0357) ----
    assets_use: BoolProperty(
        name="Use the Fresing assets pack for new projects", default=True,
        description="Use the Fresing assets pack for new projects: new projects get Fresing's own looks from the pack. "
                    "Untick it for a slow PC or for testing – new projects then use the app's built-in looks. "
                    "Projects you open keep the looks they were made with")

    # ---- project names (task 0291) ----
    new_project_name: EnumProperty(
        name="Name of a new project",
        items=(("model", "First model's name", "The first save of a new project proposes the name of the first model "
                "you imported (without an Inventor version like \" v8\"), in that model's folder"),
               ("empty", "Leave empty", "The first save of a new project proposes no name: you type one")),
        default="model",
        description="What the first save of a new project proposes as its file name. Save as on a saved project "
                    "always proposes its name with (1), (2) …")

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


def draw_lessons(layout, p) -> None:
    """Settings > Lessons (task 0271): how a lesson points at a button, a section and a part."""
    col = layout.column()
    col.label(text="Lesson highlight", icon="LIGHT")
    col.prop(p, "lesson_button")
    col.prop(p, "lesson_section")
    col.prop(p, "lesson_part")
    row = col.row(align=True)                   # task 0477a: the colour is the highlight colour of the Colours tab
    row.label(text="Colour: the highlight colour", icon="COLOR")
    row.operator("fresing.settings_tab", text="Look", icon="RIGHTARROW").tab = "colours"
    col.separator()
    col.prop(p, "lesson_play_on")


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
        if bpy.data.filepath:
            where = "the Backups folder next to this project"
        else:
            where = "Unsaved projects"
        box.label(text=f"{len(found)} backups of this project: {core.size_text(core.total_size(found))}")
        sub = box.row()
        sub.active = False
        sub.label(text=f"In {where}. Fresing > Restore a backup… puts one back")
        folder = backups.target_folder(bpy.data.filepath)[0]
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
    box.label(text=f"Update address: {url}" + ("" if source == "GitHub" else f"  (from {source})"))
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


CLASSES = (FRESING_AP_prefs,)
