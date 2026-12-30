"""Real-app test, task 0657d: a company's own sling colours in the Lifting gear window.

The invented pipe of test_wrap.step as a load, the card '2 slings round a part', and an invented company table
('Example Lifting Ltd slings', the test tour's) in a temporary Lifting equipment folder. Sling A's Size is picked as the
window's button does (its own undo step): its node picture on the canvas turns the company's blue; one real Ctrl+Z
brings the EN green back, Ctrl+Shift+Z the blue. Version 2 of the table with another colour is offered ('Use the new
one'), changes nothing before it is taken, and one Ctrl+Z takes it back. Put on the load draws the two slings in their
colours; the table window opens from the Size list's last line. Pictures (``0657d_*``) go to $UITEST_OUT/img – the
guide's pictures are made from ``0657d_1_size``, ``0657d_3_table_window`` and ``0657e_2_table_chains``. Task 0657e: the
card '4 legs', the four alike chains drawn as one given the company's 13 mm grade 10 with one pick, one Ctrl+Z; the
table window's chain page.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/st xvfb-run -a -s "-screen 0 2560x1440x24" blender \\
        -p 0 0 2560 1440 --app-template fresing_render --enable-event-simulate --python tools/ui_test_sling_table.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "slingtable",
    "checks": 21,
    "run": "app",
    "about": ("Real app: a company's own sling colours (task 0657d) – a size picked for a sling, its node picture in "
              "the company's colour, Ctrl+Z / Ctrl+Shift+Z, a newer table offered and taken, Put on drawing the "
              "slings in their colours, four alike chains given a size of the table, the table window (ui_test_sling_table.py)"),
}

import copy
import importlib
import json
import os
import subprocess
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_sling_table"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_sling_table.log"), "w")
RESULTS = []
S = {}
R = {"times": {}}
STEPS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def GN():
    return mod("blender.gear_nodes")


def GW():
    return mod("blender.gear_window")


def LW():
    return mod("blender.lifting_wrap")


def LS():
    return mod("core.lifting_set")


def win0():
    return bpy.context.window_manager.windows[0]


def gwin():
    return GW().window()


def part(which):
    return GW().parts(gwin())[which]


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(a=None, kind="WINDOW", w=None):
    w = w or (gwin() if a is not None else win0())
    if a is None:
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def op(name, area="strip", **kw):
    """A button of the window, pressed as a button would be (its undo step, its poll)."""
    a = part(area) if gwin() is not None else None
    fn = getattr(bpy.ops.fresing, name)
    with ov(a, "TOOLS" if area in ("strip", "words") else "WINDOW"):
        return fn("EXEC_DEFAULT", True, **kw)


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or gwin() or win0()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y, w=None, steps=1, frm=None):
    if frm is not None and steps > 1:
        for k in range(1, steps):
            ev("MOUSEMOVE", "NOTHING", frm[0] + (x - frm[0]) * k / steps, frm[1] + (y - frm[1]) * k / steps, w)
    ev("MOUSEMOVE", "NOTHING", x, y, w)


def click(x, y, w=None, **mods):
    move(x, y, w)
    ev("LEFTMOUSE", "PRESS", x, y, w, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, w, **mods)


def key(t, x, y, w=None, **mods):
    move(x, y, w)
    held = [m for m in ("ctrl", "shift", "alt") if mods.get(m)]
    for i, m in enumerate(held):
        ev("LEFT_" + m.upper(), "PRESS", x, y, w, **{h: True for h in held[:i]})
    ev(t, "PRESS", x, y, w, **mods)
    ev(t, "RELEASE", x, y, w, **mods)
    for i, m in reversed(list(enumerate(held))):
        ev("LEFT_" + m.upper(), "RELEASE", x, y, w, **{h: True for h in held[:i]})


def view_key(t, **mods):
    v = part("view")
    key(t, v.x + 30, v.y + 30, **mods)


def the_load():
    return GW().the_load(bpy.context.scene)


def ST():
    return mod("blender.sling_tables")


def TW():
    return mod("blender.tour_sets.lifting_wrap")


def named(name):
    build = mod("blender.build")
    logic = mod("blender.logic")
    out = []
    for r in build.model_roots(bpy.context.scene):
        out += [o for o in [r] + list(logic.descendants(r)) if o.get(build.PROP_NAME) == name]
    return sorted(out, key=lambda o: o.name)


def sling_a():
    return next(n for n in GN().graph(the_load()).nodes if n["kind"] == "round_sling")


def TS():
    return mod("blender.tour_sets.lifting_steel")


def chains():
    return [n for n in GN().graph(the_load()).nodes if n["kind"] == "chain"]


def write_table(version, colour):
    data = copy.deepcopy(TW().EXAMPLE_TABLE)
    data["slings"].update(copy.deepcopy(TS().STEEL_TABLE["slings"]))          # task 0657e: its chains and wire ropes too
    data["version"] = version
    for r in data["slings"]["round_sling"]["rows"]:
        if r["wll"] == TW().COMPANY_WLL:
            r["colour"] = colour
    d = os.path.join(S["lib"], data["name"])
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, data["name"] + ".json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    mod("blender.lifting").library(force=True)


def shot(name, crop="window", area=None):
    """The whole screen (2560 px) and a crop at 100 %: the gear window or one of its areas."""
    redraw()
    with ov():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    w = gwin() or win0()
    with bpy.context.temp_override(window=w, screen=w.screen):
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + "_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    try:
        H = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout)
    except ValueError:
        H = 1440
    if crop == "window":
        x0, y0, x1, y1 = 0, 0, w.width, w.height
    else:
        x0, y0, x1, y1 = area.x, area.y, area.x + area.width, area.y + area.height
    subprocess.run(["convert", path, "-crop", f"{int(x1 - x0)}x{int(y1 - y0)}+{int(w.x + x0)}+{int(H - (w.y + y1))}",
                    "+repage", os.path.join(IMG, name + "_100.png")], check=False)
    log("picture", name)


def step(fn):
    STEPS.append(fn)
    return fn


def pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    try:
        w, h = img.size
        px = np.empty(w * h * img.channels, np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(h, w, img.channels)[..., :3]
    finally:
        bpy.data.images.remove(img)


def bluish(name):
    """Clearly blue pixels of the canvas (the company's #1E88E5 and its shading; nothing else there is that blue)."""
    shot(name, "area", part("canvas"))
    p = pixels(os.path.join(IMG, name + "_100.png"))
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    return int(((b > 0.55) & (b - r > 0.3) & (b - g > 0.12)).sum())


# --------------------------------------------------------------------------------------------------------------------

@step
def s_start():
    check("the extension is on", pkg() is not None)
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    ev("ESC", "PRESS", a.x + 30, a.y + 30, w)
    ev("ESC", "RELEASE", a.x + 30, a.y + 30, w)
    mod("blender.workspaces").use_all(bpy.context.scene)
    S["tmp"] = tempfile.mkdtemp(prefix="slingtable_")
    S["lib"] = os.path.join(S["tmp"], "Lifting equipment")
    bpy.context.scene.fresing.out_folder = S["tmp"]
    mod("blender.ops_make")._kept()["sizes"].pop("gear", None)
    lifting = mod("blender.lifting")
    S["old"] = lifting.user_folders, ST().chosen
    lifting.user_folders = lambda: [S["lib"]]
    ST().chosen = lambda: ""
    write_table(1, TW().COMPANY_COLOUR)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_wrap.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0 or not named("PIPE"):
        return "again"
    sc = bpy.context.scene
    ld = mod("blender.lifting").new_load(sc, [named("PIPE")[0]], "Pipe")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 1.15, "ESTIMATE"
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    bpy.context.view_layer.update()
    mod("blender.panels").open_to("FRESING_PT_lifting_rigging")
    redraw()
    return 0.8


@step
def s_open():
    with ov():
        bpy.ops.fresing.gear_window("EXEC_DEFAULT", True)
    return 0.3


@step
def s_laid():
    if not GW().W.get("laid"):
        return "again"
    return 1.0


@step
def s_card():
    r = op("gear_card", card="2 round part")
    ld = the_load()
    g = GN().graph(ld)
    for n in g.nodes:                          # 5 m slings, as the tour's set
        if n["kind"] == "round_sling":
            n["length"] = TW().WRAP_SLING
    GN().set_graph(ld, g, "numbers")
    GN()._push("Sling length 5 m (test)")
    S["nid"] = sling_a()["id"]
    GN().select_node(S["nid"])
    with ov():
        bpy.ops.ed.undo_push(message="Ready")
    redraw()
    check("the card starts the set with two round slings", r == {"FINISHED"}
          and sum(n["kind"] == "round_sling" for n in GN().graph(ld).nodes) == 2, str(r))
    return 1.5


def pictures_ready():
    PIC = mod("blender.gear_pictures")
    g = GN().graph(the_load())
    return all(PIC.ready("round_sling", {k: v for k, v in n.items() if k not in ("id", "kind")})
               for n in g.nodes if n["kind"] == "round_sling")


@step
def s_before():
    if not pictures_ready():
        redraw()
        return "again"
    S["blue0"] = bluish("0657d_0_en")
    check("the company's table is the one in use", ST().in_use().name == TW().EXAMPLE_TABLE["name"],
          ST().in_use().name)
    return 0.3


@step
def s_pick():
    r = op("gear_leg_set", "words", node=S["nid"], wll=f"{TW().COMPANY_WLL:g}")
    n = sling_a()
    check("sling A's Size takes the company's 3.2 t blue row", r == {"FINISHED"}
          and n.get("colour") == TW().COMPANY_COLOUR and n.get("width") == TW().COMPANY_WIDTH, str(r))
    GN().select_node(S["nid"])
    redraw()
    return 2.0


@step
def s_picture():
    if not pictures_ready():
        redraw()
        return "again"
    S["blue1"] = bluish("0657d_1_size")
    check("its node picture on the canvas is drawn in the company's blue", S["blue1"] > S["blue0"] + 100,
          f"{S['blue0']} -> {S['blue1']} blue pixels")
    shot("0657d_1_size")
    view_key("Z", ctrl=True)
    return 1.0


@step
def s_undo():
    check("one Ctrl+Z brings the EN 1492 green back", sling_a().get("colour") != TW().COMPANY_COLOUR,
          sling_a().get("colour"))
    view_key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_redo():
    check("Ctrl+Shift+Z puts the blue back", sling_a().get("colour") == TW().COMPANY_COLOUR)
    write_table(2, "#FF6F00")
    GN().select_node(S["nid"])
    redraw()
    return 1.0


@step
def s_newer():
    words, sid = ST().newer_line(the_load(), S["nid"])
    check("a newer table is offered and changes nothing by itself",
          "v2 is newer" in words and sling_a().get("colour") == TW().COMPANY_COLOUR, words)
    shot("0657d_2_newer")
    S["sid"] = sid
    with ov():
        bpy.ops.ed.undo_push(message="Ready")
    op("gear_slings_use_newer", "words", table=sid)
    check("Use the new one gives the sling version 2's colour", sling_a().get("colour") == "#FF6F00",
          sling_a().get("colour"))
    view_key("Z", ctrl=True)
    return 1.0


@step
def s_newer_undo():
    check("one Ctrl+Z takes it back", sling_a().get("colour") == TW().COMPANY_COLOUR, sling_a().get("colour"))
    write_table(1, TW().COMPANY_COLOUR)
    GN().select_node(None)
    got = TW().WRAP_SPOTS
    pipe = named("PIPE")[0]
    bb = [pipe.matrix_world @ __import__("mathutils").Vector(c) for c in pipe.bound_box]
    for x in got:
        o = (float(x), sum(v.y for v in bb) / 8.0, max(v.z for v in bb) + 1.0)
        GW().pick_ray(bpy.context, o, (0.0, 0.0, -1.0))
    GW().put_on(bpy.context, the_load())
    redraw()
    return 1.5


@step
def s_put_on():
    drawn = LW().drawn(the_load())
    mats = [m.name for o in drawn for m in o.data.materials if m is not None]
    check("Put on the load draws sling A blue and sling B green",
          len(drawn) == 2 and any(TW().COMPANY_COLOUR in m for m in mats)
          and len({m for m in mats if m.startswith("FR Sling round sling")}) == 2, str(sorted(set(mats))[:5]))
    shot("0657d_4_put_on", "area", part("view"))
    return 0.5


@step
def s_chain_card():
    """Task 0657e: a new set on the card '4 legs' – its four alike chains are one node with '× 4'."""
    GW().take_off(bpy.context.scene, the_load())
    op("gear_card", card="4 legs")
    S["chain"] = chains()[0]["id"]
    GN().select_node(S["chain"])
    with ov():
        bpy.ops.ed.undo_push(message="Ready")
    redraw()
    check("the card's four chains are the table's (10 mm grade 8 is not in it: the 10 mm grade 10)",
          [(n["diameter"], n["grade"], n.get("colour")) for n in chains()] == [(10, 10, "#1E88E5")] * 4, str(chains()[:1]))
    return 1.0


@step
def s_chain_pick():
    row = TS().CHAIN
    r = op("gear_leg_set", "words", node=S["chain"], diameter=f"{row['diameter']:g}", grade=str(row["grade"]))
    check("one pick gives all four chains the company's 13 mm grade 10", r == {"FINISHED"} and len(chains()) == 4
          and all(n.get("wll") == row["wll"] and n.get("wll4") == row["wll4"] and n["diameter"] == 13 for n in chains()), str(r))
    GN().select_node(S["chain"])
    redraw()
    return 2.0


@step
def s_chain_shot():
    shot("0657e_1_chain_size")
    view_key("Z", ctrl=True)
    return 1.0


@step
def s_chain_undo():
    check("one Ctrl+Z takes all four back", [n["diameter"] for n in chains()] == [10] * 4, str([n["diameter"] for n in chains()]))
    with ov(part("words"), "TOOLS"):
        bpy.ops.fresing.sling_tables("INVOKE_DEFAULT")
    return 1.5


@step
def s_table_window():
    wins = [w for w in bpy.context.window_manager.windows if w.screen.get("fr_form") == "fresing.sling_tables"]
    if not wins and S.get("tries", 0) < 6:
        S["tries"] = S.get("tries", 0) + 1
        return "again"
    if wins and (wins[0].height < 600) and S.get("size_tries", 0) < 8:
        S["size_tries"] = S.get("size_tries", 0) + 1
        return "again"
    check("the table window is a whole window, not a slice", bool(wins) and wins[0].width >= 700
          and wins[0].height >= 600, [(w.width, w.height) for w in wins])
    check("the Size list's last line opens the table window", len(wins) == 1,
          [w.screen.get("fr_form") for w in bpy.context.window_manager.windows])
    S["win"] = wins[0] if wins else None
    return 2.5


@step
def s_table_shot():
    w = S.get("win")
    if w is not None:
        redraw()
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
        path = os.path.join(IMG, "0657d_3_table_window_screen.png")
        subprocess.run(["import", "-window", "root", path], check=False)
        H = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout or 1440)
        subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{H - w.y - w.height}", "+repage",
                        os.path.join(IMG, "0657d_3_table_window_100.png")], check=False)
    return 0.5


