"""Study 0478 – the gear window in the real app (Blender 5.2.3 + the installed extension, under xvfb):

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \
        --app-template fresing_render --enable-event-simulate --python tasks/0478/drive.py -- <out dir> [only=a,b]

Opens the window, takes the owner's pictures (a)–(e) and the extra ones, and checks with simulated mouse and keys:
Ctrl+Z / Ctrl+Shift+Z in the canvas and after Put on the load, Ctrl+C / Ctrl+V, Ctrl+G, our Save as a group node, the
Add menu, refused links, the dots re-solved (times at ~13 / 38 / 200 nodes, a value dragged with and without the
debounce), Home / wheel / pan / box select / delete, a click on a node → the 0476 hook, a node dragged, the editor-type
menu, the Client view, unregister / register with the window open. Writes <out>/drive.json, pictures in <out>/img/.
"""
import json
import os
import subprocess
import sys
import time
import traceback

os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "/tmp/0478_drive")
ONLY = None
for a in argv[1:]:
    if a.startswith("only="):
        ONLY = set(a[5:].split(","))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "drive.log"), "w")
R = {"checks": [], "times": {}}
S = {}

import graph as G  # noqa: E402
import gear_nodes as GN  # noqa: E402
import gear_window as GW  # noqa: E402
import preview  # noqa: E402


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[0478]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    R["checks"].append([name, bool(ok), str(detail)])
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def save():
    json.dump(R, open(os.path.join(OUT, "drive.json"), "w"), indent=1, default=str)


def main_win():
    return next(w for w in bpy.context.window_manager.windows if not w.screen.get(GW.MARK))


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def gw():
    return GW.gear_window()


def canvas_area():
    return GW.parts(gw())[1]


def region(area, kind="WINDOW"):
    return next(r for r in area.regions if r.type == kind)


def ov(area, kind="WINDOW"):
    win = gw() if area in list(gw().screen.areas) else main_win()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region(area, kind))


def tree():
    return bpy.data.node_groups.get(GN.CANVAS)


def node_xy(n):
    """Screen point of a node's header (window coordinates of the gear window)."""
    a = canvas_area()
    r = region(a)
    x, y = r.view2d.view_to_region(n.location.x + 40, n.location.y - 10, clip=False)
    return r.x + x, r.y + y


def ev(t, v="PRESS", x=None, y=None, **mods):
    win = gw()
    if x is None:
        a = canvas_area()
        x, y = a.x + a.width // 2, a.y + a.height // 2
    win.event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def key(t, **mods):
    a = canvas_area()
    x, y = a.x + a.width - 60, a.y + 60
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev(t, "PRESS", x, y, **mods)
    ev(t, "RELEASE", x, y, **mods)


def click(x, y, shift=False):
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev("LEFTMOUSE", "PRESS", x, y, shift=shift)
    ev("LEFTMOUSE", "RELEASE", x, y, shift=shift)


def text_nodes():
    return len(json.loads(bpy.context.scene.get(GN.PROP, '{"nodes":[]}'))["nodes"])


