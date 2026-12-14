"""The functions of the family "cnc" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

# ----- 4 Motion: CNC machine -----
fn(id="cnc.machine", order=1190, short="CNC set-up", title="CNC machine set-up", family="cnc", panel="FRESING_PT_cnc", button="fresing.cnc_find_axes",
   guide="cnc", lesson="ws_cnc:2", since="0.2.30", changed="0.2.530")
fn(id="cnc.gcode", order=1200, short="Run G-code", title="Run a G-code program", family="cnc", panel="FRESING_PT_animation",
   button="fresing.block_add", guide="run-gcode", tour=("gcode",), pccheck=("motion.gcode",), since="0.2.30", changed="0.2.374")
fn(id="cnc.program_timeline", order=1210, short="Next tool change", title="The program on the time line: a mark at each tool change, the line that runs",
   family="cnc", panel="FRESING_PT_animation", button="fresing.gcode_next_change", guide="program-on-timeline",
   tour=("cnc_round",), pccheck=("gcode.round",), since="0.2.376")
fn(id="cnc.look_tool", order=1220, short="Look at tool", title="Look at the tool: close to it, everything see-through", family="cnc",
   panel="FRESING_PT_animation", button="fresing.cnc_look_tool", guide="look-at-the-tool", tour=("cnc_round",),
   pccheck=("gcode.round",), since="0.2.376")
fn(id="cnc.travel", order=1230, short="Axis travel", title="Each axis' travel: Build warns at every line past it", family="cnc", panel="FRESING_PT_cnc",
   fold="fr_cnc_machine", prop="x_travel", guide="cnc-travel", tour=("cnc_round",), pccheck=("gcode.round",),
   since="0.2.376")
fn(id="cnc.acceleration", order=1240, title="Speed up and slow down (acceleration)", family="cnc", panel="FRESING_PT_cnc",
   fold="fr_cnc_machine", prop="use_accel", guide="cnc", tour=("accel",), pccheck=("gcode.acceleration",),
   since="0.2.83")
fn(id="cnc.tools", order=1250, title="Tools", family="cnc", panel="FRESING_PT_cnc_tools", button="fresing.cnc_tool_add",
   guide="tools", tour=("tools",), pccheck=("milling.tools",), since="0.2.36")
fn(id="cnc.toolchange_hand", order=1260, title="Tool change by hand", family="cnc", panel="FRESING_PT_cnc_changes",
   prop="change_mode", guide="tool-changes", tour=("hand",), pccheck=("motion.toolchange",), since="0.2.45")
fn(id="cnc.toolchange_person", order=1270, short="Tool by hand", title="A person changes the tool", family="cnc", panel="FRESING_PT_cnc_changes",
   fold="fr_cnc_operator", button="fresing.operator_spots", guide="tool-change-person", tour=("operator",),
   pccheck=("toolchange.person",), since="0.2.132")
fn(id="cnc.atc", order=1280, short="Tool pockets", title="Tool changer with pockets", family="cnc", panel="FRESING_PT_cnc_changes",
   button="fresing.cnc_pocket_click", guide="tool-changes", tour=("atc",), pccheck=("motion.toolchange",),
   since="0.2.45")
fn(id="cnc.doublearm", order=1290, short="Double arm", title="Double-arm tool changer", family="cnc", panel="FRESING_PT_cnc_changes",
   button="fresing.cnc_arm_hub", guide="tool-changes", tour=("doublearm",), pccheck=("motion.doublearm",),
   since="0.2.51", changed="0.2.338")
fn(id="cnc.rotary4", order=1300, title="4th axis", family="cnc", panel="FRESING_PT_cnc_rotary", button="fresing.cnc_rotary_check",
   guide="rotary-axes", tour=("rotary4",), pccheck=("milling.rotary",), since="0.2.52", changed="0.2.530")
fn(id="cnc.rotary5", order=1310, title="5th axis: the tool follows the part", family="cnc", panel="FRESING_PT_cnc_rotary",
   prop="kinematics", guide="rotary-axes", tour=("rotary5",), pccheck=("milling.rotary",), since="0.2.52", changed="0.2.338")
fn(id="cnc.air", order=1320, title="Air blast", family="cnc", panel="FRESING_PT_cnc", fold="fr_cnc_air",
   button="fresing.cnc_air_nozzle", guide="air-blast", tour=("air",), pccheck=("milling.air",), since="0.2.34", changed="0.2.530")
fn(id="cnc.coolant", order=1330, title="Coolant", family="cnc", panel="FRESING_PT_cnc_coolant",
   button="fresing.cnc_coolant_nozzle", guide="coolant", tour=("coolant",), pccheck=("milling.coolant",),
   since="0.2.48", changed="0.2.530")
fn(id="cnc.liquid", order=1340, title="Coolant liquid on the machine", family="cnc", panel="FRESING_PT_cnc_coolant",
   prop="liquid_on", guide="coolant-liquid", tour=("liquid", "liquid4", "liquid5", "liquid_pocket", "liquid_slot",
   "liquid_tilt", "liquid_tray", "liquid_slosh", "liquid_wall"), pccheck=("milling.liquid",), since="0.2.264",
   changed="0.2.276")