def table_op(name, **kw):
    w = S["win"]
    a = max(w.screen.areas, key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, "TOOLS")):
        return getattr(bpy.ops.fresing, name)("EXEC_DEFAULT", **kw)


@step
def s_chain_page():
    """Task 0657e: the table window's chain page: the company's three rows, the 13 mm one picked."""
    if S.get("win") is None:
        return 0.1
    form = mod("blender.form_window").data("fresing.sling_tables")
    form.kind = "chain"
    table_op("sling_table_pick", index=2)
    d = mod("blender.ops_sling_tables").draft()
    check("the table window's Chains page holds the company's rows", len(d.rows()) == 3
          and (form.row_diameter, form.row_grade, round(form.row_wll4, 2)) == (13, "10", 14.0) and not d.dirty,
          str([(r.grade, r.diameter, r.wll) for r in d.rows()]))
    for a in S["win"].screen.areas:
        a.tag_redraw()
    redraw()
    return 1.5


@step
def s_chain_page_shot():
    w = S.get("win")
    if w is None:
        return 0.1
    with bpy.context.temp_override(window=w, screen=w.screen):
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, "0657e_2_table_chains_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    H = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout or 1440)
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{H - w.y - w.height}", "+repage",
                    os.path.join(IMG, "0657e_2_table_chains_100.png")], check=False)
    d = mod("blender.ops_sling_tables").draft()
    mod("blender.form_window").data("fresing.sling_tables").kind = "wire_rope"
    check("and its Wire ropes page theirs", [r.diameter for r in d.rows()] == [10, 16], str(d.rows()[:1]))
    mod("blender.form_window").data("fresing.sling_tables").kind = "round_sling"
    return 0.5


