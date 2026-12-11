"""One list of the app's functions (task 0124; format from study 0123).

Every function the owner can see is ONE entry here. The others read it instead of keeping their own lists:

* the side panel sets of task 0062 (``family``, ``panel``, ``fold``: 0062 sorts the panels by them),
* the lessons (``panel`` / ``fold`` / ``button`` / ``prop`` + ``text``: where a lesson points; ``lesson``: the step
  that teaches it – empty until the lessons task),
* the user guide (``guide``: the anchor ``<a id="...">`` in docs/USER-GUIDE.md),
* the test tour (``tour``: the stop ids) and the PC check (``pccheck``: Full line ids),
* the website (``site/media/media.json`` names function ids per picture: ``"functions": ["joints.rotate"]`` →
  "How it's done" links to the guide, written by ``tools/build_site.py``).

A new function adds its entry here and a guide anchor; ``problems()`` (run by the precheck, ``read_repo`` gives it what
it checks against) says in plain words what is not linked. No Blender here: the precheck and the website build read it
with plain Python.
"""

from __future__ import annotations

import ast
import glob
import os
import re
from dataclasses import dataclass

# 0062's function families: the panel sets a project can show ("show only what this project needs").
FAMILIES = {
    "import": "Import & structure",
    "looks": "Looks",
    "motion": "Motion",
    "machines": "Machine motion (cylinders, mechanisms, way covers, hoses, tracks)",
    "cnc": "CNC machine",
    "milling": "Milling",
    "offshore": "Cables, drums & sea",
    "scene": "Scene & render",
    "animation": "Animation",
    "video": "Video finishing (brand kit, labels, pictures, music)",
    "queue": "Render queue",
    "web": "Web 3D model",
    "house": "Houses",
    "lifting": "Lifting plans",
    "help": "Help, updates and checks",
    "panel": "The side panel itself (workspaces, sections, Make)",
}

# 0062's workspaces: a workspace shows a function when the function's ``workspaces`` names its key – or, when that
# is empty, when its family's row here does. "all" (All functions) and "full" (Full access) show everything and are
# never written down. A workspace a later lane adds (the Lifting lane: "lifting") puts its key on its own functions
# and, where it wants whole families, here.
WORKSPACE_KEYS = ("essentials", "all", "cnc", "offshore", "product", "client", "education", "lifting", "sales", "quick",
                  "animator", "reviewer", "welding", "builder", "video", "houses", "full")
EVERYTHING = ("all", "full")
_WORK = ("cnc", "offshore", "product", "education")
FAMILY_WORKSPACES = {
    "import": _WORK + ("client", "lifting"),
    "looks": _WORK + ("lifting",),
    "motion": _WORK,
    "machines": _WORK,
    "cnc": ("cnc", "education"),
    "milling": ("cnc", "education"),
    "offshore": ("offshore", "education"),
    "scene": _WORK + ("client", "lifting"),
    "animation": _WORK + ("lifting",),
    "video": _WORK,
    "queue": _WORK + ("client", "lifting"),
    "web": ("cnc", "offshore", "product"),
    "house": (),
    "lifting": ("lifting",),                 # task 0201: only its own workspace (and All functions, Full access)
    "help": _WORK + ("client", "lifting"),
    "panel": _WORK + ("client", "lifting"),
}
# Task 0294: **Essentials** and the **task workspaces** (Sales, Quick render, Animator, Reviewer; task 0321: Welding,
# Machine builder, Video producer, Houses) are lists of
# functions, not of families: each shows exactly the functions named here (plus any function whose own
# ``workspaces=`` names the key – a function built later adds itself there). Their rows in FAMILY_WORKSPACES stay empty.
# What every one of them keeps: the side panel itself, learning, help, settings and Blender's safety (keys, backups).
_COMMON = (
    "panel.workspace", "panel.colleague_workspace", "panel.families", "panel.own_workspaces", "panel.client_view", "panel.essentials",
    "panel.task_workspaces", "panel.workspace_stars", "panel.sections", "panel.next",
    "panel.make", "panel.left", "usage.favourites", "usage.declutter", "learn.hub", "learn.question", "learn.list",
    "learn.next", "learn.window", "learn.show_me", "learn.build",
    "help.updates", "help.update_window", "help.allow_online", "help.pc_check", "help.tour", "help.demo", "help.start_here", "help.welcome", "help.whats_new",
    "help.first_setup",
    "help.show_panel", "help.blender_editors", "help.quiet_window", "help.blender_all", "help.blender_keys", "help.quiet_menus",
    "help.right_click", "settings.keys", "usage.my_usage", "help.settings", "help.windows", "settings.locations", "settings.exports",
    "settings.assets", "settings.libraries", "settings.colours", "settings.joint_arrows", "settings.part_show",
    "panel.side_look", "settings.side_look", "help.fr_mark", "usage.profiles", "help.backups", "help.tools", "help.about",
    "help.app_layout",               # task 0563: the line shows in every workspace (the update notice's place)
    "motion.lead_motions",           # task 0309: the top bar's Lead motions, one click away in every workspace
    "view.measure",                  # task 0322: the top bar's Measure (and the keys M / Alt+M), every workspace
    "view.size",                     # task 0395: the selection's size, in the Measure drop-down
    "make.parts_list",               # task 0568: Make > Parts list (CSV)…, under Make in every workspace
)
TASK_WORKSPACES = {
    # a first good picture and a simple motion
    "essentials": _COMMON + (
        "import.step", "import.settings", "import.mesh", "import.drop", "import.again", "import.update", "structure.tree",
        "looks.materials", "looks.picker", "looks.finishes", "looks.light_look", "scene.surroundings", "scene.light", "scene.camera",
        "joints.rotate", "joints.slide", "joints.hover", "joints.move", "poses.pose",
        "animation.add", "animation.joint_step", "animation.build",
        "scene.still", "scene.turntable", "scene.save",
        "scene.brochure", "panel.job_cards",                                                           # task 0517
    ),
    # a finished project -> outputs; the model's structure is not shown. Task 0321 (owner 24 Nov): Sales may MOVE the
    # joints (sliders, poses, back to CAD) to pose the machine for a client – adding or changing joints stays hidden
    "sales": _COMMON + (
        "joints.move", "joints.cad_position", "poses.pose",
        "scene.save", "looks.materials", "looks.picker", "looks.schemes", "looks.decals", "looks.light_look", "scene.surroundings",
        "scene.assets", "scene.poly_haven",                                                             # tasks 0508, 0509
        "scene.light", "scene.weather", "scene.props", "scene.camera", "scene.blur", "scene.still", "scene.shapes",
        "scene.turntable", "animation.product_video", "animation.build", "animation.finishing", "animation.brand",
        "animation.watermark", "animation.music", "queue.still", "queue.video", "queue.schemes",
        "animation.lead_motion_step", "animation.quick_look", "animation.piece", "queue.time_first",   # task 0513
        "animation.finish_in_view", "animation.email_clip",                                            # task 0514
        "scene.brochure", "looks.scheme_from_ral", "queue.each_weather",                               # task 0517
        "web.export", "web.surroundings", "web.light", "web.player", "web.view_names", "web.phone", "web.film",
    ),
    # import a STEP, sort + looks, surroundings, light, one picture or a turntable
    "quick": _COMMON + (
        "import.step", "import.settings", "import.mesh", "import.drop", "import.again", "import.up_axis", "structure.tree",
        "looks.materials", "looks.picker", "looks.find", "looks.light_look", "scene.surroundings", "scene.light", "scene.camera",
        "scene.blur", "scene.still", "scene.shapes", "scene.turntable", "queue.time_first",
        "animation.email_clip",                                                                        # task 0514
        "scene.brochure",                                                                              # task 0517
    ),
    # motion and the video
    "animator": _COMMON + (
        "import.step", "import.settings", "import.drop", "import.again", "structure.tree", "structure.visibility",
        "joints.rotate", "joints.slide", "joints.stack", "joints.hover", "joints.couplings", "joints.move", "poses.pose",
        "poses.explode", "poses.exploded_views", "machines.cylinder", "machines.mechanism", "panel.setup_window",
        "animation.add", "animation.joint_step", "animation.build", "animation.motor", "animation.camera_path",
        "animation.fade", "animation.trails", "animation.back_to_cad", "animation.xview_step", "animation.sequence",
        "animation.ready_made",
        "animation.product_video",
        "looks.light_look", "scene.surroundings", "scene.camera", "scene.blur", "scene.still",
        "scene.light", "scene.save", "scene.weather", "scene.turntable",      # task 0333 (owner 25 Nov)
        "animation.labels", "animation.finishing", "animation.cards", "animation.music", "animation.brand",
        "animation.watermark", "queue.still", "queue.video", "queue.time_test", "queue.start_later",
        "animation.lead_motion_step", "animation.quick_look", "animation.piece", "queue.time_first",   # task 0513
        "animation.finish_in_view", "animation.email_clip",                                            # task 0514
        # task 0391 (owner 29 Nov): the same tools as Video producer – weather presets and the change at the playhead,
        # the weather step, people, Save start scene, Render this view, shapes, every paint scheme
        "scene.weather_presets", "animation.weather_change", "animation.weather_step", "animation.people",
        "scene.start_scene_save", "scene.render_view", "scene.shapes", "queue.schemes",
        # task 0429 (owner 30 Nov, hunt 10 row 23): the Vessel at work step, the 3D page + Film, the weather extras
        "animation.vessel_step", "web.export", "web.film",
        "scene.night", "scene.lightning", "scene.sea_mist", "scene.hail", "scene.heat",
    ),
    # look at a finished model
    "reviewer": _COMMON + (
        "scene.save", "structure.tree", "structure.visibility", "looks.cutaway", "looks.xray", "poses.pose",
        "poses.explode", "poses.exploded_views", "animation.labels", "animation.build", "animation.clash", "scene.camera", "scene.still",
    ),
    # task 0321 (owner 24 Nov 11:44): welds on a model and pictures of them – import, the parts' looks, the welds, scene,
    # light, camera, picture. The tree is there to pick the two parts of a weld and hide what is in the way. Weld
    # symbols and the weld list (task 0320) add themselves with workspaces=("welding",); 2D drawings come later
    "welding": _COMMON + (
        "import.step", "import.settings", "import.mesh", "import.drop", "import.again", "import.update", "import.up_axis",
        "structure.tree", "looks.materials", "looks.picker", "looks.find", "looks.rules", "looks.rule_sets", "looks.finishes",
        "looks.rust", "looks.faces", "looks.welds", "looks.weld_symbols", "looks.weld_list", "looks.weld_copy",
        "looks.weld_cad", "looks.light_look", "scene.surroundings", "scene.light",
        "scene.camera", "scene.blur", "scene.still", "scene.render_view", "scene.shapes", "scene.save",
    ),
    # task 0321: making a machine move – import, structure, place, joints, cylinders, mechanisms, way covers, hoses and
    # drag chains, tracks, the Set-up window, the clash check (0294's proposal)
    "builder": _COMMON + (
        "import.step", "import.settings", "import.mesh", "import.drop", "import.again", "import.update", "import.two_copies",
        "import.from_project", "import.up_axis", "structure.tree", "structure.move", "structure.place", "structure.remove", "structure.copy", "structure.paste_across",
        "structure.cleanup", "structure.visibility", "looks.materials", "looks.picker", "looks.finishes", "looks.find",
        "joints.rotate", "joints.slide", "joints.stack", "joints.hover", "joints.cad_position", "joints.couplings",
        "joints.move", "poses.pose",
        "machines.cylinder", "machines.mechanism", "machines.waycover", "machines.waycover_two", "machines.hoses",
        "machines.chains", "flex.draw_hose", "flex.draw_chain", "flex.replace_cad", "flex.avoid", "flex.route",
        "flex.kinds", "flex.chain_types", "flex.id_band", "flex.chain_fill", "machines.tracks", "panel.setup_window",
        "animation.add", "animation.joint_step", "animation.motor", "animation.build", "animation.clash",
        "scene.camera", "scene.render_view",
        "looks.rules", "looks.rule_sets", "looks.adjust",      # task 0391 (owner 29 Nov): the groups list stays
    ),
    # task 0321: the video from a model that already moves – animation steps, camera paths, labels, picture cards, music,
    # brand kit, watermark, captions, render queue (0294's proposal)
    "video": _COMMON + (
        "scene.save", "poses.pose", "looks.light_look", "scene.surroundings", "scene.light", "scene.camera",
        "scene.blur", "scene.shapes", "scene.still",
        # task 0333 (owner 25 Nov): weather and time (+ presets, change at the playhead), turntable, Render this view,
        # the joint sliders and Save start scene
        "scene.weather", "scene.weather_presets", "animation.weather_change", "scene.start_scene_save",
        "scene.turntable", "scene.render_view", "joints.move",
        "animation.add", "animation.joint_step", "animation.build", "animation.motor", "animation.camera_path",
        "animation.fade", "animation.trails", "animation.back_to_cad", "animation.xview_step", "animation.sequence",
        "animation.ready_made",
        "animation.product_video",
        "animation.lead_motion_step", "animation.weather_step", "animation.people",
        "animation.labels", "animation.finishing", "animation.cards", "animation.music", "animation.brand",
        "animation.watermark", "queue.still", "queue.video", "queue.time_test", "queue.start_later", "queue.schemes",
        "animation.quick_look", "animation.piece", "queue.time_first",                                # task 0513
        "animation.finish_in_view", "animation.email_clip",                                            # task 0514
        # task 0429 (owner 30 Nov, hunt 10 row 23): the Vessel at work step, the 3D page + Film, the weather extras
        "animation.vessel_step", "web.export", "web.film",
        "scene.night", "scene.lightning", "scene.sea_mist", "scene.hail", "scene.heat",
    ),
    # task 0321: a house from House Planner shown in its place – surroundings, weather and time, light, camera, picture,
    # turntable, 3D page (0294's proposal)
    "houses": _COMMON + (
        "house.import", "house.toolbox", "scene.surroundings", "scene.weather", "scene.weather_presets", "scene.night",
        "scene.props", "looks.light_look", "scene.light", "scene.camera", "scene.blur", "scene.still",
        "scene.render_view", "scene.shapes", "scene.turntable", "scene.save", "queue.still",
        "web.export", "web.surroundings", "web.light", "web.player", "web.view_names", "web.phone", "web.tools",
    ),
}
# task 0333: functions that the Client view never shows although their family does (the model's structure stays)
# task 0449 (B2 row 3): no Learning hub, test tour or demo either – each opens another project; the customer stays in
# the customer's project
NO_CLIENT = ("import.", "learn.", "help.tour", "help.demo", "help.start_here", "help.windows")
# Families the side panel always shows (no tick): without them there is nothing to work on.
ALWAYS = ("import", "looks", "scene", "help", "panel")

# Places outside the side panel (a function reached from a menu).
MENUS = {
    "TOPBAR_MT_help": "Help menu",
    "TOPBAR_MT_fresing": "Fresing menu (top bar)",
    "TOPBAR_MT_fresing_mark": "Fr mark (top bar, far left)",
    "TOPBAR_MT_file": "File menu",                  # task 0291: Save / Save As
    "TOPBAR_MT_file_import": "File > Import",
    "VIEW3D_HT_header": "3D view header",
    "TOPBAR_PT_fresing_lead": "Lead motions (top bar)",
    "TOPBAR_PT_fresing_measure": "Measure (top bar)",
}

# Guide sections that are only reading (no function of their own): no entry needs to name them.
READING = {
    "layout", "start", "install", "navigate", "first-render", "scene", "tips", "inventor-export", "faster-renders",
    "troubleshooting", "self-test", "updates-not-arriving", "renders-folder", "panel-gone", "import-problems",
    "render-problems", "lifting-equipment", "lifting", "usage", "remove",
    "cutaway",            # task 0220: the old anchor of the Slice section (old links still land)
    "web3d-colours",      # task 0369: why the page's colours are the renders' (reading, no function of its own)
    "learn-basics", "learn-workspaces", "learn-samples",   # task 0304: the Learn window's chapters (each lesson's
                          # functions have their own sections)
    "chain-cad-links",    # task 0376: what the panel says of a chain of CAD links (reading, part of flex.chain_types)
    "cable-cad-rope",     # task 0376: a CAD rope's measured Ø and the bend warning (reading, part of paths.cable_kinds)
    "make-a-library",     # task 0506: how a company makes a library by address (reading, part of settings.libraries)
    "setup-assets",       # task 0507: the set-up file's "assets" block (reading, part of settings.locations)
    "sea-horizon",        # task 0405: the sea follows the camera, the curved horizon (reading: nothing to set)
}


