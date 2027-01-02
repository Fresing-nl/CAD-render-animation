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
   guide="find-joints", tour=("find_joints", "find_joints_left"), pccheck=("joints.find", "joints.find_left", "joints.fit"),
   lesson="crane:3", since="0.2.623", changed="0.2.758")     # task 0754; 0852j: what touches nothing, how far each one goes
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
fn(id="joints.ready", order=797, task_ws=('animator', 'builder'), short="More kinds",
   title="Ready joints: ball, universal joint, screw, shaft that turns and slides, flat face, pin in a slot", family="motion",
   panel="FRESING_PT_joints", button="fresing.joint_set_add", text="More kinds…", guide="ready-joints", tour=("ready_joints",),
   pccheck=("joints.ready",), since="0.2.688",
   manual_estimate=("use", 900, "two or three joints on one middle, their order and axes, and the uneven follow of a universal "
                                "joint worked out by hand"))                                                    # task 0857c
fn(id="joints.load_swings", order=805, task_ws=('animator', 'video'), short="Load swings",
   title="Loads that swing on the hook when a crane starts, stops or turns: None, Calm or Lively, worked out at Build",
   family="motion", panel="FRESING_PT_joints", prop="swing", guide="load-swings", tour=("load_swings",),
   pccheck=("scene.load_swings",), since="0.2.686",
   manual_estimate=("use", 1800, "key a pendulum by hand so that the hook swings when the crane stops"))       # task 0803c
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
   tour=("exploded_realistic", "realistic_mill", "lift_apart"), pccheck=("motion.realistic", "motion.apart_on_the_way"),
   lesson="mill:14", since="0.2.402", changed="0.2.735",
   workspaces=("offshore", "product", "education"), short="Take apart",
   manual_estimate=("part", 60, "find each part's way out and the order, then key each one"))   # task 0480i; 1000a: tested as it plays
fn(id="poses.starts_with", order=865, short="Starts with", title="Starts with: the piece a realistic take-apart leaves standing "
   "(step 1 of the assembly instructions)", family="motion", panel="TOPBAR_MT_fresing", button="fresing.xv_start",
   guide="starts-with", tour=("lift_apart",), pccheck=("motion.apart_on_the_way",), since="0.2.735",
   workspaces=("offshore", "product", "education"))   # task 1000a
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
fn(id="motion.film_notes", order=2326.5, task_ws=('animator', 'reviewer', 'video'), short="Film notes",
   title="Notes on the film with links to the moment, part, joint and step", family="motion",
   panel="FRESING_PT_review", button="fresing.film_note", guide="review-film", tour=("film_notes",),
   pccheck=("motion.film_notes",), lesson="crane:18", since="0.2.759", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 40, "write down the frame and camera, find the joint, step and part again"))
fn(id="motion.film_remarks", order=2326.6, task_ws=('animator', 'reviewer', 'video'), short="Check a film",
   title="Look through my film and leave notes at the moments worth checking", family="motion",
   panel="FRESING_PT_review", button="fresing.film_remarks", guide="film-remarks", tour=("film_remarks",),
   pccheck=("motion.film_remarks",), lesson="crane:19", since="0.2.759", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 60, "watch the film, check the timing and write down moments to revisit"))
fn(id="motion.colleague_notes", order=2326.7, task_ws=('animator', 'reviewer', 'video'), short="Share a film",
   title="A colleague’s notes on a film, by page or shared folder", family="motion",
   panel="FRESING_PT_review", button="fresing.film_share", guide="colleague-notes", tour=("colleague_notes",),
   pccheck=("motion.colleague_notes",), lesson="crane:20", since="next", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 60, "send a clip, match replies to frames and copy the answers back"))
fn(id="motion.film_ai", order=2326.8, task_ws=('animator', 'reviewer', 'video'), short="Ask my AI",
   title="Ask my AI to look at the film and propose fixes", family="motion",
   panel="FRESING_PT_review", button="fresing.film_ai", guide="film-ai", tour=("film_ai",),
   pccheck=("motion.film_ai",), lesson="crane:21", since="next", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 60, "collect camera pictures, describe the steps and match remarks to frames"))
