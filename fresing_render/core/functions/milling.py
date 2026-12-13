"""The functions of the family "milling" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

# ----- 4 Motion: milling -----
fn(id="milling.cut", order=1350, title="Milling: material disappears where the bit cuts", family="milling",
   panel="FRESING_PT_milling", button="fresing.mill_add_bit", guide="milling", pccheck=("milling.cut",),
   lesson="mill:4", since="0.2.19")
fn(id="milling.workpiece", order=1360, title="Milling: the workpiece", family="milling", panel="FRESING_PT_milling",
   button="fresing.mill_set_workpiece", guide="milling", tour=("cut_look",), lesson="mill:5", since="0.2.19")
fn(id="milling.from_cnc", order=1370, short="Mill with CNC", title="Milling with the CNC machine's tool and workpiece", family="milling",
   panel="FRESING_PT_milling", button="fresing.mill_from_cnc", guide="milling-cnc", tour=("gcode",),
   pccheck=("milling.shows_program",), since="0.2.171")
fn(id="milling.cut_look", order=1380, title="Cut faces and raw stock", family="milling", panel="FRESING_PT_milling",
   prop="cut_look", guide="milling", tour=("cut_look",), pccheck=("milling.cut_look",), since="0.2.43")
fn(id="milling.marks", order=1390, title="Tool marks on cut faces", family="milling", panel="FRESING_PT_milling", prop="marks",
   guide="tool-marks", tour=("marks",), pccheck=("milling.marks",), since="0.2.73", changed="0.2.205")
fn(id="milling.fast_map", order=1400, title="Fast 3-axis: long programs as a height map", family="milling",
   panel="FRESING_PT_milling", prop="fast_map", guide="milling-fast", tour=("toolpath",),
   pccheck=("milling.fast_map",), since="0.2.117", changed="0.2.145")
fn(id="milling.chips", order=1410, title="Chips", family="milling", panel="FRESING_PT_milling_chips", prop="chips",
   guide="chips", tour=("chips",), pccheck=("milling.chips",), lesson="mill:7", since="0.2.22")
fn(id="milling.toolpath_file", order=1420, short="Toolpath file", title="The made program as a file: Show in folder, Save as…", family="milling",
   panel="FRESING_PT_milling_toolpath", button="fresing.toolpath_save_as", guide="toolpath-file",
   pccheck=("gcode.round",), since="0.2.376")
fn(id="milling.toolpath", order=1430, title="Make a toolpath", family="milling", panel="FRESING_PT_milling_toolpath",
   button="fresing.toolpath_make", guide="toolpath", tour=("toolpath",), pccheck=("milling.toolpath",),
   since="0.2.55", changed="0.2.338",
   manual_estimate=("use", 3600, "program the roughing and finishing passes in a CAM program"))
