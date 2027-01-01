"""The functions of the family "offshore" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

# ----- 4 Motion: cables, drums; the sea -----
fn(id="offshore.cables", order=1050, title="Cables and paths", family="offshore", panel="FRESING_PT_cables",
   button="fresing.cable_add", guide="cables", tour=("cables",), pccheck=("motion.paths",), lesson="winch:9", since="0.2.80",
   changed="0.2.685",
   manual_estimate=("use", 1800, "draw the cable's path round every sheave and keep it tight through the motion"))
fn(id="paths.draw_cable", order=1060, short="Draw a cable", title="Draw a cable route by clicking: drum, sheaves, end", family="offshore",
   panel="FRESING_PT_cables", button="fresing.cable_draw", guide="draw-cable", tour=("drawn_cable", "winch"), lesson="winch:4",
   pccheck=("motion.drawn", "cables.lay_route", "cables.wheel_side", "cables.big_part"), since="0.2.180",
   changed="0.2.685",
   manual_estimate=("use", 1800, "draw the cable's path round every sheave and keep it tight through the motion"))
fn(id="paths.ground", order=1065, short="Into the ground", title="Cables from the ground, over a machine, into the ground",
   family="offshore", panel="FRESING_PT_cables", fold="fr_cables_ground", button="fresing.ground_cable", guide="ground-cables",
   tour=("ground_cables",), pccheck=("motion.ground_cables",), since="0.2.682",
   manual_estimate=("use", 5400, "draw every cable over its wheel and through the guide, keep it lying still on and in the ground "
                                 "while the machine drives under it, and turn the wheels with it"))
fn(id="paths.cable_lift", order=1066, short="Lift cables over", title="Lift a cable over: a crane takes cables from a rack to a machine",
   family="offshore", panel="FRESING_PT_animation", button="fresing.cable_lift", guide="cable-lift",
   tour=("cable_lift",), pccheck=("motion.cable_lift",), since="0.2.716",
   manual_estimate=("use", 10800, "move the crane's joints so that the hook fetches every cable, draw the cable's shape while it hangs and "
                                  "is laid over its quadrant, and swap it for the machine's cable without a jump"))
fn(id="paths.lay_line", order=1070, short="Lay line", title="A lay line with one cable: carousel, loading arm, tensioners, chute, sea",
   family="offshore", panel="FRESING_PT_cables", button="fresing.cable_draw", guide="lay-line",
   tour=("lay_line", "lay_whole"), pccheck=("cables.lay_line", "app.lesson_lay"), lesson="lay:3", since="0.2.403",
   changed="0.2.550", manual_estimate=("use", 3600, "draw the cable from the carousel over every tensioner and the chute into the sea, "
                                 "and keep the carousel, the arm and the cable in step through the lay"))
fn(id="paths.lay_window", order=1072, short="Lay line window", title="The Lay line window: name the stations in order, the cable follows",
   family="offshore", panel="FRESING_PT_cables", button="fresing.lay_window", guide="lay-window",
   tour=("lay_window",), pccheck=("motion.lay_window",), since="0.2.624",
   manual_estimate=("use", 1800, "find every station of the lay line, draw the cable over them in order and look for "
                                 "where it would run into the machine"))
fn(id="paths.grip", order=1075, short="Tensioner grip", title="A tensioner that grips the cable: pads closed on its Ø, tension steps",
   family="offshore", panel="FRESING_PT_cables", prop="grips", text="Grips the cable", guide="grip",
   tour=("lay_line",), pccheck=("cables.grip",), lesson="lay:5", since="0.2.477", changed="0.2.600",
   manual_estimate=("use", 1800, "close each tensioner's pads on the cable, keep the cable straight between them "
                                 "through the lay and work out the tension each tensioner holds"))
fn(id="paths.along", order=1077, short="Bend and pull", title="The bend and the pull along the whole cable: every station, the tightest first",
   family="offshore", panel="FRESING_PT_cables", fold="fr_cables_along", button="fresing.cable_tightest_frame",
   guide="along", tour=("along",), pccheck=("cables.along",), lesson="lay:10", since="0.2.588",
   manual_estimate=("use", 2400, "work out the bend radius at every sheave, roller, tensioner and the touch-down and the "
                                 "pull at each station along the lay, frame by frame, and find the tightest"))
fn(id="paths.second_end", order=1076, short="Second end", title="The cable's second end: off the carousel, held on the quadrant, let go",
   family="offshore", panel="FRESING_PT_cables", button="fresing.cable_end_off", guide="second-end",
   tour=("second_end",), pccheck=("cables.second_end", "app.lesson_second_end"), lesson="second_end:2", since="0.2.646",
   manual_estimate=("use", 5400, "swap the cable for a second one where its end leaves the carousel, bring that end through "
                                 "the line onto the quadrant and keep the cable's length and pull right on the way down"))
fn(id="surroundings.cut_camera", order=1078, short="Touch-down seen",
   title="The sea cut-away grows so the camera sees the touch-down", family="offshore", panel="FRESING_PT_scene",
   prop="sea_cut_camera", button="fresing.sea_cut_fit", guide="cut-camera", tour=("along",),
   pccheck=("motion.sea_cable",), lesson="into_sea:6", since="0.2.588", workspaces=("offshore", "education"))

fn(id="paths.cable_kinds", short="Cable kinds", order=1080, title="Cable kinds: machine, power, offshore cable, wire rope; standard sizes",
   family="offshore", panel="FRESING_PT_cables", prop="cable_kind", text="Kind", guide="cable-kinds",
   tour=("flex_kinds",), pccheck=("motion.flex_kinds",), lesson="drums:4", since="0.2.182", changed="0.2.607")
fn(id="offshore.served_cable", order=1090, title="Served cable look: yarn and marker spirals", family="offshore",
   panel="FRESING_PT_cables", prop="look", guide="served-cable", tour=("served",),
   pccheck=("looks.served_cable",), lesson="drums:10", since="0.2.116")
fn(id="offshore.sea_cable", order=1100, short="Cable to sea", title="Cable into the sea", family="offshore", panel="FRESING_PT_cables",
   fold="fr_cables_sea", button="fresing.cable_sea_add", guide="into-the-sea", tour=("sea_cable", "lay_touchdown", "into_sea"),
   pccheck=("motion.sea_cable", "app.lesson_into_sea"), lesson="ws_offshore:2", since="0.2.91", changed="0.2.554")
fn(id="offshore.sea_bends", short="Sea cable units", order=1110, title="Sea cable in offshore units: metres, the sea state's Hs and Tp, bend radii and the MBR",
   family="offshore", panel="FRESING_PT_cables", fold="fr_cables_sea", prop="mbr", text="Min. bend",
   guide="sea-bends", tour=("sea_bends",), pccheck=("motion.sea_bends",), lesson="into_sea:5", since="0.2.381", changed="0.2.554")
fn(id="offshore.sea_current", order=1115, short="Cable current", title="A sea cable leans in the ocean type's current", family="offshore",
   panel="FRESING_PT_cables", fold="fr_cables_sea", button="fresing.cable_sea_add", guide="sea-current",
   tour=("sea_cable",), pccheck=("motion.sea_cable_current",), lesson="into_sea:3", since="0.2.479")
fn(id="offshore.moving_cable", order=1120, short="Moving cable", title="A cable on a moving part", family="offshore", panel="FRESING_PT_cables",
   button="fresing.cable_let_go", guide="moving-cable", tour=("moving_cable",), pccheck=("motion.moving_cable",),
   lesson="winch:6",
   since="0.2.95")
fn(id="offshore.settle", order=1130, title="A let-go cable settles onto the seabed", family="offshore", panel="FRESING_PT_cables",
   fold="fr_cables_sea", prop="sea_settle", guide="settle", tour=("moving_cable", "second_end"), pccheck=("motion.moving_cable", "app.lesson_second_end"),
   lesson="second_end:7", since="0.2.103", changed="0.2.353")
fn(id="offshore.swivel", order=1140, title="A sheave on a swivel turns to its wire", family="offshore", panel="FRESING_PT_cables",
   prop="swivel", guide="swivel", tour=("swivel",), pccheck=("motion.swivel",), lesson="winch:10", since="0.2.103")
fn(id="offshore.spool", order=1150, short="Drums", title="Drums and carousels", family="offshore", panel="FRESING_PT_spools",
   button="fresing.spool_add", guide="drums", tour=("spool", "drums"), pccheck=("motion.spool", "app.lesson_drums"), lesson="drums:5", since="0.2.85", changed="0.2.652")
fn(id="offshore.drum_turns", order=1155, short="What turns", title="What turns with the drum", family="offshore", panel="FRESING_PT_spools",
   button="fresing.drum_turns", guide="drum-turns", tour=("drum_turns",), pccheck=("cables.whole_winch",), since="0.2.652")
fn(id="offshore.vessel_motion", order=1160, title="Vessel motion at sea", family="offshore", panel="FRESING_PT_vessel_motion",
   prop="enabled", guide="vessel-motion", tour=("vessel", "vessel_type", "ship_at_sea"),
   pccheck=("scene.vessel_motion", "scene.vessel_on_type", "cables.wheels_at_sea", "app.lesson_ship_at_sea"),
   lesson="ship_at_sea:3", since="0.2.65", changed="0.2.643")
fn(id="offshore.vessel_work", order=1170, title="Vessel at work: wake, waves, thruster jets", family="offshore",
   panel="FRESING_PT_vessel_work", prop="mode", guide="vessel-work", tour=("vessel_work",),
   pccheck=("scene.vessel_work",), lesson="ship_at_sea:4", since="0.2.127", changed="0.2.730")
fn(id="offshore.wake_trail", order=1172, short="Trail", title="The trail behind the vessel", family="offshore",
   panel="FRESING_PT_vessel_work", prop="trail", guide="vessel-work-trail", tour=("vessel_work",),
   pccheck=("scene.wake",), since="0.2.659")
fn(id="offshore.fast_boat", order=1173, short="Fast boat", title="A fast boat lifts her bow and leaves a hollow, up to 45 knots",
   family="offshore", panel="FRESING_PT_vessel_work", prop="mode", guide="vessel-work-fast", tour=("vessel_work",),
   pccheck=("scene.fast_boat",), since="0.2.756")
fn(id="offshore.float", order=1175, title="Let it float: things ride on the waves", family="offshore",
   panel="FRESING_PT_floaters", button="fresing.float_add", guide="let-it-float", tour=("float", "float_let_go"),
   pccheck=("scene.float",), since="0.2.657",
   manual_estimate=("use", 3600, "key by hand how each thing rises, tilts, turns and drifts on the waves you see, so it "
                                 "neither sinks into them nor hovers over them"))
fn(id="offshore.float_hits", order=1177, short="Hits afloat",
   title="Floating things bump into ships, quays and each other, and rock in a ship's waves", family="offshore",
   panel="FRESING_PT_floaters", prop="float_bump", guide="float-hits", tour=("float_bumps",),
   pccheck=("scene.float_hits",), since="0.2.676",
   manual_estimate=("use", 5400, "key by hand how each floating thing is pushed off by a hull, turns and hits the next one"))
fn(id="offshore.thrusters", order=1180, short="Thrusters", title="The vessel's thrusters", family="offshore", panel="FRESING_PT_vessel_work",
   fold="fr_vessel_thrusters", button="fresing.vessel_thrusters_find", guide="vessel-work", tour=("vessel_work",),
   since="0.2.127")