# task 0780 (study 0749 RV-A2): what a helper proposes, on cards
fn(id="motion.proposals", order=2327, task_ws=('animator', 'reviewer', 'builder'), short="Proposed changes",
   title="Proposed changes on cards: Accept writes one, Skip leaves the project as it is, Accept all takes the rest",
   family="motion", panel="FRESING_PT_review", button="fresing.proposal_accept", guide="review-proposed",
   tour=("proposals",), pccheck=("motion.proposals",), since="0.2.636", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 60, "read what was proposed, find the setting, type the value and check it"))
fn(id="motion.changes", order=2327.5, task_ws=('animator', 'reviewer', 'builder'), short="Change list",
   title="Review changes by run or by thing, try an earlier value and take changes back together",
   family="motion", panel="FRESING_PT_review", button="fresing.review_changes", guide="review-changes",
   tour=("review_changes",), pccheck=("motion.changes",), since="0.2.759", workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 60, "find the old value and check what else depends on it"))
# task 0846c: anything drives along a path over the ground
fn(id="motion.drive", order=2328, task_ws=('animator', 'builder', 'video'), short="Drive a path", headline=True,
   title="Drive along a path: draw it on the ground, then change it in the view – points, stops, speeds",
   family="motion", panel="FRESING_PT_drive", button="fresing.drive_draw", guide="drive-path",
   tour=("drive", "drive_dots", "drive_device"), pccheck=("motion.drive",), since="0.2.652",
   manual_estimate=("use", 300, "key the machine's place and heading by hand along the way, and its height on every slope"))
fn(id="motion.drive_step", order=2329, task_ws=('animator', 'builder', 'video'), short="Drive step",
   title="The Drive step: a thing goes along its path in the animation, as long as its speeds and stops take", family="motion",
   panel="FRESING_PT_drive", button="fresing.drive_add_step", guide="drive-step", tour=("drive",),
   pccheck=("motion.drive",), since="0.2.652")
# task 0847d: in a road's lane, through its crossings
fn(id="motion.drive_road", order=2328.5, task_ws=('animator', 'builder', 'video'), short="Along a road",
   title="Drive along this road: in its lane, on the country's side, the way out of a crossing or roundabout with a click",
   family="motion", panel="FRESING_PT_drive", button="fresing.drive_road", guide="drive-road", tour=("vehicle_road_street",),
   pccheck=("motion.vehicle_road",), since="0.2.753",
   manual_estimate=("use", 420, "click a path point by point in the middle of the lane, round every bend and roundabout"))
# task 0847e
fn(id="motion.drive_blur", order=2329.1, task_ws=('animator', 'video'), short="Motion blur",
   title="Motion blur for a drive: rims do not seem to turn backwards", family="motion", panel="FRESING_PT_animation",
   prop="drive_blur", text="Motion blur for this drive", guide="drive-blur", tour=("vehicle_tyres",), pccheck=("motion.vehicle_tyres",),
   since="0.2.691")
# task 0847g: a vehicle on its wheels drives as itself
fn(id="motion.drive_wheels", order=2329.2, task_ws=('animator', 'builder', 'video'), short="Wheels turn", headline=True,
   title="A vehicle on its wheels drives as itself: its wheels steer and roll along the path", family="motion",
   panel="FRESING_PT_drive", text="Drives as", button="fresing.drive_kind", guide="vehicle-drive",
   tour=("vehicle_drive_car", "vehicle_drive_truck"), pccheck=("motion.vehicle_drive",), since="0.2.682",
   manual_estimate=("use", 900, "work out how far every wheel turns along the way and key each one and the steering"))
