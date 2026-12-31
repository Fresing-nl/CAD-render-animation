"""The functions of the family "panel" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import _WORK, fn

# ----- the side panel itself (task 0062) -----
fn(id="panel.workspace", order=10, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, title="Workspaces: show only the functions a kind of work needs", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="workspaces", tour=("workspace",), pccheck=("panel.workspaces",),
   lesson="basics_app:4", since="0.2.152", changed="0.2.226")
fn(id="panel.colleague_workspace", short="Colleague's file", order=20, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="A colleague's project opens in your own workspace, and says so once",
   family="panel", panel="FRESING_PT_workspace", button="fresing.workspace_theirs", guide="colleague-project",
   pccheck=("workspace.round3",), since="0.2.259", changed="0.2.292")
fn(id="panel.families", order=30, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Functions in this project: families on and off", family="panel",
   panel="FRESING_PT_workspace", button="fresing.family_toggle", guide="families", tour=("workspace",), pccheck=("panel.workspaces",),
   since="0.2.152", changed="0.2.258")
fn(id="panel.own_workspaces", order=40, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Your own workspaces, shared as files", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_save", guide="own-workspaces", pccheck=("panel.workspaces",),
   since="0.2.152", changed="0.2.197")
fn(id="panel.client_view", order=50, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, title="Client view: the project locked against changes", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="client-view", tour=("workspace",), pccheck=("panel.workspaces",),
   since="0.2.152", changed="0.2.323")   # task 0449: Unlock…, File menu, no hub
fn(id="panel.client_unlock", short="Unlock", order=60, title="Unlock…: the one way out of the Client view, after \"Leave the customer view?\"",
   family="panel", panel="TOPBAR_MT_fresing", button="fresing.client_unlock", guide="client-unlock",
   pccheck=("panel.client_unlock",), workspaces=("client",), since="0.2.323", changed="0.2.439")   # task 0449 (owner's pick P1)
fn(id="panel.client_pin", short="Client PIN", order=65, title="Client view with a PIN: Unlock… asks for four digits (kept while the app runs)",
   family="panel", panel="FRESING_PT_workspace", button="fresing.client_pin_set", guide="client-pin",
   pccheck=("app.client_pin",), since="0.2.585")   # task 0733 – no tour stop: the real-app test and the PC check run it
fn(id="panel.addon_guard", short="Add-on warning", order=66, title="A code add-on on: a warning at start, and the Client view stays off",
   family="panel", panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="client-addons",
   pccheck=("panel.addon_guard",), since="0.2.613")   # task 0783 – no tour stop: the real-app test and the PC check run it
# task 0781 – no tour stops: a second program does the asking; the real-app test and the PC check run them
fn(id="panel.ai_level", short="AI level", order=67, title="What AI may see of this project: No AI, Text only, Text and pictures",
   family="panel", panel="FRESING_PT_workspace", button="fresing.ai_level", guide="ai-level",
   pccheck=("panel.ai_link",), since="0.2.743")
fn(id="panel.ai_apps", short="AI apps", order=68, title="Let an AI app on this PC, such as Claude Desktop, look at the project and propose changes",
   family="panel", panel="FRESING_PT_workspace", button="fresing.settings", guide="ai-apps",
   pccheck=("panel.ai_link",), since="0.2.743")
# task 0294: Essentials as the start, the task workspaces, favourites on top of the drop-down
fn(id="panel.essentials", short="Essentials", order=70, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, title="Essentials: where a new user starts – a first picture and a simple motion",
   family="panel", panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="essentials", tour=("workspace",),
   pccheck=("workspace.essentials",), lesson="ws_essentials:1", since="0.2.226")
fn(id="panel.task_workspaces", short="Job workspaces", order=80, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Workspaces for one job: Sales, Quick render, Animator, Reviewer", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="task-workspaces", tour=("workspace",),
   pccheck=("workspace.essentials",), lesson="ws_sales:1", since="0.2.226")
fn(id="panel.more_workspaces", short="More workspaces", order=90, title="Workspaces for one job, round 3: Welding, Machine builder, Video producer, Houses",
   family="panel", panel="FRESING_PT_workspace", button="fresing.workspace_pick", guide="more-workspaces",
   tour=("workspace_welding",), pccheck=("workspace.round3",), lesson="ws_welding:1", since="0.2.242")
fn(id="panel.workspace_stars", order=100, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Favourite workspaces: a star puts them on top of the list", family="panel",
   panel="FRESING_PT_workspace", button="fresing.workspace_star", guide="workspace-stars",
   pccheck=("workspace.essentials",), since="0.2.226")
fn(id="panel.sections", order=110, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, title="Sections start folded; section tabs; Ctrl+click", family="panel",
   panel="FRESING_PT_tabs", button="fresing.panel_tab", guide="sections", tour=("workspace",), lesson="basics_app:3", since="0.2.152", changed="0.2.197")
fn(id="panel.next", order=120, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="What's next card", family="panel", panel="FRESING_PT_next", button="fresing.next_hide",
   guide="whats-next", since="0.2.152", changed="0.2.318")
fn(id="panel.make", short="Make window", order=130, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Make: every picture, video and 3D page, each in a window of its own", family="panel",
   panel="FRESING_PT_make", button="fresing.make_window", guide="make", tour=("make",), pccheck=("panel.two",),
   lesson="basics_app:5", since="0.2.152", changed="0.2.223")
fn(id="make.parts_list", order=150, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Parts list", title="Parts list (CSV): every different part with its count, group, "
   "material and mass, for Excel", family="panel", panel="FRESING_PT_make", button="fresing.parts_list",
   guide="parts-list", tour=("parts_list",), pccheck=("make.parts_list",), since="0.2.430", changed="0.2.559",
   manual_estimate=("part", 2.0, "typing a part's name, count and material into a spreadsheet"))
fn(id="make.instructions", order=155, task_ws=('essentials', 'sales', 'builder'), short="Instructions",
   title="Assembly instructions (PDF): a picture per step of a Realistic take-apart and each step's parts",
   family="panel", panel="FRESING_PT_make", button="fresing.instructions", guide="assembly-instructions",
   tour=("assembly_instructions",), pccheck=("make.instructions",), since="0.2.482", changed="0.2.735",
   manual_estimate=("use", 1800.0, "step sheets drawn by hand: a picture, balloons and a part list per step"))
fn(id="panel.setup_window", order=160, task_ws=('animator', 'builder'), title="Set-up window: a CNC mill or a mechanism one step at a time", family="panel",
   panel="FRESING_PT_setup", button="fresing.setup_window", guide="setup-window", tour=("setup",),
   since="0.2.152", workspaces=("cnc", "offshore", "product", "education"), changed="0.2.368")   # 0519: Done closes
fn(id="usage.favourites", order=170, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Favourites bar: your most used buttons on top", family="panel",
   panel="FRESING_PT_favourites", button="fresing.usage_go", guide="favourites", tour=("usage",),
   pccheck=("app.usage",), since="0.2.158", changed="0.2.204")      # task 0278: folds, kept over a restart
fn(id="usage.declutter", order=180, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Offer to hide what you never use", family="panel", panel="FRESING_PT_favourites",
   button="fresing.usage_declutter", guide="declutter", tour=("usage",), pccheck=("app.usage",), since="0.2.158",
   changed="0.2.368")                                  # task 0519: after 3 starts, not 10
fn(id="usage.tidy", order=190, short="Hide unused…", title="Hide what I don't use…: the panels you did not use lately, hidden at any time",
   family="panel", panel="FRESING_PT_workspace", button="fresing.usage_tidy", guide="tidy-up", tour=("usage",),
   pccheck=("app.first_start_view",), since="0.2.368")             # task 0519 (user tests P3)

# task 0481a: the side panel's look
fn(id="panel.side_look", order=200, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Side panel look", title="The side panel's look: steps as lighter bars with a green edge, "
   "their functions as darker rows with a green ›, an open function framed with a green line down its left, folds with "
   "a green arrow and a dashed line to their end; one function of a step open at a time", family="panel",
   panel="FRESING_PT_tabs", button="fresing.panel_toggle", guide="side-look", tour=("side_look",), pccheck=("panel.side_look",), since="0.2.440")

# task 0260: two panels – the left panel, the Learning hub's switch
fn(id="panel.left", short="Left panel", order=220, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), headline=True, title="The left panel: Live preview, Build & play, Workspace, Learning hub, Favourites, "
   "What's next – the steps alone on the right", family="panel", panel="FRESING_PT_left_quick", button="fresing.left_fold",
   guide="left-panel", pccheck=("panel.two", "panel.folds"), lesson="basics_app:2", since="0.2.197", changed="0.2.204")

# task 0208: learn as you go
fn(id="learn.question", short="Learn question", order=240, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Learn what you never use: show it in the guide or the Learning hub, or list it for later",
   family="panel", panel="FRESING_PT_favourites", button="fresing.learn_show", guide="learn-as-you-go",
   tour=("learn",), pccheck=("app.learning",), since="0.2.160", changed="0.2.232")
fn(id="learn.next", short="Next to learn", order=260, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Next to learn: one quiet suggestion a session on the What's next card", family="panel",
   panel="FRESING_PT_next", button="fresing.learn_next", guide="next-to-learn", tour=("learn",),
   pccheck=("app.learning",), since="0.2.160", changed="0.2.197")
fn(id="panel.job_cards", short="Job cards", order=2580, task_ws=('essentials',), title="Job cards in What's next: a picture, a turntable video, a part that moves",
   family="panel", panel="FRESING_PT_next", button="fresing.job_card", guide="job-cards", tour=("jobcards",),
   pccheck=("scene.sales",), since="0.2.443", workspaces=_WORK + ("lifting",))