@dataclass(frozen=True)
class Function:
    id: str                  # "joints.rotate": area.name, never changes (the website and lessons keep it)
    title: str               # what the owner calls it
    family: str              # one key of FAMILIES
    panel: str               # the side panel's class name (FRESING_PT_…), or a menu of MENUS
    fold: str = ""           # the fold (ui.fold idname) inside that panel, "" = the panel body
    button: str = ""         # the operator a lesson points at ...
    text: str = ""           # ... and its button text when that operator is drawn more than once
    prop: str = ""           # or the setting (property name as the panel draws it)
    guide: str = ""          # docs/USER-GUIDE.md anchor
    tour: tuple = ()         # test-tour stop ids that show it
    pccheck: tuple = ()      # PC-check (Full) line ids that test it
    lesson: str = ""         # "crane:2" = lesson crane, its step 2 (the lessons task fills these in)
    since: str = ""          # the version it came in (task 0199: What's new lists it; the precheck wants it)
    changed: str = ""        # the version that last improved it in a way the owner sees ("improved" in What's new)
    workspaces: tuple = ()   # the workspaces that show it; () = its family's row of FAMILY_WORKSPACES
    # task 0181: what one use replaces by hand, for "time saved" (always shown as an estimate, with this basis):
    # ("use" | "part", seconds per use or per part, "what you would do by hand")
    manual_estimate: tuple = ()
    # task 0236: a function a user meets first – What's new lists these before the newest ones
    headline: bool = False
    # task 0236: a short label (at most SHORT_MAX characters) for the favourites bar, where room is tight
    short: str = ""

    def shown_in(self, key: str) -> bool:
        """Does the built-in workspace ``key`` show this function?"""
        if key in EVERYTHING:
            return True
        if key in TASK_WORKSPACES:                  # task 0294: a list of functions, not of families
            return self.id in TASK_WORKSPACES[key] or key in self.workspaces
        if key == "client" and not self.workspaces and self.id.startswith(NO_CLIENT):
            return False                                # task 0333: the Client view imports nothing
        return key in (self.workspaces or FAMILY_WORKSPACES.get(self.family, ()))


SHORT_MAX = 16
FUNCTIONS: dict[str, Function] = {}


def fn(**kw) -> Function:
    f = Function(**kw)
    if f.id in FUNCTIONS:
        DUPLICATES.append(f.id)
    FUNCTIONS[f.id] = f
    return f


DUPLICATES: list = []

# ----- the side panel itself (task 0062) -----
fn(id="panel.workspace", headline=True, title="Workspaces: show only the functions a kind of work needs", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="workspaces", tour=("workspace",), pccheck=("panel.workspaces",),
   lesson="basics_app:4", since="0.2.152", changed="0.2.226")
fn(id="panel.colleague_workspace", title="A colleague's project opens in your own workspace, and says so once",
   family="panel", panel="FRESING_PT_workspace", button="fresing.workspace_theirs", guide="colleague-project",
   pccheck=("workspace.round3",), since="0.2.259", changed="0.2.292")
fn(id="panel.families", title="Functions in this project: families on and off", family="panel",
   panel="FRESING_PT_workspace", button="fresing.family_toggle", guide="families", tour=("workspace",), pccheck=("panel.workspaces",),
   since="0.2.152", changed="0.2.258")
fn(id="panel.own_workspaces", title="Your own workspaces, shared as files", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_save", guide="own-workspaces", pccheck=("panel.workspaces",),
   since="0.2.152", changed="0.2.197")
fn(id="panel.client_view", headline=True, title="Client view: the project locked against changes", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="client-view", tour=("workspace",), pccheck=("panel.workspaces",),
   since="0.2.152", changed="0.2.323")   # task 0449: Unlock…, File menu, no hub
fn(id="panel.client_unlock", title="Unlock…: the one way out of the Client view, after \"Leave the customer view?\"",
   family="panel", panel="TOPBAR_MT_fresing", button="fresing.client_unlock", guide="client-unlock",
   pccheck=("panel.client_unlock",), workspaces=("client",), since="0.2.323", changed="0.2.439")   # task 0449 (owner's pick P1)
# task 0294: Essentials as the start, the task workspaces, favourites on top of the drop-down
fn(id="panel.essentials", headline=True, title="Essentials: where a new user starts – a first picture and a simple motion",
   family="panel", panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="essentials", tour=("workspace",),
   pccheck=("workspace.essentials",), lesson="ws_essentials:1", since="0.2.226")
fn(id="panel.task_workspaces", title="Workspaces for one job: Sales, Quick render, Animator, Reviewer", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="task-workspaces", tour=("workspace",),
   pccheck=("workspace.essentials",), lesson="ws_sales:1", since="0.2.226")
fn(id="panel.more_workspaces", title="Workspaces for one job, round 3: Welding, Machine builder, Video producer, Houses",
   family="panel", panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="more-workspaces",
   tour=("workspace_welding",), pccheck=("workspace.round3",), lesson="ws_welding:1", since="0.2.242")
fn(id="panel.workspace_stars", title="Favourite workspaces: a star puts them on top of the list", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_star", guide="workspace-stars",
   pccheck=("workspace.essentials",), since="0.2.226")
fn(id="panel.sections", headline=True, title="Sections start folded; section tabs; Ctrl+click", family="panel",
   panel="FRESING_PT_tabs", button="fresing.panel_tab", guide="sections", tour=("workspace",), lesson="basics_app:3", since="0.2.152", changed="0.2.197")
fn(id="panel.next", title="What's next card", family="panel", panel="FRESING_PT_next", button="fresing.next_hide",
   guide="whats-next", since="0.2.152", changed="0.2.318")
fn(id="panel.make", title="Make: every picture, video and 3D page, each in a window of its own", family="panel",
   panel="FRESING_PT_make", button="fresing.make_window", guide="make", tour=("make",), pccheck=("panel.two",),
   lesson="basics_app:5", since="0.2.152", changed="0.2.223")
fn(id="scene.render_view", short="Render this view", title="Render this view: what the 3D view shows, no camera needed",
   family="scene", panel="FRESING_PT_make", button="fresing.render_view", guide="render-this-view",
   tour=("render_view",), pccheck=("scene.render_view", "scene.render_view_window"), lesson="basics_render:2", since="0.2.223",
   changed="0.2.340")                                  # task 0444: Esc / ✕ stop it; task 0467: its settings window
fn(id="make.parts_list", short="Parts list", title="Parts list (CSV): every different part with its count, group, "
   "material and mass, for Excel", family="panel", panel="FRESING_PT_make", button="fresing.parts_list",
   guide="parts-list", tour=("parts_list",), pccheck=("make.parts_list",), since="0.2.430",
   manual_estimate=("part", 2.0, "typing a part's name, count and material into a spreadsheet"))
fn(id="panel.setup_window", title="Set-up window: a CNC mill or a mechanism one step at a time", family="panel",
   panel="FRESING_PT_setup", button="fresing.setup_window", guide="setup-window", tour=("setup",),
   since="0.2.152", workspaces=("cnc", "offshore", "product", "education"), changed="0.2.368")   # 0519: Done closes
fn(id="usage.favourites", title="Favourites bar: your most used buttons on top", family="panel",
   panel="FRESING_PT_favourites", button="fresing.usage_go", guide="favourites", tour=("usage",),
   pccheck=("app.usage",), since="0.2.158", changed="0.2.204")      # task 0278: folds, kept over a restart
fn(id="usage.declutter", title="Offer to hide what you never use", family="panel", panel="FRESING_PT_favourites",
   button="fresing.usage_declutter", guide="declutter", tour=("usage",), pccheck=("app.usage",), since="0.2.158",
   changed="0.2.368")                                  # task 0519: after 3 starts, not 10
fn(id="usage.tidy", short="Hide unused…", title="Hide what I don't use…: the panels you did not use lately, hidden at any time",
   family="panel", panel="FRESING_PT_workspace", button="fresing.usage_tidy", guide="tidy-up", tour=("usage",),
   pccheck=("app.first_start_view",), since="0.2.368")             # task 0519 (user tests P3)

# task 0481a: the side panel's look
fn(id="panel.side_look", short="Side panel look", title="The side panel's look: steps as lighter bars with a green edge, "
   "their functions as darker rows with a green ›, an open function framed with a green line down its left, folds with "
   "a green arrow and a dashed line to their end; one function of a step open at a time", family="panel",
   panel="FRESING_PT_tabs", button="fresing.panel_toggle", guide="side-look", tour=("side_look",), pccheck=("panel.side_look",), since="0.2.440")
fn(id="settings.side_look", short="Side panel ticks", title="Side panel settings: One function open at a time (opening "
   "a function folds the one open before) and Lines and shaded rows (off: plain boxes, for a slow PC)", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.settings", guide="side-look", tour=("side_look",),
   pccheck=("panel.side_look",), since="0.2.440")

# task 0260: two panels – the left panel, the Learning hub's switch
fn(id="panel.left", headline=True, title="The left panel: Live preview, Build & play, Workspace, Learning hub, Favourites, "
   "What's next – the steps alone on the right", family="panel", panel="FRESING_PT_left_quick", button="fresing.left_fold",
   guide="left-panel", pccheck=("panel.two", "panel.folds"), lesson="basics_app:2", since="0.2.197", changed="0.2.204")
fn(id="learn.hub", short="Learning hub", title="Learning hub: View, Show me or Build it yourself in one click", family="help",
   panel="FRESING_PT_hub", button="fresing.hub_mode", guide="learning-hub", pccheck=("panel.two",), lesson="ws_education:2", since="0.2.197")

# task 0208: learn as you go
fn(id="learn.question", title="Learn what you never use: show it in the guide or the Learning hub, or list it for later",
   family="panel", panel="FRESING_PT_favourites", button="fresing.learn_show", guide="learn-as-you-go",
   tour=("learn",), pccheck=("app.learning",), since="0.2.160", changed="0.2.232")
fn(id="learn.list", title="My learning list: guide, Learning hub and done, ticked by itself after use on 3 days",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.learn_window", guide="learning-list", tour=("learn",),
   pccheck=("app.learning",), since="0.2.160", changed="0.2.197")
fn(id="learn.next", title="Next to learn: one quiet suggestion a session on the What's next card", family="panel",
   panel="FRESING_PT_next", button="fresing.learn_next", guide="next-to-learn", tour=("learn",),
   pccheck=("app.learning",), since="0.2.160", changed="0.2.197")

# ----- learning: lessons on the sample projects (task 0230) -----
fn(id="learn.window", short="Learn", headline=True, title="Learn: sample projects to View, Show me or Build it yourself", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.learn_lessons", guide="learn", tour=("lessons",),
   pccheck=("app.lessons",), since="0.2.189", changed="0.2.197")
fn(id="learn.fresing_projects", short="Fresing projects", title="Fresing projects: learning projects of the Fresing assets pack, opened as a copy",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.learn_project", text="Open a copy", guide="learn-fresing-projects",
   pccheck=("assets.small",), since="0.2.293")
fn(id="learn.show_me", short="Show me", title="Show me: the app does each step of a lesson", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.learn_start", text="Show me", guide="learn-show-me", tour=("lessons",), pccheck=("app.lessons",),
   since="0.2.189", changed="0.2.317")
fn(id="learn.build", short="Build it", title="Build it yourself: a lesson that waits until you did each step", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.learn_start", text="Build it yourself", guide="learn-build",
   tour=("lessons",), pccheck=("app.lessons",), since="0.2.189", changed="0.2.317")

# task 0537c: one search inside the app (the guide's own rules, task 0537a)
fn(id="help.search", short="Search", headline=True, title="Search the app: functions, the user guide and the lessons "
   "in one window – Go there, Show me, Guide; Fresing > Search… or the Learning hub's field", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.search", guide="app-search", tour=("search",), pccheck=("app.search",),
   since="0.2.428")

# ----- 1 Import, 2 Structure -----
fn(id="import.step", short="Import STEP", title="Import a STEP file", family="import", panel="FRESING_PT_import",
   button="fresing.import_step", guide="import",
   pccheck=("import.crane", "import.machine", "import.materials", "import.shapes", "project.reopen"), lesson="crane:1", since="0.1.0",
   changed="0.2.305")                               # task 0340: the import settings window after the file is picked
fn(id="import.mesh", short="Import mesh", title="Import a mesh model (glTF, OBJ, FBX)", family="import", panel="FRESING_PT_import",
   button="fresing.import_mesh", text="Import mesh model…", guide="mesh-models", tour=("mesh_import",),
   pccheck=("import.mesh", "import.mesh_fbx"), since="0.2.99")
fn(id="import.update", short="Update revision", title="Model update to a new revision", family="import", panel="FRESING_PT_import",
   button="fresing.import_step", text="Update to new revision…", guide="update-model", tour=("update",),
   pccheck=("model.update", "model.update_keeps", "model.update_safe"), since="0.2.0", changed="0.2.341",
   manual_estimate=("use", 1800, "import the new revision and set up joints, looks and the animation again"))
fn(id="import.two_copies", short="STEP twice", title="The same STEP twice", family="import", panel="FRESING_PT_import",
   button="fresing.import_step", guide="import", tour=("copies",), pccheck=("model.two_copies",), since="0.2.44",
   changed="0.2.382")
fn(id="import.drop", short="Drop a file", title="Drop a STEP or mesh file on the view", family="import",
   panel="FRESING_PT_import", button="fresing.import_step", text="Import STEP…", guide="drop-a-file",
   pccheck=("import.drop",), since="0.2.218", changed="0.2.305")
fn(id="import.model_name", short="Model name", title="A model is named after its file: \"from crane_revB.step · "
   "updated 4 Dec\" on its line, Rename… beside it", family="import", panel="FRESING_PT_import",
   button="fresing.model_rename", guide="model-name", tour=("model_name",), pccheck=("files.model_name",), since="0.2.373")
fn(id="import.from_project", short="From project", title="Add model from project: a model or subassembly of another "
   "project with its joints, cylinders, mechanisms, way covers, hoses, cables, drums, labels and looks", family="import",
   panel="FRESING_PT_import", button="fresing.add_from_project", text="Add model from project…", guide="from-project",
   tour=("from_project",), pccheck=("place.from_project",), since="0.2.382")
fn(id="import.again", short="Import again", title="Imported models: import again from the cache", family="import",
   panel="FRESING_PT_import", fold="fr_import_cached", button="fresing.import_step", text="Import again", guide="imported-models",
   tour=("import_again",), pccheck=("import.again",), since="0.2.218", changed="0.2.305")
fn(id="import.settings", short="Import settings", title="Import settings: paint or material for each colour, welds, "
   "detail and up axis before a STEP file is read", family="import", panel="FRESING_PT_import",
   button="fresing.import_settings", guide="import-settings", tour=("painted",), pccheck=("import.settings",),
   since="0.2.305")
fn(id="import.leave_out", short="Import options", title="Import options: leave out small parts, bolts or "
   "sub-assemblies, simple bolts, on the floor, use these next time without asking; for very large models one object "
   "per sub-assembly and parts hidden inside left out", family="import",
   panel="FRESING_PT_import", button="fresing.import_settings", guide="import-options", tour=("leave_out",),
   pccheck=("import.leave_out", "import.speed"), since="0.2.316", changed="0.2.333")   # tasks 0342, 0341
fn(id="import.up_axis", short="Up axis", title="Change a model's up axis after the import", family="import",
   panel="FRESING_PT_import", button="fresing.model_up_axis", guide="up-axis-after-import",
   tour=("import_again",), pccheck=("import.up_axis",), since="0.2.218",
   workspaces=_WORK + ("lifting",))                 # the Client view never changes a model