def shot(name, crop=None):
    """The whole screen + the gear window at 100 %."""
    path = os.path.join(IMG, name + "_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    win = gw()
    if win is not None:
        H = 1440
        x, y, w, h = win.x, win.y, win.width, win.height
        top = H - y - h
        subprocess.run(["convert", path, "-crop", f"{w}x{h}+{x}+{top}", "+repage",
                        os.path.join(IMG, name + "_window.png")], check=False)
        if crop:
            cx, cy, cw, ch = crop           # in the window's own pixels, from its top left
            subprocess.run(["convert", path, "-crop", f"{cw}x{ch}+{x + cx}+{top + cy}", "+repage",
                            os.path.join(IMG, name + "_100.png")], check=False)
    log("picture", name)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait(seconds):
    def fn():
        return seconds
    fn.__name__ = f"wait_{seconds}"
    STEPS.append(fn)


# ---------------------------------------------------------------------------------------------------------------------

@step
def s_start():
    check("the extension is on", pkg() is not None)
    GW.APP["pkg"] = pkg()
    win = main_win()
    a = max((x for x in win.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    win.event_simulate(type="ESC", value="PRESS", x=a.x + 30, y=a.y + 30)
    win.event_simulate(type="ESC", value="RELEASE", x=a.x + 30, y=a.y + 30)
    GN.register()
    GW.register()
    GN.LOCKED[0] = lambda: bool(mod("blender.lock").ON[0])
    GW.card_pictures(os.path.join(OUT, "cards"))
    scene = bpy.context.scene
    preview.make_load(scene)
    scene[GN.PROP] = G.dumps(G.template("4 legs + master link"))
    GN.canvas(scene)
    R["ui_scale"] = bpy.context.preferences.system.ui_scale
    R["screen"] = [win.width, win.height]
    return 1.5


@step
def s_open():
    t0 = time.perf_counter()
    GW.open_window()
    S["t_open"] = t0
    return 0.3


@step
def s_layout():
    S.setdefault("tries", 0)
    S["tries"] += 1
    done = GW.layout_step(bpy.context.scene)
    redraw()
    if not done and S["tries"] < 80:
        return "again"
    R["times"]["open_and_lay_out_s"] = round(time.perf_counter() - S["t_open"], 2)
    check("the gear window opened and was laid out", done, f"{S['tries']} steps")
    return 0.8


@step
def s_layout_again():
    GW.layout_step(bpy.context.scene)          # the strip's width after the first draw
    GN.view_all(bpy.context)
    redraw()
    win = gw()
    R["window"] = [win.x, win.y, win.width, win.height]
    R["areas"] = [[a.type, a.ui_type, a.x, a.y, a.width, a.height] for a in win.screen.areas]
    log("window", R["window"], R["areas"])
    return 1.0


def picture_step(name, make, crop=None, select=None):
    def fn():
        scene = bpy.context.scene
        g = make()
        scene[GN.PROP] = G.dumps(g)
        GN.canvas(scene)
        preview.draw(scene, g)
        GN.view_all(bpy.context)
        t = tree()
        for n in t.nodes:
            n.select = False
        if select:
            for n in t.nodes:
                if select(n):
                    n.select = True
                    t.nodes.active = n
        redraw()
        return 1.2

    def fn2():
        GN.view_all(bpy.context)
        redraw()
        return 1.0

    def fn3():
        shot(name, crop)
        return 0.3
    fn.__name__ = "pic_" + name
    STEPS.extend([fn, fn2, fn3])


picture_step("a_4leg_master_link", lambda: G.template("4 legs + master link"), crop=(0, 0, 1100, 760))
picture_step("b_hoist_spreader", G.picture_b, crop=(0, 214, 1000, 726))
picture_step("c_tandem", G.picture_c, crop=(0, 214, 1000, 726))
picture_step("d_group_node", G.picture_d, crop=(0, 214, 1000, 726))
picture_step("e_refused_loop", G.picture_e, crop=(0, 214, 1000, 726))



@step
def s_refused_check():
    t = tree()
    ref = GN.STATE["refused"].get(t.name)
    red = [l for l in t.links if not l.is_valid]
    check("(e) the join is refused, its link red, the message in the header", bool(ref) and len(red) == 1,
          ref[0][2] if ref else "")
    return 0.2


@step
def s_compact_on():
    GN.COMPACT[0] = True
    a = canvas_area()
    a.spaces.active.show_region_ui = True
    bpy.context.scene[GN.PROP] = ""
    t = tree()
    t.nodes.clear()
    return 0.5


def _compact_b():
    g = G.picture_b()
    for n in g["nodes"]:
        n.pop("at", None)
    return G.layout(g, dx=205, dy=78)


@step
def s_compact_tab():
    a = canvas_area()
    for r in a.regions:
        if r.type == "UI":
            try:
                r.active_panel_category = "Gear"
            except (TypeError, ValueError, AttributeError) as exc:
                log("tab:", exc)
    return 0.3


picture_step("b2_compact_look", _compact_b, crop=(0, 214, 1026, 726),
             select=lambda n: n.kind == "hoist")


@step
def s_compact_off():
    GN.COMPACT[0] = False
    a = canvas_area()
    a.spaces.active.show_region_ui = False
    bpy.context.scene[GN.PROP] = ""
    tree().nodes.clear()
    return 0.5


# ----- times: re-solve + redraw at ~13 / 38 / 200 nodes ---------------------------------------------------------------

def timing(n):
    def fn():
        g = G.template("spreader + 4") if n == 13 else G.chain_graph(n)
        scene = bpy.context.scene
        scene[GN.PROP] = G.dumps(g)
        t0 = time.perf_counter()
        GN.canvas(scene)
        t_build = time.perf_counter() - t0
        GN.view_all(bpy.context)
        S["timing"] = (n, len(g["nodes"]), t_build)
        return 0.8

    def fn2():
        n_, nodes, t_build = S["timing"]
        a = canvas_area()
        t = tree()
        with ov(a):
            bpy.ops.wm.redraw_timer(type="DRAW", iterations=2)
            t0 = time.perf_counter()
            bpy.ops.wm.redraw_timer(type="DRAW", iterations=5)
            t_draw = (time.perf_counter() - t0) / 5
        solves = []
        both = []
        for _ in range(5):
            t0 = time.perf_counter()
            GN.solve_now(t)
            solves.append(time.perf_counter() - t0)
            with ov(a):
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            both.append(time.perf_counter() - t0)
        R["times"][f"nodes_{nodes}"] = {"build_canvas_ms": round(t_build * 1000, 1),
                                        "redraw_canvas_ms": round(t_draw * 1000, 1),
                                        "solve_ms": round(sorted(solves)[2] * 1000, 2),
                                        "solve_and_redraw_ms": round(sorted(both)[2] * 1000, 1),
                                        "canvas_px": [a.width, a.height]}
        log("timing", nodes, R["times"][f"nodes_{nodes}"])
        if nodes >= 150:
            shot("f_200_nodes")
        return 0.3
    fn.__name__ = f"timing_{n}"
    STEPS.extend([fn, fn2])


for _n in (13, 38, 200):
    timing(_n)


# ----- a value dragged: 60 changes 16 ms apart, with and without the debounce -------------------------------------

def drag_value(debounce):
    def fn():
        GN.DEBOUNCE[0] = debounce
        scene = bpy.context.scene
        scene[GN.PROP] = G.dumps(G.chain_graph(200))
        GN.canvas(scene)
        S["drag"] = {"i": 0, "solves0": len(GN.STATE["solves"]), "t0": time.perf_counter(), "writes0": GN.STATE["writes"]}
        return 0.5

    def fn2():
        d = S["drag"]
        leg = next(x for x in tree().nodes if x.kind == "chain_leg")
        leg.length = 1.0 + d["i"] * 0.01
        redraw()
        d["i"] += 1
        if d["i"] < 60:
            return "again16"
        d["t1"] = time.perf_counter()
        return 0.6

    def fn3():
        d = S["drag"]
        R["times"][f"value_drag_debounce_{debounce}"] = {
            "changes": 60, "solves": len(GN.STATE["solves"]) - d["solves0"], "writes": GN.STATE["writes"] - d["writes0"],
            "seconds_for_60_changes": round(d["t1"] - d["t0"], 2)}
        log("drag", debounce, R["times"][f"value_drag_debounce_{debounce}"])
        GN.DEBOUNCE[0] = 0.12
        return 0.2
    fn.__name__ = f"drag_{debounce}"
    STEPS.extend([fn, fn2, fn3])


drag_value(0.0)
drag_value(0.12)


# ----- undo / redo, copy / paste, Ctrl+G, own group, keys -------------------------------------------------------------

@step
def s_card_for_undo():
    a = canvas_area()
    with ov(a):
        bpy.ops.frgear.template("EXEC_DEFAULT", True, card="2 legs")
    GN.view_all(bpy.context)
    redraw()
    return 0.8


@step
def s_frame_after_draw():
    GN.view_all(bpy.context)             # (measured: right after a build Blender does not know the nodes' sizes yet –
    redraw()                             #  frame all then zooms to the maximum; it works after one draw)
    return 0.6


@step
def s_delete_node():
    t = tree()
    S["n0"] = len(t.nodes)
    S["text0"] = text_nodes()
    for n in t.nodes:
        n.select = n.kind == "shackle" and n is not None
    sh = [n for n in t.nodes if n.kind == "shackle"]
    for n in sh[1:]:
        n.select = False
    for n in t.nodes:
        n.select = False
    x, y = node_xy(sh[0])
    a = canvas_area()
    log("click at", x, y, "canvas", a.x, a.y, a.width, a.height, "view", view_rect())
    click(x, y)                            # a real click selects it (and is the 0476 hook's case too)
    S["clicked"] = sh[0].get("gid")
    S["clicked_node"] = sh[0].name
    return 0.4


@step
def s_delete_node2():
    t = tree()
    n = t.nodes.get(S["clicked_node"])
    log("after click: selected", n.select if n else None, "active", t.nodes.active.name if t.nodes.active else None)
    check("a click on a node reaches the 0476 hook", any(c[0] == S["clicked"] for c in GN.STATE["clicks"]),
          f"clicks {GN.STATE['clicks'][-2:]}, draw-watch hits {GN.STATE.get('draw_hits', 0)}")
    R["click_hook_by"] = "msgbus" if GN.STATE.get("draw_hits", 0) == 0 else "draw handler"
    key("X")
    return 0.6


@step
def s_after_delete():
    t = tree()
    S["n1"] = len(t.nodes)
    S["text1"] = text_nodes()
    check("X in the canvas deletes the node and the text follows", S["n1"] == S["n0"] - 1 and S["text1"] == S["text0"] - 1,
          f"nodes {S['n0']}→{S['n1']}, text {S['text0']}→{S['text1']}")
    key("Z", ctrl=True)
    return 0.8


@step
def s_after_undo():
    t = tree()
    n2, text2 = len(t.nodes), text_nodes()
    check("Ctrl+Z in the canvas brings the node back, canvas and text together", n2 == S["n0"] and text2 == S["text0"],
          f"nodes {n2}, text {text2}")
    key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_after_redo():
    t = tree()
    check("Ctrl+Shift+Z deletes it again", len(t.nodes) == S["n1"] and text_nodes() == S["text1"],
          f"nodes {len(t.nodes)}, text {text_nodes()}")
    key("Z", ctrl=True)
    return 0.8


@step
def s_put_on_load():
    a = canvas_area()
    old = bpy.data.objects.get(preview.COLL)     # (the pictures left a preview: start without one, as an undo step)
    if old is not None:
        bpy.data.objects.remove(old)
        with ov(a):
            bpy.ops.ed.undo_push(message="no preview")
    with ov(a):
        bpy.ops.frgear.put_on_load("EXEC_DEFAULT", True)
    S["prev"] = bpy.data.objects.get(preview.COLL) is not None
    S["nodes_put"] = len(tree().nodes)
    redraw()
    return 0.6


@step
def s_put_undo():
    S["objs_put"] = len(bpy.data.objects)
    key("Z", ctrl=True)
    return 0.8


@step
def s_put_undo2():
    check("Ctrl+Z after Put on the load takes the preview away, the canvas stays",
          S["prev"] and bpy.data.objects.get(preview.COLL) is None and len(tree().nodes) == S["nodes_put"],
          f"preview before {S['prev']}, after {bpy.data.objects.get(preview.COLL) is not None}, nodes {len(tree().nodes)}, "
          f"objects {S['objs_put']} → {len(bpy.data.objects)}")
    return 0.2


@step
def s_copy_paste():
    t = tree()
    S["n_cp"] = len(t.nodes)
    for n in t.nodes:
        n.select = False
    leg = next(n for n in t.nodes if n.kind == "chain_leg")
    x, y = node_xy(leg)
    click(x, y)
    key("C", ctrl=True)
    key("V", ctrl=True)
    return 0.8


@step
def s_copy_paste2():
    t = tree()
    gids = [n.get("gid") for n in t.nodes]
    check("Ctrl+C / Ctrl+V copies a node in the canvas with its own id", len(t.nodes) == S["n_cp"] + 1 and
          len(set(gids)) == len(gids), f"nodes {S['n_cp']}→{len(t.nodes)}, ids unique {len(set(gids)) == len(gids)}")
    a = canvas_area()
    with ov(a):
        R["ctrl_g_poll"] = bpy.ops.node.group_make.poll()
    for n in t.nodes:
        n.select = n.kind in ("chain_leg", "shackle")
    S["n_g"] = len(t.nodes)
    key("G", ctrl=True)
    return 0.6


@step
def s_ctrl_g():
    t = tree()
    R["ctrl_g_result"] = f"nodes {S['n_g']} → {len(t.nodes)}; group_make.poll() = {R['ctrl_g_poll']}"
    check("Blender's Ctrl+G does not make a group in a Python tree (measured)", len(t.nodes) == S["n_g"],
          R["ctrl_g_result"])
    return 0.2


@step
def s_own_group():
    a = canvas_area()
    with ov(a):
        bpy.ops.frgear.template("EXEC_DEFAULT", True, card="4 legs + master link")
    t = tree()
    for n in t.nodes:
        n.select = n.kind in ("quad_set", "chain_leg", "shackle")
    S["n_og"] = len(t.nodes)
    with ov(a):
        r = bpy.ops.frgear.save_group("EXEC_DEFAULT", True, name="4-leg 10 mm")
    t = tree()
    grp = [n for n in t.nodes if n.kind == "group"]
    check("our Save as a group node: 9 nodes become one group node with 4 ends", r == {"FINISHED"} and len(grp) == 1
          and len(grp[0].outputs) == 4, f"nodes {S['n_og']}→{len(t.nodes)}")
    GN.view_all(bpy.context)
    for n in t.nodes:
        n.select = n.kind == "group"
    redraw()
    return 1.0


@step
def s_own_group_pic():
    shot("g_saved_group", crop=(0, 214, 1000, 726))
    key("Z", ctrl=True)
    return 0.8


@step
def s_own_group_undo():
    t = tree()
    check("Ctrl+Z after Save as a group node gives the 9 nodes back", len(t.nodes) == S["n_og"] and
          not [n for n in t.nodes if n.kind == "group"], f"nodes {len(t.nodes)}")
    return 0.2


# ----- keys and mouse: Home, wheel, pan, box select ------------------------------------------------------------------

def view_rect():
    r = region(canvas_area())
    a = r.view2d.region_to_view(0, 0)
    b = r.view2d.region_to_view(r.width, r.height)
    return (round(a[0]), round(a[1]), round(b[0]), round(b[1]))


@step
def s_keys0():
    GN.view_all(bpy.context)
    redraw()
    return 0.6


@step
def s_keys():
    S["v0"] = view_rect()
    a = canvas_area()
    x, y = a.x + a.width // 2, a.y + a.height // 2
    ev("MOUSEMOVE", "NOTHING", x, y)
    for _ in range(3):
        ev("WHEELDOWNMOUSE", "PRESS", x, y)
    return 0.5


@step
def s_keys2():
    S["v1"] = view_rect()
    check("the wheel zooms the canvas", (S["v1"][2] - S["v1"][0]) != (S["v0"][2] - S["v0"][0]), f"{S['v0']} → {S['v1']}")
    a = canvas_area()
    x, y = a.x + a.width // 2, a.y + a.height // 2
    ev("MIDDLEMOUSE", "PRESS", x, y)
    for k in range(1, 6):
        ev("MOUSEMOVE", "NOTHING", x + 30 * k, y)
    ev("MIDDLEMOUSE", "RELEASE", x + 150, y)
    return 0.5


@step
def s_keys3():
    S["v2"] = view_rect()
    check("the middle mouse pans", S["v2"][0] != S["v1"][0], f"{S['v1']} → {S['v2']}")
    key("HOME")
    return 0.5


@step
def s_keys4():
    S["v3"] = view_rect()
    check("Home frames all nodes", S["v3"] != S["v2"], f"{S['v2']} → {S['v3']}")
    t = tree()
    for n in t.nodes:
        n.select = False
    a = canvas_area()
    r = region(a)
    key("B")
    x0, y0 = r.x + 5, r.y + r.height - 5
    x1, y1 = r.x + r.width // 2, r.y + 5
    ev("MOUSEMOVE", "NOTHING", x0, y0)
    ev("LEFTMOUSE", "PRESS", x0, y0)
    for k in range(1, 6):
        ev("MOUSEMOVE", "NOTHING", x0 + (x1 - x0) * k // 5, y0 + (y1 - y0) * k // 5)
    ev("LEFTMOUSE", "RELEASE", x1, y1)
    return 0.5


@step
def s_keys5():
    t = tree()
    sel = [n for n in t.nodes if n.select]
    check("B + drag box-selects nodes", 0 < len(sel) < len(t.nodes), f"{len(sel)} of {len(t.nodes)}")
    # drag a node: does the tree's update() run? (positions in the text)
    for n in t.nodes:
        n.select = False
    n = next(n for n in t.nodes if n.kind in ("master_link", "quad_set"))
    S["drag_loc"] = tuple(n.location)
    S["writes_before_drag"] = GN.STATE["writes"]
    x, y = node_xy(n)
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    for k in range(1, 8):
        ev("MOUSEMOVE", "NOTHING", x + 12 * k, y - 6 * k)
    ev("LEFTMOUSE", "RELEASE", x + 84, y - 42)
    S["drag_node"] = n.get("gid")
    return 0.6


@step
def s_drag2():
    t = tree()
    n = next(x for x in t.nodes if x.get("gid") == S["drag_node"])
    moved = tuple(n.location) != S["drag_loc"]
    wrote = GN.STATE["writes"] - S["writes_before_drag"]
    R["node_drag"] = {"moved": moved, "writes_during_drag": wrote}
    check("a node dragged with the mouse moves (positions reach the text by update or at save)", moved,
          f"writes during the drag: {wrote}")
    return 0.2


# ----- the Add menu, the editor-type menu, the shader editor untouched ----------------------------------------------

@step
def s_add_menu():
    a = canvas_area()
    x, y = a.x + a.width // 3, a.y + a.height - 120
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev("A", "PRESS", x, y, shift=True)
    ev("A", "RELEASE", x, y, shift=True)
    return 0.8


@step
def s_add_menu2():
    shot("h_add_menu", crop=(0, 214, 1000, 726))
    ev("ESC", "PRESS")
    ev("ESC", "RELEASE")
    return 0.4


@step
def s_shader_untouched():
    """The main window's timeline turned into a Shader editor for a moment: our kinds are not in its Add menu, our tree
    type is not offered there (poll off), and back."""
    win = main_win()
    area = min((a for a in win.screen.areas if a.type in ("DOPESHEET_EDITOR", "TIMELINE", "VIEW_3D")),
               key=lambda a: a.height)
    S["shader_area"] = (area, area.ui_type)
    area.ui_type = "ShaderNodeTree"
    import nodeitems_utils
    items = []
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region(area)):
        for cat in nodeitems_utils._node_categories.get("FR_GEAR", [[]])[0]:
            items.append((cat.identifier, cat.poll(bpy.context)))
    check("our Add-menu kinds stay out of the Shader editor", not any(p for _i, p in items), items)
    GN.POLL_ANYWHERE[0] = False
    try:
        area.ui_type = GN.TREE
        R["main_window_can_show_gear_with_poll_off"] = area.ui_type == GN.TREE
    except (TypeError, ValueError) as exc:
        R["main_window_can_show_gear_with_poll_off"] = f"refused: {exc}"
    log("set ui_type with poll off:", R["main_window_can_show_gear_with_poll_off"])
    area.ui_type = "ShaderNodeTree"
    return 0.5


@step
def s_editor_menu():
    """The editor-type menu of the canvas header (poll: only in the gear window) – a picture with it open."""
    a = canvas_area()
    hdr = region(a, "HEADER")
    x, y = hdr.x + 18, hdr.y + hdr.height // 2
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    ev("LEFTMOUSE", "RELEASE", x, y)
    return 0.8


@step
def s_editor_menu2():
    shot("i_editor_type_menu_gear_window", crop=(0, 214, 1000, 726))
    ev("ESC", "PRESS")
    ev("ESC", "RELEASE")
    win = main_win()
    area, was = S["shader_area"]
    hdr = next((r for r in area.regions if r.type == "HEADER" and r.height > 1), None)
    if hdr is not None:
        x, y = hdr.x + 18, hdr.y + hdr.height // 2
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    S["main_hdr"] = hdr is not None
    return 0.8


@step
def s_editor_menu3():
    if S["main_hdr"]:
        path = os.path.join(IMG, "j_editor_type_menu_main_window_screen.png")
        subprocess.run(["import", "-window", "root", path], check=False)
    win = main_win()
    win.event_simulate(type="ESC", value="PRESS", x=10, y=10)
    win.event_simulate(type="ESC", value="RELEASE", x=10, y=10)
    area, was = S["shader_area"]
    area.ui_type = was
    GN.POLL_ANYWHERE[0] = True
    return 0.5


# ----- the Client view ---------------------------------------------------------------------------------------------

@step
def s_client():
    a = canvas_area()
    with ov(a):
        bpy.ops.frgear.template("EXEC_DEFAULT", True, card="2 legs")
    win = main_win()
    area = max((x for x in win.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region(area)):
        try:
            bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
        except Exception as exc:  # noqa: BLE001
            log("workspace_pick:", exc)
    return 1.5


@step
def s_client2():
    R["client_view_lock_on"] = bool(mod("blender.lock").ON[0])
    R["gear_window_still_open_in_client_view"] = gw() is not None
    if gw() is None:
        check("Client view: the gear window", False, "closed")
        return 0.2
    t = tree()
    S["n_cv"] = len(t.nodes)
    S["text_cv"] = bpy.context.scene.get(GN.PROP)
    sh = next(n for n in t.nodes if n.kind == "shackle")
    x, y = node_xy(sh)
    click(x, y)
    key("X")
    return 0.8


@step
def s_client3():
    t = tree()
    R["client_view_after_X"] = {"nodes": len(t.nodes), "before": S["n_cv"],
                                "text_unchanged": bpy.context.scene.get(GN.PROP) == S["text_cv"]}
    check("Client view: X in the canvas changes nothing (the canvas is built again from the text)",
          len(t.nodes) == S["n_cv"] and R["client_view_after_X"]["text_unchanged"], R["client_view_after_X"])
    R["client_view_reverts_after_X"] = GN.STATE.get("reverts", 0)
    sh = next(n for n in t.nodes if n.kind == "shackle")
    S["cv_wll"] = sh.wll
    sh.wll = "1.0"                       # a value changed (as a drag on the field would)
    S["cv_gid"] = sh.get("gid")
    return 0.6


@step
def s_client3b():
    t = tree()
    sh = next(n for n in t.nodes if n.get("gid") == S["cv_gid"])
    R["client_view_value_change"] = {"reverts": GN.STATE.get("reverts", 0), "value_now": sh.wll, "was": S["cv_wll"],
                                     "text_unchanged": bpy.context.scene.get(GN.PROP) == S["text_cv"]}
    check("Client view: a value changed on a node is put back from the text", sh.wll == S["cv_wll"] and
          R["client_view_value_change"]["text_unchanged"], R["client_view_value_change"])
    GN.view_all(bpy.context)
    redraw()
    return 0.6


@step
def s_client_pic():
    shot("k_client_view", crop=(0, 214, 1000, 726))
    win = main_win()
    area = max((x for x in win.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region(area)):
        try:
            mod("blender.workspaces").use_all(bpy.context.scene)
        except Exception as exc:  # noqa: BLE001
            log("use_all:", exc)
    return 1.0


# ----- unregister / register with the window open ---------------------------------------------------------------------

@step
def s_unreg():
    R["lock_after_client"] = bool(mod("blender.lock").ON[0])
    t0 = time.perf_counter()
    GN.unregister()
    R["times"]["unregister_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    t = bpy.data.node_groups.get(GN.CANVAS)
    a = canvas_area()
    R["unregistered_window"] = {"tree": getattr(t, "bl_idname", None), "area": a.ui_type if a else None,
                                "space_tree": getattr(getattr(a.spaces.active, "node_tree", None), "name", None) if a else None}
    redraw()
    return 0.8


@step
def s_unreg_pic():
    shot("l_unregistered", crop=(0, 214, 1000, 726))
    t0 = time.perf_counter()
    GN.register()
    R["times"]["register_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    t = bpy.data.node_groups.get(GN.CANVAS)
    a = canvas_area()
    R["registered_again_window"] = {"tree": getattr(t, "bl_idname", None), "area": a.ui_type if a else None,
                                    "nodes": len(t.nodes) if t else None}
    check("unregister → register with the window open: the canvas comes back", t is not None and
          t.bl_idname == GN.TREE and a is not None, R["registered_again_window"])
    return 0.5


@step
def s_save_reopen():
    path = os.path.join(OUT, "drive_saved.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    R["saved_kb"] = os.path.getsize(path) // 1024
    return 0.5


@step
def s_end():
    R["solve_count"] = len(GN.STATE["solves"])
    save()
    fails = [c[0] for c in R["checks"] if not c[1]]
    log("FAILS:", fails)
    log("done")
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    base = ("s_start", "s_open", "s_layout", "s_layout_again", "s_end")
    if ONLY and fn.__name__ not in base and not any(o in fn.__name__ for o in ONLY):
        _i[0] += 1
        return 0.0
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        save()
        r = 0.5
    if r == "again":
        return 0.2
    if r == "again16":
        return 0.016
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