# task 0884c: trailers behind what drives
fn(id="motion.trailer", order=2329.31, task_ws=('animator', 'builder', 'video'), short="Couple a trailer", headline=True,
   title="Couple a trailer with a click: it comes behind the truck, legs up, hoses on, and goes along on every path; Uncouple puts it on its legs",
   family="motion", panel="FRESING_PT_drive", fold="combo", button="fresing.combo_couple", guide="trailers", tour=("trailers_corner",),
   pccheck=("motion.trailers",), since="0.2.697",
   manual_estimate=("use", 1200, "work out where the trailer goes behind the truck at every moment, and key it, its wheels, legs and hoses"))
fn(id="motion.trailer_fetch", order=2329.32, task_ws=('animator', 'builder', 'video'), short="Fetch a trailer",
   title="Fetch a trailer: the truck backs under one that stands and couples it, or puts it down where a path ends", family="motion",
   panel="FRESING_PT_drive", fold="combo", button="fresing.combo_fetch", guide="trailer-fetch", tour=("trailers_fetch",), pccheck=("motion.trailers",), since="0.2.697")
fn(id="motion.trailer_steer", order=2329.33, task_ws=('animator', 'builder', 'video'), short="Trailer steering",
   title="A trailer's axles steer by themselves, stand straight or are steered by hand, with points or with Q and E while driving", family="motion",
   panel="FRESING_PT_drive", fold="combo", button="fresing.combo_point", guide="trailer-steer", tour=("trailers_corner",), pccheck=("motion.trailers",), since="0.2.697")
fn(id="motion.trailer_back_in", order=2329.34, task_ws=('animator', 'builder', 'video'), short="Back it in", headline=True,
   title="Back a trailer to a dock: click its wall, and the app works out how the truck steers", family="motion", panel="FRESING_PT_drive", fold="combo",
   button="fresing.combo_back_in", guide="trailer-back-in", tour=("trailers_dock",), pccheck=("motion.trailers",), since="0.2.697",
   manual_estimate=("use", 1800, "find the truck's way backwards that brings the trailer square to the dock, by trying"))
fn(id="motion.trailer_room", order=2329.35, task_ws=('animator', 'builder', 'video'), short="Room it needs", headline=True,
   title="Show the room a transport needs: a coloured strip on the ground, wheels and overhang apart, red where something stands in the way",
   family="motion", panel="FRESING_PT_drive", fold="combo", button="fresing.combo_room", guide="trailer-room", tour=("trailers_corner",),
   pccheck=("motion.trailers",), since="0.2.697", manual_estimate=("use", 1500, "draw the truck and trailer at many places of the way and trace round them"))
# task 0897b: a truck's loader crane at work
fn(id="motion.truck_crane", order=2329.341, task_ws=('animator', 'builder', 'video'), short="Truck crane", headline=True,
   title="Lift something with a truck's crane: click the thing, click where it goes; legs, booms, slings and the way over what stands in between come by themselves",
   family="motion", panel="FRESING_PT_truck_crane", button="fresing.crane_lift", guide="truck-crane", tour=("truck_crane_small", "truck_crane_large"),
   pccheck=("motion.truck_crane",), since="next",
   manual_estimate=("use", 5400, "key the legs, the booms, their cylinders, the hook and the slings of a truck crane for one lift, without a boom through the load"))
fn(id="motion.soil", order=2329.82, task_ws=('animator', 'builder', 'video'), short="Live ground", headline=True,
   title="Live ground: parts that cut, push and heap up the soil while they move, in the view and in the film", family="motion",
   panel="FRESING_PT_soil", button="fresing.soil_tick", guide="live-ground", tour=("soil", "soil_hand"),
   pccheck=("motion.soil",), since="0.2.676",
   manual_estimate=("use", 3600, "model a trench and its heaps by hand for every stage of the digging"))
