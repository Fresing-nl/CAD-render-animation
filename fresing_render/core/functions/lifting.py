"""The functions of the family "lifting" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

# ----- 8 Lifting plan (task 0201, Lifting lane L4) -----
_LIFT = ("lifting",)

fn(id="lifting.first_use", order=1720, title="Lifting plan: the planning-aid line, I understand", family="lifting",
   panel="FRESING_PT_lifting", button="fresing.lifting_understand", guide="lifting-first-use", since="0.2.156",
   workspaces=_LIFT)
fn(id="lifting.place", order=1730, short="Place a crane", title="Place a crane from the lifting library", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.lifting_place", guide="lifting-place", tour=("lifting_place",),
   pccheck=("lifting.place", "lifting.place_numbers", "lifting.hooks", "lifting.mobile_look", "lifting.crawlers", "lifting.truck_cranes"), lesson="ws_lifting:2", since="0.2.156", changed="0.2.689",
   workspaces=_LIFT)     # task 0687: much quicker beside a big model; 0807a: real hooks; 0807b: mobile cranes; 0807c: crawler cranes in detail; 0807d: the knuckle-boom cranes made again
fn(id="lifting.from_hook", order=1731, short="Crane from hook", title="Find the crane from its hook on a machine",
   family="lifting", panel="FRESING_PT_lifting", button="fresing.crane_from_hook", guide="built-in-crane",
   tour=("crawler_hook",), pccheck=("lifting.carry",), since="0.2.758", workspaces=_LIFT)
fn(id="lifting.fold", order=1732, short="Folding crane", title="Rig a folding crane",
   family="lifting", panel="FRESING_PT_lifting", button="fresing.crane_fold", guide="built-in-crane",
   tour=("crawler_hook",), pccheck=("lifting.fold",), since="0.2.758", workspaces=_LIFT)
fn(id="lifting.carry", order=1733, short="Carry a part", title="Carry a part from pickup to release",
   family="lifting", panel="FRESING_PT_lifting", button="fresing.crane_carry", guide="carry-part",
   tour=("lifting_path",), pccheck=("lifting.carry",), since="0.2.758", workspaces=_LIFT)
fn(id="lifting.setup", order=1740, short="Crane pose", title="Crane pose and chart set-up (counterweight, outrigger spread)", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.lifting_setup_value", guide="lifting-setup",
   tour=("lifting_place",), pccheck=("lifting.place",), since="0.2.156", workspaces=_LIFT)
fn(id="lifting.crane_road", order=1745, short="Crane on road", title="Ready for the road: an all-terrain crane rolls, steers and crabs",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.crane_road", guide="crane-road",
   tour=("crane_road",), pccheck=("motion.vehicle_presets",), since="0.2.682", changed="0.2.753", workspaces=_LIFT)     # task 0847b
fn(id="lifting.crane_arrive", order=1747, short="Crane arrives", title="Drives in and sets up: an all-terrain crane's arrival as one animation",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.crane_arrive", guide="crane-arrive",
   tour=("crane_arrival",), pccheck=("motion.crane_arrival",), since="0.2.753", workspaces=_LIFT)     # task 0847f
fn(id="lifting.crane_setup", order=1750, short="Own crane", title="Set up your own crane: joints, hook, masses, load chart, Save", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.crane_setup", guide="lifting-own-crane",
   tour=("crane_setup",), pccheck=("lifting.setup",), since="0.2.161", changed="0.2.528", workspaces=_LIFT)
fn(id="lifting.load", order=1760, title="The load: parts or a box, its mass and contingency", family="lifting",
   panel="FRESING_PT_lifting_load", button="fresing.lifting_load_selected", guide="lifting-load",
   tour=("lifting_cog",), pccheck=("lifting.hook",), since="0.2.156", changed="0.2.548", workspaces=_LIFT)
fn(id="lifting.cog", order=1770, short="CoG marker", title="Centre of gravity marker (computed or set by hand)", family="lifting",
   panel="FRESING_PT_lifting_load", button="fresing.lifting_cog_move", guide="lifting-cog", tour=("lifting_cog",),
   pccheck=("lifting.hook",), since="0.2.156", workspaces=_LIFT)
fn(id="lifting.hook", order=1780, short="Hook to here", title="Hook to here and the crane use at the hook", family="lifting",
   panel="FRESING_PT_lifting_hook", button="fresing.lifting_hook_here", guide="lifting-hook",
   tour=("lifting_hook",), pccheck=("lifting.hook", "lifting.ground"), since="0.2.156", changed="0.2.354",
   workspaces=_LIFT)

fn(id="lifting.rig", order=1790, short="Lift points", title="Rigging: lift points, sling set, shackles, spreader", family="lifting",
   panel="FRESING_PT_lifting_rigging", button="fresing.lifting_points_find", guide="lifting-rigging",
   tour=("lifting_rig", "lifting_spreader"), pccheck=("lifting.hang",), since="0.2.192", workspaces=_LIFT)
fn(id="lifting.hang", order=1800, short="Hang on the hook", title="Hang the load on the hook: tilt, leg angles and forces, C2–C4",
   family="lifting", panel="FRESING_PT_lifting_rigging", button="fresing.lifting_hang", guide="lifting-hang",
   tour=("lifting_rig", "lifting_spreader"), pccheck=("lifting.hang", "lifting.ground", "lifting.in_hook", "lifting.gear_real", "lifting.slings_real"),
   since="0.2.192", changed="0.2.728", workspaces=_LIFT)     # tasks 0825a / b: the gear and the slings as they are made
fn(id="lifting.reeve", order=1810, short="Reeve the rope", title="The hoist rope in its falls over head and block sheaves, line pull",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.lifting_reeve", guide="lifting-reeve",
   tour=("lifting_rig",), pccheck=("lifting.reeve",), since="0.2.192", changed="0.2.663", workspaces=_LIFT)
fn(id="lifting.hook_choice", order=1812, short="Two hooks", title="A loader crane's two hooks: the rope's own and the one fixed "
   "to the boom's end, picked by the load", family="lifting", panel="FRESING_PT_lifting_equipment", prop="hook_choice",
   guide="lifting-two-hooks", tour=("lifting_two_hooks",), pccheck=("lifting.two_hooks",), since="0.2.663", workspaces=_LIFT)
fn(id="lifting.load_swings", order=1811, short="Crane load swing", title="The load of a crane of the lifting plan swings when "
   "the crane starts, stops or slews: None, Calm or Lively; the plan's numbers stay those of the still load", family="lifting",
   panel="FRESING_PT_lifting_equipment", prop="load_swing", guide="lifting-load-swings", tour=("load_swings",),
   pccheck=("lifting.load_swings",), since="0.2.702", workspaces=_LIFT)     # task 0803b (the tour shows it on an overhead crane)
# task 0858b: cranes on a ship's deck
fn(id="lifting.deck_crane", order=1813, short="Crane on a deck", title="A crane on a ship's deck: it stands on the vessel you "
   "click, moves with her and counts its angles from her stern; also a crane of the vessel's own model", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.crane_adopt", guide="deck-cranes",
   tour=("deck_cranes", "ship_own_cranes"), pccheck=("lifting.deck_cranes", "lifting.ship_own_cranes"), since="0.2.685",
   workspaces=_LIFT)
fn(id="lifting.no_go", order=1814, short="No-go areas", title="Slew and no-go areas of a crane, proposed from what "
   "stands on the ship", family="lifting", panel="FRESING_PT_lifting_equipment", fold="fr_lifting_areas",
   button="fresing.lifting_areas_propose", guide="deck-crane-areas", tour=("deck_crane_areas",),
   pccheck=("lifting.deck_cranes",), since="0.2.685", workspaces=_LIFT)
fn(id="lifting.winch", order=1815, short="Winch numbers", title="A crane's winch: rope speed, acceleration, reaction time, its "
   "modes, off-lead and side-lead limits; charts per wave height", family="lifting", panel="FRESING_PT_lifting_equipment",
   prop="hs", guide="deck-crane-winch", pccheck=("lifting.deck_cranes",), since="0.2.685", workspaces=_LIFT)
fn(id="lifting.winch_sea", order=1817, short="Winch at sea", title="A crane's winch against the ship's motion: Off, Passive, "
   "Active or Constant tension, over the seabed or another deck", family="lifting", panel="FRESING_PT_lifting_equipment",
   button="fresing.lifting_sea_mode", guide="winch-at-sea", tour=("winch_sea",), pccheck=("lifting.winch_sea",),
   since="0.2.694", workspaces=_LIFT)
fn(id="lifting.ship_checks", order=1819, short="Checks at sea", title="A ship crane's checks along the path: chart at sea, rope "
   "lean, winch speed, left at the hook, peak weight, load's swing", family="lifting",
   panel="FRESING_PT_lifting_path", button="fresing.lifting_path_check", guide="ship-crane-checks", tour=("ship_checks",),
   pccheck=("lifting.ship_checks",), since="0.2.728", workspaces=_LIFT)
fn(id="lifting.multi_sea", order=1818, short="Cranes at sea", title="A load on two cranes at sea: both on one vessel, or "
   "on a vessel and a quay, with how far the two sides move against each other", family="lifting",
   panel="FRESING_PT_lifting_rigging", button="fresing.multi_window", guide="multi-crane-sea", tour=("multi_sea",),
   pccheck=("lifting.multi_sea",), since="0.2.704", workspaces=_LIFT)
fn(id="lifting.a_frame", order=1816, short="A-frame", title="An A-frame: load per tilt angle, Hold the hook's height",
   family="lifting", panel="FRESING_PT_lifting_equipment", prop="hold", guide="a-frame",
   tour=("deck_cranes", "ship_own_cranes"), pccheck=("lifting.deck_cranes", "lifting.ship_own_cranes"), since="0.2.685",
   workspaces=_LIFT)
fn(id="lifting.gear", order=1820, short="Lifting gear", title="The Lifting gear window: cards, the set as nodes, the "
   "lifting points clicked on the load, Put on the load", family="lifting", panel="FRESING_PT_lifting_rigging",
   button="fresing.gear_window", guide="lifting-gear-window", tour=("lifting_gear",),
   pccheck=("lifting.gear_window", "lifting.gear_fold", "lifting.beams_real"), since="0.2.419", changed="0.2.755",
   workspaces=_LIFT)   # task 0546; 0825c: beams and hoists as built; 0548: alike legs folded "× 4"; task 0689: 3 / 4 legs as the plan's C3

fn(id="lifting.heave_unit", order=1821, short="Heave unit", title="A passive heave unit (a gas spring) between the hook "
   "and the load: three sample sizes or your own numbers, drawn as far out as the load pulls it",
   family="lifting", panel="FRESING_PT_lifting_rigging", button="fresing.gear_window", guide="lifting-heave-unit",
   tour=("lifting_heave",), pccheck=("lifting.heave_unit",), since="0.2.675", workspaces=_LIFT)   # task 0858g

fn(id="lifting.wrap", order=1822, short="Round a part", title="Slings round a part: a choke or basket round a pipe "
   "or beam, the spot clicked on the part, Put on the load, hung on the hook", family="lifting",
   panel="FRESING_PT_lifting_rigging", button="fresing.gear_window", guide="lifting-wrap", tour=("lifting_wrap",),
   pccheck=("lifting.wrap",), since="0.2.500", changed="0.2.557",
   workspaces=_LIFT)   # tasks 0604a–f; task 0689: rounded corners, the basket's use

fn(id="lifting.wrap_spreader", order=1823, short="From a spreader", title="Slings round a part, hung from a spreader: Put on the load, then hung on the hook",
   family="lifting", panel="FRESING_PT_lifting_rigging", button="fresing.gear_window", guide="lifting-wrap-spreader",
   tour=("lifting_wrap_spreader",), pccheck=("lifting.wrap_spreader",), since="0.2.590",
   workspaces=_LIFT)   # tasks 0655a–d

fn(id="lifting.sling_table", order=1826, short="Sling colours", title="A company's own sling colours and sizes: a table "
   "of round and web slings, chains and wire ropes saved in the Lifting equipment folder, the Size and Length picked in the Lifting gear window",
   family="lifting", panel="FRESING_PT_lifting_rigging", button="fresing.sling_tables", guide="lifting-sling-table",
   tour=("lifting_sling_table", "lifting_steel"), pccheck=("lifting.sling_table", "lifting.steel_table"), since="0.2.627",
   changed="0.2.736", workspaces=_LIFT)   # tasks 0657a–e

fn(id="lifting.wrap_across", order=1824, short="Two padeyes", title="One sling under a part, its two ends on two padeyes of "
   "a spreader: a basket across two padeyes, level when both ends pull alike", family="lifting",
   panel="FRESING_PT_lifting_rigging", button="fresing.gear_window", guide="lifting-wrap-across",
   tour=("lifting_wrap_across",), pccheck=("lifting.wrap_across",), since="0.2.620", workspaces=_LIFT)   # task 0655e

fn(id="lifting.wrap_mixed", order=1824.5, short="Padeye + sling", title="Lift points and slings round a part in one set: a "
   "chain with a shackle on a padeye and a sling round a pipe, to one hook or under a spreader", family="lifting",
   panel="FRESING_PT_lifting_rigging", button="fresing.gear_window", guide="lifting-wrap-mixed",
   tour=("lifting_mixed", "lifting_mixed_beam"), pccheck=("lifting.mixed",), since="0.2.700", workspaces=_LIFT)   # tasks 0656a, b

fn(id="lifting.own_gear", order=1825, short="My lifting gear", title="Make lifting gear: your own spreader, frame or yoke from "
   "its STEP file or from parts of the project – points proposed, the WLL typed, Use once or Save to my library",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.own_gear_open", guide="lifting-own-gear",
   tour=("lifting_own_gear",), pccheck=("lifting.own_gear", "lifting.own_gear_use"), since="0.2.466", changed="0.2.471",
   workspaces=_LIFT)   # task 0606; task 0607: used in a plan – its own model on the hook, its own checks

fn(id="lifting.multi", order=1827, short="Multi-crane lift", title="Multi-crane lift window: two or three cranes on one "
   "load – hooks, the load's way (upend with a tailing crane, tandem, or poses by hand), Propose, each crane's share "
   "along the whole lift", family="lifting", panel="FRESING_PT_lifting_rigging", button="fresing.multi_window",
   guide="multi-crane-lift", tour=("lifting_multi_window",), pccheck=("lifting.multi_window",), since="0.2.591",
   workspaces=_LIFT)
fn(id="lifting.foundation", order=1828, short="Foundations", title="Upend a monopile through a gripper and set a transition piece",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.foundation", guide="foundation-tools",
   tour=("foundation",), pccheck=("lifting.foundation",), since="0.2.759", workspaces=_LIFT)
fn(id="lifting.path", order=1830, short="Lift path", title="Lift path: a set-down point, the proposed steps and every check along "
   "the path with its worst moment", family="lifting", panel="FRESING_PT_lifting_path",
   button="fresing.lifting_set_down_point", guide="lifting-path", tour=("lifting_path",), pccheck=("lifting.path", "lifting.hook_room"),
   since="0.2.269", changed="0.2.756", workspaces=_LIFT)
fn(id="lifting.level", order=1832, short="Hang it level", title="Hang it level: the leg lengths with which the load hangs level, "
   "worked out and set with one click", family="lifting", panel="FRESING_PT_lifting_rigging", button="fresing.lifting_level",
   guide="lifting-level", tour=("lifting_ground",), pccheck=("lifting.standing",), since="0.2.709", workspaces=_LIFT)   # task 0852m
fn(id="lifting.film_length", order=1834, short="Film length", title="Film length of a lift: one number, spread over the steps, never "
   "faster than the crane can", family="lifting", panel="FRESING_PT_lifting_path", prop="lift_film_s",
   guide="lifting-film-length", tour=("lifting_ground",), pccheck=("lifting.standing",), since="0.2.709", workspaces=_LIFT)
fn(id="lifting.data_box", order=1840, short="Lift data box", title="Lift data box in renders and videos: load, radius, crane use, "
   "worst so far", family="lifting", panel="FRESING_PT_lifting_path", prop="data_box", guide="lifting-data-box",
   tour=("lifting_path",), pccheck=("lifting.path",), since="0.2.269", workspaces=_LIFT)

fn(id="lifting.clearance", order=1850, short="Clearance", title="Clearance along the lift: the boom, the load and the rigging kept "
   "clear of everything else", family="lifting", panel="FRESING_PT_lifting_zones", prop="clearance_m",
   guide="lifting-zones", tour=("lifting_zones",), pccheck=("lifting.zones",), since="0.2.275", changed="0.2.692",
   workspaces=_LIFT)
fn(id="lifting.zones", order=1860, short="Lift zones", title="Reach rings, exclusion zone and ground footprint coloured by pressure",
   family="lifting", panel="FRESING_PT_lifting_zones", prop="show_zone", guide="lifting-zones",
   tour=("lifting_zones",), pccheck=("lifting.zones",), since="0.2.275", changed="0.2.508", workspaces=_LIFT)
fn(id="lifting.sheet", order=1870, short="Plan sheet", title="Plan sheet (PDF): the lift's data, every check, one page per step "
   "with a plan and a side view measured, a title block to sign", family="lifting", panel="FRESING_PT_lifting_plan",
   button="fresing.lifting_plan_sheet", guide="lifting-plan", tour=("lifting_plan",),
   pccheck=("lifting.zones", "lifting.plan"), since="0.2.275", changed="0.2.671", workspaces=_LIFT)
fn(id="lifting.multi_sheet", order=1875, short="Tandem sheets", title="Multi-crane lift: one plan sheet per crane, the "
   "combined sheet and the drawings at each event (PDF, DXF)", family="lifting", panel="FRESING_PT_lifting_plan",
   button="fresing.lifting_plan_sheet", guide="lifting-multi-sheets", pccheck=("lifting.multi_sheet",),
   since="0.2.502", changed="0.2.532", workspaces=_LIFT)
fn(id="lifting.drawings", order=1880, short="Lift drawings", title="Lift drawings (DXF): plan and side view of every step in mm "
   "for Inventor, AutoCAD, LibreCAD", family="lifting", panel="FRESING_PT_lifting_plan",
   button="fresing.lifting_plan_dxf", guide="lifting-plan", tour=("lifting_plan",), pccheck=("lifting.plan",),
   since="0.2.309", workspaces=_LIFT)
fn(id="lifting.outlines", order=1890, short="Lift outlines", title="The crane's and the obstacles' outlines from above on the "
   "ground", family="lifting", panel="FRESING_PT_lifting_zones", prop="show_outlines", guide="lifting-zones",
   tour=("lifting_plan",), pccheck=("lifting.plan",), since="0.2.309", changed="0.2.508", workspaces=_LIFT)
fn(id="lifting.ground_button", order=1895, short="Ground drawing", title="The lifting plan's drawing on the ground on "
   "and off from the 3D view's header (off by default; off = nothing of it worked out)", family="lifting",
   panel="FRESING_PT_lifting_zones", button="fresing.lifting_ground", guide="lifting-ground-button",
   tour=("lifting_zones",), since="0.2.508", changed="0.2.549", workspaces=_LIFT)

fn(id="lifting.make", order=1900, short="Make a crane", title="Make a crane from numbers (type, start from a class, Make)", family="lifting",
   panel="FRESING_PT_lifting_equipment", button="fresing.lifting_make", guide="lifting-make", tour=("lifting_make",),
   pccheck=("lifting.make",), since="0.2.159", workspaces=_LIFT)
fn(id="lifting.chart_entry", order=1910, short="Crane chart", title="Enter the chart of your real crane (CSV) – the SAMPLE mark comes off",
   family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.lifting_chart_csv", guide="lifting-make-chart",
   since="0.2.159", workspaces=_LIFT)
# task 0533 (user tests L1–L5, T3)
fn(id="lifting.chart_template", order=1920, short="Empty chart", title="Save an empty chart (CSV for Excel) to fill in your crane's "
   "capacities", family="lifting", panel="FRESING_PT_lifting_equipment", button="fresing.lifting_chart_template",
   guide="lifting-chart-template", pccheck=("lifting.user_tests",), since="0.2.369", workspaces=_LIFT)
fn(id="lifting.boom_length", order=1930, short="Boom length", title="Boom length per plan: shortest that reaches, or a chart length "
   "kept", family="lifting", panel="FRESING_PT_lifting_hook", prop="boom_pick", guide="lifting-boom-length",
   tour=("lifting_hook",), pccheck=("lifting.user_tests",), since="0.2.369", workspaces=_LIFT)
fn(id="lifting.crane_form", order=1940, short="Crane form", title="Make a crane: pad size, tail swing radius, masses without the "
   "counterweight, the outrigger words drawn", family="lifting", panel="FRESING_PT_lifting_equipment",
   button="fresing.lifting_make", guide="lifting-make-form", tour=("lifting_make",), pccheck=("lifting.user_tests",),
   since="0.2.369", workspaces=_LIFT)
fn(id="lifting.clearance_kinds", order=1950, short="Clearance kinds", title="Clearance by kind: power lines (OSHA table), machine "
   "to machine, load to structure; Mark as", family="lifting", panel="FRESING_PT_lifting_zones",
   button="fresing.lifting_clear_kind", guide="lifting-clearance-kinds", tour=("lifting_zones",),
   pccheck=("lifting.user_tests",), since="0.2.369", workspaces=_LIFT)
fn(id="lifting.signoff", order=1960, short="Sign-off", title="Sign-off on the plan sheet: Prepared by, Checked by, Approved by, "
   "each with a date", family="lifting", panel="FRESING_PT_lifting_plan", button="fresing.lifting_signoff_today",
   guide="lifting-signoff", tour=("lifting_plan",), pccheck=("lifting.user_tests",), since="0.2.369",
   workspaces=_LIFT)