@step
def s_question():
    """Task 0833c: changes no file has – Start from EN 1492 asks; Cancel keeps them."""
    w = S.get("win")
    if w is None:
        return 0.1
    OT = mod("blender.ops_sling_tables")
    OT.draft().set_field("label", "one hour of work")
    a = max(w.screen.areas, key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, "TOOLS")):
        bpy.ops.fresing.sling_table_new("EXEC_DEFAULT")
    check("Start from EN 1492 asks before it drops changes that are not saved",
          OT._S["ask"] is not None and OT.draft().field("label") == "one hour of work", OT._S["message"])
    redraw()
    return 1.0


@step
def s_question_shot():
    w = S.get("win")
    if w is None:
        return 0.1
    path = os.path.join(IMG, "0833c_question_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    H = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout or 1440)
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{H - w.y - w.height}", "+repage",
                    os.path.join(IMG, "0833c_question_100.png")], check=False)
    a = max(w.screen.areas, key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, "TOOLS")):
        bpy.ops.fresing.sling_table_answer("EXEC_DEFAULT", answer="CANCEL")
    OT = mod("blender.ops_sling_tables")
    check("Cancel keeps the table and its changes", OT._S["ask"] is None
          and OT.draft().field("label") == "one hour of work")
    OT._S["draft"] = None
    return 0.5