fn(id="motion.soil_kind", order=2329.86, task_ws=('animator', 'builder', 'video'), short="Kind of soil",
   title="The soil of the live ground: sand, clay, gravel or mud, hard ground below, what is taken away, what falls in again",
   family="motion", panel="FRESING_PT_soil", prop="kind", guide="live-ground-soil", tour=("soil",),
   pccheck=("motion.soil",), since="0.2.676")
fn(id="motion.soil_look", order=2329.7, task_ws=('animator', 'builder', 'video'), short="Ground look",
   title="How the live ground looks: crumbs, track prints, wet below the water, dust in the wind, a cloud under water",
   family="motion", panel="FRESING_PT_soil", prop="dust", guide="live-ground-look", tour=("soil_look",),
   pccheck=("motion.soil_look",), since="0.2.698")
fn(id="motion.soil_slot", order=2329.88, task_ws=('animator', 'builder', 'video'), short="Deep slot",
   title="A deep, narrow slot with standing walls, dug by a chain, a boom or a block; it falls shut behind it", family="motion",
   panel="FRESING_PT_soil", prop="slot", guide="live-ground-slot", tour=("deep_slot",), pccheck=("motion.slot",), since="0.2.725")
fn(id="motion.ground_cut", order=2329.9, task_ws=('animator', 'builder', 'video'), short="Ground cut", headline=True,
   title="Look into the ground: the earth cut open beside a machine, with its layers, a scale and the depth of the cable",
   family="motion", panel="FRESING_PT_ground_cut", prop="on", guide="look-into-the-ground", tour=("ground_cut",),
   pccheck=("motion.ground_cut",), since="0.2.694",
   manual_estimate=("use", 5400, "model the cut earth with its layers, cut the ground along the machine's way, draw the depth line"))
fn(id="motion.ground_layers", order=2329.92, task_ws=('animator', 'builder', 'video'), short="Ground layers",
   title="Layers in the cut ground: six ready-made grounds as pictures, or up to five of your own; borders, the ground water", family="motion",
   panel="FRESING_PT_ground_cut", button="fresing.ground_ready", guide="look-into-the-ground-layers", tour=("ground_cut",),
   pccheck=("motion.ground_cut",), since="0.2.694")
fn(id="motion.ground_marks", order=2329.94, task_ws=('animator', 'builder', 'video'), short="Ground marks",
   title="Marks in the cut ground in four styles, or your own: names, thickness, scale, depth; Save my style", family="motion",
   panel="FRESING_PT_ground_cut", button="fresing.ground_style", guide="look-into-the-ground-marks", tour=("ground_cut",),
   pccheck=("motion.ground_cut",), since="0.2.694")
# task 0916a: a vehicle on a drive ground with one click
fn(id="motion.test_drive", order=2329.3, task_ws=('animator', 'builder', 'video'), short="Test drive", headline=True,
   title="Test drive: pick a vehicle and a ground, press Start driving and you sit at the wheel, with the keys or a game controller",
   family="motion", panel="FRESING_PT_drive", button="fresing.test_drive", text="Test drive…", guide="test-drive",
   tour=("test_drive",), pccheck=("motion.test_drive",), since="0.2.693")
# task 0846d: driven with the keys, kept as takes
fn(id="motion.drive_live", order=2329.4, task_ws=('animator', 'builder', 'video'), short="Drive yourself", headline=True,
   title="Drive it yourself: a machine or a vehicle driven with the arrow keys, kept as a take that plays exactly as driven",
   family="motion", panel="FRESING_PT_drive", button="fresing.drive_live", text="Drive it yourself…", guide="drive-live",
   tour=("drive_live",), pccheck=("motion.drive_live",), since="0.2.667",
   manual_estimate=("use", 420, "draw the way, set every speed and stop, and correct them until it looks driven"))
