"""Task 0724: hand-made cases for what is new since 0.2.523: python3 new_cases.py <tour files> <out.json>"""
import json
import os
import sys

F, DEST = sys.argv[1:3]
W = os.path.expanduser("~/crash/work/")
HUB = os.path.join(os.path.dirname(F), "Learning hub 0.2.615.blend")
WELDS = os.path.join(F, "Welds.blend")
out = []
CTRLZ, SHIFTZ = ["holdkey", "Z", {"ctrl": True}], ["holdkey", "Z", {"ctrl": True, "shift": True}]


def P(t):
    return os.path.join(F, t + ".blend")


def case(id, project, *steps):
    out.append({"id": id, "project": project, "steps": ["open", ["wait", 3]] + list(steps) + ["diag", "walk"]})


def ex(op, **kw):
    return ["execk", "fresing." + op, kw]


def inv(op, **kw):
    return ["opk", "fresing." + op, kw]


UNDO_ALL = ["undo"] * 6 + ["diag", "walk"] + ["redo"] * 6 + ["diag", "walk"]
MIDDLE = {                 # what happens in the middle of a drag or a job
    "undo": [CTRLZ, CTRLZ, SHIFTZ, ["release"], CTRLZ],
    "close": ["closewins", ["wait", 0.5], ["release"], "undo", "redo"],
    "open": [["openother", WELDS], ["wait", 1], ["release"], "undo"],
    "save": [["sum", "S"], ["save", W + "%s.blend"], ["release"], "undo", ["reopen", W + "%s.blend"], ["same", "S"]],
    "client": [ex("workspace_pick", name="Client view"), ["wait", 0.7], ["release"], "undo", "redo",
               ex("workspace_pick", name="All functions"), "undo"],
    "remove": [["py", "bpy.ops.fresing.lead_remove('EXEC_DEFAULT', True)"], ["wait", 0.3], ["release"], "undo", "undo"],
}


def middles(id, project, *head, only=None):
    for k, v in MIDDLE.items():
        if only and k not in only:
            continue
        n = f"{id}-{k}"
        v = [[x[0], x[1] % n] if isinstance(x, list) and len(x) == 2 and "%s" in str(x[1]) else x for x in v]
        case(n, project, *head, *v, "esc", *UNDO_ALL)


LEAD = [["py", "note = [m.name for m in s.lead_motions]"], inv("lead_edit"),
        ["pyw", "L = mod('blender.lead_strip'); ok = L.strip_area(L.window()) is not None", 20], ["wait", 1]]
for w in ("end", "body"):
    middles(f"lead-bar-{w}", HUB, *LEAD, ["hold", f"lead_bar('{w}')", 60, 0])
case("lead-window-buttons", HUB, *LEAD, *[x for i in range(4) for x in (
    ex("lead_new"), ex("lead_row_add"), ex("lead_row_add"), ex("lead_stop_add"), "undo", ex("lead_make_one"),
    ex("lead_bars"), "undo", "undo", "redo", ex("lead_way_back"), ex("lead_backwards"), "undo")], *UNDO_ALL)
case("lead-play-everything", HUB, inv("lead_play"), ["wait", 0.5], ex("lead_new"), "undo", inv("lead_play"),
     ["wait", 0.3], ["save", W + "lp.blend"], inv("lead_play"), ["wait", 0.3], ex("lead_remove"), "undo",
     inv("lead_play"), ["wait", 0.3], ["openother", WELDS], ["wait", 1], "undo")

MULTI = P("Multi-crane lift window")
MHEAD = [["wait", 2], inv("multi_window"),
         ["pyw", "M = mod('blender.multi_window'); w = M.window(); ok = bool(w and M.parts(w).get('strip'))", 20], ["wait", 1], ex("multi_window_propose"), ["wait", 1]]
middles("multi-bar", MULTI, *MHEAD, ["hold", "multi_bar()", -40, 0], only=("undo", "close", "open", "save", "client"))
middles("multi-now", MULTI, *MHEAD, ["hold", "multi_bar('now')", 90, 0], only=("undo", "close", "open", "client"))
case("multi-buttons", MULTI, *MHEAD, ["sum", "A"], ex("multi_window_check"), ex("multi_new"), "undo", "undo", ["same", "A"],
     ex("multi_holds_auto"), ex("multi_window_propose"), "undo", "undo", "redo", ex("multi_remove"), "undo", ["same", "A"],
     ex("multi_window_check"), ["save", W + "multi.blend"], ["sum", "S"], ["reopen", W + "multi.blend"], ["same", "S"],
     *UNDO_ALL)
