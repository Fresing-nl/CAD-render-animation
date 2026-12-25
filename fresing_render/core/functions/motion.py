"""The functions of the family "motion" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import _WORK, fn

# ----- 4 Motion: joints, poses -----
fn(id="joints.find", short="Find joints", order=735, task_ws=('animator', 'builder'), title="Find joints: the app looks for what "
   "can move", family="motion", panel="FRESING_PT_joints", button="fresing.find_joints", text="Find joints…",
   guide="find-joints", tour=("find_joints", "find_joints_left"), pccheck=("joints.find", "joints.find_left"),
   lesson="crane:3", since="0.2.623", changed="0.2.662")     # task 0754; 0852j: what touches nothing, how far each one goes
fn(id="joints.limits", short="Find the limits", order=737, task_ws=('animator', 'builder'), title="Find the limits: how far a "
   "joint goes until something touches", family="motion", panel="FRESING_PT_joints", button="fresing.free_way",
   text="Find the limits", guide="joint-limits", tour=("joint_limits",), pccheck=("joints.limits",), since="0.2.662")   # task 0852j
fn(id="joints.rotate", order=740, task_ws=('essentials', 'animator', 'builder'), title="Rotate joint", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_pick_axis", text="Add rotate joint", guide="motion", tour=("joint",),
   pccheck=("joints.rotate",), lesson="crane:4", since="0.2.0", changed="0.2.543")     # task 0694: "+ = up" by the value
fn(id="joints.slide", order=750, task_ws=('essentials', 'animator', 'builder'), title="Slide joint", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_pick_axis", text="Add slide joint", guide="motion", lesson="mill:3", since="0.2.0",
   changed="0.2.543")                                         # task 0694: "+ = to +X" by the value
fn(id="joints.stack", order=760, task_ws=('animator', 'builder'), title="Joint on a joint (stacked)", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_pick_axis", text="Add slide joint", guide="motion", tour=("stack",),
   pccheck=("joints.stack", "joints.show"), lesson="crane:5", since="0.2.10", changed="0.2.224")
fn(id="joints.sits_on", short="Sits on", order=765, task_ws=('animator', 'builder'), title="Sits on: a new joint offered to ride on the "
   "joint whose parts it rests on", family="motion", panel="FRESING_PT_joints", button="fresing.joint_sits_on",
   guide="motion", tour=("sits_on",), pccheck=("joints.sits_on",), since="0.2.543")     # task 0694 (0558's hint, one click)
fn(id="joints.hover", order=770, task_ws=('essentials', 'animator', 'builder'), title="Hover highlight when picking an axis", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_pick_axis", text="Add rotate joint", guide="motion", pccheck=("motion.hover",),
   since="0.2.63", changed="0.2.339")
fn(id="joints.cad_position", order=780, task_ws=('sales', 'builder'), short="Back to CAD", title="Everything back to CAD position", family="motion", panel="FRESING_PT_motion",
   button="fresing.pose_reset", guide="motion", since="0.2.5")
fn(id="joints.couplings", order=790, task_ws=('animator', 'builder'), short="Couplings", title="Couplings and motors", family="motion", panel="FRESING_PT_joints",
   button="fresing.joint_follow", guide="couplings", tour=("cables",), pccheck=("couplings.motor",), since="0.2.18",
   changed="0.2.224")
fn(id="joints.move", short="Move a joint", order=800, task_ws=('essentials', 'sales', 'animator', 'builder', 'video'), title="Move a joint: its slider, CAD (0) / Min / Max – also where adding joints is hidden (Sales)",
   family="motion", panel="FRESING_PT_joints", button="fresing.joint_value", text="CAD (0)", guide="move-joints",
   pccheck=("workspace.round3",), since="0.2.242")
fn(id="joints.follow_curve", order=795, task_ws=('animator', 'builder'), short="Follow a curve",
   title="Follow by a curve (cam, Geneva wheel), follow two joints, stop at a limit", family="motion",
   panel="FRESING_PT_joints", button="fresing.joint_by", guide="follow-curve", tour=("cams",),
   pccheck=("joints.follow_curve",), since="0.2.659",
   manual_estimate=("use", 1200, "a driver with a formula per cam, keys for every turn, and none that stops at a limit"))
fn(id="joints.hand_keys", order=810, short="Key (I)", title="Your own keys with I – kept by Build", family="motion",
   panel="FRESING_PT_joints", button="fresing.joint_key", guide="hand-keys", tour=("hand_key",),
   pccheck=("animation.hand_keys",), since="0.2.385", changed="0.2.543")     # task 0527 (user tests M1); 0694: keys on
#                                                       an exploded view's piece ride with their step
fn(id="joints.show_keys", order=820, short="Show its keys", title="Show a joint's keys in the Graph Editor", family="motion",
   panel="FRESING_PT_joints", button="fresing.joint_keys", guide="hand-keys", tour=("hand_key",),
   pccheck=("animation.hand_keys",), since="0.2.385")     # task 0527 (user tests M4)
fn(id="poses.pose", order=830, task_ws=('essentials', 'sales', 'animator', 'reviewer', 'builder', 'video'), title="Poses", family="motion", panel="FRESING_PT_poses", button="fresing.pose_save",
   guide="poses", tour=("update",), pccheck=("states.poses",), since="0.2.12")
fn(id="poses.explode", order=840, task_ws=('animator', 'reviewer'), short="View from a pose",
   title="Exploded view from a pose: Make an exploded view from this pose", family="motion",
   panel="FRESING_PT_poses", button="fresing.xv_from_pose", guide="exploded-views", tour=("explode",),
   pccheck=("states.poses",), since="0.2.18", changed="0.2.380",   # task 0480c (O1): the Poses box opens the window
   workspaces=("offshore", "product", "education"),
   manual_estimate=("part", 20, "move each part out along its own direction and key it"))
fn(id="poses.exploded_views", order=850, task_ws=('animator', 'reviewer'), headline=True, title="Exploded views: Explode in one click, then click a part and move it",
   family="motion", panel="TOPBAR_MT_fresing", button="fresing.xv_window", guide="exploded-views",
   tour=("exploded_views", "exploded_stack", "xview_trails"), pccheck=("motion.exploded_views",), lesson="crane:13", since="0.2.380",
   changed="0.2.540",     # task 0696: Duplicate copies every choice (trail lines, Unscrew)
   workspaces=("offshore", "product", "education"), short="Exploded views",
   manual_estimate=("part", 20, "move each part out along its own direction"))   # task 0480c
fn(id="poses.realistic", order=860, title="Realistic take-apart: each piece its own way out, in an order that works",
   family="motion", panel="TOPBAR_MT_fresing", button="fresing.xv_window", guide="realistic-take-apart",
   tour=("exploded_realistic", "realistic_mill"), pccheck=("motion.realistic",), lesson="mill:14", since="0.2.402",
   workspaces=("offshore", "product", "education"), short="Take apart",
   manual_estimate=("part", 60, "find each part's way out and the order, then key each one"))   # task 0480i
fn(id="poses.unscrew", order=870, short="Unscrew", title="Screws and nuts unscrew along their thread as an exploded view plays",
   family="motion", panel="TOPBAR_MT_fresing", button="fresing.xv_window", guide="unscrew-fasteners",
   tour=("bolts_unscrew",), pccheck=("motion.realistic",), since="0.2.449", changed="0.2.540",
   workspaces=("offshore", "product", "education"))   # task 0480j; task 0696: the thread's own size, words
# task 0309: lead motions – one slider per function, on the top bar in every workspace and in the Client view
fn(id="motion.lead_motions", order=2310, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Lead motions", title="Lead motions: one slider per function of the machine",
   family="motion", panel="TOPBAR_PT_fresing_lead", button="fresing.lead_play", guide="lead-motions",
   tour=("lead_motions",), pccheck=("motion.lead_motion", "lifting.multi_slider"), lesson="crane:15", since="0.2.236", changed="0.2.544",
   headline=True,
   workspaces=_WORK + ("client", "lifting"),         # (and every task workspace: _COMMON)
   manual_estimate=("use", 60, "move each joint of the function one after another in the joint box"))
# task 0572c: the Edit lead motions window's strip of bars – a lead motion made of lead motions, laid out on its slider
fn(id="motion.lead_bars", order=2315, short="Lead bars",
   title="Lead motions: bars on the slider – one lead motion after another, dragged into place", family="motion",
   panel="TOPBAR_PT_fresing_lead", button="fresing.lead_bars", guide="lead-bars", tour=("lead_bars",),
   pccheck=("motion.lead_bars",), since="0.2.478", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 120, "work out each lead motion's start and end % by hand"))
# task 0480g (P2): the exploded views on the top bar's Lead motions – one slider each, in the Client view too
fn(id="motion.xview_sliders", order=2320, short="View sliders",
   title="Lead motions: a slider per exploded view, together to apart (the Client view too)", family="motion",
   panel="TOPBAR_PT_fresing_lead", button="fresing.xv_slide", guide="client-exploded-views", since="0.2.420",
   changed="0.2.540", workspaces=_WORK + ("client",))   # task 0696: Use scene shows the scene's own view there
fn(id="view.part_show", order=2940, short="Row's parts", title="A clicked list row shows its parts in the view – a picture, never "
   "a selection: tinted with their edges (fainter behind other parts), a label at the top, a short pulse; very big rows "
   "as boxes; Esc ends it", family="motion", panel="FRESING_PT_joints", button="fresing.part_show_clear",
   guide="part-show", tour=("joint",), pccheck=("view.part_show",), since="0.2.404")        # task 0476a
# task 0779 (study 0596, review RV3): the motions looked through one by one, in the main window
fn(id="motion.review", order=2325, task_ws=('animator', 'reviewer', 'builder'), short="Review motions", headline=True,
   title="Review: every motion of the machine checked one by one, with a test move and a mark", family="motion",
   panel="FRESING_PT_review", button="fresing.review_go", guide="review-motions", tour=("review",),
   pccheck=("motion.review",), lesson="crane:6", since="0.2.631", workspaces=_WORK + ("client", "lifting"),
   manual_estimate=("use", 180, "find each joint in the list, move it to both ends and write down which ones you had"))
fn(id="motion.review_try", order=2326, task_ws=('animator', 'reviewer', 'builder'), short="Try a value",
   title="Try a value on a motion's card: Apply keeps it, Reset puts everything back", family="motion",
   panel="FRESING_PT_review", button="fresing.review_next_open", guide="review-try", tour=("review",),
   pccheck=("motion.review",), since="0.2.631", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 40, "note the old value, type the new one, look, type the old one back"))
# task 0780 (study 0749 RV-A2): what a helper proposes, on cards
fn(id="motion.proposals", order=2327, task_ws=('animator', 'reviewer', 'builder'), short="Proposed changes",
   title="Proposed changes on cards: Accept writes one, Skip leaves the project as it is, Accept all takes the rest",
   family="motion", panel="FRESING_PT_review", button="fresing.proposal_accept", guide="review-proposed",
   tour=("proposals",), pccheck=("motion.proposals",), since="0.2.636", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 60, "read what was proposed, find the setting, type the value and check it"))
# task 0846c: anything drives along a path over the ground
fn(id="motion.drive", order=2328, task_ws=('animator', 'builder', 'video'), short="Drive a path", headline=True,
   title="Drive along a path: draw it on the ground, then change it in the view – points, stops, speeds",
   family="motion", panel="FRESING_PT_drive", button="fresing.drive_draw", guide="drive-path",
   tour=("drive", "drive_dots"), pccheck=("motion.drive",), since="0.2.652",
   manual_estimate=("use", 300, "key the machine's place and heading by hand along the way, and its height on every slope"))
fn(id="motion.drive_step", order=2329, task_ws=('animator', 'builder', 'video'), short="Drive step",
   title="The Drive step: a thing goes along its path in the animation, as long as its speeds and stops take", family="motion",
   panel="FRESING_PT_drive", button="fresing.drive_add_step", guide="drive-step", tour=("drive",),
   pccheck=("motion.drive",), since="0.2.652")
# task 0847g: a vehicle on its wheels drives as itself
fn(id="motion.drive_wheels", order=2329.2, task_ws=('animator', 'builder', 'video'), short="Wheels turn", headline=True,
   title="A vehicle on its wheels drives as itself: its wheels steer and roll along the path", family="motion",
   panel="FRESING_PT_drive", text="Drives as", button="fresing.drive_kind", guide="vehicle-drive",
   tour=("vehicle_drive_car", "vehicle_drive_truck"), pccheck=("motion.vehicle_drive",), since="next",
   manual_estimate=("use", 900, "work out how far every wheel turns along the way and key each one and the steering"))
# task 0884c: trailers behind what drives
fn(id="motion.trailer", order=2329.91, task_ws=('animator', 'builder', 'video'), short="Couple a trailer", headline=True,
   title="Couple a trailer with a click: it comes behind the truck, legs up, hoses on, and goes along on every path; Uncouple puts it on its legs",
   family="motion", panel="FRESING_PT_drive", fold="combo", button="fresing.combo_couple", guide="trailers", tour=("trailers_corner",),
   pccheck=("motion.trailers",), since="next",
   manual_estimate=("use", 1200, "work out where the trailer goes behind the truck at every moment, and key it, its wheels, legs and hoses"))
fn(id="motion.trailer_fetch", order=2329.92, task_ws=('animator', 'builder', 'video'), short="Fetch a trailer",
   title="Fetch a trailer: the truck backs under one that stands and couples it, or puts it down where a path ends", family="motion",
   panel="FRESING_PT_drive", fold="combo", button="fresing.combo_fetch", guide="trailer-fetch", tour=("trailers_fetch",), pccheck=("motion.trailers",), since="next")
fn(id="motion.trailer_steer", order=2329.93, task_ws=('animator', 'builder', 'video'), short="Trailer steering",
   title="A trailer's axles steer by themselves, stand straight or are steered by hand, with points or with Q and E while driving", family="motion",
   panel="FRESING_PT_drive", fold="combo", button="fresing.combo_point", guide="trailer-steer", tour=("trailers_corner",), pccheck=("motion.trailers",), since="next")
fn(id="motion.trailer_back_in", order=2329.94, task_ws=('animator', 'builder', 'video'), short="Back it in", headline=True,
   title="Back a trailer to a dock: click its wall, and the app works out how the truck steers", family="motion", panel="FRESING_PT_drive", fold="combo",
   button="fresing.combo_back_in", guide="trailer-back-in", tour=("trailers_dock",), pccheck=("motion.trailers",), since="next",
   manual_estimate=("use", 1800, "find the truck's way backwards that brings the trailer square to the dock, by trying"))
fn(id="motion.trailer_room", order=2329.95, task_ws=('animator', 'builder', 'video'), short="Room it needs", headline=True,
   title="Show the room a transport needs: a coloured strip on the ground, wheels and overhang apart, red where something stands in the way",
   family="motion", panel="FRESING_PT_drive", fold="combo", button="fresing.combo_room", guide="trailer-room", tour=("trailers_corner",),
   pccheck=("motion.trailers",), since="next", manual_estimate=("use", 1500, "draw the truck and trailer at many places of the way and trace round them"))
# task 0884j: what a truck or trailer can do, and ready sequences
fn(id="motion.vehicle_moves", order=2329.96, task_ws=('animator', 'builder', 'video'), short="Ready moves", headline=True,
   title="Ready moves of a truck, trailer or van: doors, ramps, tail lift, tipping body, legs, air springs, lifting axle – each a slider, with one press",
   family="motion", panel="FRESING_PT_vehicle_moves", button="fresing.moves_find", guide="vehicle-moves", tour=("moves_tip",), pccheck=("motion.vehicle_moves",),
   since="next", manual_estimate=("use", 1500, "find each door, ramp and ram, give it a joint with its axis and limits, and couple the ones that move together"))
fn(id="motion.vehicle_scenes", order=2329.97, task_ws=('animator', 'builder', 'video'), short="Ready sequences", headline=True,
   title="Ready sequences: tip and drive on; ramps down and a machine drives on; back in, unload, drive away – as ordinary steps you can change", family="motion",
   panel="FRESING_PT_vehicle_moves", button="fresing.moves_scene", guide="vehicle-scenes", tour=("moves_load", "moves_deliver"), pccheck=("motion.vehicle_moves",),
   since="next", manual_estimate=("use", 2400, "draw every path, time every door and ramp to it, and key what stands on the trailer"))
fn(id="motion.vehicle_way", order=2329.98, task_ws=('animator', 'builder', 'video'), short="In the way?",
   title="Is anything in the way of a vehicle's moves: a door into a wall, a ramp into the ground", family="motion", panel="FRESING_PT_vehicle_moves",
   button="fresing.moves_check", guide="vehicle-way", tour=("moves_deliver",), pccheck=("motion.vehicle_moves",), since="next")
# task 0846d: driven with the keys, kept as takes
fn(id="motion.drive_live", order=2329.4, task_ws=('animator', 'builder', 'video'), short="Drive yourself", headline=True,
   title="Drive it yourself: a machine or a vehicle driven with the arrow keys, kept as a take that plays exactly as driven",
   family="motion", panel="FRESING_PT_drive", button="fresing.drive_live", text="Drive it yourself…", guide="drive-live",
   tour=("drive_live",), pccheck=("motion.drive_live",), since="0.2.667",
   manual_estimate=("use", 420, "draw the way, set every speed and stop, and correct them until it looks driven"))
fn(id="motion.drive_takes", order=2329.6, task_ws=('animator', 'builder', 'video'), short="Drive takes",
   title="Takes of a drive: keep several, pick one, drive a stretch again from any place on the line", family="motion",
   panel="FRESING_PT_drive", button="fresing.drive_live", text="Drive again from this dot…", guide="drive-takes", tour=("drive_live",),
   pccheck=("motion.drive_live",), since="0.2.667")
fn(id="motion.drive_device", order=2329.8, task_ws=('animator', 'builder', 'video'), short="Drive controller",
   title="Drive with a game controller: sticks, triggers and buttons beside the arrow keys; which does what in Fresing Settings > "
   "Controllers", family="motion", panel="TOPBAR_MT_fresing", button="fresing.settings", guide="drive-controller",
   tour=("drive_device",), pccheck=("motion.drive_device",), since="next")
