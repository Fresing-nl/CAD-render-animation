"""The functions of the family "machines" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

# ----- 4 Motion: machine parts -----
fn(id="machines.cylinder", order=880, task_ws=('animator', 'builder'), title="Cylinders", family="machines", panel="FRESING_PT_cylinders",
   button="fresing.cylinder_add", guide="cylinders", tour=("cylinder",), pccheck=("joints.cylinder",),
   lesson="ws_builder:2", since="0.2.25",
   manual_estimate=("use", 600, "barrel and rod pivots, constraints and limits"), changed="0.2.352")
fn(id="machines.ball_ends", order=885, task_ws=('animator', 'builder'), short="Ball ends", title="Ball ends and rods of one part: point any way",
   family="machines", panel="FRESING_PT_cylinders", button="fresing.cylinder_rod_add", guide="ball-ends", tour=("ball_ends",),
   pccheck=("joints.ball_ends",), since="0.2.655",
   manual_estimate=("use", 900, "an aim constraint per rod and a check that it keeps its length"))
fn(id="machines.platform", order=887, task_ws=('animator', 'builder'), short="Platforms", family="machines",
   title="Platform on cylinders: tilting tables, gangways kept still at sea", panel="FRESING_PT_platforms",
   button="fresing.platform_setup", guide="platforms", tour=("platform",), pccheck=("motion.platform",), since="0.2.671",
   manual_estimate=("use", 3600, "six cylinders with ball ends, six joints and a check of every stroke"))
fn(id="machines.platform_still", order=888, task_ws=('animator', 'builder'), short="Still at sea", family="machines",
   title="Keep a platform still at sea", panel="FRESING_PT_platforms", prop="still", guide="platform-still", tour=("platform",),
   pccheck=("motion.platform",), since="0.2.671")
fn(id="machines.mechanism", order=890, task_ws=('animator', 'builder'), title="Mechanisms: scissor lift, crank", family="machines",
   panel="FRESING_PT_mechanisms", button="fresing.mechanism_add", guide="mechanisms", tour=("mechanism",),
   pccheck=("joints.mechanism",), since="0.2.26", changed="0.2.597")
fn(id="machines.loops", order=895, task_ws=('animator', 'builder'), short="Closed rings",
   title="Closed rings: the app works out the joints that follow", family="machines", panel="FRESING_PT_loops",
   button="fresing.loop_hold", guide="closed-rings", tour=("ring_lift",), pccheck=("joints.closed_ring",), since="0.2.665",
   manual_estimate=("use", 3600, "bones and inverse kinematics, or every joint keyed by hand, frame by frame"))
fn(id="machines.swashplate", order=897, task_ws=('animator', 'builder'), short="Swashplates", family="machines",
   title="Swashplate: a helicopter's rotor head from five clicks", panel="FRESING_PT_swashplates",
   button="fresing.swash_setup", guide="swashplate", tour=("swashplate",), pccheck=("motion.swashplate",), since="0.2.699",
   manual_estimate=("use", 7200, "twelve joints, four rods and three cylinders with ball ends, and the closed ring that holds them"))
fn(id="machines.waycover", order=900, task_ws=('builder',), title="Way covers", family="machines", panel="FRESING_PT_waycover",
   button="fresing.waycover_make", guide="way-covers", tour=("waycover",), pccheck=("machining.waycover",),
   since="0.2.28", changed="0.2.338", workspaces=("cnc", "education"),
   manual_estimate=("use", 900, "one slide per section with its share of the travel"))
fn(id="machines.waycover_two", order=910, task_ws=('builder',), short="Two way covers", title="Two way covers on one axis", family="machines", panel="FRESING_PT_waycover",
   button="fresing.waycover_cover_add", guide="way-covers", tour=("waycover2",),
   pccheck=("machining.waycover_two",), since="0.2.61", workspaces=("cnc", "education"))
fn(id="machines.hoses", order=920, task_ws=('builder',), short="Hoses & cables", title="Hoses and cables that follow the motion", family="machines", panel="FRESING_PT_flex",
   button="fresing.flex_add_hose", guide="hoses", tour=("hoses",), pccheck=("motion.flex",), since="0.2.78",
   manual_estimate=("use", 1200, "reshape the hose as a curve at the key frames of the motion"))
fn(id="machines.chains", order=930, task_ws=('builder',), title="Drag chains", family="machines", panel="FRESING_PT_flex",
   button="fresing.flex_add_chain", guide="hoses", tour=("chains",), pccheck=("motion.flex",), since="0.2.78")
fn(id="flex.draw_hose", order=940, task_ws=('builder',), title="Draw a hose or cable by clicking: fittings and clips", family="machines",
   panel="FRESING_PT_flex", button="fresing.flex_draw", text="Draw hose", guide="draw-hose", tour=("drawn_hose",),
   pccheck=("motion.drawn",), since="0.2.180",
   manual_estimate=("use", 1500, "model the hose as a curve between the fittings and reshape it at the key frames"))
fn(id="flex.draw_chain", order=950, task_ws=('builder',), title="Draw a drag chain between two brackets", family="machines", panel="FRESING_PT_flex",
   button="fresing.flex_draw", text="Draw drag chain", guide="draw-chain", tour=("drawn_chain",),
   pccheck=("motion.drawn",), since="0.2.180")
fn(id="flex.replace_cad", short="Drawn hose", order=960, task_ws=('builder',), title="A drawn hose, chain or cable replaces the simplified CAD part", family="machines",
   panel="FRESING_PT_flex", button="fresing.drawn_replace", guide="replace-cad", tour=("drawn_replace",),
   pccheck=("motion.drawn",), lesson="winch:5", since="0.2.180")
fn(id="flex.avoid", short="Hose avoids", order=970, task_ws=('builder',), title="Hoses and cables avoid other parts: they lie on them instead of going through",
   family="machines", panel="FRESING_PT_flex", prop="avoid", text="Avoid other parts", guide="flex-avoid",
   tour=("flex_avoid",), pccheck=("motion.flex_avoid",), since="0.2.225",
   manual_estimate=("use", 1800, "reshape the hose by hand at every key frame where it would go through a part"))
fn(id="flex.route", order=980, task_ws=('builder',), title="Shape a hose's route: drag via points between its ends", family="machines",
   panel="FRESING_PT_flex", button="fresing.flex_route", text="Shape the route", guide="flex-route",
   tour=("flex_route",), pccheck=("motion.flex_avoid",), since="0.2.225")
fn(id="flex.kinds", order=990, task_ws=('builder',), title="Hose and cable kinds, colours and standard sizes", family="machines",
   panel="FRESING_PT_flex", prop="hose_kind", text="Kind", guide="flex-kinds", tour=("flex_kinds",),
   pccheck=("motion.flex_kinds",), since="0.2.182")
fn(id="flex.chain_types", order=1000, task_ws=('builder',), title="Drag chain types: open, closed, half-open, steel", family="machines",
   panel="FRESING_PT_flex", prop="chain_kind", text="Type", guide="chain-types", tour=("chain_types",),
   pccheck=("motion.flex_kinds",), since="0.2.182", changed="0.2.288")
fn(id="flex.id_band", order=1010, task_ws=('builder',), title="A hydraulic hose's ID band near each end", family="machines", panel="FRESING_PT_flex",
   prop="id_band", text="ID band", guide="flex-id-band", tour=("flex_kinds",), pccheck=("motion.flex_kinds",),
   since="0.2.288")
fn(id="flex.chain_fill", order=1020, task_ws=('builder',), title="Cables drawn inside an open drag chain", family="machines", panel="FRESING_PT_flex",
   prop="fill_cables", text="Cables inside", guide="chain-fill", tour=("chain_types",),
   pccheck=("motion.flex_kinds",), since="0.2.288")
fn(id="machines.tracks", order=1030, task_ws=('builder',), title="Tracks and belts", family="machines", panel="FRESING_PT_tracks",
   button="fresing.track_add", guide="tracks", tour=("tracks", "tensioner"), pccheck=("motion.tracks", "app.lesson_tensioner"), lesson="tensioner:3", since="0.2.87",
   changed="0.2.338")
fn(id="machines.track_make", order=1031, short="Make a track", task_ws=('animator', 'builder'), title="Make a track from two wheels or a plain block",
   family="machines", panel="FRESING_PT_tracks", button="fresing.track_make", guide="make-track", tour=("track_make",),
   pccheck=("motion.made_chains",), since="0.2.675")
fn(id="machines.digging_chain", order=1032, short="Digging chain", task_ws=('animator', 'builder'), title="Make a digging chain round a boom",
   family="machines", panel="FRESING_PT_tracks", button="fresing.digging_chain_make", guide="make-digging-chain",
   tour=("digging_chain_make",), pccheck=("motion.made_chains",), since="0.2.675")
fn(id="machines.vehicles", order=1035, short="Vehicles", task_ws=('animator', 'builder'), title="Set up a vehicle: wheels, steering, suspension",
   family="machines", panel="FRESING_PT_vehicles", button="fresing.vehicle_setup", guide="vehicles-on-wheels",
   tour=("vehicle_car", "vehicle_truck"), pccheck=("motion.vehicles",), since="0.2.649")
fn(id="machines.vehicle_ride", order=1036, task_ws=('animator', 'builder'), title="A vehicle rides over the ground on its springs",
   family="machines", panel="FRESING_PT_vehicles", prop="ride_firm", text="Soft – Firm", guide="vehicle-ride",
   tour=("vehicle_ride_car", "vehicle_ride_truck"), pccheck=("motion.vehicle_ride",), since="0.2.664")
# task 0847e
fn(id="machines.vehicle_tyres", order=1036.5, task_ws=('animator', 'builder'), short="Soft tyres",
   title="Tyres that squash: a flat on the ground, walls that bulge, hard or soft", family="machines", panel="FRESING_PT_vehicles",
   button="fresing.vehicle_tyres", text="Tyres", guide="vehicle-tyres", tour=("vehicle_tyres",), pccheck=("motion.vehicle_tyres",), since="0.2.691",
   manual_estimate=("use", 1200, "shape every tyre by hand where it stands and key it while the wheel turns"))
# task 0886
fn(id="machines.vehicle_cab", order=1036.7, task_ws=('animator', 'builder'), short="Cab on springs",
   title="A truck's cab nods, leans and bobs on its own springs, shakes while the engine idles, and tilts forward", family="machines",
   panel="FRESING_PT_vehicles", button="fresing.vehicle_cab_tilt", text="Tilt the cab", guide="vehicle-cab", tour=("vehicle_cab",),
   pccheck=("motion.vehicle_cab",), since="0.2.756",
   manual_estimate=("use", 1800, "key the cab, its springs, dampers and hoses by hand for every bend, bump and stop"))
fn(id="machines.vehicle_presets", order=1038, task_ws=('animator', 'builder'), short="Vehicle presets", title="Vehicle presets: keep a set-up, use it on another model",
   family="machines", panel="FRESING_PT_vehicles", button="fresing.vehicle_preset_save", guide="vehicle-presets",
   tour=("vehicle_preset",), pccheck=("motion.vehicle_presets",), since="0.2.682")     # task 0847b
fn(id="machines.track_sets", order=1037, short="Track sets", task_ws=('animator', 'builder'),
   title="Set up a tracked machine: track sets that tilt with the ground", family="machines", panel="FRESING_PT_track_sets",
   button="fresing.trackset_setup", guide="track-sets", tour=("track_sets",), pccheck=("motion.track_sets",), since="0.2.662")
fn(id="machines.transporters", order=1041, short="Transporters", task_ws=('animator', 'builder'),
   title="A modular transporter drives under a load, lifts it and takes it round a corner, level", family="machines",
   panel="FRESING_PT_transporters", button="fresing.transporter_add", guide="heavy-transporters",
   tour=("transporter_corner", "transporter_barge", "transporter_long"), pccheck=("motion.transporters",), since="0.2.703",
   changed="0.2.710")     # task 0889c
fn(id="machines.carry_model", order=1041.2, short="Carry my model", task_ws=('animator', 'builder'),
   title="Your model on a heavy transporter: beams, stools, saddles and chains by themselves", family="machines",
   panel="FRESING_PT_vehicle_supports", button="fresing.supports_carry", guide="carry-my-model",
   tour=("carry_ship_section", "carry_and_leave"), pccheck=("motion.carry_model",), since="next",     # task 0889d
   manual_estimate=("use", 5400, "model the beams and stools to the load's underside, draw the chains, hang all of it on the transporter"))
fn(id="machines.supports_by_hand", order=1041.4, short="Supports by hand", task_ws=('animator', 'builder'),
   title="Supports under a load by hand: moved with their height, sizes, materials, tonnes on each", family="machines",
   panel="FRESING_PT_vehicle_supports", button="fresing.supports_move", guide="supports-by-hand",
   tour=("carry_by_hand",), pccheck=("motion.carry_model",), since="next")     # task 0889d, round 2
fn(id="machines.loose_supports", order=1041.6, short="Supports only", task_ws=('animator', 'builder'),
   title="Fit loose timber, mats and steel supports under a model and estimate pressure", family="machines",
   panel="FRESING_PT_vehicle_supports", button="fresing.dunnage", guide="loose-supports",
   tour=("loose_supports",), pccheck=("motion.loose_supports",), since="next")
fn(id="machines.big_ships", order=1042, short="Big ships", task_ws=('animator', 'builder'),
   title="Big ships: sink and take a load that floats in, let trucks drive aboard, stand up on their legs", family="machines",
   panel="FRESING_PT_big_ships", button="fresing.big_ship_add", guide="big-ships", tour=("ship_float_on", "ship_roll_on", "ship_legs"),
   pccheck=("motion.big_ships",), since="0.2.756",
   manual_estimate=("use", 10800, "key the ship, the load, four tugs and their lines by hand, and make the water that runs off the deck"))     # task 0890f
fn(id="machines.track_stones", order=1039, short="Over stones", task_ws=('animator', 'builder'),
   title="Tracks that give with the ground: over stones, planks and kerbs, also without pivots", family="machines",
   panel="FRESING_PT_track_sets", prop="level", text="The frame", guide="track-stones", tour=("track_stones",),
   pccheck=("motion.track_stones",), since="0.2.694")     # task 0922a
fn(id="machines.track_tension", order=1039.5, short="Track tensioner", task_ws=('animator', 'builder'),
   title="Hydraulic track tensioner: a cylinder that pushes an end wheel outward and keeps the track tight", family="machines",
   panel="FRESING_PT_track_sets", button="fresing.trackset_setup", guide="track-tension", tour=("track_tension",),
   pccheck=("motion.track_tension",), since="0.2.753")     # task 0922c
fn(id="machines.track_drive", order=1040, title="A track that follows a joint (a motor, a cable)", family="machines",
   panel="FRESING_PT_tracks", prop="drive", text="Follows", guide="track-drive", tour=("track_drive",),
   pccheck=("motion.track_drive",), since="0.2.374")