case("multi-crane-removed", MULTI, *MHEAD, ex("lifting_select"), ex("lifting_remove"), ["wait", 1],
     ex("multi_window_check"), ex("multi_window_propose"), "undo", "undo", *UNDO_ALL)

MAKER = [inv("maker"), ["pyw", "ok = len(C.window_manager.windows) > 1", 6], ["wait", 2]]
OUTD, MILL = P("The ground round the crane"), P("Your floor plan and workshop round the mill")
TAB = [["py", "s.maker.tab = 'OUTDOOR'"], ["target", "second"], ["wait", 0.5]]
for kind, clicks in (("POND", [(.35, .35), (.5, .3), (.6, .45), (.45, .5)]), ("RIVER", [(.3, .3), (.45, .4), (.6, .35)]),
                     ("LAKE", [(.4, .4)])):
    cl = [["click", *c] for c in clicks]
    case(f"water-{kind}", OUTD, *MAKER, *TAB, ["sum", "A"], inv("water_draw", kind=kind), *cl, "undo", "undo", *cl,
         "enter", ["wait", 1], "undo", "redo", *cl, "enter", "esc", "esc", ["sum", "B"], "undo", "undo", "undo", "undo",
         ["same", "A"], "redo", "redo", "redo", "redo", "diag", ["save", W + f"w{kind}.blend"], ["sum", "S"],
         ["reopen", W + f"w{kind}.blend"], ["same", "S"])
case("water-level", OUTD, *MAKER, *TAB, inv("water_draw", kind="POND"), ["click", .35, .35], ["click", .55, .3],
     ["click", .6, .5], ["click", .4, .5], "enter", ["wait", 1], "esc", "esc", inv("water_level_drag"),
     ["hold", "view_spot(.4, .4)", 40, 30], CTRLZ, ["release"], "undo", "undo", "undo", "redo", "redo",
     inv("water_level_drag"), ["hold", "view_spot(.4, .4)", 40, 30], ex("water_remove"), ["release"], *UNDO_ALL)
for brush in ("plants_brush", "terrain_brush"):
    middles(brush, OUTD, *MAKER, *TAB, *([ex("plants_add")] if brush == "plants_brush" else []), inv(brush),
            ["wait", 0.4], ["hold", "view_spot(.4, .4)", 120, 30], only=("undo", "close", "open", "save", "client"))
case("terrain-and-plants-gone", OUTD, *MAKER, *TAB, ["sum", "A"], inv("plants_brush"), ex("terrain_remove"),
     ["click", .4, .4], "undo", ["same", "A"], inv("plants_brush"), ["drag", .3, .3, .6, .5, 8], ex("terrain_remove"),
     "undo", "undo", "undo", ["same", "A"], *UNDO_ALL)
WTAB = [["py", "s.maker.tab = 'WORKSHOP'"], ["target", "second"], ["wait", 0.5]]
for tool in ("ws_mezzanine", "ws_marking", "ws_stair", "ws_draw", "ws_opening", "ws_column", "ws_corner", "ws_machine"):
    middles(tool, MILL, *MAKER, *WTAB, inv(tool), ["click", .4, .4], ["click", .55, .55],
            ["hold", "view_spot(.45, .45)", 80, 40], only=("undo", "close", "open", "save", "client"))
for key in ("ASSEMBLY", "WAREHOUSE"):
    case(f"preset-{key}", MILL, *MAKER, *WTAB, ["sum", "A"],
         ["py", "m = mod('blender.maker_presets'); note = sorted(k for k in dir(m) if not k.startswith('_'))[:60]"],
         ex("ws_preset_pick", key="builtin:" + key), ex("ws_make"), ["wait", 2], "undo", ["same", "A"], "redo", "redo",
         ex("ws_crane_add"), ex("ws_crane_second"), "undo", "undo", ex("ws_mezz_add"), ex("ws_stair_add"), "undo",
         ex("ws_doors_from_layer"), ["save", W + f"p{key}.blend"], ["sum", "S"], ["reopen", W + f"p{key}.blend"],
         ["same", "S"], *UNDO_ALL)

SAME = [["py", "bpy.ops.fresing.import_step('EXEC_DEFAULT', True, filepath=data('test_same_parts.step'), quality='draft')"],
        ["wait", 8], ["py", "r = mod('blender.same_setup').set_up_test_model(scene); note = list(r); MEM['src'] = r['winch'].name; "
                      "MEM['rol'] = r['roller'].name; o = r['winch']; C.view_layer.objects.active = o; o.select_set(True)"],
        "push", ["sum", "A"]]
