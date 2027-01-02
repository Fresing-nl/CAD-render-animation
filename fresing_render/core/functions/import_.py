"""The functions of the family "import" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import _WORK, fn

# ----- 1 Import, 2 Structure -----
fn(id="import.step", order=320, task_ws=('essentials', 'quick', 'animator', 'welding', 'builder'), short="Import STEP", title="Import a STEP file", family="import", panel="FRESING_PT_import",
   button="fresing.import_step", guide="import",
   pccheck=("import.crane", "import.machine", "import.materials", "import.shapes", "import.composite", "project.reopen"),
   lesson="crane:1", since="0.1.0",
   changed="0.2.593")                                  # task 0340: the import settings window; 0759: supplier files
fn(id="import.samples", order=325, task_ws=('essentials', 'quick', 'animator', 'welding', 'builder'),
   title="Test pieces before importing a model", short="Test pieces", family="import", panel="FRESING_PT_import",
   button="fresing.sample_add", guide="before-import", tour=("test_pieces",), pccheck=("scene.before_import",), since="next")
fn(id="import.mesh", order=330, task_ws=('essentials', 'quick', 'welding', 'builder'), short="Import mesh", title="Import a mesh model (glTF, OBJ, FBX)", family="import", panel="FRESING_PT_import",
   button="fresing.import_mesh", text="Import mesh model…", guide="mesh-models", tour=("mesh_import",),
   pccheck=("import.mesh", "import.mesh_fbx"), since="0.2.99")
fn(id="import.update", order=340, task_ws=('essentials', 'welding', 'builder'), short="Update revision", title="Model update to a new revision", family="import", panel="FRESING_PT_import",
   button="fresing.import_step", text="Update to new revision…", guide="update-model", tour=("update",),
   pccheck=("model.update", "model.update_keeps", "model.update_look", "model.update_motion", "model.update_safe"), since="0.2.0", changed="0.2.737",
   manual_estimate=("use", 1800, "import the new revision and set up joints, looks and the animation again"))
fn(id="import.two_copies", order=350, task_ws=('builder',), short="STEP twice", title="The same STEP twice", family="import", panel="FRESING_PT_import",
   button="fresing.import_step", guide="import", tour=("copies",), pccheck=("model.two_copies",), since="0.2.44",
   changed="0.2.382")
fn(id="import.drop", order=360, task_ws=('essentials', 'quick', 'animator', 'welding', 'builder'), short="Drop a file", title="Drop a STEP or mesh file on the view", family="import",
   panel="FRESING_PT_import", button="fresing.import_step", text="Import STEP…", guide="drop-a-file",
   pccheck=("import.drop",), since="0.2.218", changed="0.2.305")
fn(id="import.model_name", order=370, short="Model name", title="A model is named after its file: \"from crane_revB.step · "
   "updated 4 Dec\" on its line, Rename… beside it", family="import", panel="FRESING_PT_import",
   button="fresing.model_rename", guide="model-name", tour=("model_name",), pccheck=("files.model_name",), since="0.2.373")
fn(id="import.from_project", order=380, task_ws=('builder',), short="From project", title="Add model from project: a model or subassembly of another "
   "project with its joints, cylinders, mechanisms, way covers, hoses, cables, drums, labels and looks", family="import",
   panel="FRESING_PT_import", button="fresing.add_from_project", text="Add model from project…", guide="from-project",
   tour=("from_project",), pccheck=("place.from_project",), since="0.2.382")
fn(id="import.again", order=390, task_ws=('essentials', 'quick', 'animator', 'welding', 'builder'), short="Import again", title="Imported models: import again from the cache", family="import",
   panel="FRESING_PT_import", fold="fr_import_cached", button="fresing.import_step", text="Import again", guide="imported-models",
   tour=("import_again",), pccheck=("import.again",), since="0.2.218", changed="0.2.305")
fn(id="import.settings", order=400, task_ws=('essentials', 'quick', 'animator', 'welding', 'builder'), short="Import settings", title="Import settings: paint or material for each colour, welds, "
   "detail and up axis before a STEP file is read", family="import", panel="FRESING_PT_import",
   button="fresing.import_settings", guide="import-settings", tour=("painted",), pccheck=("import.settings",),
   since="0.2.305")
fn(id="import.leave_out", order=410, short="Import options", title="Import options: leave out small parts, bolts or "
   "sub-assemblies, simple bolts, on the floor, use these next time without asking; for very large models one object "
   "per sub-assembly and parts hidden inside left out", family="import",
   panel="FRESING_PT_import", button="fresing.import_settings", guide="import-options", tour=("leave_out",),
   pccheck=("import.leave_out", "import.speed"), since="0.2.316", changed="0.2.333")   # tasks 0342, 0341
fn(id="import.up_axis", order=420, task_ws=('quick', 'welding', 'builder'), short="Up axis", title="Change a model's up axis after the import", family="import",
   panel="FRESING_PT_import", button="fresing.model_up_axis", guide="up-axis-after-import",
   tour=("import_again",), pccheck=("import.up_axis",), since="0.2.218",
   workspaces=_WORK + ("lifting",))                 # the Client view never changes a model
fn(id="structure.tree", order=430, task_ws=('essentials', 'quick', 'animator', 'reviewer', 'welding', 'builder'), short="Hide parts", title="Structure: find, select, hide and lock parts", family="import",
   panel="FRESING_PT_structure", button="fresing.hide_selected", text="Hide", guide="structure", lesson="basics_select:3", since="0.1.0",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0553a: a click takes the part under the pointer (the app's ray, never Blender's pick box or its click cycling);
# the same part again = one level deeper, then back
fn(id="structure.click_pick", order=440, short="Click picks", title="A click in the view: the part right under the pointer, or its "
   "sub-assembly; click it again to go one level deeper", family="import", panel="VIEW3D_HT_header",
   button="fresing.click_pick", guide="click-pick", tour=("click_pick",), pccheck=("app.click_pick",), since="0.2.423",
   changed="0.2.481", workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0553c: Alt+click a part – a list of its levels and the parts behind it; a row's parts shown on hover
fn(id="structure.pick_list", order=445, short="Pick from list", title="Alt+click a part: a list of its levels, from the "
   "whole model down to the part, and the parts behind it – rest on a row to see its parts, click to pick it",
   family="import", panel="VIEW3D_HT_header", button="fresing.pick_from_list", guide="pick-from-list",
   tour=("pick_list",), pccheck=("app.pick_list",), since="0.2.581",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0307: G / R move and turn; what cannot move says why at once (locked in place, a built animation)
# task 0338: G / R on a locked part – the Unlock popup by the mouse, then Lock it again in the view's top left
fn(id="structure.move", order=450, task_ws=('builder',), short="Move / turn", title="Move and turn a model, subassembly or part with G / R; a locked one "
   "opens a small Unlock popup by the mouse (then Lock it again); a line in the status bar when it cannot move",
   family="import", panel="FRESING_PT_structure", button="fresing.toggle_lock", guide="moving-parts",
   pccheck=("structure.move", "structure.unlock_popup"), lesson="basics_place:2", since="0.2.216", changed="0.2.250", workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0292: Place (numbers, steps, snap, mouse, arrows and rings, floor, back), Remove…, a lock in every tree row
fn(id="structure.place", order=460, task_ws=('builder',), short="Place", title="Place a model, subassembly or part: X / Y / Z and turns, steps, snap, "
   "Move by a distance along X / Y / Z or an edge, move and turn with the mouse, arrows and rings, Put on the floor, "
   "Back to the CAD place", family="import",
   panel="FRESING_PT_place", button="fresing.place_floor", guide="place", tour=("place", "basics_place"), pccheck=("place.move",),
   lesson="basics_place:3", since="0.2.219", changed="0.2.382", workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0797: press on the selected thing and drag it over the background; the choice upright / with the ground
fn(id="structure.ground_drag", order=465, task_ws=('builder',), short="Drag over ground", title="Drag a machine, sub-assembly "
   "or prop over the ground (press on it and drag): it stands on the terrain, floor, quay or deck under it, upright or "
   "leaning with it; Stand on it again", family="import",
   panel="FRESING_PT_place", button="fresing.ground_drag", guide="ground-drag", tour=("ground_lean", "ground_upright"),
   pccheck=("place.ground_drag",), since="0.2.629", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.remove", order=470, task_ws=('builder',), short="Remove", title="Remove a model, subassembly or parts with what lives on them (a window "
   "lists what goes; Delete / X open it)", family="import", panel="FRESING_PT_place", button="fresing.remove",
   guide="remove-model", tour=("remove",), pccheck=("place.remove",), since="0.2.219",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.copy", order=480, task_ws=('builder',), short="Copy", title="Copy and paste a model, subassembly or parts with its joints, cylinders, "
   "mechanisms, way covers, hoses, cables, drums and labels (Ctrl+C / Ctrl+V, right-click > Copy / Paste here)",
   family="import",
   panel="FRESING_PT_place", button="fresing.paste", guide="copy-paste", tour=("copy",),
   pccheck=("place.copy", "place.copy_cable"),
   since="0.2.227", changed="0.2.271", workspaces=("cnc", "offshore", "product", "education", "lifting"))
# task 0859b: parts made by the app that take any size
fn(id="structure.parts", order=484, task_ws=('builder',), short="Parts library", title="Add a part… – beams, bolts, pipes, wheels, gears and more "
   "that take any size: on a face, a shaft, in a hole (bolts in every hole) or along a line; change it later by typing, or by pulling a green arrow", family="import",
   panel="FRESING_PT_parts", button="fresing.part_use", guide="parts-library", tour=("parts_library", "parts_fasteners", "parts_steel",
   "parts_pipes", "parts_drives", "parts_controls", "parts_ship"), pccheck=("structure.parts",), lesson="parts:2",
   since="0.2.669", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.parts_size", order=486, task_ws=('builder',), short="Resize a part", title="Give a part of the library another size: type it, pull its "
   "green arrow or change one number; Make it … anyway for a size that does not exist", family="import", panel="FRESING_PT_parts",
   button="fresing.part_anyway", guide="parts-size", tour=("parts_library",), lesson="parts:3", pccheck=("structure.parts",), since="0.2.669",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.parts_own", order=486.4, task_ws=('builder',), short="Keep this part", title="Keep this part… – a part of the library with your size, "
   "looks and name, kept for every project; it stands in Add a part… under My own", family="import", panel="FRESING_PT_parts",
   button="fresing.part_keep", guide="parts-own", tour=("parts_own",), lesson="parts:11", pccheck=("structure.parts_own",), since="0.2.701",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.parts_step", order=486.6, task_ws=('builder',), short="Parts as STEP", title="Save as STEP… – library parts as true solids "
   "in mm for Inventor or Fusion, at the zero point or where they stand", family="import", panel="FRESING_PT_parts",
   button="fresing.part_step", guide="parts-step", tour=("parts_own",), lesson="parts:13", pccheck=("structure.parts_own",), since="0.2.701",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.parts_turn", order=487, task_ws=('builder',), short="Make it turn", title="Make it turn – a wheel, gears, a belt or a chain of the parts "
   "library gets its joints in one click", family="import", panel="FRESING_PT_parts", button="fresing.part_turn", guide="parts-turn",
   tour=("parts_library",), lesson="parts:10", pccheck=("structure.parts",), since="0.2.669", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.use_setup_on", order=482, task_ws=('builder',), short="Same set-up",
   title="Use this set-up on… – one winch or roller set up by hand, its joints, mechanisms, cables, drums and rollers "
   "put on every one that is the same (right-click > Use this set-up on…, 2 Structure > Place)", family="import",
   panel="FRESING_PT_place", button="fresing.use_setup_on", guide="use-setup-on",
   pccheck=("place.use_setup_on",), since="0.2.601", changed="0.2.642", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.pattern", order=483, task_ws=('builder',), short="Pattern", title="Pattern… – copies of a machine, "
   "sub-assembly or part in a row, a grid, a circle or along a line (right-click > Pattern…, 2 Structure > Patterns): "
   "light copies that follow the original or working copies with their own joints", family="import",
   panel="FRESING_PT_patterns", button="fresing.pattern", guide="pattern", tour=("pattern",),
   pccheck=("place.pattern",), since="0.2.639", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.split_bodies", order=485, task_ws=('builder',), short="Split bodies", title="Split a part of several "
   "bodies into a sub-assembly of one part per body (right-click > Split into its bodies…, the tick at the import); "
   "One part again puts it back", family="import",
   panel="FRESING_PT_structure", button="fresing.split_bodies", guide="split-bodies", tour=("bodies",),
   pccheck=("import.split_bodies",), since="0.2.594", changed="0.2.644", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.paste_across", order=490, task_ws=('builder',), short="Paste elsewhere", title="Copy in one project, Paste (Ctrl+V) in "
   "another – or in a second app window: the model comes with its joints, cables, drums and looks, at its own "
   "coordinates", family="import",
   panel="FRESING_PT_place", button="fresing.paste", guide="paste-across", tour=("paste_across",),
   pccheck=("place.paste_across",), since="0.2.391", workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.cleanup", order=500, task_ws=('builder',), title="Clean-up: small parts, remove for good", family="import",
   panel="FRESING_PT_cleanup", button="fresing.select_small", guide="cleanup", since="0.2.0",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="structure.visibility", order=510, task_ws=('animator', 'reviewer', 'builder'), title="Visibility sets", family="import", panel="FRESING_PT_visibility",
   button="fresing.vis_save", guide="visibility", pccheck=("states.poses",), since="0.2.12",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="looks.weld_copy", order=650, task_ws=('welding',), short="Weld copies", title="Copies take their welds along", family="import", panel="FRESING_PT_place",
   button="fresing.paste", guide="weld-copies", pccheck=("looks.weld_symbols",), since="0.2.240",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="import.export_mesh", order=2350, short="Export mesh", title="Export mesh: STL, OBJ or glTF of the selection or the whole "
   "model", family="import", panel="TOPBAR_MT_file", button="fresing.export_mesh", text="Export mesh…",
   guide="export-mesh", tour=("size_export",), pccheck=("view.size_export",), since="0.2.291",
   workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 300, "open the model in another program and export it from there"))
fn(id="import.print_model", order=2355, short="3D print model", title="Model for 3D printing: a scale model that moves, "
   "as files for your slicer", family="import", panel="TOPBAR_MT_file", button="fresing.print_model",
   text="Model for 3D printing…", guide="print-model", tour=("print_model",), pccheck=("view.print_model",), since="0.2.666", changed="0.2.737",
   workspaces=_WORK + ("lifting",),
   manual_estimate=("use", 14400, "split the model, thicken it and draw hinges for a 3D printer in CAD"))