fn(id="structure.tree", short="Hide parts", title="Structure: find, select, hide and lock parts", family="import",
   panel="FRESING_PT_structure", button="fresing.hide_selected", text="Hide", guide="structure", lesson="basics_select:3", since="0.1.0",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0553a: a click takes the part under the pointer (the app's ray, never Blender's pick box or its click cycling);
# the same part again = one level deeper, then back
fn(id="structure.click_pick", short="Click picks", title="A click in the view: the part right under the pointer, or its "
   "sub-assembly; click it again to go one level deeper", family="import", panel="FRESING_PT_structure",
   prop="pick_mode", guide="click-pick", tour=("click_pick",), pccheck=("app.click_pick",), since="0.2.423",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0307: G / R move and turn; what cannot move says why at once (locked in place, a built animation)
# task 0338: G / R on a locked part – the Unlock popup by the mouse, then Lock it again in the view's top left
fn(id="structure.move", short="Move / turn", title="Move and turn a model, subassembly or part with G / R; a locked one "
   "opens a small Unlock popup by the mouse (then Lock it again); a line in the status bar when it cannot move",
   family="import", panel="FRESING_PT_structure", button="fresing.toggle_lock", guide="moving-parts",
   pccheck=("structure.move", "structure.unlock_popup"), lesson="basics_place:2", since="0.2.216", changed="0.2.250", workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0292: Place (numbers, steps, snap, mouse, arrows and rings, floor, back), Remove…, a lock in every tree row
fn(id="structure.place", short="Place", title="Place a model, subassembly or part: X / Y / Z and turns, steps, snap, "
   "Move by a distance along X / Y / Z or an edge, move and turn with the mouse, arrows and rings, Put on the floor, "
   "Back to the CAD place", family="import",
   panel="FRESING_PT_place", button="fresing.place_floor", guide="place", tour=("place", "basics_place"), pccheck=("place.move",),
   lesson="basics_place:3", since="0.2.219", changed="0.2.382", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.remove", short="Remove", title="Remove a model, subassembly or parts with what lives on them (a window "
   "lists what goes; Delete / X open it)", family="import", panel="FRESING_PT_place", button="fresing.remove",
   guide="remove-model", tour=("remove",), pccheck=("place.remove",), since="0.2.219",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.copy", short="Copy", title="Copy and paste a model, subassembly or parts with its joints, cylinders, "
   "mechanisms, way covers, hoses, cables, drums and labels (Ctrl+C / Ctrl+V, right-click > Copy / Paste here)",
   family="import",
   panel="FRESING_PT_place", button="fresing.paste", guide="copy-paste", tour=("copy",),
   pccheck=("place.copy", "place.copy_cable"),
   since="0.2.227", changed="0.2.271", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.paste_across", short="Paste elsewhere", title="Copy in one project, Paste (Ctrl+V) in "
   "another – or in a second app window: the model comes with its joints, cables, drums and looks, at its own "
   "coordinates", family="import",
   panel="FRESING_PT_place", button="fresing.paste", guide="paste-across", tour=("paste_across",),
   pccheck=("place.paste_across",), since="0.2.391", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.cleanup", title="Clean-up: small parts, remove for good", family="import",
   panel="FRESING_PT_cleanup", button="fresing.select_small", guide="cleanup", since="0.2.0",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.visibility", title="Visibility sets", family="import", panel="FRESING_PT_visibility",
   button="fresing.vis_save", guide="visibility", pccheck=("states.poses",), since="0.2.12",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))

# ----- 3 Looks -----
fn(id="looks.materials", short="Materials", title="Material groups and their materials", family="looks", panel="FRESING_PT_looks",
   button="fresing.materials", guide="looks", tour=("materials",), pccheck=("looks.materials", "looks.plain_steel"),
   lesson="mill:6", since="0.2.8", changed="0.2.357", manual_estimate=("part", 5, "pick the part and give it its material"))
fn(id="looks.own_material", short="Own material", title="Your own Blender material stays on its part", family="looks",
   panel="FRESING_PT_looks", button="fresing.let_group_set", guide="own-material", tour=("own_material",),
   pccheck=("looks.own_material",), since="0.2.390")
fn(id="looks.marine", title="Marine looks: growth, streaks, concrete", family="looks", panel="FRESING_PT_looks",
   button="fresing.materials", guide="looks", tour=("marine",), pccheck=("looks.marine",), since="0.2.94",
   changed="0.2.237")
fn(id="looks.finishes", title="Finishes: knurls, spun, plates, blasted, grains, perlage", family="looks",
   panel="FRESING_PT_looks", button="fresing.materials", guide="finishes", tour=("finishes",),
   pccheck=("looks.finishes",), since="0.2.229", changed="0.2.302")
# task 0318: carbon fibre that follows every CAD face, the group's Rust slider, better existing looks
fn(id="looks.carbon", title="Carbon fibre that follows curved parts and folds (no seam)", family="looks",
   panel="FRESING_PT_looks", prop="material", guide="carbon", tour=("finishes",), pccheck=("looks.rust",),
   since="0.2.237")
fn(id="looks.rust", title="Rust: a slider per group, only where steel rusts", family="looks",
   panel="FRESING_PT_looks", prop="rust", guide="rust", tour=("finishes",), pccheck=("looks.rust",),
   since="0.2.237")
# task 0273: the material picker (a window of pictures), this project's materials, own / department / company materials
fn(id="looks.picker", short="Material picker",
   title="Material picker: pictures, filters, this project's list, your own and your company's materials",
   family="looks", panel="FRESING_PT_looks", button="fresing.materials", guide="material-picker",
   tour=("material_picker",), pccheck=("looks.picker", "assets.looks"), lesson="ws_essentials:2", since="0.2.241",
   changed="0.2.425")                                   # task 0508: the window became the Assets window (a tab)
fn(id="looks.own_materials", title="Your own materials: Save as my material, From a Blender material", family="looks",
   panel="FRESING_PT_looks", button="fresing.mat_save", guide="own-materials", pccheck=("looks.picker",),
   since="0.2.241")
# task 0314: adjust a look – plain sliders per material, live; Reset; the shader editor; "slower" looks marked
fn(id="looks.adjust", short="Adjust a look",
   title="Adjust a look: Shine, Metal ↔ paint, Dirt, Relief, Clear coat – live, Reset, Open in the shader editor",
   family="looks", panel="FRESING_PT_looks", button="fresing.look_reset", guide="adjust-a-look",
   tour=("look_adjust",), pccheck=("looks.adjust",), since="0.2.245")
fn(id="looks.rule_sets", title="Rule sets", family="looks", panel="FRESING_PT_looks",
   button="fresing.rule_set_switch", guide="rule-sets", pccheck=("rules.switch",), since="0.2.13", changed="0.2.319")
fn(id="looks.faces", title="Paint faces", family="looks", panel="FRESING_PT_faces", button="fresing.paint_faces",
   guide="faces", tour=("faces",), pccheck=("faces.painted", "faces.undo"), since="0.2.9")
fn(id="looks.decals", title="Logos & stickers", family="looks", panel="FRESING_PT_decals",
   button="fresing.decal_add", guide="decals", tour=("decals",), pccheck=("decals.add",), since="0.2.21")
fn(id="looks.welds", title="Welds", family="looks", panel="FRESING_PT_welds", button="fresing.weld_add",
   guide="welds", tour=("welds",), pccheck=("looks.welds",), lesson="ws_welding:2", since="0.2.231", changed="0.2.237")
fn(id="looks.weld_copy", short="Weld copies", title="Copies take their welds along", family="import", panel="FRESING_PT_place",
   button="fresing.paste", guide="weld-copies", pccheck=("looks.weld_symbols",), since="0.2.240",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="looks.weld_symbols", short="Weld symbols", title="Weld symbols (ISO 2553): one switch, off by default", family="looks",
   panel="FRESING_PT_welds", prop="symbols", guide="weld-symbols", tour=("welds",), pccheck=("looks.weld_symbols",),
   since="0.2.240", changed="0.2.338")
fn(id="looks.weld_list", short="Weld list", title="Weld list and CSV", family="looks", panel="FRESING_PT_welds", button="fresing.weld_list",
   guide="weld-list", tour=("welds",), pccheck=("looks.weld_symbols",), since="0.2.240", changed="0.2.373")
fn(id="looks.weld_cad", short="Welds from CAD", title="Welds from the CAD file: solid beads in a STEP become welds",
   family="looks", panel="FRESING_PT_welds", button="fresing.weld_cad_find", guide="welds-from-cad", tour=("welds_cad",),
   pccheck=("looks.weld_cad", "looks.weld_gap"), since="0.2.251", changed="0.2.268")
fn(id="looks.xray", title="X-ray look", family="looks", panel="FRESING_PT_xray", button="fresing.xray_selected",
   guide="xray", tour=("fade",), pccheck=("motion.fade",), since="0.2.59")
fn(id="looks.cutaway", title="Slice", family="looks", panel="FRESING_PT_cutaway", button="fresing.cut_add",
   guide="slice", tour=("cutaway",), pccheck=("looks.cutaway",), lesson="ws_product:2", since="0.2.64", changed="0.2.170")
fn(id="looks.find", short="Find & sort", title="Find & sort parts", family="looks", panel="FRESING_PT_find", button="fresing.find_word",
   guide="find", since="0.2.8")
fn(id="looks.rules", title="Sorting rules", family="looks", panel="FRESING_PT_rules", button="fresing.rule_add",
   guide="rules", since="0.2.8", changed="0.2.357")
fn(id="looks.schemes", short="Paint schemes", title="Paint schemes & templates", family="looks", panel="FRESING_PT_schemes",
   button="fresing.scheme_save", guide="schemes", lesson="ws_sales:2", since="0.2.13")

# ----- 4 Motion: joints, poses -----
fn(id="joints.rotate", title="Rotate joint", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_pick_axis", text="Add rotate joint", guide="motion", tour=("joint",),
   pccheck=("joints.rotate",), lesson="crane:3", since="0.2.0", changed="0.2.224")
fn(id="joints.slide", title="Slide joint", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_pick_axis", text="Add slide joint", guide="motion", lesson="mill:3", since="0.2.0",
   changed="0.2.224")
fn(id="joints.stack", title="Joint on a joint (stacked)", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_pick_axis", text="Add slide joint", guide="motion", tour=("stack",),
   pccheck=("joints.stack", "joints.show"), lesson="crane:4", since="0.2.10", changed="0.2.224")
fn(id="joints.hover", title="Hover highlight when picking an axis", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_pick_axis", text="Add rotate joint", guide="motion", pccheck=("motion.hover",),
   since="0.2.63", changed="0.2.339")
fn(id="joints.cad_position", short="Back to CAD", title="Everything back to CAD position", family="motion", panel="FRESING_PT_motion",
   button="fresing.pose_reset", guide="motion", since="0.2.5")
fn(id="joints.couplings", short="Couplings", title="Couplings and motors", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_follow", guide="couplings", tour=("cables",), pccheck=("couplings.motor",), since="0.2.18",
   changed="0.2.224")
fn(id="joints.move", title="Move a joint: its slider, CAD (0) / Min / Max – also where adding joints is hidden (Sales)",
   family="motion", panel="FRESING_PT_joints", button="fresing.joint_value", text="CAD (0)", guide="move-joints",
   pccheck=("workspace.round3",), since="0.2.242")
fn(id="joints.hand_keys", short="Key (I)", title="Your own keys with I – kept by Build", family="motion",
   panel="FRESING_PT_joints", button="fresing.joint_key", guide="hand-keys", tour=("hand_key",),
   pccheck=("animation.hand_keys",), since="0.2.385")     # task 0527 (user tests M1)
fn(id="joints.show_keys", short="Show its keys", title="Show a joint's keys in the Graph Editor", family="motion",
   panel="FRESING_PT_joints", button="fresing.joint_keys", guide="hand-keys", tour=("hand_key",),
   pccheck=("animation.hand_keys",), since="0.2.385")     # task 0527 (user tests M4)
fn(id="poses.pose", title="Poses", family="motion", panel="FRESING_PT_poses", button="fresing.pose_save",
   guide="poses", tour=("update",), pccheck=("states.poses",), since="0.2.12")
fn(id="poses.explode", short="View from a pose",
   title="Exploded view from a pose: Make an exploded view from this pose", family="motion",
   panel="FRESING_PT_poses", button="fresing.xv_from_pose", guide="exploded-views", tour=("explode",),
   pccheck=("states.poses",), since="0.2.18", changed="0.2.380",   # task 0480c (O1): the Poses box opens the window
   workspaces=("offshore", "product", "education"),
   manual_estimate=("part", 20, "move each part out along its own direction and key it"))
fn(id="poses.exploded_views", headline=True, title="Exploded views: Explode in one click, then click a part and move it",
   family="motion", panel="TOPBAR_MT_fresing", button="fresing.xv_window", guide="exploded-views",
   tour=("exploded_views", "exploded_stack"), pccheck=("motion.exploded_views",), lesson="crane:10", since="0.2.380",
   changed="0.2.459",
   workspaces=("offshore", "product", "education"), short="Exploded views",
   manual_estimate=("part", 20, "move each part out along its own direction"))   # task 0480c
fn(id="poses.realistic", title="Realistic take-apart: each piece its own way out, in an order that works",
   family="motion", panel="TOPBAR_MT_fresing", button="fresing.xv_window", guide="realistic-take-apart",
   tour=("exploded_realistic", "realistic_mill"), pccheck=("motion.realistic",), lesson="mill:14", since="0.2.402",
   workspaces=("offshore", "product", "education"), short="Take apart",
   manual_estimate=("part", 60, "find each part's way out and the order, then key each one"))   # task 0480i
fn(id="poses.unscrew", short="Unscrew", title="Screws and nuts unscrew along their thread as an exploded view plays",
   family="motion", panel="TOPBAR_MT_fresing", button="fresing.xv_window", guide="unscrew-fasteners",
   tour=("bolts_unscrew",), pccheck=("motion.realistic",), since="0.2.449",
   workspaces=("offshore", "product", "education"))   # task 0480j

# ----- 4 Motion: machine parts -----
fn(id="machines.cylinder", title="Cylinders", family="machines", panel="FRESING_PT_cylinders",
   button="fresing.cylinder_add", guide="cylinders", tour=("cylinder",), pccheck=("joints.cylinder",),
   lesson="ws_builder:2", since="0.2.25",
   manual_estimate=("use", 600, "barrel and rod pivots, constraints and limits"), changed="0.2.352")
fn(id="machines.mechanism", title="Mechanisms: scissor lift, crank", family="machines",
   panel="FRESING_PT_mechanisms", button="fresing.mechanism_add", guide="mechanisms", tour=("mechanism",),
   pccheck=("joints.mechanism",), since="0.2.26")
fn(id="machines.waycover", title="Way covers", family="machines", panel="FRESING_PT_waycover",
   button="fresing.waycover_make", guide="way-covers", tour=("waycover",), pccheck=("machining.waycover",),
   since="0.2.28", changed="0.2.338", workspaces=("cnc", "education"),
   manual_estimate=("use", 900, "one slide per section with its share of the travel"))
fn(id="machines.waycover_two", short="Two way covers", title="Two way covers on one axis", family="machines", panel="FRESING_PT_waycover",
   button="fresing.waycover_cover_add", guide="way-covers", tour=("waycover2",),
   pccheck=("machining.waycover_two",), since="0.2.61", workspaces=("cnc", "education"))
fn(id="machines.hoses", short="Hoses & cables", title="Hoses and cables that follow the motion", family="machines", panel="FRESING_PT_flex",
   button="fresing.flex_add_hose", guide="hoses", tour=("hoses",), pccheck=("motion.flex",), since="0.2.78",
   manual_estimate=("use", 1200, "reshape the hose as a curve at the key frames of the motion"))
fn(id="machines.chains", title="Drag chains", family="machines", panel="FRESING_PT_flex",
   button="fresing.flex_add_chain", guide="hoses", tour=("chains",), pccheck=("motion.flex",), since="0.2.78")
fn(id="flex.draw_hose", title="Draw a hose or cable by clicking: fittings and clips", family="machines",
   panel="FRESING_PT_flex", button="fresing.flex_draw", text="Draw hose", guide="draw-hose", tour=("drawn_hose",),
   pccheck=("motion.drawn",), since="0.2.180",
   manual_estimate=("use", 1500, "model the hose as a curve between the fittings and reshape it at the key frames"))
fn(id="flex.draw_chain", title="Draw a drag chain between two brackets", family="machines", panel="FRESING_PT_flex",
   button="fresing.flex_draw", text="Draw drag chain", guide="draw-chain", tour=("drawn_chain",),
   pccheck=("motion.drawn",), since="0.2.180")
fn(id="flex.replace_cad", title="A drawn hose, chain or cable replaces the simplified CAD part", family="machines",
   panel="FRESING_PT_flex", button="fresing.drawn_replace", guide="replace-cad", tour=("drawn_replace",),
   pccheck=("motion.drawn",), since="0.2.180")
fn(id="flex.avoid", title="Hoses and cables avoid other parts: they lie on them instead of going through",
   family="machines", panel="FRESING_PT_flex", prop="avoid", text="Avoid other parts", guide="flex-avoid",
   tour=("flex_avoid",), pccheck=("motion.flex_avoid",), since="0.2.225",
   manual_estimate=("use", 1800, "reshape the hose by hand at every key frame where it would go through a part"))
fn(id="flex.route", title="Shape a hose's route: drag via points between its ends", family="machines",
   panel="FRESING_PT_flex", button="fresing.flex_route", text="Shape the route", guide="flex-route",
   tour=("flex_route",), pccheck=("motion.flex_avoid",), since="0.2.225")
fn(id="flex.kinds", title="Hose and cable kinds, colours and standard sizes", family="machines",
   panel="FRESING_PT_flex", prop="hose_kind", text="Kind", guide="flex-kinds", tour=("flex_kinds",),
   pccheck=("motion.flex_kinds",), since="0.2.182")
fn(id="flex.chain_types", title="Drag chain types: open, closed, half-open, steel", family="machines",
   panel="FRESING_PT_flex", prop="chain_kind", text="Type", guide="chain-types", tour=("chain_types",),
   pccheck=("motion.flex_kinds",), since="0.2.182", changed="0.2.288")
fn(id="flex.id_band", title="A hydraulic hose's ID band near each end", family="machines", panel="FRESING_PT_flex",
   prop="id_band", text="ID band", guide="flex-id-band", tour=("flex_kinds",), pccheck=("motion.flex_kinds",),
   since="0.2.288")
fn(id="flex.chain_fill", title="Cables drawn inside an open drag chain", family="machines", panel="FRESING_PT_flex",
   prop="fill_cables", text="Cables inside", guide="chain-fill", tour=("chain_types",),
   pccheck=("motion.flex_kinds",), since="0.2.288")
fn(id="machines.tracks", title="Tracks and belts", family="machines", panel="FRESING_PT_tracks",
   button="fresing.track_add", guide="tracks", tour=("tracks",), pccheck=("motion.tracks",), since="0.2.87",
   changed="0.2.338")
fn(id="machines.track_drive", title="A track that follows a joint (a motor, a cable)", family="machines",
   panel="FRESING_PT_tracks", prop="drive", text="Follows", guide="track-drive", tour=("track_drive",),
   pccheck=("motion.track_drive",), since="0.2.374")

# ----- 4 Motion: cables, drums; the sea -----
fn(id="offshore.cables", title="Cables and paths", family="offshore", panel="FRESING_PT_cables",
   button="fresing.cable_add", guide="cables", tour=("cables",), pccheck=("motion.paths",), since="0.2.80",
   changed="0.2.321",
   manual_estimate=("use", 1800, "draw the cable's path round every sheave and keep it tight through the motion"))
fn(id="paths.draw_cable", short="Draw a cable", title="Draw a cable route by clicking: drum, sheaves, end", family="offshore",
   panel="FRESING_PT_cables", button="fresing.cable_draw", guide="draw-cable", tour=("drawn_cable",),
   pccheck=("motion.drawn",), since="0.2.180",
   manual_estimate=("use", 1800, "draw the cable's path round every sheave and keep it tight through the motion"))
fn(id="paths.lay_line", short="Lay line", title="A lay line with one cable: carousel, loading arm, tensioners, chute, sea",
   family="offshore", panel="FRESING_PT_cables", button="fresing.cable_draw", guide="lay-line",
   pccheck=("cables.lay_line",), since="0.2.403",
   manual_estimate=("use", 3600, "draw the cable from the carousel over every tensioner and the chute into the sea, "
                                 "and keep the carousel, the arm and the cable in step through the lay"))
fn(id="paths.cable_kinds", title="Cable kinds: machine, power, offshore cable, wire rope; standard sizes",
   family="offshore", panel="FRESING_PT_cables", prop="cable_kind", text="Kind", guide="cable-kinds",
   tour=("flex_kinds",), pccheck=("motion.flex_kinds",), since="0.2.182", changed="0.2.288")
fn(id="offshore.served_cable", title="Served cable look: yarn and marker spirals", family="offshore",
   panel="FRESING_PT_cables", prop="look", guide="served-cable", tour=("served",),
   pccheck=("looks.served_cable",), since="0.2.116")
fn(id="offshore.sea_cable", short="Cable to sea", title="Cable into the sea", family="offshore", panel="FRESING_PT_cables",
   fold="fr_cables_sea", button="fresing.cable_sea_add", guide="into-the-sea", tour=("sea_cable",),
   pccheck=("motion.sea_cable",), lesson="ws_offshore:2", since="0.2.91", changed="0.2.157")
fn(id="offshore.sea_bends", title="Sea cable in offshore units: metres, the sea state's Hs and Tp, bend radii and the MBR",
   family="offshore", panel="FRESING_PT_cables", fold="fr_cables_sea", prop="mbr_m", text="Min. bend (m)",
   guide="sea-bends", tour=("sea_bends",), pccheck=("motion.sea_bends",), since="0.2.381")
fn(id="offshore.moving_cable", short="Moving cable", title="A cable on a moving part", family="offshore", panel="FRESING_PT_cables",
   button="fresing.cable_let_go", guide="moving-cable", tour=("moving_cable",), pccheck=("motion.moving_cable",),
   since="0.2.95")
fn(id="offshore.settle", title="A let-go cable settles onto the seabed", family="offshore", panel="FRESING_PT_cables",
   fold="fr_cables_sea", prop="sea_settle", guide="settle", tour=("moving_cable",), pccheck=("motion.moving_cable",),
   since="0.2.103", changed="0.2.353")
fn(id="offshore.swivel", title="A sheave on a swivel turns to its wire", family="offshore", panel="FRESING_PT_cables",
   prop="swivel", guide="swivel", tour=("swivel",), pccheck=("motion.swivel",), since="0.2.103")
fn(id="offshore.spool", short="Drums", title="Drums and carousels", family="offshore", panel="FRESING_PT_spools",
   button="fresing.spool_add", guide="drums", tour=("spool",), pccheck=("motion.spool",), since="0.2.85", changed="0.2.321")
fn(id="offshore.vessel_motion", title="Vessel motion at sea", family="offshore", panel="FRESING_PT_vessel_motion",
   prop="enabled", guide="vessel-motion", tour=("vessel",), pccheck=("scene.vessel_motion",), since="0.2.65")
fn(id="offshore.vessel_work", title="Vessel at work: wake, waves, thruster jets", family="offshore",
   panel="FRESING_PT_vessel_work", prop="mode", guide="vessel-work", tour=("vessel_work",),
   pccheck=("scene.vessel_work",), since="0.2.127")
fn(id="offshore.thrusters", short="Thrusters", title="The vessel's thrusters", family="offshore", panel="FRESING_PT_vessel_work",
   fold="fr_vessel_thrusters", button="fresing.vessel_thrusters_find", guide="vessel-work", tour=("vessel_work",),
   since="0.2.127")

# ----- 4 Motion: CNC machine -----
fn(id="cnc.machine", short="CNC set-up", title="CNC machine set-up", family="cnc", panel="FRESING_PT_cnc", button="fresing.cnc_find_axes",
   guide="cnc", lesson="ws_cnc:2", since="0.2.30")
fn(id="cnc.gcode", short="Run G-code", title="Run a G-code program", family="cnc", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="run-gcode", tour=("gcode",), pccheck=("motion.gcode",), since="0.2.30", changed="0.2.374")
fn(id="cnc.program_timeline", short="Next tool change", title="The program on the time line: a mark at each tool change, the line that runs",
   family="cnc", panel="FRESING_PT_animation", button="fresing.gcode_next_change", guide="program-on-timeline",
   tour=("cnc_round",), pccheck=("gcode.round",), since="0.2.376")
fn(id="cnc.look_tool", short="Look at tool", title="Look at the tool: close to it, everything see-through", family="cnc",
   panel="FRESING_PT_animation", button="fresing.cnc_look_tool", guide="look-at-the-tool", tour=("cnc_round",),
   pccheck=("gcode.round",), since="0.2.376")
fn(id="cnc.travel", short="Axis travel", title="Each axis' travel: Build warns at every line past it", family="cnc", panel="FRESING_PT_cnc",
   fold="fr_cnc_machine", prop="x_travel", guide="cnc-travel", tour=("cnc_round",), pccheck=("gcode.round",),
   since="0.2.376")
fn(id="cnc.acceleration", title="Speed up and slow down (acceleration)", family="cnc", panel="FRESING_PT_cnc",
   fold="fr_cnc_machine", prop="use_accel", guide="cnc", tour=("accel",), pccheck=("gcode.acceleration",),
   since="0.2.83")
fn(id="cnc.tools", title="Tools", family="cnc", panel="FRESING_PT_cnc_tools", button="fresing.cnc_tool_add",
   guide="tools", tour=("tools",), pccheck=("milling.tools",), since="0.2.36")
fn(id="cnc.toolchange_hand", title="Tool change by hand", family="cnc", panel="FRESING_PT_cnc_changes",
   prop="change_mode", guide="tool-changes", tour=("hand",), pccheck=("motion.toolchange",), since="0.2.45")
fn(id="cnc.toolchange_person", short="Tool by hand", title="A person changes the tool", family="cnc", panel="FRESING_PT_cnc_changes",
   fold="fr_cnc_operator", button="fresing.operator_spots", guide="tool-change-person", tour=("operator",),
   pccheck=("toolchange.person",), since="0.2.132")
fn(id="cnc.atc", short="Tool pockets", title="Tool changer with pockets", family="cnc", panel="FRESING_PT_cnc_changes",
   button="fresing.cnc_pocket_click", guide="tool-changes", tour=("atc",), pccheck=("motion.toolchange",),
   since="0.2.45")
fn(id="cnc.doublearm", short="Double arm", title="Double-arm tool changer", family="cnc", panel="FRESING_PT_cnc_changes",
   button="fresing.cnc_arm_hub", guide="tool-changes", tour=("doublearm",), pccheck=("motion.doublearm",),
   since="0.2.51", changed="0.2.338")
fn(id="cnc.rotary4", title="4th axis", family="cnc", panel="FRESING_PT_cnc_rotary", button="fresing.cnc_rotary_check",
   guide="rotary-axes", tour=("rotary4",), pccheck=("milling.rotary",), since="0.2.52", changed="0.2.338")
fn(id="cnc.rotary5", title="5th axis: the tool follows the part", family="cnc", panel="FRESING_PT_cnc_rotary",
   prop="kinematics", guide="rotary-axes", tour=("rotary5",), pccheck=("milling.rotary",), since="0.2.52", changed="0.2.338")
fn(id="cnc.air", title="Air blast", family="cnc", panel="FRESING_PT_cnc", fold="fr_cnc_air",
   button="fresing.cnc_air_nozzle", guide="air-blast", tour=("air",), pccheck=("milling.air",), since="0.2.34", changed="0.2.338")
fn(id="cnc.coolant", title="Coolant", family="cnc", panel="FRESING_PT_cnc_coolant",
   button="fresing.cnc_coolant_nozzle", guide="coolant", tour=("coolant",), pccheck=("milling.coolant",),
   since="0.2.48", changed="0.2.338")
fn(id="cnc.liquid", title="Coolant liquid on the machine", family="cnc", panel="FRESING_PT_cnc_coolant",
   prop="liquid_on", guide="coolant-liquid", tour=("liquid", "liquid4", "liquid5", "liquid_pocket", "liquid_slot",
   "liquid_tilt", "liquid_tray", "liquid_slosh", "liquid_wall"), pccheck=("milling.liquid",), since="0.2.264",
   changed="0.2.276")

# ----- 4 Motion: milling -----
fn(id="milling.cut", title="Milling: material disappears where the bit cuts", family="milling",
   panel="FRESING_PT_milling", button="fresing.mill_add_bit", guide="milling", pccheck=("milling.cut",),
   lesson="mill:4", since="0.2.19")
fn(id="milling.workpiece", title="Milling: the workpiece", family="milling", panel="FRESING_PT_milling",
   button="fresing.mill_set_workpiece", guide="milling", tour=("cut_look",), lesson="mill:5", since="0.2.19")
fn(id="milling.from_cnc", short="Mill with CNC", title="Milling with the CNC machine's tool and workpiece", family="milling",
   panel="FRESING_PT_milling", button="fresing.mill_from_cnc", guide="milling-cnc", tour=("gcode",),
   pccheck=("milling.shows_program",), since="0.2.171")
fn(id="milling.cut_look", title="Cut faces and raw stock", family="milling", panel="FRESING_PT_milling",
   prop="cut_look", guide="milling", tour=("cut_look",), pccheck=("milling.cut_look",), since="0.2.43")
fn(id="milling.marks", title="Tool marks on cut faces", family="milling", panel="FRESING_PT_milling", prop="marks",
   guide="tool-marks", tour=("marks",), pccheck=("milling.marks",), since="0.2.73", changed="0.2.205")
fn(id="milling.fast_map", title="Fast 3-axis: long programs as a height map", family="milling",
   panel="FRESING_PT_milling", prop="fast_map", guide="milling-fast", tour=("toolpath",),
   pccheck=("milling.fast_map",), since="0.2.117", changed="0.2.145")
fn(id="milling.chips", title="Chips", family="milling", panel="FRESING_PT_milling_chips", prop="chips",
   guide="chips", tour=("chips",), pccheck=("milling.chips",), lesson="mill:7", since="0.2.22")
fn(id="milling.toolpath_file", short="Toolpath file", title="The made program as a file: Show in folder, Save as…", family="milling",
   panel="FRESING_PT_milling_toolpath", button="fresing.toolpath_save_as", guide="toolpath-file",
   pccheck=("gcode.round",), since="0.2.376")
fn(id="milling.toolpath", title="Make a toolpath", family="milling", panel="FRESING_PT_milling_toolpath",
   button="fresing.toolpath_make", guide="toolpath", tour=("toolpath",), pccheck=("milling.toolpath",),
   since="0.2.55", changed="0.2.338",
   manual_estimate=("use", 3600, "program the roughing and finishing passes in a CAM program"))

# ----- 5 Scene & Render -----
fn(id="looks.light_look", title="Light look", family="scene", panel="FRESING_PT_scene", button="fresing.light_look",
   text="Product studio", guide="light-look", tour=("looks",), pccheck=("scene.looks",), lesson="crane:2", since="0.2.17", changed="0.2.372")
fn(id="scene.surroundings", title="Background & surroundings", family="scene", panel="FRESING_PT_scene",
   prop="background", guide="surroundings", tour=("sea_cable",), pccheck=("scene.sea", "scene.hall", "scene.sea_spec"), since="0.2.12")
fn(id="scene.light", title="Light", family="scene", panel="FRESING_PT_scene", prop="lighting", guide="light",
   lesson="ws_quick:2", since="0.2.12")
fn(id="scene.props", title="Props for scale", family="scene", panel="FRESING_PT_props", button="fresing.prop_add",
   guide="props", tour=("props", "vessel"), pccheck=("scene.props",), since="0.2.17", changed="0.2.344",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="animation.people", title="People walk, carry and meet", family="animation", panel="FRESING_PT_people",
   button="fresing.person_add", guide="people", tour=("people",), pccheck=("people.walk",), since="0.2.128",
   changed="0.2.344")
fn(id="scene.props_detail", title="Props: detail by distance", family="scene", panel="FRESING_PT_props",
   prop="props_detail", guide="props-detail", tour=("props",), since="0.2.124",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="scene.maker_plan", title="Surroundings maker: your floor plan under the floor (picture, PDF or DXF, to scale)",
   family="scene", panel="TOPBAR_MT_fresing", button="fresing.maker", guide="surroundings-maker",
   tour=("maker_plan",), pccheck=("maker.plan",), since="0.2.458", short="Floor plan",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 600, "draw the hall's walls to scale from a paper plan"))   # task 0619
fn(id="scene.terrain", title="Surroundings maker, Outdoor: the ground round the machine (a terrain made to size)",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.terrain_make", guide="outdoor-terrain",
   tour=("outdoor_terrain",), pccheck=("maker.terrain",), since="0.2.466", short="Terrain",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "model a landscape round the machine and texture it by hand"))   # task 0627b
fn(id="scene.terrain_brushes", title="Terrain brushes: raise, lower, smooth, flatten (More: roughen, reset), hills",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.terrain_brush", guide="terrain-brushes",
   since="0.2.466", short="Shape the ground",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                              # task 0627b
fn(id="scene.terrain_paint", title="Ground kinds: paint grass, gravel, sand, asphalt, concrete, rock, mud, snow",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.terrain_slot", guide="terrain-paint",
   since="0.2.466", short="Paint the ground",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                              # task 0627b
fn(id="scene.terrain_map", title="The ground as a map: ground kinds in colour, hill shading, height lines",
   family="scene", panel="FRESING_PT_maker_window", prop="view", guide="terrain-map", since="0.2.466",
   short="Map view", workspaces=("cnc", "offshore", "product", "education", "lifting"))           # task 0627b
fn(id="scene.ocean_types", headline=True, title="Ocean types: North Sea … Severe North Sea storm, with every wave control",
   family="scene", panel="FRESING_PT_scene", prop="type", guide="ocean-types",
   pccheck=("scene.ocean_types", "scene.sea_horizon"),
   since="0.2.360", changed="0.2.434", workspaces=("offshore", "education", "product"))
fn(id="scene.sea_more", title="Sea: wave height and period, swells, current, crest length, foam (More)", family="scene",
   panel="FRESING_PT_scene", fold="fr_sea_more", prop="hs", guide="ocean-types", pccheck=("scene.ocean_types",),
   since="0.2.360", workspaces=("offshore", "education"))
fn(id="scene.sea_presets", title="Sea presets: save a sea, use your company's", family="scene",
   panel="FRESING_PT_scene", fold="fr_sea_more", button="fresing.sea_preset_save", guide="sea-presets",
   since="0.2.360", workspaces=("offshore", "education"))
fn(id="scene.sea_fine", title="The fine sea: real short waves and white water near the camera (Quality Medium / High)",
   family="scene", panel="FRESING_PT_scene", fold="fr_sea_more", button="fresing.sea_fine_make", guide="fine-sea",
   tour=("fine_sea",), pccheck=("scene.sea_detail",), since="0.2.397", workspaces=("offshore", "education", "product"))
fn(id="scene.sea_ground", title="Sea cut-away shows the ground", family="scene", panel="FRESING_PT_scene",
   prop="sea_cut_ground", guide="sea-ground", tour=("marine",), pccheck=("scene.sea_ground",), since="0.2.115",
   workspaces=("offshore", "education"))
fn(id="scene.weather", title="Weather & time", family="scene", panel="FRESING_PT_weather", prop="enabled",
   guide="weather", tour=("weather",),
   pccheck=("weather.time", "weather.rain", "weather.snow", "weather.fog", "weather.sea"), since="0.2.88",
   lesson="weather:2", workspaces=("offshore", "education"))
# task 0299: weather round 2
fn(id="scene.weather_presets", short="Weather presets", title="Weather presets with pictures", family="scene",
   panel="FRESING_PT_weather", fold="fr_weather_presets", button="fresing.weather_preset", guide="weather-presets",
   tour=("wx_sunrise", "wx_sunset"), pccheck=("weather.sunrise", "weather.sunset"), lesson="weather:3", since="0.2.228",
   changed="0.2.330", workspaces=("offshore", "education"))     # task 0452: one name each, the picture clicks
fn(id="animation.weather_change", short="Change weather", title="Change the weather at the playhead",
   family="animation", panel="FRESING_PT_weather", button="fresing.weather_change", guide="weather-change",
   tour=("wx_thunder",), pccheck=("weather.thunderstorm",), lesson="weather:4", since="0.2.228",
   changed="0.2.330", workspaces=("offshore", "education"))     # task 0452: overlapping changes are named
fn(id="scene.lightning", title="Thunderstorm and lightning", family="scene", panel="FRESING_PT_weather",
   prop="lightning", guide="weather-lightning", tour=("wx_thunder",), pccheck=("weather.thunderstorm",), since="0.2.228",
   workspaces=("offshore", "education"))
fn(id="scene.sea_mist", title="Fog and sea mist", family="scene", panel="FRESING_PT_weather", prop="mist",
   guide="weather-mist", tour=("wx_mist",), pccheck=("weather.mist",), since="0.2.228",
   changed="0.2.330", workspaces=("offshore", "education"))     # task 0452: says when the air hides the model
fn(id="scene.hail", title="Hail and sleet", family="scene", panel="FRESING_PT_weather", prop="hail",
   guide="weather-hail", tour=("wx_hail",), pccheck=("weather.hail",), since="0.2.228",
   workspaces=("offshore", "education"))
fn(id="scene.heat", title="Hot and calm: heat haze", family="scene", panel="FRESING_PT_weather", prop="heat",
   guide="weather-heat", tour=("wx_heat",), pccheck=("weather.heat",), since="0.2.228",
   workspaces=("offshore", "education"))
fn(id="scene.start_scene_save", short="Save start scene", title="Save into start scene", family="scene", panel="FRESING_PT_weather",
   button="fresing.save_into_start_scene", guide="start-scene", tour=("start_scene",), since="0.2.125",
   changed="0.2.330",                                  # task 0452: the background and the light look too
   workspaces=("offshore", "education"))
fn(id="scene.night", short="Night shift", title="Night shift and work lights", family="scene", panel="FRESING_PT_weather",
   button="fresing.work_light_add", guide="weather", tour=("night",), since="0.2.88",
   workspaces=("offshore", "education"))
fn(id="scene.camera", title="Camera views", family="scene", panel="FRESING_PT_camera", button="fresing.camera_add",
   text="3/4 hero, high", guide="camera", tour=("blur",), pccheck=("scene.views",), lesson="crane:5", since="0.2.12")
fn(id="scene.blur", short="Background blur", title="Background blur and sharp spot", family="scene", panel="FRESING_PT_camera",
   button="fresing.focus_pick", guide="camera", tour=("blur",), pccheck=("scene.blur",), since="0.2.17",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="scene.turntable", title="Turntable video", family="scene", panel="FRESING_PT_turntable",
   button="fresing.turntable", guide="turntable", tour=("turntable",), pccheck=("scene.turntable",), lesson="basics_animate:7", since="0.2.17",
   changed="0.2.426",                                  # task 0566: a Time test (0.2.247: Turntable again keeps the user's steps)
   manual_estimate=("use", 900, "camera on a circle, keys, render settings and the video file"))
fn(id="scene.still", title="Render a picture", family="scene", panel="FRESING_PT_output", button="fresing.render",
   guide="image-size", tour=("still",), pccheck=("render.gpu", "render.cpu", "render.eevee", "gpu.device",
                                                  "render.stop"),
   lesson="basics_render:3", since="0.1.0", changed="0.2.306")                   # task 0444: Esc / ✕ stop it, time left, the size saved
fn(id="web.for_customer", short="For the customer", title="For the customer: finished pictures, videos and 3D pages in one folder next to the project; the 3D page as one file; Film ticked by itself",
   family="web", panel="FRESING_PT_web3d", prop="animation_shown", guide="for-the-customer", tour=("web3d",),
   pccheck=("outputs.customer",), since="0.2.400")
fn(id="scene.shapes", title="Upright 9:16, upright 4:5 and square 1:1 pictures", family="scene", panel="FRESING_PT_output",
   prop="out_orientation", guide="image-size", tour=("shapes",), pccheck=("scene.format_fit",), since="0.2.23",
   changed="0.2.371")                                  # task 0513 (V8): 4:5 (LinkedIn, Instagram) in every size list
fn(id="scene.save", title="Saved scenes", family="scene", panel="FRESING_PT_shots", button="fresing.shot_save",
   guide="saved-scenes", tour=("still", "usebox"), pccheck=("states.poses",), lesson="crane:6", since="0.2.12",
   changed="0.2.443")                                  # task 0517 (V7): the box lists everything Use sets

# ----- House, web 3D -----
# ----- 8 Lifting plan (task 0201, Lifting lane L4) -----
_LIFT = ("lifting",)
fn(id="lifting.first_use", title="Lifting plan: the planning-aid line, I understand", family="lifting",
   panel="FRESING_PT_lifting", button="fresing.lifting_understand", guide="lifting-first-use", since="0.2.156",
   workspaces=_LIFT)
fn(id="lifting.place", short="Place a crane", title="Place a crane from the lifting library", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.lifting_place", guide="lifting-place", tour=("lifting_place",),
   pccheck=("lifting.place",), lesson="ws_lifting:2", since="0.2.156", workspaces=_LIFT)
fn(id="lifting.setup", short="Crane pose", title="Crane pose and chart set-up (counterweight, outrigger spread)", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.lifting_setup_value", guide="lifting-setup",
   tour=("lifting_place",), pccheck=("lifting.place",), since="0.2.156", workspaces=_LIFT)
fn(id="lifting.crane_setup", short="Own crane", title="Set up your own crane: joints, hook, masses, load chart, Save", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.crane_setup", guide="lifting-own-crane",
   tour=("crane_setup",), pccheck=("lifting.setup",), since="0.2.161", workspaces=_LIFT)
fn(id="lifting.load", title="The load: parts or a box, its mass and contingency", family="lifting",
   panel="FRESING_PT_lifting_load", button="fresing.lifting_load_selected", guide="lifting-load",
   tour=("lifting_cog",), pccheck=("lifting.hook",), since="0.2.156", workspaces=_LIFT)
fn(id="lifting.cog", short="CoG marker", title="Centre of gravity marker (computed or set by hand)", family="lifting",
   panel="FRESING_PT_lifting_load", button="fresing.lifting_cog_move", guide="lifting-cog", tour=("lifting_cog",),
   pccheck=("lifting.hook",), since="0.2.156", workspaces=_LIFT)
fn(id="lifting.hook", short="Hook to here", title="Hook to here and the crane use at the hook", family="lifting",
   panel="FRESING_PT_lifting_hook", button="fresing.lifting_hook_here", guide="lifting-hook",
   tour=("lifting_hook",), pccheck=("lifting.hook", "lifting.ground"), since="0.2.156", changed="0.2.354",
   workspaces=_LIFT)

fn(id="lifting.rig", short="Lift points", title="Rigging: lift points, sling set, shackles, spreader", family="lifting",
   panel="FRESING_PT_lifting_rigging", button="fresing.lifting_points_find", guide="lifting-rigging",
   tour=("lifting_rig", "lifting_spreader"), pccheck=("lifting.hang",), since="0.2.192", workspaces=_LIFT)
fn(id="lifting.hang", short="Hang on the hook", title="Hang the load on the hook: tilt, leg angles and forces, C2–C4",
   family="lifting", panel="FRESING_PT_lifting_rigging", button="fresing.lifting_hang", guide="lifting-hang",
   tour=("lifting_rig", "lifting_spreader"), pccheck=("lifting.hang", "lifting.ground"), since="0.2.192",
   changed="0.2.354", workspaces=_LIFT)
fn(id="lifting.reeve", short="Reeve the rope", title="The hoist rope in its falls over head and block sheaves, line pull",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.lifting_reeve", guide="lifting-reeve",
   tour=("lifting_rig",), pccheck=("lifting.reeve",), since="0.2.192", workspaces=_LIFT)
fn(id="lifting.gear", short="Lifting gear", title="The Lifting gear window: cards, the set as nodes, the "
   "lifting points clicked on the load, Put on the load", family="lifting", panel="FRESING_PT_lifting_rigging",
   button="fresing.gear_window", guide="lifting-gear-window", tour=("lifting_gear",),
   pccheck=("lifting.gear_window", "lifting.gear_fold"), since="0.2.419", changed="0.2.450",
   workspaces=_LIFT)   # task 0546; task 0548: alike legs folded "× 4"
fn(id="lifting.own_gear", short="My lifting gear", title="Make lifting gear: your own spreader, frame or yoke from "
   "its STEP file or from parts of the project – points proposed, the WLL typed, Use once or Save to my library",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.own_gear_open", guide="lifting-own-gear",
   tour=("lifting_own_gear",), pccheck=("lifting.own_gear",), since="0.2.466", workspaces=_LIFT)   # task 0606

fn(id="lifting.path", short="Lift path", title="Lift path: a set-down point, the proposed steps and every check along "
   "the path with its worst moment", family="lifting", panel="FRESING_PT_lifting_path",
   button="fresing.lifting_set_down_point", guide="lifting-path", tour=("lifting_path",), pccheck=("lifting.path",),
   since="0.2.269", changed="0.2.354", workspaces=_LIFT)
fn(id="lifting.data_box", short="Lift data box", title="Lift data box in renders and videos: load, radius, crane use, "
   "worst so far", family="lifting", panel="FRESING_PT_lifting_path", prop="data_box", guide="lifting-data-box",
   tour=("lifting_path",), pccheck=("lifting.path",), since="0.2.269", workspaces=_LIFT)

fn(id="lifting.clearance", short="Clearance", title="Clearance along the lift: the boom, the load and the rigging kept "
   "clear of everything else", family="lifting", panel="FRESING_PT_lifting_zones", prop="clearance_m",
   guide="lifting-zones", tour=("lifting_zones",), pccheck=("lifting.zones",), since="0.2.275", changed="0.2.325",
   workspaces=_LIFT)
fn(id="lifting.zones", short="Lift zones", title="Reach rings, exclusion zone and ground footprint coloured by pressure",
   family="lifting", panel="FRESING_PT_lifting_zones", prop="show_zone", guide="lifting-zones",
   tour=("lifting_zones",), pccheck=("lifting.zones",), since="0.2.275", workspaces=_LIFT)
fn(id="lifting.sheet", short="Plan sheet", title="Plan sheet (PDF): the lift's data, every check, one page per step "
   "with a plan and a side view measured, a title block to sign", family="lifting", panel="FRESING_PT_lifting_plan",
   button="fresing.lifting_plan_sheet", guide="lifting-plan", tour=("lifting_plan",),
   pccheck=("lifting.zones", "lifting.plan"), since="0.2.275", changed="0.2.429", workspaces=_LIFT)
fn(id="lifting.drawings", short="Lift drawings", title="Lift drawings (DXF): plan and side view of every step in mm "
   "for Inventor, AutoCAD, LibreCAD", family="lifting", panel="FRESING_PT_lifting_plan",
   button="fresing.lifting_plan_dxf", guide="lifting-plan", tour=("lifting_plan",), pccheck=("lifting.plan",),
   since="0.2.309", workspaces=_LIFT)
fn(id="lifting.outlines", short="Lift outlines", title="The crane's and the obstacles' outlines from above on the "
   "ground", family="lifting", panel="FRESING_PT_lifting_zones", prop="show_outlines", guide="lifting-zones",
   tour=("lifting_plan",), pccheck=("lifting.plan",), since="0.2.309", workspaces=_LIFT)

fn(id="lifting.make", short="Make a crane", title="Make a crane from numbers (type, start from a class, Make)", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.lifting_make", guide="lifting-make", tour=("lifting_make",),
   pccheck=("lifting.make",), since="0.2.159", workspaces=_LIFT)
fn(id="lifting.chart_entry", short="Crane chart", title="Enter the chart of your real crane (CSV) – the SAMPLE mark comes off",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.lifting_chart_csv", guide="lifting-make-chart",
   since="0.2.159", workspaces=_LIFT)
# task 0533 (user tests L1–L5, T3)
fn(id="lifting.chart_template", short="Empty chart", title="Save an empty chart (CSV for Excel) to fill in your crane's "
   "capacities", family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.lifting_chart_template",
   guide="lifting-chart-template", pccheck=("lifting.user_tests",), since="0.2.369", workspaces=_LIFT)
fn(id="lifting.boom_length", short="Boom length", title="Boom length per plan: shortest that reaches, or a chart length "
   "kept", family="lifting", panel="FRESING_PT_lifting_hook", prop="boom_pick", guide="lifting-boom-length",
   tour=("lifting_hook",), pccheck=("lifting.user_tests",), since="0.2.369", workspaces=_LIFT)
fn(id="lifting.crane_form", short="Crane form", title="Make a crane: pad size, tail swing radius, masses without the "
   "counterweight, the outrigger words drawn", family="lifting", panel="FRESING_PT_lifting_equipment",
   button="fresing.lifting_make", guide="lifting-make-form", tour=("lifting_make",), pccheck=("lifting.user_tests",),
   since="0.2.369", workspaces=_LIFT)
fn(id="lifting.clearance_kinds", short="Clearance kinds", title="Clearance by kind: power lines (OSHA table), machine "
   "to machine, load to structure; Mark as", family="lifting", panel="FRESING_PT_lifting_zones",
   button="fresing.lifting_clear_kind", guide="lifting-clearance-kinds", tour=("lifting_zones",),
   pccheck=("lifting.user_tests",), since="0.2.369", workspaces=_LIFT)
fn(id="lifting.signoff", short="Sign-off", title="Sign-off on the plan sheet: Prepared by, Checked by, Approved by, "
   "each with a date", family="lifting", panel="FRESING_PT_lifting_plan", button="fresing.lifting_signoff_today",
   guide="lifting-signoff", tour=("lifting_plan",), pccheck=("lifting.user_tests",), since="0.2.369",
   workspaces=_LIFT)

fn(id="house.import", short="House import", title="House from House Planner", family="house", panel="FRESING_PT_house",
   button="fresing.house_import", guide="house", tour=("house",), pccheck=("house.bake",), lesson="ws_houses:2", since="0.2.92", changed="0.2.318")
fn(id="house.toolbox", short="House alone", title="A house from House Planner by itself (Bake now, sent back)", family="house",
   panel="FRESING_PT_house", button="fresing.toolbox_start", guide="house-toolbox", tour=("house_toolbox",),
   pccheck=("house.toolbox",), since="0.2.173", changed="0.2.326")
fn(id="web.export", title="Web 3D model", family="web", panel="FRESING_PT_web3d", button="fresing.web3d_export",
   guide="web3d", tour=("web3d",), pccheck=("web3d.export", "web3d.small"), since="0.2.77", changed="0.2.296",
   manual_estimate=("use", 7200, "bake the materials, export a glTF and build a viewer page"))
fn(id="web.surroundings", title="Web 3D model with surroundings", family="web", panel="FRESING_PT_web3d",
   prop="env_mode", guide="web3d-surroundings", tour=("web3d_env",), pccheck=("web3d.surroundings",),
   since="0.2.86")
fn(id="web.marine_detail", title="Web 3D model: Marine detail Normal / Fine", family="web", panel="FRESING_PT_web3d",
   prop="marine_detail", guide="web3d-marine", tour=("web3d",), pccheck=("web3d.export",), since="0.2.126")
fn(id="web.light", title="Web 3D model with baked light", family="web", panel="FRESING_PT_web3d", prop="light",
   guide="web3d-light", tour=("web3d_light",), pccheck=("web3d.bake",), since="0.2.89")
fn(id="web.moving", title="Web 3D model: cables, ropes, hoses and tracks move with their looks; a milled block is cut as the program plays", family="web",
   panel="FRESING_PT_web3d", prop="animation", guide="web3d-moving", pccheck=("web3d.moving", "web3d.milling"), since="0.2.114",
   changed="0.2.441")                                  # task 0575: a milled block cut on the page
fn(id="web.under", title="Web 3D model under the sea: seabed, sea cut-away, camera under water", family="web",
   panel="FRESING_PT_web3d", prop="env_mode", guide="web3d-under", pccheck=("web3d.under",), since="0.2.129")
fn(id="web.welds", title="Web 3D page: welds with their ripples and heat tint", family="web", panel="FRESING_PT_web3d",
   button="fresing.web3d_export", guide="web3d-welds", pccheck=("web3d.welds",), since="0.2.265", changed="0.2.296")
fn(id="web.player", title="Web 3D page: settings, playback, saved views", family="web", panel="FRESING_PT_web3d",
   button="fresing.web3d_export", guide="web3d-player", tour=("web3d",), pccheck=("web3d.export",), since="0.2.112")
fn(id="web.view_names", title="Web 3D model: View names – camera names or numbered", family="web",
   panel="FRESING_PT_web3d", prop="view_names", guide="web3d-view-names", tour=("web3d",), pccheck=("web3d.export",),
   since="0.2.140")
fn(id="web.page_views", title="Web 3D model: Page views – tick which cameras become saved views", family="web",
   panel="FRESING_PT_web3d", button="fresing.web3d_view", guide="web3d-page-views", tour=("web3d",),
   pccheck=("web3d.export",), since="0.2.253")
fn(id="web.phone", short="Web 3D, phone", title="Web 3D page on a phone: one views control, nothing overlapping, the model in the free area",
   family="web", panel="FRESING_PT_web3d", button="fresing.web3d_export", guide="web3d-phone", tour=("web3d",),
   pccheck=("web3d.export",), since="0.2.140", changed="0.2.253")
fn(id="web.film", short="Web 3D Film", title="Web 3D page: Film – the motion seen through the video's camera, with captions, labels and cards",
   family="web", panel="FRESING_PT_web3d", prop="film_captions", guide="web3d-film", tour=("web3d",),
   pccheck=("web3d.film",), since="0.2.194")
fn(id="web.lead_motions", short="Web 3D Motions", title="Web 3D page: the lead motions as sliders (Motions)",
   family="web", panel="FRESING_PT_web3d", prop="lead_sliders", guide="web3d-motions", tour=("web3d",),
   pccheck=("web3d.lead_motions",), since="0.2.238", changed="0.2.453")
fn(id="web.exploded_views", short="Web 3D views", title="Web 3D page: the exploded views as sliders (Motions)",
   family="web", panel="FRESING_PT_web3d", prop="lead_sliders", guide="web3d-exploded-views",
   pccheck=("web3d.explode",), since="0.2.420")      # task 0480g (P3)
fn(id="web.tools", title="Web 3D page: part info, measure, slice (several, by a face or X/Y/Z), fade the rest",
   family="web", panel="FRESING_PT_web3d", prop="measure_faces", guide="web3d-tools", tour=("web3d",),
   pccheck=("web3d.export",), since="0.2.131", changed="0.2.296")

# ----- 6 Animation -----
fn(id="animation.add", title="Animation", family="animation", panel="FRESING_PT_animation", button="fresing.anim_add",
   guide="animation", tour=("joint",), lesson="crane:7", since="0.2.10")
fn(id="animation.joint_step", title="Move joint step", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="animation", tour=("joint",), lesson="crane:8", since="0.2.10")
fn(id="animation.build", title="Build & play", family="animation", panel="FRESING_PT_left_quick",
   button="fresing.anim_build", guide="animation", tour=("joint",), pccheck=("animation.user_keys",), lesson="crane:9",
   since="0.2.10", changed="0.2.315")     # task 0278: only on the left panel; tasks 0330, 0387: keep the user's own keys
fn(id="animation.graph_keys", short="Edit keys", title="Edit keys in the Graph Editor (Full access)",
   family="animation", panel="FRESING_PT_animation", button="fresing.anim_graph", guide="own-keys",
   pccheck=("animation.user_keys", "animation.edits_kept"), since="0.2.284", changed="0.2.315")     # task 0387 (0380 row 17); 0422
fn(id="animation.starts_with", short="Starts / Lasts", title="Steps that start together and last to the end",
   family="animation", panel="FRESING_PT_animation", prop="start_rule", guide="steps-together", tour=("ride_whole",),
   pccheck=("animation.together",), since="0.2.375")     # task 0480b (study 0480 pick A)
fn(id="animation.bars", short="Step bars", title="Steps on the time line", family="animation",
   panel="FRESING_PT_animation", prop="anim_bars", guide="steps-on-the-time-line", tour=("step_bars",),
   pccheck=("anim.bars",), since="0.2.401")     # task 0480d (study 0480 picks D + E)
fn(id="animation.motor", title="Run motor step", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="run-motor", pccheck=("couplings.motor",), since="0.2.18")
fn(id="animation.camera_path", short="Camera path", title="Camera rides along, flies a path, watches a part", family="animation",
   panel="FRESING_PT_animation", button="fresing.path_add_view", guide="camera-path", tour=("camera", "basics_flight"),
   pccheck=("camera.path",), lesson="basics_animate:4", since="0.2.62")
fn(id="animation.camera_curve", short="Camera curve", title="Edit the camera path as a curve", family="animation",
   panel="FRESING_PT_animation", button="fresing.path_edit", guide="camera-curve", tour=("camera_curve",),
   pccheck=("camera.curve",), since="0.2.388", changed="0.2.413")
fn(id="animation.fade", short="Fade", title="Fade out and fade in", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="fade", tour=("fade",), pccheck=("motion.fade",), since="0.2.59")
fn(id="animation.trails", title="Trail lines", family="animation", panel="FRESING_PT_trails",
   button="fresing.trail_add", guide="trails", tour=("fade",), pccheck=("motion.fade",), since="0.2.59")
fn(id="animation.sequence", short="Assembly order", title="Assembly sequence", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="sequence", tour=("sequence", "sequenceframe"),
   pccheck=("animation.sequence", "animation.sequence_frame"), since="0.2.79",
   workspaces=("offshore", "product", "education"),
   manual_estimate=("part", 30, "key each part's way out and its timing"))
fn(id="animation.back_to_cad", title="Back to CAD step", family="animation", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="back-to-cad", tour=("backtocad",), pccheck=("animation.back_to_cad",),
   since="0.2.102")
# task 0480f: an exploded view played by a step (P1); a saved scene / the turntable show one at a %; a sequence ends in one
fn(id="animation.xview_step", short="Play a view", title="Play an exploded view (Explode to view step)",
   family="animation", panel="FRESING_PT_animation", prop="xview", guide="play-exploded-view", tour=("play_view",),
   pccheck=("anim.xview",), since="0.2.392", workspaces=("offshore", "product", "education"))
# task 0480e: ready-made groups of steps in the + (0480 pick B)
fn(id="animation.ready_made", short="Ready-made steps", title="Ready-made steps: take apart, explode, turn around, fly "
   "through the cameras in one click", family="animation", panel="FRESING_PT_animation", button="fresing.anim_ready",
   guide="ready-made-steps", tour=("ready_made",), pccheck=("anim.presets",), since="0.2.444",
   manual_estimate=("use", 90, "add the steps one by one and set their kinds, targets and times"))
fn(id="animation.weather_step", title="Weather & time step", family="animation", panel="FRESING_PT_animation",
   prop="wx_preset", guide="weather", tour=("weather_step",), pccheck=("weather.step",), since="0.2.88")
fn(id="animation.vessel_step", title="Vessel at work step", family="animation", panel="FRESING_PT_animation",
   prop="vw_mode", guide="vessel-work-step", tour=("vessel_work",), since="0.2.127")
# task 0309: lead motions – one slider per function, on the top bar in every workspace and in the Client view
fn(id="motion.lead_motions", short="Lead motions", title="Lead motions: one slider per function of the machine",
   family="motion", panel="TOPBAR_PT_fresing_lead", button="fresing.lead_play", guide="lead-motions",
   tour=("lead_motions",), pccheck=("motion.lead_motion",), lesson="crane:12", since="0.2.236", changed="0.2.328",
   headline=True,
   workspaces=_WORK + ("client", "lifting"),         # (and every task workspace: _COMMON)
   manual_estimate=("use", 60, "move each joint of the function one after another in the joint box"))
# task 0480g (P2): the exploded views on the top bar's Lead motions – one slider each, in the Client view too
fn(id="motion.xview_sliders", short="View sliders",
   title="Lead motions: a slider per exploded view, together to apart (the Client view too)", family="motion",
   panel="TOPBAR_PT_fresing_lead", button="fresing.xv_slide", guide="client-exploded-views", since="0.2.420",
   workspaces=_WORK + ("client",))
# task 0322: measuring in the 3D view – on the top bar in every workspace and in the Client view, keys M / Alt+M
fn(id="view.measure", short="Measure", title="Measure in the 3D view: distance, edge, gap, angle, Ø, point to axis",
   family="scene", panel="TOPBAR_PT_fresing_measure", button="fresing.measure", guide="measure", tour=("measure",),
   pccheck=("view.measure",), since="0.2.244", headline=True,
   workspaces=_WORK + ("client", "lifting"),         # (and every task workspace: _COMMON)
   manual_estimate=("use", 90, "read the size off the drawing or measure it in the CAD program and type it in"))
# task 0395: the selection's size in the Measure drop-down; File > Export mesh… (STL / OBJ / glTF)
fn(id="view.size", short="Size", title="The size of what is selected: X × Y × Z of the box round its shown parts",
   family="scene", panel="TOPBAR_PT_fresing_measure", button="fresing.measure_size_copy", guide="measure-size",
   tour=("size_export",), pccheck=("view.size_export",), since="0.2.291", changed="0.2.300",
   workspaces=_WORK + ("client", "lifting"),
   manual_estimate=("use", 60, "read the overall size off the drawing or the CAD program"))
fn(id="import.export_mesh", short="Export mesh", title="Export mesh: STL, OBJ or glTF of the selection or the whole "
   "model", family="import", panel="TOPBAR_MT_file", button="fresing.export_mesh", text="Export mesh…",
   guide="export-mesh", tour=("size_export",), pccheck=("view.size_export",), since="0.2.291",
   workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 300, "open the model in another program and export it from there"))
fn(id="animation.lead_motion_step", short="Lead motion step", title="Lead motion step", family="animation",
   panel="FRESING_PT_animation", prop="lead", guide="lead-motion-step", tour=("lead_motions",),
   pccheck=("motion.lead_motion",), since="0.2.236", changed="0.2.328", workspaces=_WORK + ("lifting",))
fn(id="animation.finishing", title="Video finishing: title, end card, captions", family="video",
   panel="FRESING_PT_finishing", prop="fin_title_on", guide="finishing", tour=("finishing",), since="0.2.23")
fn(id="animation.cards", short="Picture cards", title="Picture cards in a video", family="video", panel="FRESING_PT_cards",
   button="fresing.card_add", guide="pictures-music", tour=("finishing",), since="0.2.27")
fn(id="animation.music", title="Music under a video", family="video", panel="FRESING_PT_music",
   prop="music_on", guide="pictures-music", tour=("finishing",), pccheck=("video.labels",), lesson="ws_video:2", since="0.2.27")
fn(id="animation.labels", short="Labels", title="Labels with lines", family="video", panel="FRESING_PT_labels",
   button="fresing.callout_add", guide="labels", tour=("labels",), pccheck=("video.labels",), lesson="ws_animator:2", since="0.2.27")
fn(id="animation.brand", title="Brand kit & logo", family="video", panel="FRESING_PT_brand",
   button="fresing.brand_save", guide="brand-kit", tour=("finishing",), pccheck=("video.finishing",),
   since="0.2.23")
fn(id="animation.watermark", title="Watermark", family="video", panel="FRESING_PT_watermark", prop="wm_on",
   guide="watermark", tour=("finishing",), pccheck=("video.finishing",), since="0.2.23")
fn(id="animation.clash", title="Clash check", family="animation", panel="FRESING_PT_clash",
   button="fresing.clash_check", guide="clash", tour=("clash",), pccheck=("animation.clash", "animation.clash_helpers"),
   lesson="ws_reviewer:2", since="0.2.53", changed="0.2.331",
   manual_estimate=("use", 1200, "play the animation slowly and look for parts that run into each other"))
fn(id="animation.clash_hoses", title="Clash check: every hose", family="animation", panel="FRESING_PT_clash",
   prop="check_hoses", text="Check hoses", guide="clash-hoses", tour=("hose_clash",), pccheck=("motion.hose_clash",),
   since="0.2.374")
fn(id="animation.clash_model", title="Clash check: overlaps in the model itself", family="animation",
   panel="FRESING_PT_clash", prop="model_overlaps", guide="clash-model", pccheck=("animation.clash_model",),
   since="0.2.285", changed="0.2.301")
fn(id="animation.product_video", short="Product video", title="One-click product video", family="animation", panel="FRESING_PT_animation",
   fold="fr_product_video", button="fresing.product_video", guide="product-video", tour=("productvideo",),
   pccheck=("animation.product_video",), since="0.2.81", changed="0.2.426",     # task 0566: a Time test
   manual_estimate=("use", 3600, "shots, cameras, titles and cuts in a video editor"))

# ----- 7 Render queue -----
fn(id="queue.output_time_test", short="Output time test", title="Time test for the Turntable and Product video",
   family="queue", panel="FRESING_PT_turntable", button="fresing.output_time_test", text="Time test (2 frames)",
   guide="queue-time-test", since="0.2.426",
   workspaces=("product", "education"))                # task 0566: the same test as the Video box's
fn(id="queue.still", title="Render queue: a picture", family="queue", panel="FRESING_PT_queue",
   button="fresing.queue_add", guide="queue", tour=("queue",), pccheck=("queue.frame_shown",), lesson="crane:11", since="0.2.12",
   changed="0.2.322")                                  # task 0445: says where it went, quality + size + time left per row
fn(id="queue.video", title="Render queue: a video", family="queue", panel="FRESING_PT_queue",
   button="fresing.queue_add", guide="queue", tour=("queue",),
   pccheck=("queue.video", "queue.eevee", "queue.words"), since="0.2.0",
   changed="0.2.322")                                  # task 0445: no second copy, can wait for a later start
fn(id="queue.time_test", title="Time test", family="queue", panel="FRESING_PT_queue", button="fresing.queue_add",
   text="Time test (2 frames)", guide="queue", pccheck=("queue.time_test",), since="0.2.4",
   changed="0.2.371")                                  # task 0513: times only the piece From – to
# task 0513 (user tests V1, V2, V3): a quick look of the motion, a piece of the film, the time before every Make
fn(id="animation.quick_look", short="Quick look", title="Quick look: the 3D view's drawing of the film as an MP4 in seconds",
   family="animation", panel="FRESING_PT_make_anim", button="fresing.make_quick_look", guide="quick-look",
   tour=("quicklook",), pccheck=("video.quick_look",), since="0.2.371")
fn(id="animation.piece", short="Only a piece", title="Only a piece of the film: From – to in seconds",
   family="animation", panel="FRESING_PT_make_anim", prop="piece_on", guide="film-piece", tour=("quicklook",),
   since="0.2.371")
# task 0514 (user tests V4, V5): the finishing before the video, the e-mail clip
fn(id="animation.finish_in_view", short="In camera view", title="Labels, logo and title card shown in the camera view",
   family="video", panel="FRESING_PT_finishing", prop="finish_in_view", guide="finish-in-view", tour=("finishview",),
   pccheck=("video.email_clip",), since="0.2.384")
fn(id="animation.email_clip", short="E-mail clip", title="Short clip for e-mail: 5 s, the whole model, your title and logo",
   family="animation", panel="FRESING_PT_make_anim", button="fresing.email_clip", guide="email-clip", tour=("emailclip",),
   pccheck=("video.email_clip",), since="0.2.384")
# task 0517 (user tests S4, S5, S7, V6, V7): sales in one click
fn(id="scene.brochure", short="Brochure", title="Brochure picture: weather, light and a fitted camera in one click",
   family="scene", panel="FRESING_PT_scene", button="fresing.brochure", guide="brochure", tour=("brochure",),
   pccheck=("scene.sales",), since="0.2.443", workspaces=_WORK + ("lifting",))
fn(id="looks.scheme_from_ral", short="RAL scheme", title="New paint scheme from RAL numbers",
   family="looks", panel="FRESING_PT_schemes", button="fresing.scheme_from_ral", guide="scheme-from-ral",
   tour=("ralscheme",), pccheck=("scene.sales",), since="0.2.443")
fn(id="queue.each_weather", short="Each weather", title="Queue a picture in each weather",
   family="queue", panel="FRESING_PT_weather", button="fresing.queue_weathers", guide="each-weather",
   tour=("eachweather",), pccheck=("scene.sales",), since="0.2.443", workspaces=("offshore", "education"))
fn(id="panel.job_cards", title="Job cards in What's next: a picture, a turntable video, a part that moves",
   family="panel", panel="FRESING_PT_next", button="fresing.job_card", guide="job-cards", tour=("jobcards",),
   pccheck=("scene.sales",), since="0.2.443", workspaces=_WORK + ("lifting",))
fn(id="queue.time_first", short="Time first", title="Every Make says its time first; a long one asks Start / Make it smaller / Cancel",
   family="queue", panel="FRESING_PT_make", button="fresing.make_smaller", guide="time-first", since="0.2.371")
fn(id="queue.start_later", short="Start later", title="Start the queue later", family="queue", panel="FRESING_PT_queue",
   button="fresing.queue_start_later", guide="queue", tour=("startlater",), since="0.2.49",
   changed="0.2.322")                                  # task 0445: Start now says the plan goes; a video can join it
# task 0515 (user tests V9): one queue for the PC – every project's jobs, the later start kept
fn(id="queue.one_queue", short="One queue", title="One render queue for the PC: every project's jobs, one start at 22:00",
   family="queue", panel="FRESING_PT_queue", button="fresing.queue_move", guide="queue-pc", tour=("queue",),
   pccheck=("queue.one_queue",), since="0.2.390")
# task 0567: the graphics card while rendering – load, max temperature, quiet hours, when the queue is done
fn(id="render.pace", short="Graphics card", title="A quieter graphics card: load, max temperature, quiet hours, when the queue is done",
   family="queue", panel="FRESING_PT_queue", button="fresing.queue_pace", guide="render-pace", tour=("render_pace",),
   pccheck=("render.pace",), since="0.2.435")
fn(id="queue.schemes", short="Every scheme", title="Every paint scheme", family="queue", panel="FRESING_PT_queue", fold="fr_queue_schemes",
   button="fresing.queue_schemes", guide="queue", tour=("schemes",), pccheck=("queue.schemes",), since="0.2.60",
   manual_estimate=("use", 600, "switch to each paint scheme and queue its render"))

# ----- Help menu -----
fn(id="help.updates", title="Updates", family="help", panel="TOPBAR_MT_help", button="fresing.update_check",
   guide="updates", pccheck=("updates.check", "updates.safe"), since="0.2.16", changed="0.2.220")
fn(id="help.update_window", short="Update window", title="Update window: from Update now until the new version is "
   "open, a small window of its own says each step – Downloading … 34 of 120 MB, Installing …, Starting again –, and "
   "on a failure what failed and that the old version still works", family="help", panel="TOPBAR_MT_help",
   button="fresing.update_install", guide="update-window", tour=("update_window",), pccheck=("updates.window",),
   since="0.2.446")          # task 0520 (P9)
fn(id="help.allow_online", short="Online access", title="Allow online access: one button where Settings > Updates "
   "and Assets say online access is off – switches on Blender's own setting and keeps it; a company set-up that keeps "
   "the app off line shows who decides instead", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.allow_online", guide="allow-online", tour=("update_window",), pccheck=("online.allow",),
   workspaces=_WORK + ("lifting",), since="0.2.446")      # not the Client view: it changes no preference there          # task 0520 (P8)
fn(id="help.pc_check", title="PC check", family="help", panel="TOPBAR_MT_help", button="fresing.pc_check",
   guide="pc-check", pccheck=("app.start",), since="0.2.24", changed="0.2.320")
fn(id="help.tour", title="Learning hub", family="help", panel="TOPBAR_MT_help", button="fresing.tour_make",
   guide="tour", pccheck=("tour.make_1", "tour.make_2", "tour.make_3", "tour.make_4", "tour.make_5",
                             "tour.make_6"), since="0.2.47", changed="0.2.370")
fn(id="help.tour_test", short="Test the app",
   title="Test the app – OK / Problem…: the Learning hub with OK, Problem and notes; Go shows the look and makes the file, "
         "Find stop no.", family="help", panel="TOPBAR_MT_help", button="fresing.tour_test", guide="tour-test",
   pccheck=("tour.go_shows",), since="0.2.370")
fn(id="help.demo", title="Demo project: Vessel in a wind park", family="help", panel="TOPBAR_MT_help",
   button="fresing.demo_project", guide="demo", tour=("demo",), pccheck=("demo.cancel",), since="0.2.68",
   changed="0.2.329")
fn(id="help.demo_kits", title="Demo kits: add a demo project from a zip, make it, remove it", family="help",
   panel="TOPBAR_MT_help", button="fresing.demo_kit_add", guide="demo-kits", pccheck=("demo.kit",), since="0.2.178",
   workspaces=_WORK + ("lifting",))          # not in the Client view: a kit is code that runs in the app
fn(id="help.start_here", headline=True, title="Fresing menu: Learning hub, What's new, guide, checks in one place", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.tour_take", guide="start-here", tour=("start_here",),
   pccheck=("app.start_here",), since="0.2.155", changed="0.2.197")
fn(id="help.welcome", short="Welcome", title="Welcome for a new user: take the Learning hub", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.welcome", guide="welcome", tour=("start_here",), pccheck=("app.start_here",), since="0.2.155")
fn(id="help.first_setup", headline=True, short="Set up again",
   title="First-start set-up: your work, your PC, your company's set-up file and folders, the Learning hub "
         "(Fresing > Set up again…)", family="help", panel="TOPBAR_MT_fresing", button="fresing.first_setup",
   guide="first-start", tour=("start_here",), pccheck=("app.first_setup", "app.window_place"), since="0.2.235", changed="0.2.368",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))     # not the Client view: greyed there
# task 0519 (user tests P1, P2, P4, P10, P11)
fn(id="help.joined_workspace", short="Joined workspace", title="Two or more kinds of work ticked at the first start: one workspace with just those "
   "joined (\"Sales + Animator\"), saved as your own; the House Planner scene on the last page", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.first_setup", guide="joined-workspace",
   pccheck=("app.first_start_view",), since="0.2.368", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="help.text_size", short="Text size", title="Text size on a big screen: 100, 125 or 150 %, asked once",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.first_setup", guide="text-size",
   pccheck=("app.first_start_view",), since="0.2.368", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="help.view_whole", short="Whole model", title="Show the whole model: the view frames the model, not the "
   "surroundings – also a double-click of the middle mouse button, and Home outside Full access", family="help",
   panel="VIEW3D_HT_header", button="fresing.view_whole", guide="whole-model", tour=("whole_model",),
   pccheck=("app.first_start_view", "app.view_nav"), since="0.2.368", changed="0.2.424")
# task 0564: the mouse does it; its button is the header's Show the whole model (the way back), which the Client view's
# lock allows (a click on it counts for help.view_whole, the first entry naming it)
fn(id="help.view_pointer", short="Zoom at pointer", title="Zoom and turn where the pointer is: the mouse wheel "
   "zooms into the part under the pointer without stopping, a middle-mouse drag turns about it",
   family="help", panel="VIEW3D_HT_header", button="fresing.view_whole", guide="view-pointer", tour=("whole_model",),
   pccheck=("app.view_nav",), since="0.2.426", changed="0.2.463")      # task 0525: Settings > General > View switches it off
fn(id="help.whats_new", headline=True, short="What's new", title="What's new after an update, with an update of the Learning hub's new and changed lesson models",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.whats_new", guide="whats-new-start",
   tour=("start_here",), pccheck=("app.start_here",), since="0.2.155")
fn(id="help.show_panel", short="Show the panel", title="Show the Fresing panel", family="help", panel="VIEW3D_HT_header",
   button="fresing.show_panel", guide="panel-gone", tour=("panel_back",), pccheck=("app.layout",), since="0.2.150")
fn(id="help.blender_editors", headline=True, short="Blender editors", title="Blender's Outliner and Properties hidden; Fresing > Show Blender's editors brings "
   "them back; a solid side panel", family="help", panel="TOPBAR_MT_fresing", button="fresing.blender_editors",
   guide="blender-editors", pccheck=("app.editors",), since="0.2.179")
fn(id="help.quiet_window", headline=True, short="Quiet window", title="A quiet window: the 3D view header, top bar, "
   "start-up screen and File > New without Blender's editing parts", family="help", panel="VIEW3D_HT_header",
   button="fresing.blender_all", guide="quiet-window", pccheck=("app.quiet",), since="0.2.184", changed="0.2.286",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))     # not the Client view: greyed there
fn(id="help.blender_all", short="All of Blender", title="Fresing > Show all of Blender / Back to the Fresing window", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.blender_all", guide="quiet-window", pccheck=("app.quiet",),
   since="0.2.184", changed="0.2.286", workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0367: the top-bar menus File, Render, Window, Help and the side panel's Blender tabs (study 0222 package C)
fn(id="help.quiet_menus", short="Shorter menus", title="Shorter top-bar menus (File, Render, Window, Help with a "
   "sub-menu Blender) and only the Fresing tab in the side panel outside Full access; the app's Render menu in Full "
   "access too (Blender's under Render > Blender)", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.blender_all", guide="quiet-menus", pccheck=("app.menus",),
   since="0.2.270", changed="0.2.286", workspaces=("cnc", "offshore", "product", "education", "lifting"))

# task 0253: Blender's keys outside Full access, F12 / Ctrl+F12, the right-click menu (study 0222 package B)
fn(id="help.blender_keys", short="Blender keys", title="Blender's keys that delete or change parts do nothing outside Full "
   "access; F12 / Ctrl+F12 render with the app (also in Full access)", family="help", panel="VIEW3D_HT_header",
   button="fresing.key_render",
   guide="keys-and-right-click", tour=("keys",), pccheck=("app.keys",), since="0.2.202", changed="0.2.300",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="help.right_click", headline=True, short="Right-click menu", title="Right-click on a part: a short Fresing menu "
   "(zoom to it, show in the tree, hide, show only, label here, add joint here)", family="help",
   panel="VIEW3D_HT_header", button="fresing.view_menu", guide="keys-and-right-click", tour=("keys",),
   pccheck=("app.keys",), since="0.2.202", changed="0.2.286")
fn(id="settings.keys", headline=True, short="Keys", title="Keys: every key of the app in one list – moving the view, "
   "selecting, Fresing's own, Blender's –, search, change Fresing's own keys (kept over a restart), a printable key "
   "sheet; Fresing > Keys…", family="help", panel="TOPBAR_MT_fresing", button="fresing.keys", guide="keys",
   tour=("keys_tab",), pccheck=("settings.keys",), lesson="basics_view:2", since="0.2.256")          # task 0295

fn(id="usage.my_usage", title="My usage: what you use, time per stage (only while you use the app), time saved (estimate)",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.usage_window", guide="my-usage", tour=("usage",),
   pccheck=("app.usage",), since="0.2.158", changed="0.2.201")
fn(id="help.settings", headline=True, short="Settings", title="Fresing Settings: all of the app's settings in one "
   "window with tabs (General, Side panel, Lessons, Backups, Updates, My usage, About)", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.settings", guide="settings", tour=("settings",),
   pccheck=("app.settings", "settings.kept"), since="0.2.201", changed="0.2.206")
fn(id="help.windows", headline=True, short="Function windows", title="Function windows: Make a crane, Save as my own "
   "workspace, the PC check and the other forms open in a window of their own that stays open while you work, can go "
   "onto another screen and opens again where it was", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.learn_lessons", guide="function-windows", tour=("lessons",), pccheck=("app.windows",),
   since="0.2.217")
fn(id="settings.colours", short="Colours", title="Colours: the app colour – Fresing Green, Blue, Violet, Blender blue "
   "or your own – for the picked rows, ticks, blue buttons and Make's icons, and the highlight colour of what the app "
   "points at in the model (a clicked joint's parts, the lessons); Back to Fresing Green or your company's colour",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.settings", guide="colours",
   tour=("colours",), pccheck=("settings.colours",), since="0.2.367")           # task 0477a
fn(id="settings.joint_arrows", short="Joint arrows", title="Joint arrows: how a clicked joint's arrow looks – both "
   "ways with the travel limits or a curved arrow with its range (the start), the line or ring of before, solid 3D "
   "arrows, a travel bar; a dark edge, fainter behind parts, a label with the name and value, the size",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.settings", guide="joint-arrows",
   tour=("joint",), pccheck=("motion.joint_arrows",), since="0.2.379", changed="0.2.436")       # tasks 0502, 0551h
fn(id="settings.part_show", short="Row's parts look", title="Show a row's parts: how a clicked list row shows its "
   "parts in the view, per kind of list – tint + edges, edges only, tint only, see-through, rest faded (Structure: "
   "selection); Reset to standard", family="help", panel="TOPBAR_MT_fresing", button="fresing.settings",
   guide="part-show", tour=("joint",), pccheck=("view.part_show",), since="0.2.404")        # task 0476a
fn(id="view.part_show", short="Row's parts", title="A clicked list row shows its parts in the view – a picture, never "
   "a selection: tinted with their edges (fainter behind other parts), a label at the top, a short pulse; very big rows "
   "as boxes; Esc ends it", family="motion", panel="FRESING_PT_joints", button="fresing.part_show_clear",
   guide="part-show", tour=("joint",), pccheck=("view.part_show",), since="0.2.404")        # task 0476a
fn(id="view.part_rows", short="List shows parts", title="A click on a row of a list shows its parts in the view: "
   "paint groups, sorting rules, search results, welds, cylinders, lead motions, steps, hoses, cables, drums, tracks, "
   "way covers, cuts, cranes and loads, visibility sets, labels, bits and tools … – each kind of list in its own look "
   "(paint groups: edges only, so the paint stays true); 2 Structure still selects", family="looks",
   panel="FRESING_PT_looks", button="fresing.part_show_clear", guide="part-rows", tour=("group_parts",), pccheck=("view.part_rows",),
   since="0.2.416", changed="0.2.445")          # tasks 0476b, 0476c (the zoom icon on the clicked row)
fn(id="settings.locations", short="Locations", title="Locations: folders for STEP models, logos, materials, rule "
   "sets, templates … of your company, your department and your own, each item with its badge; one set-up file "
   "(.frsetup) brings a company's folders and settings", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.settings", guide="locations", tour=("locations",), pccheck=("settings.locations",),
   since="0.2.210")
fn(id="settings.assets_update", short="Pack update", title="Fresing assets pack update: Fresing Settings > Updates "
   "offers a newer pack with its size – Download, every file checked, put in place at the next start (Install.bat "
   "brings the pack with a new install; projects keep their looks)", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.settings", guide="assets-update", tour=("assets_update",), pccheck=("assets.update",),
   since="0.2.304")           # task 0358
fn(id="settings.exports", short="Export places", title="Export places: where pictures, videos and 3D pages go – next "
   "to the project, Pictures, a company share –, the default, and also a copy to a second place", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.settings", guide="export-places", tour=("locations",),
   pccheck=("settings.locations",), since="0.2.210")

fn(id="settings.assets", short="Assets pack", title="Fresing assets pack: Settings > Assets shows whether the pack is "
   "on this PC – version, size, place, licence –, Check the pack reads every file, and the switch \"Use the Fresing "
   "assets pack for new projects\" (for a slow PC or for testing; opened projects keep their looks)", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.settings", guide="assets-pack", tour=("assets_tab",),
   pccheck=("assets.pack",), since="0.2.294")           # task 0357
fn(id="settings.libraries", short="Libraries", title="Libraries by address: Settings > Assets lists the asset "
   "libraries a company, a supplier or a partner offers on the web – each with its number of assets and the date of its "
   "listing, or \"offline – N on this PC\" –; + Add a library… checks an address before it adds it, a switch and Remove "
   "per library; Blender's own Online Essentials is switched off once, so a start without internet shows no red line",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.settings", guide="libraries-by-address",
   tour=("libraries_tab",), pccheck=("libraries.start",), since="0.2.377")       # task 0506
fn(id="scene.add_own", short="Add my own", title="+ Add my own…: a 360° photo (.exr / .hdr), an environment or a "
   "prop (.blend) of your own into Mine, or your department's or company's folder, in one click – it shows in the "
   "lists at once (badge Mine …), with an asset.json beside it; a .blend's pictures come along. Keep… copies a "
   "downloaded asset of a library the same way; a company set-up file can switch online sources off",
   family="scene", panel="FRESING_PT_scene", button="fresing.library_add_own", guide="add-my-own",
   tour=("add_own",), pccheck=("libraries.keep",), since="0.2.389",
   workspaces=_WORK + ("lifting",))          # task 0507; not the Client view: it never adds files
fn(id="help.travel_check", short="Travel check", title="Before a web 3D page or a project copy leaves your PC: assets "
   "whose licence does not allow passing them on are listed – Leave them out, Replace by a grey box or Export anyway; "
   "File > Save Copy… gets the same check", family="help", panel="TOPBAR_MT_file", button="fresing.save_copy",
   guide="travel-check", pccheck=("libraries.travel_check",), since="0.2.399",
   workspaces=_WORK + ("lifting",))          # task 0512; not the Client view: it saves no copy
fn(id="scene.assets", short="Assets window", title="The Assets window: Materials, Environments, 360° photos and Props "
   "in one window – Fresing's own first, then the libraries by address, Company, Department and Mine; a search on this "
   "PC, pictures with a source and a licence badge, a download mark for what is not on this PC yet; Use puts it in (a prop at its "
   "real size, a wrong unit named with Make it 1:1), Keep… keeps a download; picture strips under Background & "
   "surroundings and Props for scale with the last used", family="scene", panel="FRESING_PT_scene",
   button="fresing.materials", guide="assets-window", tour=("asset_picker",), pccheck=("assets.picker",),
   since="0.2.425", workspaces=_WORK + ("lifting",))          # task 0508 (Sales: its own list)
fn(id="scene.overhead_crane", short="Overhead crane", title="Overhead crane made by the app: a bridge crane from its "
   "span, runway, rail height and capacity (single or double girder), with joints for bridge, trolley and hoist and "
   "a rope that follows the hook, a colour per section (bridge, trolley, hook block, runway), a pendant or a radio "
   "remote – shown in the Learning hub; its maker window follows", family="scene",
   panel="TOPBAR_PT_fresing_lead", button="fresing.lead_play", guide="overhead-crane", tour=("overhead_crane",),
   pccheck=("scene.overhead_crane",), since="0.2.465")       # task 0617 (the maker: 0619 / 0623)
fn(id="scene.poly_haven", short="Poly Haven", title="Poly Haven in the Assets window: its 360° photos (1k · 2k · 4k), "
   "textures as materials at their real size and models as props – labelled \"from Poly Haven\", CC0; its list read "
   "at most once a day, searched on this PC, a file downloaded only on Use or Keep…; nothing asked with online access "
   "off or a company set-up that switches online sources off", family="scene", panel="FRESING_PT_scene",
   button="fresing.polyhaven_resolution", guide="poly-haven", tour=("poly_haven",), pccheck=("assets.poly_haven",),
   since="0.2.433", workspaces=_WORK + ("lifting",))          # task 0509
fn(id="looks.texture_folder", short="Texture folder", title="Materials > Add my own: a texture folder… – a folder of "
   "pictures (colour, roughness, normal, height, AO, metal) becomes a material in Mine, box-mapped at the real size you "
   "give once", family="looks", panel="FRESING_PT_looks", button="fresing.library_add_texture", guide="texture-folder",
   tour=("poly_haven",), pccheck=("assets.poly_haven",), since="0.2.433",
   workspaces=_WORK + ("lifting",))          # task 0509 (owner 0550 P2 (a))
fn(id="scene.blendkit", short="Blendkit", title="Blendkit in the Assets window: a line under the Source list – Get… "
   "opens Blendkit's own page where you install their add-on and sign in with your own account, Open shows their "
   "panel (search, drag and drop) – and what you download from them shows up in the window as \"Blendkit (on this "
   "PC)\" with the licence their file gives; a company's set-up file can hide it", family="scene",
   panel="FRESING_PT_scene", button="fresing.blendkit_get", guide="blendkit", pccheck=("libraries.blendkit",),
   since="0.2.437", workspaces=_WORK + ("lifting",))          # task 0511
fn(id="looks.use_new", short="New looks", title="Use the new Fresing looks: two small pictures from the "
   "camera – now and with the new looks – and the list of what changes; OK saves a backup first and changes the "
   "project as one undo step, every group keeping its own colour, wear, rust and Adjust; also brings a newer pack "
   "version in", family="help", panel="TOPBAR_MT_fresing", button="fresing.assets_use_new", guide="use-new-looks",
   tour=("assets_use_new",), pccheck=("assets.use_new",), since="0.2.307", workspaces=("cnc", "offshore", "product", "education", "lifting"))   # task 0359
fn(id="settings.graphics", headline=True, short="Graphics card", title="Always the graphics card: NVIDIA, AMD or Intel "
   "Arc before the processor's built-in graphics – for the window and for renders; a calm notice with Show me how when "
   "not; Settings > General > Graphics", family="help", panel="TOPBAR_MT_fresing", button="fresing.gpu_how",
   guide="graphics-card", pccheck=("pc.gpu",), since="0.2.221")       # task 0296
fn(id="help.fr_mark", short="Fr mark", title="The Fr mark at the left of the top bar: About Fresing Render, "
   "Fresing Settings and Blender's own menu", family="help", panel="TOPBAR_MT_fresing_mark", button="fresing.about",
   guide="fr-mark", tour=("fr_mark",), pccheck=("app.fr_mark",), since="0.2.209")
fn(id="usage.profiles", title="Profiles: your workspace with the favourites bar and hides as one file", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.usage_export", guide="usage-profiles", pccheck=("app.usage",),
   since="0.2.158", changed="0.2.181")

fn(id="help.backups", headline=True, short="Backups", title="Automatic backups every few minutes (1–30) next to the "
   "project or in a folder you pick, each labelled; Fresing > Restore a backup… puts one back", family="help", panel="TOPBAR_MT_fresing", button="fresing.backups_window",
   guide="backups", tour=("backups",), pccheck=("backups.makes_one",), lesson="basics_app:6", since="0.2.187", changed="0.2.463",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))     # not the Client view: greyed there
fn(id="help.project_names", short="Project names", title="Saving a new project proposes its first model's name; Save "
   "As proposes \"name (1)\", selected to type over", family="help", panel="TOPBAR_MT_file", button="fresing.save",
   guide="saving", pccheck=("files.name",), since="0.2.233")
fn(id="help.newer_project", short="Newer projects", title="A project saved by a newer Fresing Render opens to look at "
   "only: a plain message, Save is off, nothing in it is lost", family="help", panel="TOPBAR_MT_file",
   button="fresing.save", guide="newer-project", pccheck=("project.newer",), since="0.2.264", changed="0.2.373")
fn(id="help.save_in_use", short="Colleague's file", title="Save never writes over a project a colleague has open "
   "(\"In use by …\"): Save As… keeps your changes; Blender's own Save when closing is refused too", family="help",
   panel="TOPBAR_MT_file", button="fresing.save", guide="save-in-use", pccheck=("project.in_use_save",),
   since="0.2.299")
fn(id="help.open_read_only", short="Read-only", title="Open read-only: a project a colleague has open is looked at, "
   "never saved over (\"Read-only – open by jan on PC-7\"); Save As… makes your own copy", family="help",
   panel="FRESING_PT_left_quick", button="fresing.open_read_only", guide="open-read-only",
   pccheck=("project.read_only",), since="0.2.373")
fn(id="help.app_layout", short="App layout back", title="Started without the Fresing Render layout (a cube, Blender's "
   "splash – after Blender's own crash box's Restart): the left panel says so, Open Fresing Render starts the app again; "
   "New project opens the Fresing start", family="help", panel="FRESING_PT_app_layout", button="fresing.open_app_layout",
   guide="plain-blender", pccheck=("panel.app_layout",), since="0.2.442")      # task 0563
fn(id="help.tools", short="One shortcut", title="One shortcut only: self-test, PC check and the app's Tools folder in Fresing > Tools and checks",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.open_app_folder", guide="tools-and-checks",
   pccheck=("app.tools",), since="0.2.167")

fn(id="help.about", short="About", title="About Fresing Render: version, licence, third-party licences, offline", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.about", guide="about-licences", pccheck=("app.licences",),
   since="0.2.162")

# ---------------------------------------------------------------------------
# keeping the lists in step (the precheck runs this; no Blender)
# ---------------------------------------------------------------------------

ID = re.compile(r"[a-z0-9_]+\.[a-z0-9_]+\Z")
VERSION = re.compile(r"\d+\.\d+\.\d+\Z")


def guide_anchors(text: str) -> list:
    """The anchors of docs/USER-GUIDE.md (``<a id="..."></a>``), in order (a duplicate shows twice)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)        # the notes for the chats are not the guide
    return re.findall(r'<a id="([^"]+)"></a>', text)


def problems(functions=None, *, anchors=None, stops=None, lines=None, panels=None, folds=None, operators=None,
             props=None, texts=None, lessons=None, lesson_steps=None, duplicates=None) -> list:
    """Plain sentences, one per thing out of step; [] = all fine.

    anchors: the guide's anchors; stops: the tour's stop ids; lines: the PC check's Full line ids; panels: the side
    panels' class names; folds: the fold ids; operators: the operator ids; props: the property names the panels draw;
    texts: the source the button texts must appear in; lessons: {"crane": number of steps}; lesson_steps: {"crane":
    [the function id each step teaches]} (task 0230). An argument left None is not checked (``read_repo`` gives them
    all)."""
    funcs = FUNCTIONS if functions is None else functions
    items = list(funcs.values()) if isinstance(funcs, dict) else list(funcs)
    out = []
    seen = set()
    known = {f.id for f in items}
    for key, ids in TASK_WORKSPACES.items() if functions is None else ():   # task 0294: only real functions
        for fid in ids:
            if fid not in known:
                out.append(f"workspace '{key}': '{fid}' is not a function id (TASK_WORKSPACES in "
                           "fresing_render/core/functions.py)")
    for d in (DUPLICATES if duplicates is None else duplicates):
        out.append(f"{d}: two entries have this id in fresing_render/core/functions.py (ids must be unique)")
    for f in items:
        if f.id in seen:
            out.append(f"{f.id}: two entries have this id in fresing_render/core/functions.py (ids must be unique)")
        seen.add(f.id)
        if not ID.match(f.id):
            out.append(f"{f.id}: an id is area.name in small letters (like joints.rotate)")
        if f.family not in FAMILIES:
            out.append(f"{f.id}: family '{f.family}' is not one of {', '.join(FAMILIES)}")
        if not f.title:
            out.append(f"{f.id}: give it a title (the owner's word for it)")
        for key in f.workspaces:
            if key not in WORKSPACE_KEYS:
                out.append(f"{f.id}: workspace '{key}' is not one of {', '.join(WORKSPACE_KEYS)} (a misspelt key "
                           "hides the function in that workspace)")
        if not f.since:
            out.append(f"{f.id}: no since= version: write since=\"<the version it comes in>\" in its entry in "
                       "fresing_render/core/functions.py (What's new lists it after an update, task 0199)")
        elif not VERSION.match(f.since):
            out.append(f"{f.id}: since '{f.since}' is not a version like 0.2.47")
        if f.changed and not VERSION.match(f.changed):
            out.append(f"{f.id}: changed '{f.changed}' is not a version like 0.2.47")
        if len(f.short) > SHORT_MAX:
            out.append(f"{f.id}: short '{f.short}' is longer than {SHORT_MAX} characters (the favourites bar cuts it)")
        if f.headline and not f.since:
            out.append(f"{f.id}: headline=True needs a since= version")
        est = f.manual_estimate
        if est and not (len(est) == 3 and est[0] in ("use", "part") and isinstance(est[1], (int, float))
                        and est[1] > 0 and isinstance(est[2], str) and est[2]):
            out.append(f"{f.id}: manual_estimate is (\"use\" or \"part\", seconds > 0, \"what you would do by hand\")")
        if not (f.button or f.prop):
            out.append(f"{f.id}: no button or setting for a lesson to point at (button= or prop=)")
        if panels is not None and f.panel not in panels and f.panel not in MENUS:
            out.append(f"{f.id}: unknown panel '{f.panel}' (a FRESING_PT_… class in blender/ui*.py, or "
                       f"{' / '.join(MENUS)})")
        if folds is not None and f.fold and f.fold not in folds:
            out.append(f"{f.id}: unknown fold '{f.fold}' (the idname of a fold(...) in blender/ui*.py)")
        if operators is not None and f.button and f.button not in operators:
            out.append(f"{f.id}: unknown button '{f.button}' (no operator has this bl_idname)")
        if props is not None and f.prop and f.prop not in props:
            out.append(f"{f.id}: unknown setting '{f.prop}' (no panel draws a property of this name)")
        if texts is not None and f.text and f'"{f.text}"' not in texts:
            out.append(f"{f.id}: the button text '{f.text}' is not in the app's code (copy it from the panel)")
        if anchors is not None:
            if not f.guide:
                out.append(f"{f.id}: no guide anchor (guide=; add <a id=\"…\"></a> above its section in "
                           "docs/USER-GUIDE.md)")
            elif f.guide not in anchors:
                out.append(f"{f.id}: the guide has no anchor '{f.guide}' (add <a id=\"{f.guide}\"></a> above its "
                           "section in docs/USER-GUIDE.md)")
        if stops is not None:
            out += [f"{f.id}: no tour stop '{t}'" for t in f.tour if t not in stops]
        if lines is not None:
            out += [f"{f.id}: no PC-check Full line '{p}'" for p in f.pccheck if p not in lines]
        if lessons is not None and f.lesson:
            name, _, k = f.lesson.partition(":")
            if name not in lessons or not k.isdigit() or not 1 <= int(k) <= lessons[name]:
                out.append(f"{f.id}: lesson step '{f.lesson}' does not exist")
            elif lesson_steps is not None and name in lesson_steps and lesson_steps[name][int(k) - 1] != f.id:
                out.append(f"{f.id}: lesson step '{f.lesson}' teaches '{lesson_steps[name][int(k) - 1]}', not this "
                           "function: link the step that teaches it (lesson=\"<lesson>:<step>\")")
    if lesson_steps is not None:
        ids = {f.id for f in items}
        for name, fids in lesson_steps.items():
            for k, fid in enumerate(fids, 1):
                if fid not in ids:
                    out.append(f"lesson '{name}' step {k}: the function '{fid}' is not in "
                               "fresing_render/core/functions.py")
    if stops is not None:
        named = {t for f in items for t in f.tour}
        out += [f"tour stop '{s}' is named by no entry: add it to the tour=() of its function in "
                "fresing_render/core/functions.py" for s in stops if s not in named]
    if lines is not None:
        named = {p for f in items for p in f.pccheck}
        out += [f"PC-check line '{p}' is named by no entry: add it to the pccheck=() of its function in "
                "fresing_render/core/functions.py" for p in lines if p not in named]
    if anchors is not None:
        anchors = list(anchors)
        for a in sorted({a for a in anchors if anchors.count(a) > 1}):
            out.append(f"the guide has the anchor '{a}' twice (docs/USER-GUIDE.md): give one another id")
        named = {f.guide for f in items}
        out += [f"guide section '{a}' is named by no entry: add one in fresing_render/core/functions.py (or add it "
                "to READING there if it is only reading)" for a in dict.fromkeys(anchors)
                if a not in named and a not in READING]
    return out


def guide_link(fid: str, base: str = "guide/") -> str:
    """The website's link for a function id in media.json (``functions: [...]``)."""
    return f"{base}#{FUNCTIONS[fid].guide}"


# ---------------------------------------------------------------------------
# what the list is checked against, read from the repository (no Blender)
# ---------------------------------------------------------------------------

def _src(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _strings(node) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def read_repo(root: str) -> dict:
    """Everything ``problems`` checks against, read from a checkout: the keyword arguments of ``problems``."""
    pkg = os.path.join(root, "fresing_render")
    out = {"anchors": guide_anchors(_src(os.path.join(root, "docs", "USER-GUIDE.md")))}
    from . import tour_files                          # task 0585d3: tour.py + one file per set in tour_sets/
    out["stops"] = [i for i, _s in tour_files.stops(os.path.join(pkg, "blender"))]
    lines = []
    for name in ("checks.py", "heavy.py"):
        path = os.path.join(pkg, "pccheck", name)
        if not os.path.isfile(path):
            continue
        for node in ast.walk(ast.parse(_src(path))):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for d in node.decorator_list:
                if not (isinstance(d, ast.Call) and getattr(d.func, "id", "") == "line" and d.args):
                    continue
                modes = d.args[3] if len(d.args) >= 4 else None
                for k in d.keywords:
                    if k.arg == "modes":
                        modes = k.value
                names = {n.id for n in ast.walk(modes) if isinstance(n, ast.Name)} if modes is not None else {"F"}
                if "F" in names and _strings(d.args[0]):
                    lines.append(_strings(d.args[0]))
    out["lines"] = lines
    panels, folds, operators, props, texts = set(), set(), set(), set(), []
    for path in sorted(glob.glob(os.path.join(pkg, "**", "*.py"), recursive=True)):
        src = _src(path)
        texts.append(src)
        tree = ast.parse(src)
        ui = os.path.basename(path).startswith("ui")
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                if ui and node.name.startswith("FRESING_PT_"):
                    panels.add(node.name)
                for s in node.body:
                    if (isinstance(s, ast.Assign) and len(s.targets) == 1
                            and getattr(s.targets[0], "id", "") == "bl_idname"):
                        v = _strings(s.value)
                        if v and v.startswith("fresing."):
                            operators.add(v)
            elif ui and isinstance(node, ast.Call):
                name = getattr(node.func, "id", "") or getattr(node.func, "attr", "")
                if name == "fold" and len(node.args) >= 2 and _strings(node.args[1]):
                    folds.add(_strings(node.args[1]))
                elif name in ("prop", "prop_search") and len(node.args) >= 2 and _strings(node.args[1]):
                    props.add(_strings(node.args[1]))
    out.update(panels=panels, folds=folds, operators=operators, props=props, texts="\n".join(texts))
    out["lesson_steps"] = read_lessons(os.path.join(pkg, "blender", "lessons"))
    out["lessons"] = {k: len(v) for k, v in out["lesson_steps"].items()}
    return out


def read_lessons(folder: str) -> dict:
    """The lessons in ``blender/lessons/*.py`` without Blender: {lesson id: [the function id of each step]} – read
    from ``Lesson("<id>", …, [Step("<function id>", …), …])`` (task 0230)."""
    out = {}
    for path in sorted(glob.glob(os.path.join(folder, "*.py"))):
        for node in ast.walk(ast.parse(_src(path))):
            if not (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Lesson" and node.args
                    and _strings(node.args[0])):
                continue
            steps = next((a for a in node.args if isinstance(a, ast.List)), None)
            for k in node.keywords:
                if k.arg == "steps" and isinstance(k.value, ast.List):
                    steps = k.value
            fids = []
            for st in (steps.elts if steps is not None else []):
                if isinstance(st, ast.Call) and getattr(st.func, "id", "") == "Step" and st.args:
                    fids.append(_strings(st.args[0]) or "?")
            out[_strings(node.args[0])] = fids
    return out