EMPTY = ["new", ["wait", 3], ex("workspace_pick", name="All functions")]
case("same-setup", HUB, *EMPTY, *SAME, ["py", "bpy.ops.fresing.use_setup_on('INVOKE_DEFAULT', True, source=MEM['src'])"],
     ["wait", 1.5], "enter", ["wait", 1.5], ["sum", "B"], "undo", ["same", "A"], "redo", ["same", "B"],
     ["py", "bpy.ops.fresing.use_setup_on('INVOKE_DEFAULT', True, source=MEM['src'])"], ["wait", 1.5], "undo", "undo",
     "enter", ["wait", 1], *UNDO_ALL)
case("same-setup-save-update", HUB, *EMPTY, *SAME,
     ["py", "SS = mod('blender.same_setup'); f = SS.find(scene, bpy.data.objects[MEM['src']]); note = str(f)[:300]"],
     ["py", "bpy.ops.fresing.use_setup_on('INVOKE_DEFAULT', True, source=MEM['src'])"], ["wait", 1.5], "enter", ["wait", 2],
     ["sum", "B"], ["save", W + "same.blend"], ["reopen", W + "same.blend"], ["same", "B"],
     ["py", "r = next(o for o in scene.objects if o.get('fr_cache') and not o.parent); "
            "mod('blender.reimport').update_model(C, r, str(r['fr_cache'])); note = len(s.joints)"], "push", ["same", "B"],
     *UNDO_ALL)

BOD = P("Split a part into its bodies")
case("bodies", BOD, ["py", "note = [(o.name, o.get('fr_kind')) for o in scene.objects if o.get('fr_name')][:30]"],
     ["sum", "A"], *[x for i in range(6) for x in (["clickpart", i], inv("split_bodies"), ["wait", .8], "enter", ["wait", 1],
                                                 "undo", "redo", inv("one_part_again"), ["wait", .8], "enter", ["wait", 1],
                                                 "undo", "diag")], ["save", W + "bod.blend"], ["sum", "S"],
     ["reopen", W + "bod.blend"], ["same", "S"], *UNDO_ALL)

case("looks-words", HUB, ["py", "note = [k for k in dir(s) if 'word' in k]"], ["sum", "A"],
     ["py", "k = [k for k in dir(s) if 'word' in k and isinstance(getattr(s, k), str)]; note = k\n"
            "for q in k: setattr(s, q, 'boom RAL 5010, base red, hook chrome')"], "push", ["sum", "A"],
     ex("looks_words_preview"), ex("looks_words_apply"), ["sum", "B"], "undo", ["same", "A"], "redo", ["same", "B"],
     ex("looks_words_apply"), ex("scheme_save", name="w"), "undo", "undo", "undo", ["same", "A"], *UNDO_ALL)
case("three-shots", P("Three shots"), ["sum", "A"], ex("propose_shots"), "undo", ex("propose_shots", others=True),
     ex("shot_light"), ex("shot_taste"), "undo", "undo", "redo", ex("camera_remove"), ex("propose_shots", others=True),
     ex("propose_shots"), "undo", "undo", "undo", "redo", "redo", ex("shot_light"), ["save", W + "sh.blend"], ["sum", "S"],
     ["reopen", W + "sh.blend"], ["same", "S"], ex("propose_shots", others=True), *UNDO_ALL)

