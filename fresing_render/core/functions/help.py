"""The functions of the family "help" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import _WORK, fn

fn(id="settings.side_look", order=210, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Side panel ticks", title="Side panel settings: One function open at a time (opening "
   "a function folds the one open before) and Lines and shaded rows (off: plain boxes, for a slow PC)", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.settings", guide="side-look", tour=("side_look",),
   pccheck=("panel.side_look",), since="0.2.440")
fn(id="learn.hub", order=230, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Learning hub", title="Learning hub: View, Show me or Build it yourself in one click", family="help",
   panel="FRESING_PT_hub", button="fresing.hub_mode", guide="learning-hub", pccheck=("panel.two",), lesson="ws_education:2", since="0.2.197", changed="0.2.555")
fn(id="learn.list", short="Learning list", order=250, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="My learning list: guide, Learning hub and done, ticked by itself after use on 3 days",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.learn_window", guide="learning-list", tour=("learn",),
   pccheck=("app.learning",), since="0.2.160", changed="0.2.197")

# ----- learning: lessons on the sample projects (task 0230) -----
fn(id="learn.window", order=270, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Learn", headline=True, title="Learn: sample projects to View, Show me or Build it yourself", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.learn_lessons", guide="learn", tour=("lessons",),
   pccheck=("app.lessons",), since="0.2.189", changed="0.2.197")
fn(id="learn.practice", order=275, short="Practice path", title="Practice path: the lessons to do in order before you set "
   "up a machine of your own, the minutes each takes and a tick when you finished it in Build it yourself", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.learn_lessons", guide="learn-practice-path", tour=("lessons",),
   pccheck=("app.lesson_winch_film",), since="0.2.599")
fn(id="learn.fresing_projects", order=280, short="Fresing projects", title="Fresing projects: learning projects of the Fresing assets pack, opened as a copy",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.learn_project", text="Open a copy", guide="learn-fresing-projects",
   pccheck=("assets.small",), since="0.2.293")
fn(id="learn.show_me", order=290, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Show me", title="Show me: the app does each step of a lesson", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.learn_start", text="Show me", guide="learn-show-me", tour=("lessons",), pccheck=("app.lessons",),
   since="0.2.189", changed="0.2.317")
fn(id="learn.build", order=300, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Build it", title="Build it yourself: a lesson that waits until you did each step", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.learn_start", text="Build it yourself", guide="learn-build",
   tour=("lessons",), pccheck=("app.lessons",), since="0.2.189", changed="0.2.317")

# task 0537c: one search inside the app (the guide's own rules, task 0537a)
fn(id="help.search", order=310, short="Search", headline=True, title="Search the app: functions, the user guide and the lessons "
   "in one window – Go there, Show me, Guide; Fresing > Search… or the Learning hub's field", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.search", guide="app-search", tour=("search",), pccheck=("app.search",),
   since="0.2.428", changed="0.2.541")

# ----- Help menu -----
fn(id="help.updates", order=2640, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Updates", family="help", panel="TOPBAR_MT_help", button="fresing.update_check",
   guide="updates", pccheck=("updates.check", "updates.safe"), since="0.2.16", changed="0.2.220")
fn(id="help.update_window", order=2650, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Update window", title="Update window: from Update now until the new version is "
   "open, a small window of its own says each step – Downloading … 34 of 120 MB, Installing …, Starting again –, and "
   "on a failure what failed and that the old version still works", family="help", panel="TOPBAR_MT_help",
   button="fresing.update_install", guide="update-window", tour=("update_window",), pccheck=("updates.window",),
   since="0.2.446")          # task 0520 (P9)
fn(id="help.allow_online", order=2660, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Online access", title="Allow online access: one button where Settings > Updates "
   "and Assets say online access is off – switches on Blender's own setting and keeps it; a company set-up that keeps "
   "the app off line shows who decides instead", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.allow_online", guide="allow-online", tour=("update_window",), pccheck=("online.allow",),
   workspaces=_WORK + ("lifting",), since="0.2.446")      # not the Client view: it changes no preference there          # task 0520 (P8)
fn(id="help.pc_check", order=2670, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="PC check", family="help", panel="TOPBAR_MT_help", button="fresing.pc_check",
   guide="pc-check", pccheck=("app.start",), since="0.2.24", changed="0.2.320")
fn(id="help.tour", order=2680, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Learning hub", family="help", panel="TOPBAR_MT_help", button="fresing.tour_make",
   guide="tour", pccheck=("tour.make_1", "tour.make_2", "tour.make_3", "tour.make_4", "tour.make_5",
                             "tour.make_6"), since="0.2.47", changed="0.2.370")
fn(id="help.tour_test", order=2690, short="Test the app",
   title="Test the app – OK / Problem…: the Learning hub with OK, Problem and notes; Go shows the look and makes the file, "
         "Find stop no.", family="help", panel="TOPBAR_MT_help", button="fresing.tour_test", guide="tour-test",
   pccheck=("tour.go_shows",), since="0.2.370")
fn(id="help.demo", order=2700, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Demo project: Vessel in a wind park", family="help", panel="TOPBAR_MT_help",
   button="fresing.demo_project", guide="demo", tour=("demo",), pccheck=("demo.cancel",), since="0.2.68",
   changed="0.2.685")
fn(id="help.demo_kits", order=2710, title="Demo kits: add a demo project from a zip, make it, remove it", family="help",
   panel="TOPBAR_MT_help", button="fresing.demo_kit_add", guide="demo-kits", pccheck=("demo.kit",), since="0.2.178",
   workspaces=_WORK + ("lifting",))          # not in the Client view: a kit is code that runs in the app
fn(id="help.demo_kit_films", order=2715, short="Kit films queued", title="Demo kits: the kit's films wait in this PC's render queue after Make",
   family="help", panel="TOPBAR_MT_help", button="fresing.demo_project", guide="kit-films", pccheck=("demo.kit",),
   since="0.2.602", workspaces=_WORK + ("lifting",))     # task 0769: the films a kit's last stage put in the queue
fn(id="help.start_here", short="Start here", order=2720, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, title="Fresing menu: Learning hub, What's new, guide, checks in one place", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.tour_take", guide="start-here", tour=("start_here",),
   pccheck=("app.start_here",), since="0.2.155", changed="0.2.197")
fn(id="help.welcome", order=2730, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Welcome", title="Welcome for a new user: take the Learning hub", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.welcome", guide="welcome", tour=("start_here",), pccheck=("app.start_here",), since="0.2.155")
fn(id="help.first_setup", order=2740, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Set up again",
   title="First-start set-up: your work, your PC, your company's set-up file and folders, the Learning hub "
         "(Fresing > Set up again…)", family="help", panel="TOPBAR_MT_fresing", button="fresing.first_setup",
   guide="first-start", tour=("start_here",), pccheck=("app.first_setup", "app.window_place"), since="0.2.235", changed="0.2.555",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))     # not the Client view: greyed there
# task 0519 (user tests P1, P2, P4, P10, P11)
fn(id="help.joined_workspace", order=2750, short="Joined workspace", title="Two or more kinds of work ticked at the first start: one workspace with just those "
   "joined (\"Sales + Animator\"), saved as your own; the House Planner scene on the last page", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.first_setup", guide="joined-workspace",
   pccheck=("app.first_start_view",), since="0.2.368", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="help.text_size", order=2760, short="Text size", title="Text size on a big screen: 100, 125 or 150 %, asked once",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.first_setup", guide="text-size",
   pccheck=("app.first_start_view",), since="0.2.368", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="help.view_whole", order=2770, short="Whole model", title="Show the whole model: the view frames the model, not the "
   "surroundings – also a double-click of the middle mouse button, and Home outside Full access", family="help",
   panel="VIEW3D_HT_header", button="fresing.view_whole", guide="whole-model", tour=("whole_model",),
   pccheck=("app.first_start_view", "app.view_nav"), since="0.2.368", changed="0.2.538")
# task 0564: the mouse does it; its button is the header's Show the whole model (the way back), which the Client view's
# lock allows (a click on it counts for help.view_whole, the first entry naming it)
fn(id="help.view_pointer", order=2780, short="Zoom at pointer", title="Zoom and turn where the pointer is: the mouse wheel "
   "zooms into the part under the pointer without stopping, a middle-mouse drag turns about it",
   family="help", panel="VIEW3D_HT_header", button="fresing.view_whole", guide="view-pointer", tour=("whole_model",),
   pccheck=("app.view_nav", "app.view_heals"), since="0.2.426", changed="0.2.579")      # task 0525: Settings > General > View switches it off
# task 0553b: the row Part · Sub · 1 · 2 · 3 · Top beside the breadcrumb of the picked part, and Page Up / Page Down
fn(id="help.pick_row", order=2785, short="Pick level", title="What a click picks: the row Part · Sub · 1 · 2 · 3 · Top in the "
   "3D view's header, the breadcrumb of the picked part, Page Up / Page Down one level up / down – kept for you",
   family="help", panel="VIEW3D_HT_header", button="fresing.pick_step", guide="pick-row", tour=("pick_row",),
   pccheck=("app.pick_row",), since="0.2.481", workspaces=("cnc", "offshore", "product", "education", "lifting", "client"))
fn(id="help.whats_new", order=2790, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="What's new", title="What's new after an update, with an update of the Learning hub's new and changed lesson models",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.whats_new", guide="whats-new-start",
   tour=("start_here",), pccheck=("app.start_here",), since="0.2.155")
fn(id="help.show_panel", order=2800, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Show the panel", title="Show the Fresing panel", family="help", panel="VIEW3D_HT_header",
   button="fresing.show_panel", guide="panel-gone", tour=("panel_back",), pccheck=("app.layout",), since="0.2.150")
fn(id="help.blender_editors", order=2810, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Blender editors", title="Blender's Outliner and Properties hidden; Fresing > Show Blender's editors brings "
   "them back; a solid side panel", family="help", panel="TOPBAR_MT_fresing", button="fresing.blender_editors",
   guide="blender-editors", pccheck=("app.editors",), since="0.2.179")
fn(id="help.quiet_window", order=2820, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Quiet window", title="A quiet window: the 3D view header, top bar, "
   "start-up screen and File > New without Blender's editing parts", family="help", panel="VIEW3D_HT_header",
   button="fresing.blender_all", guide="quiet-window", pccheck=("app.quiet",), since="0.2.184", changed="0.2.286",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))     # not the Client view: greyed there
fn(id="help.blender_all", order=2830, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="All of Blender", title="Fresing > Show all of Blender / Back to the Fresing window", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.blender_all", guide="quiet-window", pccheck=("app.quiet",),
   since="0.2.184", changed="0.2.286", workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0647: the Blender switch (study 0297, owner's picks; only with Settings > Colours > Show the Blender switch on)
fn(id="help.blender_switch", order=2835, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Blender switch", title="The Blender switch: a pill Fresing Render | Blender at the top "
   "bar's right end – one click shows all of Blender, one click brings the Fresing window back (Settings > Look > "
   "Show the Blender switch, or the first start's I already know Blender)", family="help",
   panel="TOPBAR_HT_upper_bar", button="fresing.blender_switch", guide="blender-switch", tour=("blender_switch",),
   pccheck=("app.switch",), since="0.2.472", workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0367: the top-bar menus File, Render, Window, Help and the side panel's Blender tabs (study 0222 package C)
fn(id="help.quiet_menus", order=2840, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Shorter menus", title="Shorter top-bar menus (File, Render, Window, Help with a "
   "sub-menu Blender) and only the Fresing tab in the side panel outside Full access; the app's Render menu in Full "
   "access too (Blender's under Render > Blender)", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.blender_all", guide="quiet-menus", pccheck=("app.menus",),
   since="0.2.270", changed="0.2.286", workspaces=("cnc", "offshore", "product", "education", "lifting"))

# task 0253: Blender's keys outside Full access, F12 / Ctrl+F12, the right-click menu (study 0222 package B)
fn(id="help.blender_keys", order=2850, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Blender keys", title="Blender's keys that delete or change parts do nothing outside Full "
   "access; F12 / Ctrl+F12 render with the app (also in Full access)", family="help", panel="VIEW3D_HT_header",
   button="fresing.key_render",
   guide="keys-and-right-click", tour=("keys",), pccheck=("app.keys",), since="0.2.202", changed="0.2.300",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="help.right_click", order=2860, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Right-click menu", title="Right-click on a part: a short Fresing menu "
   "(find it in the lists, zoom to it, hide, show only, label here, add joint here)", family="help",
   panel="VIEW3D_HT_header", button="fresing.view_menu", guide="keys-and-right-click", tour=("keys",),
   pccheck=("app.keys",), since="0.2.202", changed="0.2.484")
fn(id="view.find_in", order=2865, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Find in", title="Right-click a part > Find in: every "
   "place the app knows it – Structure, its paint group, painted faces, the joints that move or carry it, and every "
   "list (welds, hoses, cables, labels, steps …); one click picks its row and shows its parts", family="help",
   panel="VIEW3D_HT_header", button="fresing.find_in_go", guide="find-in", tour=("find_in",),
   pccheck=("view.find_in",), since="0.2.484")          # task 0658 (Stress line: stress.find_in)
fn(id="settings.keys", order=2870, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Keys", title="Keys: every key of the app in one list – moving the view, "
   "selecting, Fresing's own, Blender's –, search, change Fresing's own keys (kept over a restart), a printable key "
   "sheet; Fresing > Keys…", family="help", panel="TOPBAR_MT_fresing", button="fresing.keys", guide="keys",
   tour=("keys_tab",), pccheck=("settings.keys",), lesson="basics_view:2", since="0.2.256")          # task 0295

fn(id="help.units", order=2875, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Units", title="Units: Metric or Imperial for "
   "your screen, or your own named set; a unit and decimals per kind of measurement, decimal comma or point, kn or kt; "
   "a project's Units for outputs; Fresing > Units", family="help", panel="TOPBAR_MT_fresing", button="fresing.units_use",
   guide="units", tour=("units_tab",), pccheck=("app.units",), since="0.2.480", changed="0.2.582")  # task 0536b, 0705

fn(id="help.units_org", order=2877, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Company units", title="Company units: a company's or "
   "department's unit presets from its set-up file, read-only with their badge, Copy to mine; its standard for whoever "
   "has not chosen and for a new project's Units for outputs", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.units_copy", guide="units-organisation", tour=("units_tab",),
   pccheck=("app.units",), since="0.2.506")  # task 0536c
# (task 0705, review 0668 A 14: the organisation's presets are checked inside the PC check's app.units)

fn(id="usage.my_usage", short="My usage", order=2880, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="My usage: what you use, time per stage (only while you use the app), time saved (estimate)",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.usage_window", guide="my-usage", tour=("usage",),
   pccheck=("app.usage",), since="0.2.158", changed="0.2.201")
fn(id="help.settings", order=2890, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Settings", title="Fresing Settings: all of the app's settings in one "
   "window with tabs (General, Side panel, Lessons, Backups, Updates, My usage, About)", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.settings", guide="settings", tour=("settings",),
   pccheck=("app.settings", "settings.kept"), since="0.2.201", changed="0.2.206")
fn(id="help.windows", order=2900, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Function windows", title="Function windows: Make a crane, Save as my own "
   "workspace, the PC check and the other forms open in a window of their own that stays open while you work, can go "
   "onto another screen and opens again where it was", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.learn_lessons", guide="function-windows", tour=("lessons",), pccheck=("app.windows",),
   since="0.2.217")
fn(id="settings.look", order=2905, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Look", title="Look: Dark, Fresing Light (light grey panels, black "
   "text) or Follow Windows (light or dark as Windows' own apps, looked at every 10 seconds); kept for you, never in a "
   "project", family="help", panel="TOPBAR_MT_fresing", button="fresing.look_use", guide="look", tour=("look",),
   pccheck=("look.modes",), since="0.2.513")                                     # task 0549b
fn(id="settings.colours", order=2910, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Colours", title="Colours: the app colour – Fresing Green, Blue, Violet, Blender blue "
   "or your own – for the picked rows, ticks, blue buttons and Make's icons, and the highlight colour of what the app "
   "points at in the model (a clicked joint's parts, the lessons); Back to Fresing Green or your company's colour",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.settings", guide="colours",
   tour=("colours",), pccheck=("settings.colours",), since="0.2.367")           # task 0477a
fn(id="settings.joint_arrows", order=2920, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Joint arrows", title="Joint arrows: how a clicked joint's arrow looks – both "
   "ways with the travel limits or a curved arrow with its range (the start), the line or ring of before, solid 3D "
   "arrows, a travel bar; a dark edge, fainter behind parts, a label with the name and value, the size",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.settings", guide="joint-arrows",
   tour=("joint",), pccheck=("motion.joint_arrows",), since="0.2.379", changed="0.2.436")       # tasks 0502, 0551h
fn(id="settings.part_show", order=2930, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Row's parts look", title="Show a row's parts: how a clicked list row shows its "
   "parts in the view, per kind of list – tint + edges, edges only, tint only, see-through, rest faded (Structure: "
   "selection); Reset to standard", family="help", panel="TOPBAR_MT_fresing", button="fresing.settings",
   guide="part-show", tour=("joint",), pccheck=("view.part_show",), since="0.2.404")        # task 0476a
fn(id="settings.locations", order=2960, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Locations", title="Locations: folders for STEP models, logos, materials, rule "
   "sets, templates … of your company, your department and your own, each item with its badge; one set-up file "
   "(.frsetup) brings a company's folders and settings", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.settings", guide="locations", tour=("locations",), pccheck=("settings.locations",),
   since="0.2.210")
fn(id="settings.assets_update", order=2970, short="Pack update", title="Fresing assets pack update: Fresing Settings > Updates "
   "offers a newer pack with its size – Download, every file checked, put in place at the next start (Install.bat "
   "brings the pack with a new install; projects keep their looks)", family="help", panel="TOPBAR_MT_fresing",
   button="fresing.settings", guide="assets-update", tour=("assets_update",), pccheck=("assets.update",),
   since="0.2.304")           # task 0358
fn(id="settings.exports", order=2980, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Export places", title="Export places: where pictures, videos and 3D pages go – next "
   "to the project, Pictures, a company share –, the default, and also a copy to a second place", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.settings", guide="export-places", tour=("locations",),
   pccheck=("settings.locations",), since="0.2.210")

fn(id="settings.assets", order=2990, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Assets pack", title="Fresing assets pack: Settings > Assets shows whether the pack is "
   "on this PC – version, size, place, licence –, Check the pack reads every file, and the switch \"Use the Fresing "
   "assets pack for new projects\" (for a slow PC or for testing; opened projects keep their looks)", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.settings", guide="assets-pack", tour=("assets_tab",),
   pccheck=("assets.pack",), since="0.2.294")           # task 0357
fn(id="settings.libraries", order=3000, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Libraries", title="Libraries by address: Settings > Assets lists the asset "
   "libraries a company, a supplier or a partner offers on the web – each with its number of assets and the date of its "
   "listing, or \"offline – N on this PC\" –; + Add a library… checks an address before it adds it, a switch and Remove "
   "per library; Blender's own Online Essentials is switched off once, so a start without internet shows no red line",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.settings", guide="libraries-by-address",
   tour=("libraries_tab",), pccheck=("libraries.start",), since="0.2.377")       # task 0506
fn(id="help.travel_check", order=3020, short="Travel check", title="Before a web 3D page or a project copy leaves your PC: assets "
   "whose licence does not allow passing them on are listed – Leave them out, Replace by a grey box or Export anyway; "
   "File > Save Copy… gets the same check", family="help", panel="TOPBAR_MT_file", button="fresing.save_copy",
   guide="travel-check", tour=("travel_check",), pccheck=("libraries.travel_check",), since="0.2.399",
   workspaces=_WORK + ("lifting",))          # task 0512; not the Client view: it saves no copy
fn(id="help.close_ask", order=3025, short="Save first?", title="Save changes before closing?: asked before New project, Open or Quit with unsaved work",
   family="help", panel="TOPBAR_MT_file", button="fresing.close_ask", guide="close-ask",
   since="0.2.587", workspaces=_WORK + ("lifting",))          # task 0560 (0668 D 6), listed by task 0727
fn(id="looks.use_new", order=3070, short="New looks", title="Use the new Fresing looks: two small pictures from the "
   "camera – now and with the new looks – and the list of what changes; OK saves a backup first and changes the "
   "project as one undo step, every group keeping its own colour, wear, rust and Adjust; also brings a newer pack "
   "version in", family="help", panel="TOPBAR_MT_fresing", button="fresing.assets_use_new", guide="use-new-looks",
   tour=("assets_use_new",), pccheck=("assets.use_new",), since="0.2.307", workspaces=("cnc", "offshore", "product", "education", "lifting"))   # task 0359
fn(id="settings.graphics", order=3080, headline=True, short="Graphics card", title="Always the graphics card: NVIDIA, AMD or Intel "
   "Arc before the processor's built-in graphics – for the window and for renders; a calm notice with Show me how when "
   "not; Settings > General > Graphics", family="help", panel="TOPBAR_MT_fresing", button="fresing.gpu_how",
   guide="graphics-card", pccheck=("pc.gpu",), since="0.2.221")       # task 0296
fn(id="help.fr_mark", order=3090, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Fr mark", title="The Fr mark at the left of the top bar: About Fresing Render, "
   "Fresing Settings and Blender's own menu", family="help", panel="TOPBAR_MT_fresing_mark", button="fresing.about",
   guide="fr-mark", tour=("fr_mark",), pccheck=("app.fr_mark",), since="0.2.209")
fn(id="usage.profiles", short="Profiles", order=3100, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Profiles: your workspace with the favourites bar and hides as one file", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.usage_export", guide="usage-profiles", pccheck=("app.usage",),
   since="0.2.158", changed="0.2.181")

fn(id="help.backups", order=3110, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, short="Backups", title="Automatic backups every few minutes (1–30) next to the "
   "project or in a folder you pick, each labelled; Fresing > Restore a backup… puts one back", family="help", panel="TOPBAR_MT_fresing", button="fresing.backups_window",
   guide="backups", tour=("backups",), pccheck=("backups.makes_one", "backups.after_a_crash", "backups.opens_first"), lesson="basics_app:6", since="0.2.187", changed="0.2.730",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))     # not the Client view: greyed there
fn(id="help.project_names", order=3120, short="Project names", title="Saving a new project proposes its first model's name; Save "
   "As proposes \"name (1)\", selected to type over", family="help", panel="TOPBAR_MT_file", button="fresing.save",
   guide="saving", pccheck=("files.name",), since="0.2.233")
fn(id="help.newer_project", order=3130, short="Newer projects", title="A project saved by a newer Fresing Render opens to look at "
   "only: a plain message, Save is off, nothing in it is lost", family="help", panel="TOPBAR_MT_file",
   button="fresing.save", guide="newer-project", pccheck=("project.newer",), since="0.2.264", changed="0.2.373")
fn(id="help.save_in_use", order=3140, short="Colleague's file", title="Save never writes over a project a colleague has open "
   "(\"In use by …\"): Save As… keeps your changes; Blender's own Save when closing is refused too", family="help",
   panel="TOPBAR_MT_file", button="fresing.save", guide="save-in-use", pccheck=("project.in_use_save",),
   since="0.2.299")
fn(id="help.open_read_only", order=3150, short="Read-only", title="Open read-only: a project a colleague has open is looked at, "
   "never saved over (\"Read-only – open by jan on PC-7\"); Save As… makes your own copy", family="help",
   panel="FRESING_PT_left_quick", button="fresing.open_read_only", guide="open-read-only",
   pccheck=("project.read_only",), since="0.2.373")
fn(id="help.app_layout", order=3160, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="App layout back", title="Started without the Fresing Render layout (a cube, Blender's "
   "splash – after Blender's own crash box's Restart): right after a crash the app opens again by itself, "
   "else the left panel says so and Open Fresing Render starts it; New project opens the Fresing start", family="help", panel="FRESING_PT_app_layout", button="fresing.open_app_layout",
   guide="plain-blender", pccheck=("panel.app_layout",), since="0.2.442", changed="0.2.637")      # task 0563
fn(id="help.tools", order=3170, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="One shortcut", title="One shortcut only: self-test, PC check and the app's Tools folder in Fresing > Tools and checks",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.open_app_folder", guide="tools-and-checks",
   pccheck=("app.tools",), since="0.2.167")

fn(id="help.speed", order=3175, common=True, short="Speed recorder", title="Record what is slow in the view or the menus",
   family="help", panel="TOPBAR_MT_fresing", button="fresing.speed", guide="speed-recorder",
   tour=("speed_recorder",), pccheck=("app.speed",), since="next")

fn(id="help.about", order=3180, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="About", title="About Fresing Render: version, licence, third-party licences, offline", family="help",
   panel="TOPBAR_MT_fresing", button="fresing.about", guide="about-licences", pccheck=("app.licences",),
   since="0.2.162")
