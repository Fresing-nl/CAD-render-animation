"""The functions of the family "looks" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import _WORK, fn

# ----- 3 Looks -----
fn(id="looks.materials", order=520, task_ws=('essentials', 'sales', 'quick', 'welding', 'builder'), short="Materials", title="Material groups and their materials", family="looks", panel="FRESING_PT_looks",
   button="fresing.materials", guide="looks", tour=("materials",), pccheck=("looks.materials", "looks.plain_steel"),
   lesson="mill:6", since="0.2.8", changed="0.2.357", manual_estimate=("part", 5, "pick the part and give it its material"))
fn(id="looks.own_material", order=530, short="Own material", title="Your own Blender material stays on its part", family="looks",
   panel="FRESING_PT_looks", button="fresing.let_group_set", guide="own-material", tour=("own_material",),
   pccheck=("looks.own_material",), since="0.2.390")
fn(id="looks.marine", order=540, title="Marine looks: growth, streaks, concrete", family="looks", panel="FRESING_PT_looks",
   button="fresing.materials", guide="looks", tour=("marine",), pccheck=("looks.marine",), since="0.2.94",
   changed="0.2.237")
fn(id="looks.finishes", order=550, task_ws=('essentials', 'welding', 'builder'), title="Finishes: knurls, spun, plates, blasted, grains, perlage", family="looks",
   panel="FRESING_PT_looks", button="fresing.materials", guide="finishes", tour=("finishes",),
   pccheck=("looks.finishes",), since="0.2.229", changed="0.2.302")
# task 0318: carbon fibre that follows every CAD face, the group's Rust slider, better existing looks
fn(id="looks.carbon", order=560, title="Carbon fibre that follows curved parts and folds (no seam)", family="looks",
   panel="FRESING_PT_looks", prop="material", guide="carbon", tour=("finishes",), pccheck=("looks.rust",),
   since="0.2.237")
fn(id="looks.rust", order=570, task_ws=('welding',), title="Rust: a slider per group, only where steel rusts", family="looks",
   panel="FRESING_PT_looks", prop="rust", guide="rust", tour=("finishes",), pccheck=("looks.rust",),
   since="0.2.237")
# task 0807b: a whole machine new, slightly worn or worn out; task 0921a: six sliders, for a thing, a group or the scene
fn(id="looks.condition", order=575, task_ws=('sales', 'quick'), short="Wear and dirt",
   title="How worn, how dirty: worn paint, rust, faded, mud, dust and grease on a part, a machine or the whole scene", family="looks",
   panel="FRESING_PT_wear", button="fresing.condition", guide="condition", tour=("condition",),
   pccheck=("looks.condition", "looks.wear"), since="0.2.656", changed="0.2.755")
# task 0273: the material picker (a window of pictures), this project's materials, own / department / company materials
fn(id="looks.picker", order=580, task_ws=('essentials', 'sales', 'quick', 'welding', 'builder'), short="Material picker",
   title="Material picker: pictures, filters, this project's list, your own and your company's materials",
   family="looks", panel="FRESING_PT_looks", button="fresing.materials", guide="material-picker",
   tour=("material_picker",), pccheck=("looks.picker", "assets.looks"), lesson="ws_essentials:2", since="0.2.241",
   changed="0.2.425")                                   # task 0508: the window became the Assets window (a tab)
fn(id="looks.own_materials", short="Own materials", order=590, title="Your own materials: Save as my material, From a Blender material", family="looks",
   panel="FRESING_PT_looks", button="fresing.mat_save", guide="own-materials", pccheck=("looks.picker",),
   since="0.2.241")
# task 0314: adjust a look – plain sliders per material, live; Reset; the shader editor; "slower" looks marked
fn(id="looks.adjust", order=600, task_ws=('builder',), short="Adjust a look",
   title="Adjust a look: Shine, Metal ↔ paint, Dirt, Relief, Clear coat – live, Reset, Open in the shader editor",
   family="looks", panel="FRESING_PT_looks", button="fresing.look_reset", guide="adjust-a-look",
   tour=("look_adjust",), pccheck=("looks.adjust",), since="0.2.245")
fn(id="looks.rule_sets", order=610, task_ws=('welding', 'builder'), title="Rule sets", family="looks", panel="FRESING_PT_looks",
   button="fresing.rule_set_switch", guide="rule-sets", pccheck=("rules.switch",), since="0.2.13", changed="0.2.319")
# task 0785: looks typed in words (core/look_words.py), no AI
fn(id="looks.words", order=615, task_ws=('sales', 'quick', 'welding'), short="Looks from words",
   title="Describe the looks: type which part gets which colour or material, in English, Dutch or German",
   family="looks", panel="FRESING_PT_looks", button="fresing.looks_words_apply", guide="looks-words",
   tour=("look_words",), pccheck=("looks.words",), since="0.2.614", changed="0.2.643")
fn(id="looks.faces", order=620, task_ws=('welding',), title="Paint faces", family="looks", panel="FRESING_PT_faces", button="fresing.paint_faces",
   guide="faces", tour=("faces",), pccheck=("faces.painted", "faces.undo"), since="0.2.9")
fn(id="looks.decals", order=630, task_ws=('sales',), title="Logos & stickers", family="looks", panel="FRESING_PT_decals",
   button="fresing.decal_add", guide="decals", tour=("decals",), pccheck=("decals.add",), since="0.2.21")
fn(id="looks.welds", order=640, task_ws=('welding',), title="Welds", family="looks", panel="FRESING_PT_welds", button="fresing.weld_add",
   guide="welds", tour=("welds",), pccheck=("looks.welds",), lesson="ws_welding:2", since="0.2.231", changed="0.2.237")
fn(id="looks.weld_symbols", order=660, task_ws=('welding',), short="Weld symbols", title="Weld symbols (ISO 2553): one switch, off by default", family="looks",
   panel="FRESING_PT_welds", prop="symbols", guide="weld-symbols", tour=("welds",), pccheck=("looks.weld_symbols",),
   since="0.2.240", changed="0.2.338")
fn(id="looks.weld_list", order=670, task_ws=('welding',), short="Weld list", title="Weld list and CSV", family="looks", panel="FRESING_PT_welds", button="fresing.weld_list",
   guide="weld-list", tour=("welds",), pccheck=("looks.weld_symbols",), since="0.2.240", changed="0.2.373")
fn(id="looks.weld_cad", order=680, task_ws=('welding',), short="Welds from CAD", title="Welds from the CAD file: solid beads in a STEP become welds",
   family="looks", panel="FRESING_PT_welds", button="fresing.weld_cad_find", guide="welds-from-cad", tour=("welds_cad",),
   pccheck=("looks.weld_cad", "looks.weld_gap"), since="0.2.251", changed="0.2.268")
fn(id="looks.xray", order=690, task_ws=('reviewer',), title="X-ray look", family="looks", panel="FRESING_PT_xray", button="fresing.xray_selected",
   guide="xray", tour=("fade",), pccheck=("motion.fade",), since="0.2.59")
fn(id="looks.cutaway", order=700, task_ws=('reviewer',), title="Slice", family="looks", panel="FRESING_PT_cutaway", button="fresing.cut_add",
   guide="slice", tour=("cutaway",), pccheck=("looks.cutaway",), lesson="ws_product:2", since="0.2.64", changed="0.2.170")
fn(id="looks.find", order=710, task_ws=('quick', 'welding', 'builder'), short="Find & sort", title="Find & sort parts", family="looks", panel="FRESING_PT_find", button="fresing.find_word",
   guide="find", since="0.2.8")
fn(id="looks.rules", order=720, task_ws=('welding', 'builder'), title="Sorting rules", family="looks", panel="FRESING_PT_rules", button="fresing.rule_add",
   guide="rules", since="0.2.8", changed="0.2.357")
fn(id="looks.schemes", order=730, task_ws=('sales',), short="Paint schemes", title="Paint schemes & templates", family="looks", panel="FRESING_PT_schemes",
   button="fresing.scheme_save", guide="schemes", lesson="ws_sales:2", since="0.2.13")
fn(id="looks.scheme_from_ral", order=2560, task_ws=('sales',), short="RAL scheme", title="New paint scheme from RAL numbers",
   family="looks", panel="FRESING_PT_schemes", button="fresing.scheme_from_ral", guide="scheme-from-ral",
   tour=("ralscheme",), pccheck=("scene.sales",), since="0.2.443")
fn(id="view.part_rows", order=2950, short="List shows parts", title="A click on a row of a list shows its parts in the view: "
   "paint groups, sorting rules, search results, welds, cylinders, lead motions, steps, hoses, cables, drums, tracks, "
   "way covers, cuts, cranes and loads, visibility sets, labels, bits and tools … – each kind of list in its own look "
   "(paint groups: edges only, so the paint stays true); 2 Structure still selects", family="looks",
   panel="FRESING_PT_looks", button="fresing.part_show_clear", guide="part-rows", tour=("group_parts",), pccheck=("view.part_rows",),
   since="0.2.416", changed="0.2.445")          # tasks 0476b, 0476c (the zoom icon on the clicked row)
fn(id="looks.texture_folder", order=3050, short="Texture folder", title="Materials > Add my own: a texture folder… – a folder of "
   "pictures (colour, roughness, normal, height, AO, metal) becomes a material in Mine, box-mapped at the real size you "
   "give once", family="looks", panel="FRESING_PT_looks", button="fresing.library_add_texture", guide="texture-folder",
   tour=("poly_haven",), pccheck=("assets.poly_haven",), since="0.2.433",
   workspaces=_WORK + ("lifting",))          # task 0509 (owner 0550 P2 (a))


fn(id="looks.wear_areas", order=576, task_ws=("sales", "quick"), short="Local wear",
   title="Wear in one area, including rust where the water came", family="looks",
   panel="FRESING_PT_wear", fold="fr_wear_areas", button="fresing.wear_area", guide="wear-areas",
   tour=("wear_areas",), pccheck=("looks.wear_areas",), since="next")