IMPORT = ["py", "with override(): note = bpy.ops.fresing.import_step('EXEC_DEFAULT', True, filepath=data('test_mill_cabinet.step'), quality='fine')"]
JOBS = {
    "import": (HUB, [IMPORT]),
    "clash": (HUB, [ex("anim_build"), inv("clash_check")]),
    "liquid": (P("Coolant liquid"), [inv("liquid_bake")]),
    "crane-check": (P("Set up a crane from a STEP"), [inv("crane_check")]),
    "fine-sea": (P("The fine sea"), [inv("sea_fine_make")]),
    "rebake": (P("Cable into the sea"), [ex("anim_build"), inv("rebake")]),
    "toolpath": (P("The app makes the toolpath"), [inv("toolpath_make")]),
    "web3d": (HUB, [ex("web3d_export", filepath=W + "page.html"), inv("web3d_export", filepath=W + "page2.html")]),
    "freeways": (HUB, [ex("xv_new"), inv("xv_realistic")]),
    "welds": (P("Welds"), [inv("weld_cad_find")]),
    "arm": (P("Double-arm tool changer"), [inv("cnc_arm_check")]),
    "rotary": (P("4th axis - rotary table"), [inv("cnc_rotary_check")]),
    "house": (P("House from House Planner"), [inv("house_bake")]),
    "lift-make": (P("Lifting plan, crane from numbers"), [inv("lifting_make"), ["wait", 1], "enter"]),
    "quicklook": (HUB, [ex("make_quick_look")]),
}
for k, (proj, start) in JOBS.items():
    for wait in (0.4,):
        run = [*start, ["wait", wait], "modals"]
        case(f"job-{k}-undo", proj, "push", *run, "undo", ["wait", .5], "undo", "redo", "modals", ["wait", 4], "esc", ["wait", 1],
             *UNDO_ALL)
        case(f"job-{k}-save", proj, "push", *run, ["save", W + f"job-{k}.blend"], ["sum", "S"], ["wait", 3], "esc", ["wait", 1],
             ["reopen", W + f"job-{k}.blend"], ["same", "S"], *UNDO_ALL)
        case(f"job-{k}-open", proj, "push", *run, ["openother", WELDS], ["wait", 4], "modals", ["clickpart", 1], *UNDO_ALL)
        case(f"job-{k}-new", proj, "push", *run, "new", ["wait", 4], "modals", *UNDO_ALL)
        case(f"job-{k}-client", proj, "push", *run, ex("workspace_pick", name="Client view"), ["wait", 3], "undo", "esc",
             ex("workspace_pick", name="All functions"), ["wait", 1], *UNDO_ALL)
        case(f"job-{k}-delete", proj, "push", *run, ["py", "\nfor o in list(scene.objects)[:]:\n    if o.get('fr_name') and "
             "o.type == 'MESH': bpy.data.objects.remove(o)\n"], "push", ["wait", 3], "undo", "esc", *UNDO_ALL)
        case(f"job-{k}-work", proj, "push", *run, ex("joint_remove"), ex("group_add", name="x"), ex("anim_clear"),
             ex("anim_build"), ["wait", 2], "undo", "undo", "esc", *UNDO_ALL)

WINS = ["lead_edit", "multi_window", "maker", "materials", "gear_window", "settings", "screens_window", "sling_tables",
        "xv_window", "parts_list", "setup_window", "search", "make_window", "lifting_box", "weld_list", "learn_window"]
for i, a in enumerate(WINS):
    b = WINS[(i + 1) % len(WINS)]
    case(f"two-{a}-{b}", HUB, inv(a), ["wait", 1.5], inv(b), ["wait", 1.5], "winops", ex("lead_new"), ex("group_add", name="q"),
         "undo", "undo", "undo", "redo", "winops", ex("workspace_pick", name="Client view"), ["wait", 1], "winops", "undo",
         ex("workspace_pick", name="All functions"), ["wait", .5], "closewins", *UNDO_ALL)

CAB = P("Cable over sheaves")
for proj in ("Cable over sheaves", "Drums and carousels", "Lay vessel", "Winch, sheaves and a moving end", "Cable into the sea"):
    case(f"cable-edit-{proj}", P(proj), ["sum", "A"], ex("cable_contact_flip"), "undo", ["same", "A"],
         ex("cable_contact_later"), ex("anim_build"), "undo", "undo", ["same", "A"], ex("cable_tightest_frame"),
         ex("cable_contact_remove"), ex("cable_read"), "undo", "undo", ["same", "A"], ex("cable_remove"), "undo", ["same", "A"],
         ex("anim_build"), ex("cable_remove"), "undo", "redo", "undo", "undo", ["same", "A"], ex("spool_remove"), "undo",
         ["same", "A"], ["save", W + "cab.blend"], ["sum", "S"], ["reopen", W + "cab.blend"], ["same", "S"], *UNDO_ALL)
    case(f"cable-draw-{proj}", P(proj), inv("cable_draw"), ["wait", 1], ["clickpart", 1], ["clickpart", 3], "undo",
         ["clickpart", 2], ["clickpart", 4], "enter", ["wait", 1.5], "undo", "redo", ex("anim_build"), *UNDO_ALL)
case("pick-list", HUB, *[x for k in range(3) for x in (inv("pick_from_list"), ["click", .5, .5], "undo", "redo",
     ["py", "w, x, y = view_spot(.5, .5)\nfor v in ('PRESS', 'RELEASE'): w.event_simulate(type='LEFTMOUSE', value=v, alt=True, x=x, y=y)"],
     ["wait", .5], ex("hide_selected"), "undo", "undo", ["click", .52, .48])], *UNDO_ALL)
json.dump(out, open(DEST, "w"))
print(len(out))