# task 0916b
fn(id="motion.drive_live_wheels", order=2329.5, task_ws=('animator', 'builder', 'video'), short="Live wheels", headline=True,
   title="Drive it yourself: the wheels of a vehicle roll, steer and ride on their springs while you drive", family="motion",
   panel="FRESING_PT_drive", button="fresing.drive_live", text="Drive it yourself…", guide="drive-live-wheels",
   tour=("vehicle_drive_live",), pccheck=("motion.drive_live_wheels",), since="0.2.691",
   manual_estimate=("use", 600, "drive a box, build, look whether the wheels fit, and drive again"))
# task 0843b
fn(id="motion.drive_ship", order=2329.55, task_ws=('animator', 'builder', 'video'), short="Drive a ship", headline=True,
   title="Drive a ship: along a line or with the arrow keys; her propellers, the white water and her wake follow", family="motion",
   panel="FRESING_PT_drive", button="fresing.drive_kind", text="Drives as", guide="drive-ship",
   tour=("drive_ship", "drive_ship_live"), pccheck=("scene.drive_ship",), since="0.2.737",
   manual_estimate=("use", 5400, "key her way, how she slides through a bend, every propeller and the wake by hand"))
fn(id="motion.ready_manoeuvres", order=2329.57, task_ws=('animator', 'builder', 'video'), short="Ready manoeuvres", headline=True,
   title="Ready manoeuvres of a ship: come alongside, push on, turn on the spot, tow a barge, hold her place", family="motion",
   panel="FRESING_PT_drive", button="fresing.vessel_click", text="Ready manoeuvre…", guide="ready-manoeuvres",
   tour=("ready_manoeuvres",), pccheck=("scene.ready_manoeuvres",), since="0.2.757",
   manual_estimate=("use", 3600, "work out where she lies against the quay, draw the way there, and key the barge behind the tug by hand"))
fn(id="motion.drive_takes", order=2329.6, task_ws=('animator', 'builder', 'video'), short="Drive takes",
   title="Takes of a drive: keep several, pick one, drive a stretch again from any place on the line", family="motion",
   panel="FRESING_PT_drive", button="fresing.drive_live", text="Drive again from this dot…", guide="drive-takes", tour=("drive_live",),
   pccheck=("motion.drive_live",), since="0.2.667")
fn(id="motion.wading", order=2329.96, task_ws=('animator', 'builder', 'video'), short="Into the sea", headline=True,
   title="Into the sea: a machine drives from the beach into the water – how deep, wet and dry, sand on its tracks", family="motion",
   panel="FRESING_PT_drive", button="fresing.wading_deck", guide="drive-into-sea", tour=("into_the_sea",),
   pccheck=("motion.wading",), since="0.2.698",
   manual_estimate=("use", 3600, "key wet marks, foam and waves round every leg by hand, and measure the water along the way"))
fn(id="motion.wading_cut", order=2329.98, task_ws=('animator', 'builder', 'video'), short="Cut the sea open",
   title="Cut the sea open round a machine: its tracks, its tool and the slot show under water", family="motion",
   panel="FRESING_PT_drive", button="fresing.wading_cut", guide="drive-into-sea-cut", tour=("into_the_sea",),
   pccheck=("motion.wading",), since="0.2.698")
fn(id="motion.cable_run", order=2329.984, task_ws=('animator', 'builder', 'video'), short="Cable run", headline=True,
   title="A cable run inland: one line from the sea to an open pit – the machine digs, lays its cables, turns and lifts where it must",
   family="motion", panel="FRESING_PT_cable_run", button="fresing.run_draw", guide="cable-run", tour=("cable_run",),
   pccheck=("motion.cable_run", "motion.cable_list"), since="0.2.741",
   manual_estimate=("use", 7200, "draw the way, work out every bend, key the tool's depth, the turns and the pit, and join the pieces by hand"))
fn(id="motion.cable_run_tight", order=2329.985, task_ws=('animator', 'builder', 'video'), short="Too tight",
   title="Where a cable run is too tight for the tool: red in the view, rounded or lifted, turned and lowered with one click",
   family="motion", panel="FRESING_PT_cable_run", button="fresing.run_mend", text="Round it", guide="cable-run-tight", tour=("cable_run",),
   pccheck=("motion.cable_run",), since="0.2.741")
