"""Study 0503 – route 1 in the real app (Blender 5.2.3 + the installed extension, under xvfb, 2560 x 1440):

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \\
        --app-template fresing_render --enable-event-simulate --python tasks/0503/drive.py -- <out> [look=wide] [only=…]

The gear window of 0478 (cards on top, canvas left, load right) with the top-down canvas; every picture of the brief;
simulated mouse and keys for: a drag that snaps (with its snap mark mid-drag), an in-between drop, a refused drop, a
node moved onto another, Shift+A + type + click, the gear strip (click a node, then a piece), X (in a chain, a branch,
the start), Ctrl+Z / Ctrl+Shift+Z after each, Ctrl+C / Ctrl+V, the Client view, save + reopen, the Shader editor
untouched, a node click → the 0476 hook, timings at ~13 / 40 / 200 nodes, how many rows fit. Writes <out>/drive.json.
"""
import json
import os
import statistics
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
OUT = os.path.abspath(argv[0] if argv else "/tmp/0503_drive")
OPT = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
ONLY = set(OPT["only"].split(",")) if "only" in OPT else None
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "drive.log"), "w")
R = {"checks": [], "times": {}, "sets": {}, "events": []}
S = {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[0503]", msg, flush=True)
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


import topdown as TD  # noqa: E402
TD.use(mod("core.lifting_set"))
import pictures as PIC  # noqa: E402
import canvas as C  # noqa: E402
import sets as SETS  # noqa: E402
import window as GW  # noqa: E402

C.set_look(OPT.get("look", "wide"))
C.PIC_DRAW[0] = OPT.get("pics", "icon")


def save():
    R["events"] = C.STATE["events"][-80:]
    R["reconciles"] = C.STATE["reconciles"]
    R["picture_times"] = {k: v for k, v in PIC._P["times"].items()}
    json.dump(R, open(os.path.join(OUT, "drive.json"), "w"), indent=1, default=str)


def main_win():
    return next(w for w in bpy.context.window_manager.windows if not w.screen.get(GW.MARK))


def gw():
    return GW.gear_window()


def canvas_area():
    return GW.parts(gw())[1]


def region(area, kind="WINDOW"):
    return next(r for r in area.regions if r.type == kind)


def ov(area=None, kind="WINDOW"):
    area = area or canvas_area()
    win = gw() if gw() is not None and area in list(gw().screen.areas) else main_win()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region(area, kind))


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def tree():
    return C.tree(make=False)


def node(gid=None, kind=None, name=None):
    g = C.graph()
    t = tree()
    for n in t.nodes:
        x = g.node(n.get("gid", ""))
        if x is None:
            continue
        if gid and n.get("gid") != gid:
            continue
        if kind and x.get("kind") != kind:
            continue
        if name and x.get("name") != name:
            continue
        return n
    return None


def gid_of(kind, nth=0, g=None, where=None):
    g = g or C.graph()
    ids = [n["id"] for n in g.nodes if n["kind"] == kind and (where is None or where(g, n["id"]))]
    return ids[nth] if len(ids) > nth else None


def node_xy(n, dx=30, dy=-10):
    """Window point on a node: dx / dy from its top left (px at the current zoom; y up)."""
    a = canvas_area()
    r = region(a)
    f = C.fac()
    x, y = r.view2d.view_to_region(n.location.x * f, n.location.y * f, clip=False)
    return r.x + x + dx, r.y + y + dy


def below_xy(n, rows=1.0):
    """Window point under a node's bottom middle (where a piece dropped on it lands)."""
    a = canvas_area()
    r = region(a)
    f = C.fac()
    x, y = r.view2d.view_to_region(n.location.x * f + n.dimensions.x / 2,
                                   n.location.y * f - n.dimensions.y - 20 * f, clip=False)
    return r.x + x, r.y + y


def zoom():
    """Pixels per view unit of the canvas (1.0 = 100 %)."""
    r = region(canvas_area())
    x0, _ = r.view2d.region_to_view(0, 0)
    x1, _ = r.view2d.region_to_view(r.width, 0)
    return r.width / max(1e-6, x1 - x0)


def ev(t, v="PRESS", x=None, y=None, **mods):
    win = gw()
    if x is None:
        a = canvas_area()
        x, y = a.x + a.width // 2, a.y + a.height // 2
    win.event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def key(t, x=None, y=None, **mods):
    if x is None:
        a = canvas_area()
        x, y = a.x + a.width - 80, a.y + 80
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev(t, "PRESS", x, y, **mods)
    mods.pop("unicode", None)
    ev(t, "RELEASE", x, y, **mods)