@step
def s_from_settings():
    for w in list(bpy.context.window_manager.windows):
        if w.screen.get("fr_form"):
            with bpy.context.temp_override(window=w, screen=w.screen):
                bpy.ops.wm.window_close()
    return 0.8


@step
def s_settings():
    with ov():
        bpy.ops.fresing.settings("INVOKE_DEFAULT")
    return 2.5


@step
def s_settings_edit():
    w = next((w for w in bpy.context.window_manager.windows if w.screen.get("fr_settings")), None)
    S["settings"] = w
    if w is not None:
        a = max(w.screen.areas, key=lambda a: a.width * a.height)
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, "TOOLS")):
            bpy.ops.fresing.sling_tables("INVOKE_DEFAULT")
    return 3.0


@step
def s_settings_check():
    wins = [w for w in bpy.context.window_manager.windows if w.screen.get("fr_form") == "fresing.sling_tables"]
    check("Edit… in Fresing Settings opens the whole table window too", S.get("settings") is not None
          and len(wins) == 1 and wins[0].height >= 600, [(w.width, w.height) for w in wins])
    return 0.5


@step
def s_end():
    lifting = mod("blender.lifting")
    lifting.user_folders, ST().chosen = S["old"]
    bpy.context.preferences.system.use_region_overlap = S["overlap"]
    return 0.1


@step
def s_finish():
    for w in list(bpy.context.window_manager.windows):
        if w.screen.get("fr_form"):
            with bpy.context.temp_override(window=w, screen=w.screen):
                bpy.ops.wm.window_close()
    if gwin() is not None:
        GW().close()
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_sling_table.json"), "w"), indent=1, default=str)
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        S["again"] = S.get("again", 0) + 1
        if S["again"] < 80:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