fn(id="motion.cable_run_film", order=2329.986, task_ws=('animator', 'builder', 'video'), short="Run in pieces",
   title="The film of a cable run in short pieces, each with its own camera; time jumps between them", family="motion",
   panel="FRESING_PT_cable_run", button="fresing.run_queue", guide="cable-run-film", tour=("cable_run",),
   pccheck=("motion.cable_run",), since="0.2.741")
# task 0905e2: trains on tracks
fn(id="motion.train", order=2329.65, task_ws=("animator", "builder", "video"), short="Send a train", headline=True,
   title="A train goes along its tracks in three clicks: it finds the way through the turnouts, its bogies follow the rails, its wheels turn",
   family="motion", panel="FRESING_PT_drive", fold="trains", button="fresing.train_send", guide="train-send", tour=("train", "train_way"),
   pccheck=("motion.train",), since="0.2.757",
   manual_estimate=("use", 5400, "key every wagon and bogie along the rails and turn every wheel by hand"))
fn(id="motion.train_put", order=2329.66, task_ws=('animator', 'builder', 'video'), short="Put a train down",
   title="Put a train on a track with a click: goods trains, trainsets, a locomotive, with bogies and wheels that turn", family="motion",
   panel="FRESING_PT_drive", fold="trains", button="fresing.train_put", guide="train-drive", tour=("train",), pccheck=("motion.train",), since="0.2.757")
fn(id="motion.train_live", order=2329.67, task_ws=('animator', 'builder', 'video'), short="Drive a train", headline=True,
   title="Drive a train yourself: heavy as it is, with keys or a game controller; left and right set the turnout ahead", family="motion",
   panel="FRESING_PT_drive", fold="trains", button="fresing.train_live", guide="train-live", tour=("train_live",), pccheck=("motion.train",),
   since="0.2.757")
fn(id="motion.train_own", order=2329.68, task_ws=('animator', 'builder', 'video'), short="Own on rails",
   title="Your own crane or machine on rails: its wheels are found and turn with the way", family="motion",
   panel="FRESING_PT_drive", fold="trains", button="fresing.train_send", guide="train-own", tour=("train_way",), pccheck=("motion.train",), since="0.2.757")
fn(id="motion.train_step", order=2329.69, task_ws=('animator', 'builder', 'video'), short="Train step",
   title="The Train step: a train on its trip in the animation, as long as its way, its speeds and its stops take", family="motion",
   panel="FRESING_PT_drive", fold="trains", button="fresing.train_add_step", guide="train-step", tour=("train",), pccheck=("motion.train",), since="0.2.757")
fn(id="motion.drive_device", order=2329.8, task_ws=('animator', 'builder', 'video'), short="Drive controller",
   title="Drive with a game controller: sticks, triggers and buttons beside the arrow keys; which does what in Fresing Settings > "
   "Controllers", family="motion", panel="TOPBAR_MT_fresing", button="fresing.settings", guide="drive-controller",
   tour=("drive_device",), pccheck=("motion.drive_device",), since="0.2.682")
fn(id="motion.train_work", order=2329.71, task_ws=('animator', 'builder', 'video'), short="Train jobs",
   title="Couple, uncouple and move, load or empty a wagon, open doors on one side and raise the pantograph", family="motion",
   panel="FRESING_PT_drive", fold="trains", button="fresing.train_work", guide="train-work", tour=("train_work",), pccheck=("motion.train_work",), since="0.2.759")
fn(id="motion.train_shunt", order=2329.72, task_ws=('animator', 'builder', 'video'), short="Shunt a wagon",
   title="Pick a wagon and a siding to plan the moves, stops and turnouts", family="motion",
   panel="FRESING_PT_drive", fold="trains", button="fresing.train_shunt", guide="train-work", tour=("train_work",), pccheck=("motion.train_work",), since="0.2.759")