def click(x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def text():
    return bpy.context.scene.get(C.PROP, "")


def shot(name, crop="canvas"):
    """The whole screen (2560 x 1440), the gear window, and the canvas at 100 %."""
    path = os.path.join(IMG, name + "_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    win = gw()
    if win is not None:
        H = 1440
        top = H - win.y - win.height
        subprocess.run(["convert", path, "-crop", f"{win.width}x{win.height}+{win.x}+{top}", "+repage",
                        os.path.join(IMG, name + "_window.png")], check=False)
        if crop == "canvas":
            a = canvas_area()
            cx, cy = win.x + a.x, H - (win.y + a.y + a.height)
            subprocess.run(["convert", path, "-crop", f"{a.width}x{a.height}+{cx}+{cy}", "+repage",
                            os.path.join(IMG, name + "_100.png")], check=False)
    log("picture", name)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def later(seconds):
    def fn():
        return seconds
    fn.__name__ = f"wait_{seconds}"
    STEPS.append(fn)


def settle():
    """Wait until the reconcile timer has run (no transform, nothing pending)."""
    if C.STATE["pending"] or C.transforming() or C.STATE.get("auto"):
        return "again"
    return 0.4


def use_set(name, make=None):
    g = make() if make else (SETS.SETS[name]() if name in SETS.SETS else TD._ls().template(name))
    C.write(g)
    C.build(g, tree())
    C.say("Drag a piece onto a node, or click a node and then a piece of gear: it snaps in below.")
    if gw() is not None:
        with ov():
            bpy.ops.ed.undo_push(message="Set")      # as a card's button does (one undo step)
    return g


def frame_all():
    with ov():
        bpy.ops.node.view_all()
    redraw()


# --------------------------------------------------------------------------------------------------------------------

@step
def s_start():
    check("the extension is on", pkg() is not None)
    bpy.context.preferences.use_preferences_save = False
    GW.APP["pkg"] = pkg()
    win = main_win()
    a = max((x for x in win.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    win.event_simulate(type="ESC", value="PRESS", x=a.x + 30, y=a.y + 30)
    win.event_simulate(type="ESC", value="RELEASE", x=a.x + 30, y=a.y + 30)
    C.register()
    GW.register()
    C.STATE["lock"] = lambda: bool(mod("blender.lock").ON[0])
    scene = bpy.context.scene
    me = bpy.data.meshes.new("Pump skid (invented)")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 2.0
        v.co.y *= 1.2
        v.co.z = v.co.z * 0.6 + 0.3
    bm.to_mesh(me)
    ob = bpy.data.objects.new("Pump skid (invented)", me)
    scene.collection.objects.link(ob)
    use_set("c")
    R["ui_scale"] = bpy.context.preferences.system.ui_scale
    R["fac"] = C.fac()
    return 1.5


@step
def s_open():
    S["t_open"] = time.perf_counter()
    GW.open_window()
    return 0.3


@step
def s_layout():
    S["tries"] = S.get("tries", 0) + 1
    done = GW.layout_step(bpy.context.scene)
    redraw()
    if not done and S["tries"] < 80:
        return "again"
    R["times"]["open_and_lay_out_s"] = round(time.perf_counter() - S["t_open"], 2)
    check("the gear window opened and was laid out", done, f"{S['tries']} steps")
    return 0.8


@step
def s_layout2():
    GW.layout_step(bpy.context.scene)
    frame_all()
    win = gw()
    R["window"] = [win.x, win.y, win.width, win.height]
    R["areas"] = [[a.type, a.ui_type, a.x, a.y, a.width, a.height] for a in win.screen.areas]
    a = canvas_area()
    R["canvas_px"] = [a.width, a.height, region(a).width, region(a).height]
    log("window", R["window"], R["areas"])
    return 1.0


# ----- the owner's pictures of whole sets -----------------------------------------------------------------------------

def set_picture(name, make=None, label=None, look=None):
    def fn():
        if look:
            C.set_look(look)
        g = use_set(name, make)
        S["g_" + (label or name)] = g
        redraw()
        return 0.8

    def fn2():
        frame_all()
        return 0.8

    def fn3():
        g = S["g_" + (label or name)]
        z = zoom()
        cols, rows = TD.size(g)
        a = canvas_area()
        f = C.fac()
        node_h = max((n.dimensions.y for n in tree().nodes), default=0)
        R["sets"][label or name] = {
            "nodes": len(g.nodes), "columns": cols, "rows": rows, "zoom_after_home": round(z, 3),
            "text_px_after_home": round(11 * f * z, 1), "node_height_px_100": round(node_h, 1),
            "rows_fit_at_100": round(a.height / (C.ROW * f), 2), "cols_fit_at_100": round(a.width / (C.COL * f), 2),
            "look": C.LOOK[0], "problems": C.STATE.get("problems", [])[:1], "summary": C.STATE.get("summary")}
        log("set", label or name, R["sets"][label or name])
        shot(f"{label or name}")
        if look:
            C.set_look(OPT.get("look", "wide"))
        return 0.3
    for f_ in (fn, fn2, fn3):
        f_.__name__ = f"pic_{label or name}_{f_.__name__}"
    STEPS.extend([fn, fn2, fn3])


set_picture("a", label="a_4leg_master_link")
set_picture("b", label="b_hoist_2legs_tall")
set_picture("c", label="c_0478b_set")
set_picture("s", label="s_spreader_on_2legs")
set_picture("u", label="u_spreader_under_spreader")
set_picture("g", label="g_group_node")
set_picture("h", label="h_tandem")
set_picture("c", label="c_0478b_set_tall_look", look="tall")
set_picture("b", label="b_hoist_2legs_tall_look", look="tall")
set_picture("c", label="c_0478b_set_compact_look", look="compact")
set_picture("c", label="c_0478b_set_wide_look", look="wide")
STEPS.append(lambda: (C.PIC_DRAW.__setitem__(0, "icon"), 0.1)[1])
set_picture("c", label="c_0478b_set_blender_icons", look="compact")
STEPS.append(lambda: (C.PIC_DRAW.__setitem__(0, OPT.get("pics", "icon")), 0.1)[1])
set_picture("190", label="t_190_compact_look", look="compact", make=lambda: SETS.big(200))


# ----- (d) a drop that snaps: a lift point missing under shackle D; Shift+A, type, click under the shackle ------------

def _set_d():
    g = TD._ls().template("4 legs")
    lp = gid_of("lift_point", 3, g)
    g.remove(lp)
    return g


@step
def s_d_set():
    S["g_d"] = use_set("d", _set_d)
    return 0.6


@step
def s_d_frame():
    frame_all()
    return 0.8


@step
def s_d_before():
    S["text_before_d"] = text()
    shot("d0_before_drop")
    # Shift+A over the canvas, type to search, Enter: the new node hangs on the mouse
    a = canvas_area()
    S["shift_a_at"] = (a.x + a.width // 2, a.y + 120)
    key("A", *S["shift_a_at"], shift=True)
    return 0.6


@step
def s_d_type():
    for ch in "LIFT":
        key(ch, *S["shift_a_at"], unicode=ch.lower())
    return 0.6


@step
def s_d_pick():
    shot("d1_shift_a_search")
    key("RET", *S["shift_a_at"])
    return 0.5


@step
def s_d_move():
    R["shift_a_translate_running"] = C.transforming()
    sh = node(gid=gid_of("shackle", 3))
    x, y = below_xy(sh)
    S["d_target"] = (x, y)
    x0, y0 = S["shift_a_at"]
    for k in range(1, 11):
        ev("MOUSEMOVE", "NOTHING", x0 + (x - x0) * k / 10, y0 + (y - y0) * k / 10)
    return 0.6


@step
def s_d_mid():
    R["modal_operators_during_drop"] = [o.bl_idname for w in bpy.context.window_manager.windows
                                        for o in w.modal_operators]
    R["d_mid_drag"] = {"transforming": C.transforming(), "hot": C.STATE["hot"], "hot_msg": C.STATE["hot_msg"],
                       "hot_ok": C.STATE["hot_ok"]}
    check("Shift+A: the new node hangs on the mouse and the snap mark shows its place",
          C.STATE["hot"] == gid_of("shackle", 3) and C.STATE["hot_ok"], R["d_mid_drag"])
    shot("d2_drop_in_progress")
    x, y = S["d_target"]
    click(x, y)
    return 0.3


@step
def s_d_after():
    return settle()


@step
def s_d_after2():
    g = C.graph()
    sh = gid_of("shackle", 3, g)
    ok = [g.kind(k) for k in TD.kids(g, sh)] == ["lift_point"]
    check("the dropped lift point snapped in below shackle D", ok, C.STATE["msg"])
    check("the set is whole again (no problems)", not C.STATE.get("problems"), C.STATE.get("problems"))
    S["text_after_d"] = text()
    shot("d3_after_snap")
    key("Z", ctrl=True)
    return 0.8


@step
def s_d_undo():
    r = settle()
    if r == "again":
        return r
    same_text = text() == S["text_before_d"]
    n_nodes = len(tree().nodes)
    check("Ctrl+Z after a snap: the drop and the snap go back together (text and canvas)",
          same_text and n_nodes == len(C.graph().nodes), f"text same {same_text}, nodes {n_nodes}")
    key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_d_redo():
    r = settle()
    if r == "again":
        return r
    check("Ctrl+Shift+Z: the drop comes back snapped", text() == S["text_after_d"] or
          TD.same_shape(C.graph(), TD._ls().Graph.from_json(S["text_after_d"])), C.STATE["msg"])
    S["undo_walk"] = []
    return 0.3


def _undo_walk(redo=False):
    def f():
        r = settle()
        if r == "again":
            return r
        S["undo_walk"].append(("redo " if redo else "undo ") + ("after" if text() == S["text_after_d"] else
                              "before" if text() == S["text_before_d"] else "other"))
        key("Z", ctrl=True, shift=redo)
        return 0.6
    return f


for _i in range(5):                             # how many Ctrl+Z presses until the change before the drop comes back
    STEPS.append(_undo_walk())
for _i in range(5):
    STEPS.append(_undo_walk(redo=True))


@step
def s_d_walk():
    r = settle()
    if r == "again":
        return r
    S["undo_walk"].append("end " + ("after" if text() == S["text_after_d"] else
                                    "before" if text() == S["text_before_d"] else "other"))
    R["undo_walk"] = S["undo_walk"]
    R["undo_pushes"] = C.STATE["pushes"]
    log("undo walk", S["undo_walk"])
    use_set("a")
    return 0.3


# ----- (e) in between: a swivel dropped on the top shackle (it holds the hoist) --------------------------------------

def drag_new(kind_word, target_gid, prefix, settle_shot=True):
    """Shift+A, type the word, Enter, carry it under the target node, picture mid-drag, click, picture after."""
    def a():
        S[prefix + "_before"] = text()
        a_ = canvas_area()
        S["shift_a_at"] = (a_.x + a_.width // 2 + 200, a_.y + 100)
        key("A", *S["shift_a_at"], shift=True)
        return 0.5

    def b():
        for ch in kind_word:
            key(ch, *S["shift_a_at"], unicode=ch.lower())
        return 0.5

    def c():
        key("RET", *S["shift_a_at"])
        return 0.5

    def d():
        n = node(gid=target_gid())
        x, y = below_xy(n)
        S[prefix + "_xy"] = (x, y)
        x0, y0 = S["shift_a_at"]
        for k in range(1, 11):
            ev("MOUSEMOVE", "NOTHING", x0 + (x - x0) * k / 10, y0 + (y - y0) * k / 10)
        return 0.6

    def e():
        R[prefix + "_mid"] = {"hot": C.STATE["hot"], "msg": C.STATE["hot_msg"], "ok": C.STATE["hot_ok"]}
        shot(prefix + "_1_drop_in_progress")
        click(*S[prefix + "_xy"])
        return 0.3

    def f():
        return settle()

    def g_():
        shot(prefix + "_2_after")
        R[prefix + "_after"] = {"msg": C.STATE["msg"], "bad": C.STATE["msg_bad"], "changed": text() != S[prefix + "_before"]}
        return 0.2
    for i, fn in enumerate((a, b, c, d, e, f, g_)):
        fn.__name__ = f"{prefix}_{i}"
    STEPS.extend([a, b, c, d, e, f, g_])


@step
def s_e_set():
    S["g_e"] = use_set("b")
    return 0.5


@step
def s_e_frame():
    frame_all()
    return 0.6


drag_new("SWIV", lambda: gid_of("shackle", 0), "e_in_between")


@step
def s_e_check():
    g = C.graph()
    sh, sw = gid_of("shackle", 0, g), gid_of("swivel", 0, g)
    ok = sw is not None and TD.kids(g, sh) == [sw] and [g.kind(x) for x in TD.kids(g, sw)] == ["hoist"]
    check("in between: the swivel went between the shackle and the hoist, the hoist moved one row down", ok,
          R.get("e_in_between_after"))
    return 0.2


# ----- (f) refused: a round sling dropped on a chain leg ------------------------------------------------------------

drag_new("ROUND", lambda: gid_of("chain", 0), "f_refused")


@step
def s_f_check():
    a = R.get("f_refused_after", {})
    check("refused drop: nothing changes and the reason is said", not a.get("changed") and a.get("bad") and
          "cannot hang straight" in a.get("msg", ""), a)
    check("mid-drag the refusal shows in red before the drop", R.get("f_refused_mid", {}).get("ok") is False,
          R.get("f_refused_mid"))
    return 0.2


# ----- a node moved with the mouse onto another node ------------------------------------------------------------------

def drag_node(src_gid, target_gid, prefix, shots=True, up=0):
    def a():
        S[prefix + "_before"] = text()
        n = node(gid=src_gid())
        x, y = node_xy(n)
        t = node(gid=target_gid())
        tx, ty = below_xy(t)
        ty += up                                     # px higher: the top of the dragged node in the gap            # the grab point was 30 px into the header: land its middle
        ev("MOUSEMOVE", "NOTHING", x, y)
        ev("LEFTMOUSE", "PRESS", x, y)
        for k in range(1, 13):
            ev("MOUSEMOVE", "NOTHING", x + (tx - 40 - x) * k / 12, y + (ty - y) * k / 12)
        S[prefix + "_end"] = (tx - 40, ty)
        return 0.6

    def b():
        R[prefix + "_mid"] = {"transforming": C.transforming(), "hot": C.STATE["hot"], "msg": C.STATE["hot_msg"],
                              "ok": C.STATE["hot_ok"], "dbg": C.STATE.get("hot_dbg")}
        if shots:
            shot(prefix + "_1_mid_drag")
        ev("LEFTMOUSE", "RELEASE", *S[prefix + "_end"])
        return 0.3

    def c():
        return settle()

    def d():
        R[prefix + "_after"] = {"msg": C.STATE["msg"], "bad": C.STATE["msg_bad"], "changed": text() != S[prefix + "_before"]}
        if shots:
            shot(prefix + "_2_after")
        return 0.2
    for i, fn in enumerate((a, b, c, d)):
        fn.__name__ = f"{prefix}_{i}"
    STEPS.extend([a, b, c, d])


@step
def s_m_set():
    use_set("a")
    return 0.5


@step
def s_m_frame():
    frame_all()
    return 0.6


# lift point A dragged onto shackle B (full: refused, put back)
drag_node(lambda: gid_of("lift_point", 0), lambda: gid_of("shackle", 1), "m1_refused_move")


@step
def s_m1_check():
    a = R.get("m1_refused_move_after", {})
    check("a node moved onto a full node is put back with the reason", not a.get("changed") and a.get("bad"), a)
    g = C.graph()
    want = C.expected(g)
    off = [n.get("gid") for n in tree().nodes if abs(n.location.x - want[n["gid"]][0]) > 1
           or abs(n.location.y - want[n["gid"]][1]) > 1]
    check("no crooked leftovers: every node is back in its place", not off, off)
    return 0.2


# shackle D (with lift point D below it) dragged onto the crane hook: it hangs there with its lift point
drag_node(lambda: gid_of("shackle", 3), lambda: gid_of("crane_hook", 0), "m2_move_branch", shots=True, up=20)


@step
def s_m2_check():
    g = C.graph()
    sh, hook = gid_of("shackle", 3, g), gid_of("crane_hook", 0, g)
    ok = sh is not None and TD.parents(g, sh) == [hook] and [g.kind(x) for x in TD.kids(g, sh)] == ["lift_point"]
    check("a node moved onto a node with room hangs there with what hangs below it", ok, R.get("m2_move_branch_after"))
    S["text_m2"] = text()
    key("Z", ctrl=True)
    return 0.6


@step
def s_m2_undo():
    r = settle()
    if r == "again":
        return r
    check("Ctrl+Z after a move: back where it was", text() == S["m2_move_branch_before"])
    return 0.2


# ----- adding without a drag: click a node, then a piece in the gear strip --------------------------------------------

@step
def s_strip():
    use_set("b")
    return 0.4


@step
def s_strip2():
    frame_all()
    return 0.6


@step
def s_strip3():
    n = node(gid=gid_of("hoist", 0))
    S["strip_before"] = text()
    x, y = node_xy(n)
    click(x, y)
    return 0.5


@step
def s_strip4():
    act = tree().nodes.active
    R["click_hook"] = C.STATE["clicks"][-3:]
    check("a click on a node reaches the 0476 hook (ON_CLICK)", act is not None and
          C.STATE["clicks"] and C.STATE["clicks"][-1] == gid_of("hoist", 0), R["click_hook"])
    # the gear strip's button for "Swivel" (simulated click on it in the canvas's toolbar region)
    a = canvas_area()
    tools = region(a, "TOOLS")
    R["gear_strip_px"] = [tools.width, tools.height]
    with ov(a, "TOOLS"):
        bpy.ops.frgeartd.add("EXEC_DEFAULT", True, kind="swivel")
    return 0.5


@step
def s_strip5():
    g = C.graph()
    hs, sw = gid_of("hoist", 0, g), gid_of("swivel", 0, g)
    check("gear strip: a piece added below the clicked node (in between: the hoist's place was taken)",
          sw is not None and TD.kids(g, hs) == [sw], C.STATE["msg"])
    shot("j_gear_strip_after_add", crop="canvas")
    key("Z", ctrl=True)
    return 0.6


@step
def s_strip6():
    r = settle()
    if r == "again":
        return r
    check("Ctrl+Z after the gear strip: the piece is gone", text() == S["strip_before"])
    return 0.2


# ----- X: in a chain → the rest moves up; with a branch → it goes; the start → stays --------------------------------

def delete(kind, nth=0, prefix="x"):
    def a():
        S[prefix + "_before"] = text()
        S[prefix + "_n"] = len(C.graph().nodes)
        n = node(gid=gid_of(kind, nth))
        x, y = node_xy(n)
        click(x, y)
        return 0.4

    def b():
        key("X", *node_xy(node(gid=gid_of(kind, nth))))
        return 0.4

    def c():
        return settle()

    def d():
        R[prefix] = {"before": S[prefix + "_n"], "after": len(C.graph().nodes), "msg": C.STATE["msg"],
                     "bad": C.STATE["msg_bad"], "canvas": len(tree().nodes)}
        return 0.2
    for i, fn in enumerate((a, b, c, d)):
        fn.__name__ = f"{prefix}_{i}"
    STEPS.extend([a, b, c, d])


@step
def s_x_set():
    use_set("b")
    return 0.4


delete("hoist", 0, "x_chain")


@step
def s_x_chain_check():
    g = C.graph()
    sh, ml = gid_of("shackle", 0, g), gid_of("master_link", 0, g)
    r = R["x_chain"]
    check("X on a piece in a chain: the rest moves up", r["after"] == r["before"] - 1 and TD.kids(g, sh) == [ml]
          and r["canvas"] == r["after"], r)
    shot("x1_after_delete_in_chain")
    key("Z", ctrl=True)
    return 0.6


@step
def s_x_chain_undo():
    r = settle()
    if r == "again":
        return r
    check("Ctrl+Z after X: the piece is back, text and canvas", text() == S["x_chain_before"] and
          len(tree().nodes) == len(C.graph().nodes),
          {"text_same": text() == S["x_chain_before"], "nodes_text": len(C.graph().nodes), "canvas": len(tree().nodes)})
    return 0.2


delete("master_link", 0, "x_branch")


@step
def s_x_branch_check():
    r = R["x_branch"]
    check("X on a piece with several below: it and everything below it go", r["after"] == r["before"] - 7, r)
    key("Z", ctrl=True)
    return 0.6


@step
def s_x_branch_undo():
    return settle()


delete("crane_hook", 0, "x_start")


@step
def s_x_start_check():
    r = R["x_start"]
    check("X on the start: it stays, with the reason", r["after"] == r["before"] and r["bad"] and
          r["canvas"] == r["after"], r)
    return 0.2


# ----- Ctrl+C / Ctrl+V ------------------------------------------------------------------------------------------------

@step
def s_paste():
    use_set("a")
    S["paste_before_n"] = len(C.graph().nodes)
    n = node(gid=gid_of("shackle", 0))
    x, y = node_xy(n)
    click(x, y)
    return 0.4


@step
def s_paste2():
    key("C", *node_xy(node(gid=gid_of("shackle", 0))), ctrl=True)
    return 0.3


@step
def s_paste3():
    # the mouse under the crane hook (it has room), then Ctrl+V
    x, y = below_xy(node(gid=gid_of("crane_hook", 0)))
    key("V", x, y, ctrl=True)
    return 0.5


@step
def s_paste4():
    r = settle()
    if r == "again":
        return r
    g = C.graph()
    R["paste"] = {"before": S["paste_before_n"], "after": len(g.nodes), "msg": C.STATE["msg"],
                  "reconcile": C.STATE["last_drop"]}
    check("Ctrl+V: the pasted piece snaps in (or is refused) – never left lying free",
          len(tree().nodes) == len(g.nodes), R["paste"])
    return 0.2


# ----- timings: a change at ~13 / 40 / 200 nodes (layout + solve + redraw) --------------------------------------------

def ref_draw(area, locs):
    """Blender's own node editor (a Geometry Nodes group of plain Math nodes at the same places, same zoom): the time
    to draw the canvas again – what Blender itself costs for that many nodes on this machine."""
    ng = bpy.data.node_groups.new(f"FR ref {len(locs)}", "GeometryNodeTree")
    for x, y in locs:
        n = ng.nodes.new("ShaderNodeMath")
        n.location = (x, y)
        n.width = C.WIDTH
    sp = area.spaces.active
    old = (sp.tree_type, sp.node_tree)
    sp.tree_type = "GeometryNodeTree"
    sp.pin = True
    sp.node_tree = ng
    ms = []
    for i in range(6):
        t0 = time.perf_counter()
        with ov(area):
            bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
        ms.append((time.perf_counter() - t0) * 1000)
    sp.pin = False
    sp.tree_type = old[0]
    sp.node_tree = old[1]
    bpy.data.node_groups.remove(ng)
    return round(statistics.median(ms[1:]), 1)


def timing(label, make):
    def a():
        g = make()
        C.write(g)
        t0 = time.perf_counter()
        C.build(g, tree())
        R["times"][f"build_{label}_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        return 0.6

    def b():
        frame_all()
        return 0.8

    def c():
        g = C.graph()
        n = len(g.nodes)
        a_ = canvas_area()
        target = next(x["id"] for x in g.nodes if x["kind"] == "shackle")
        tot, lay, sol, drw = [], [], [], []
        for i in range(5):
            g = C.graph()
            t0 = time.perf_counter()
            d = TD.decide(g, target, "swivel")                       # one change: in between
            nid = TD.apply(g, d, "swivel")
            C.write(g)
            t1 = time.perf_counter()
            C.build(g, tree())                                       # layout + node places + solve
            t2 = time.perf_counter()
            with ov(a_):
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)   # the canvas drawn again
            t3 = time.perf_counter()
            tot.append((t3 - t0) * 1000)
            lay.append((t2 - t1) * 1000 - C.STATE["solve_ms"])
            sol.append(C.STATE["solve_ms"])
            drw.append((t3 - t2) * 1000)
            TD.remove(g, nid)
            C.write(g)
        g = C.graph()
        tl = []
        for i in range(5):
            t0 = time.perf_counter()
            TD.layout(g, C.COL, C.ROW)
            tl.append((time.perf_counter() - t0) * 1000)
        dv = []
        for i in range(5):
            with ov(a_):
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            dv.append(C.STATE.get("draw_ms", 0))
        parts = {}
        for mode in ("", "gpu", "nopic", "none"):       # Blender's drawing: with pictures, text only, empty nodes
            C.PIC_DRAW[0] = "gpu" if mode == "gpu" else "icon"
            C.PLAIN[0] = "" if mode == "gpu" else mode
            ms = []
            for i in range(5):
                t0 = time.perf_counter()
                with ov(a_):
                    bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
                ms.append((time.perf_counter() - t0) * 1000)
            parts[mode or "pictures"] = round(statistics.median(ms), 1)
        C.PLAIN[0] = ""
        C.PIC_DRAW[0] = OPT.get("pics", "icon")
        parts["blender_own_math_nodes"] = ref_draw(a_, [(n.location.x, n.location.y) for n in tree().nodes])
        import route2_draw as R2
        parts.update(R2.measure(a_, C.graph(), ov))
        R["times"][f"draw_{label}"] = parts
        log("draw", label, parts)
        R["times"][f"change_{label}"] = {
            "nodes": n, "change_total_ms": round(statistics.median(tot), 1),
            "layout_and_places_ms": round(statistics.median(lay), 1), "layout_only_ms": round(statistics.median(tl), 2),
            "solve_ms": round(statistics.median(sol), 1), "redraw_canvas_ms": round(statistics.median(drw), 1),
            "our_connectors_draw_ms": round(statistics.median(dv), 2)}
        log("timing", label, R["times"][f"change_{label}"])
        C.write(C.graph())
        return 0.3

    def d():
        shot(f"t_{label}_nodes")
        return 0.2
    for i, fn in enumerate((a, b, c, d)):
        fn.__name__ = f"timing_{label}_{i}"
    STEPS.extend([a, b, c, d])


timing("13", lambda: TD._ls().template("4 legs"))
timing("41", lambda: SETS.big(40))
timing("190", lambda: SETS.big(200))


@step
def s_must_have_times():
    t = R["times"]
    a, b = t.get("change_41", {}), t.get("change_190", {})
    check("a change at 40 nodes: layout + solve + redraw <= 50 ms", a.get("change_total_ms", 1e9) <= 50, a)
    check("a change at 200 nodes: <= 150 ms", b.get("change_total_ms", 1e9) <= 150, b)
    return 0.2


# ----- the Client view: the canvas shows the set, a drag is put back -------------------------------------------------

@step
def s_client():
    use_set("a")
    win = main_win()
    area = max((x for x in win.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region(area)):
        try:
            bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
        except Exception as exc:  # noqa: BLE001
            log("workspace_pick:", exc)
    return 1.5


@step
def s_client1():
    R["client_lock_on"] = bool(mod("blender.lock").ON[0])
    R["client_window_open"] = gw() is not None
    if gw() is None:
        check("Client view: the gear window stays open", False)
        return 0.2
    frame_all()
    return 0.6


drag_node(lambda: gid_of("shackle", 3), lambda: gid_of("crane_hook", 0), "k_client_drag", shots=False)


@step
def s_client2():
    a = R.get("k_client_drag_after", {})
    check("Client view: a drag changes nothing (put back, said)", not a.get("changed"), a)
    shot("k_client_view")
    win = main_win()
    area = max((x for x in win.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region(area)):
        try:
            bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        except Exception as exc:  # noqa: BLE001
            log("workspace_pick back:", exc)
    return 1.2


# ----- the user's own Shader editor stays as it is --------------------------------------------------------------------

@step
def s_shader():
    win = main_win()
    area = min((a for a in win.screen.areas if a.type in ("DOPESHEET_EDITOR", "TIMELINE", "VIEW_3D")),
               key=lambda a: a.height)
    S["shader_area"] = (area, area.ui_type)
    mat = bpy.data.materials.new("Probe material")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    ob = bpy.data.objects.get("Pump skid (invented)")
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    area.ui_type = "ShaderNodeTree"
    S["shader_locs"] = [tuple(n.location) for n in mat.node_tree.nodes]
    S["mat"] = mat.name
    redraw()
    return 0.8


@step
def s_shader2():
    mat = bpy.data.materials[S["mat"]]
    locs = [tuple(n.location) for n in mat.node_tree.nodes]
    th = bpy.context.preferences.themes[0].node_editor
    R["theme_noodle_curving"] = th.noodle_curving
    check("the user's Shader editor: its nodes stay where they are, our layout and lines never touch it",
          locs == S["shader_locs"] and not any(o for o in [C.STATE["hot"]]), locs)
    area, was = S["shader_area"]
    area.ui_type = was
    return 0.4


# ----- save + reopen --------------------------------------------------------------------------------------------------

@step
def s_save():
    use_set("c")
    S["text_saved"] = text()
    path = os.path.join(OUT, "gear_0503.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    R["blend_kb"] = round(os.path.getsize(path) / 1024)
    S["reopen_path"] = path
    save()
    return 0.4


@step
def s_reopen():
    bpy.ops.wm.open_mainfile(filepath=S["reopen_path"])
    return 1.5


@step
def s_reopen2():
    t = tree()
    g = C.graph()
    want = C.expected(g)
    ok = t is not None and len(t.nodes) == len(g.nodes) and all(
        abs(n.location.x - want[n["gid"]][0]) < 1 and abs(n.location.y - want[n["gid"]][1]) < 1 for n in t.nodes)
    check("save + reopen: the same set, every node in its place", ok and text() == S["text_saved"],
          f"{len(t.nodes) if t else None} nodes")
    return 0.2


# ----- the pictures: every kind at 100 % / 200 %, dark and light; the own item -----------------------------------------

def _save_png(arr, path):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("fr_tmp_png", w, h, alpha=True)
    im.pixels.foreach_set(arr.astype("float32").ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


@step
def s_sheet():
    import numpy as np
    t0 = time.perf_counter()
    imgs = []
    times = {}
    for kind, nd in PIC.ALL_KEYS:
        a = time.perf_counter()
        m, rgb = PIC.shape(kind, nd)
        b = time.perf_counter()
        img = PIC.render(m, rgb, 128)
        c = time.perf_counter()
        times[PIC.key_of(kind, nd)] = {"shape_ms": round((b - a) * 1000, 1), "draw_ms": round((c - b) * 1000, 1),
                                       "triangles": m.triangles}
        imgs.append((PIC.key_of(kind, nd), img))
    R["times"]["all_pictures_s"] = round(time.perf_counter() - t0, 2)
    R["picture_each"] = times
    f = C.fac()
    on_node = int(round(C.PIC_SCALE[0] * 20 * f))
    R["picture_px_on_node_100"] = on_node
    # contact sheets: dark (Blender's node body grey) and light (Blender Light's node body), 100 % and 200 %
    for theme, bg in (("dark", (0.19, 0.19, 0.20)), ("light", (0.80, 0.80, 0.80))):
        for zoom_, px in (("100", on_node), ("200", on_node * 2)):
            cols = 8
            cell = px + 16
            rows = (len(imgs) + cols - 1) // cols
            sheet = np.zeros((rows * cell, cols * cell, 4), np.float32)
            sheet[..., :3] = bg
            sheet[..., 3] = 1
            for i, (_k, img) in enumerate(imgs):
                r_, c_ = divmod(i, cols)
                idx = (np.arange(px) * img.shape[0] / px).astype(int)
                small = img[idx][:, idx]
                y0 = (rows - 1 - r_) * cell + 8
                x0 = c_ * cell + 8
                a_ = small[..., 3:4]
                sheet[y0:y0 + px, x0:x0 + px, :3] = small[..., :3] * a_ + sheet[y0:y0 + px, x0:x0 + px, :3] * (1 - a_)
            _save_png(sheet, os.path.join(IMG, f"i_pictures_{theme}_{zoom_}.png"))
    R["picture_order"] = [k for k, _ in imgs]
    return 0.2


@step
def s_own():
    folder = os.path.join(OUT, "own")
    py = os.path.join(os.path.expanduser("~"), "venv", "bin", "python")
    t0 = time.perf_counter()
    subprocess.run([py, os.path.join(HERE, "make_own_frame.py"), folder], check=True, capture_output=True)
    name = "Spreader frame 3x2 (invented)"
    path = os.path.join(folder, name, name + ".step")
    times = {"make_step_s": round(time.perf_counter() - t0, 2), "step_kb": round(os.path.getsize(path) / 1024)}
    try:
        a = time.perf_counter()
        m = PIC.own_item(path)
        b = time.perf_counter()
        img = PIC.render(m, PIC.YELLOW, 128)
        c = time.perf_counter()
        key_ = PIC.own_key(path)
        PIC.put(key_, img)
        d = time.perf_counter()
        times.update({"read_and_mesh_ms": round((b - a) * 1000, 1), "draw_ms": round((c - b) * 1000, 1),
                      "hash_and_preview_ms": round((d - c) * 1000, 1), "triangles": m.triangles})
        _save_png(img, os.path.join(IMG, "i_own_item_128.png"))
        check("an own item's picture is made from its STEP model", m.triangles > 100, times)
    except Exception as exc:  # noqa: BLE001
        check("an own item's picture is made from its STEP model", False, repr(exc))
        log(traceback.format_exc())
    R["own_item"] = times
    S["own_path"] = path
    return 0.2


@step
def s_own_node():
    if "own_path" not in S:
        return 0.1

    def make():
        g = SETS.s_spreader_two_legs()
        sp = gid_of("spreader", 0, g)
        g.node(sp)["model"] = S["own_path"]
        g.node(sp)["name"] = "Spreader frame 3x2"
        return g
    use_set("own", make)
    return 0.5


@step
def s_own_node2():
    frame_all()
    return 0.8


@step
def s_own_node3():
    shot("l_own_item_in_a_set")
    return 0.2


# --------------------------------------------------------------------------------------------------------------------

@step
def s_end():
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
    base = ("s_start", "s_open", "s_layout", "s_layout2", "s_end")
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
        S["again"] = S.get("again", 0) + 1
        if S["again"] > 100:
            log("gave up waiting in", fn.__name__)
            S["again"] = 0
            _i[0] += 1
            return 0.2
        return 0.1
    S["again"] = 0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
