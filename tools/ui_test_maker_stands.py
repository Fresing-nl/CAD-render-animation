"""Real-app test, task 0626b: jib and gantry cranes in step 6 Cranes of the Surroundings maker's Workshop tab, as a user
puts them down and drags them.

On a 1920 x 1080 screen: a hall of 36 x 20 m round the test mill, More, step 6 open. Then with real mouse events:

* **Pillar jib** – the kind picked, a click on **Add crane**, a click on the floor: it stands there, picked, clear;
* **Wall jib** – a click on the wall; **Gantry** – three clicks; **Semi-gantry** – the wall, then the floor rail;
* **Esc** stops the tool; **Ctrl+Z** takes the last crane back, one more Ctrl+Z the one before it; redo by hand again;
* **Pick**: the pillar jib pressed and dragged 3 m, Ctrl+Z puts it back; the wall jib dragged along its wall; the
  semi-gantry's rail dragged: its span; a drag ended with Esc changes nothing;
* **Reach** changed on the page, **Lift and move** by its button's call.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/wst xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_stands.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender)
META = {
    "key": "maker_stands",
    "checks": 14,
    "run": "app",
    "about": ("Real app: jib and gantry cranes in the Workshop tab's step 6 (task 0626b) – each kind put down with mouse "
              "clicks, Esc, Ctrl+Z, dragged with Pick, its reach changed, Lift and move (ui_test_maker_stands.py)"),
}

import importlib
import json
import math
import os
import subprocess
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_stands"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_stands.log"), "w")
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


def MW():
    return mod("blender.maker_window")


def WS():
    return mod("blender.maker_workshop")


def W():
    return mod("core.workshop")


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS"):
    """A context in the maker window's area (its page: TOOLS, its view: WINDOW) – or the main 3D view."""
    w = mwin()
    if w is None:
        w = win0()
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
        kind = "WINDOW"
    else:
        a = MW().area_of(w)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or mwin()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y, **mods)


def click(x, y, **mods):
    move(x, y, **mods)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(t, **mods):
    x, y = view_middle()
    ev(t, "PRESS", x, y, **mods)
    ev(t, "RELEASE", x, y, **mods)


def view_middle():
    a = MW().area_of(mwin())
    r = region(a)
    return r.x + r.width * 0.5, r.y + r.height * 0.5


def screen_xy(p):
    """A floor point (x, y) in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], 0.002)))
    return r.x + q.x, r.y + q.y


def px_m():
    """Metres per pixel in the view now."""
    a = screen_xy((0.0, 0.0))
    b = screen_xy((10.0, 0.0))
    return 10.0 / max(1e-9, math.dist(a, b))


def shot(name):
    redraw()
    for w in bpy.context.window_manager.windows:
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    log("picture", name)
    return path


def step(fn):
    STEPS.append(fn)
    return fn


def ws():
    return WS().get(bpy.context.scene)


def crop_window(path):
    """The maker window's part of a whole-screen picture (as the guide shows it)."""
    w = mwin()
    if w is None or not os.path.isfile(path):
        return path
    H = win0().height
    out = path[:-4] + "_window.png"
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{H - w.y - w.height}", "+repage", out],
                   check=False)
    return out


def MC():
    return mod("blender.maker_cranes")


def KC():
    return mod("blender.ops_maker_cranes")


def WC():
    return mod("blender.workshop_crane")


def main_button(path):
    """The middle of the open step's main button (window coordinates) in a whole-screen picture: the lowest wide bar
    in the theme's accent colour on the page (the tabs at the top have it too)."""
    import numpy as np
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    px = px.reshape(h, w, 4)
    win = mwin()
    r = region(MW().area_of(win), "TOOLS")
    ox, oy = win.x + r.x, win.y + r.y
    part = px[oy:oy + r.height, ox:ox + r.width, :3]
    accent = np.array([c for c in bpy.context.preferences.themes[0].user_interface.wcol_tool.inner_sel[:3]])
    hit = (np.abs(part - accent) < 0.06).all(axis=2)
    rows = np.flatnonzero(hit.sum(axis=1) > 0.25 * r.width)
    if not len(rows):
        return None
    band = rows[rows < rows[0] + 40]
    y = int(np.median(band))
    return r.x + int(np.median(np.flatnonzero(hit[y]))), r.y + y


def stands():
    """{kind: Placed} of the workshop's cranes that stand."""
    return {p.crane.kind: p for p in MC().placed(bpy.context.scene) if p.made}


def spot(kind):
    m = stands()[kind].matrix
    return m[0][3], m[1][3]


def at(x, y):
    """A place in the hall (m from its front left corner) in the maker window's coordinates."""
    return screen_xy((S["x0"] + x, S["y0"] + y))


def press(p, **mods):
    ev("LEFTMOUSE", "PRESS", *p, **mods)


def let_go(p, **mods):
    ev("LEFTMOUSE", "RELEASE", *p, **mods)


def said(kind):
    p = stands().get(kind)
    return KC().problem_line(bpy.context.scene, p.id) if p is not None else "not there"


def tool(kind):
    """Add crane for ``kind``, as its button does (the first one is a real click on the button)."""
    bpy.context.scene.fresing.maker.crane_add_kind = kind
    with ov():
        bpy.ops.fresing.ws_crane_place("INVOKE_DEFAULT", kind=kind)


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
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_mill.step"))
    with ov():
        r = bpy.ops.fresing.import_step(filepath=data, quality="draft")
    log("import", data, r)
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0:
        return "again"
    return 0.8


@step
def s_open():
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    log("maker", r)
    return 0.3


@step
def s_hall():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    sc = bpy.context.scene
    mk = sc.fresing.maker
    mk.tab, mk.mode = "WORKSHOP", "MORE"
    WS()._feet_on_floor(sc)
    lo, hi = MC()._machine_box(sc)
    S["x0"], S["y0"] = (lo[0] + hi[0]) / 2.0 - 9.0, (lo[1] + hi[1]) / 2.0 - 6.0
    w = W().Workshop(name="Hall")
    n = [w.add_node(S["x0"] + x, S["y0"] + y) for x, y in ((0, 0), (36, 0), (36, 20), (0, 20))]
    for a, b in zip(n, n[1:] + n[:1]):
        w.add_wall(a, b)
    w.sync_rooms()
    w.rooms[0].eaves = 8.0
    WS().put(sc, w)
    WS().build(sc)
    with ov():
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    bpy.ops.ed.undo_push(message="Hall")
    redraw()
    return 1.0


@step
def s_open_step():
    U = mod("blender.ui_maker_workshop")
    mod("blender.ui").fold_set(U.FOLD + "cranes", True)
    bpy.context.scene.fresing.maker.crane_add_kind = "JIB_PILLAR"
    redraw()
    return 1.0


# ---- each kind put down

@step
def s_add():
    redraw()
    S["add"] = main_button(shot("0626b_add"))
    log("Add crane at", S["add"])
    if S["add"] is None:
        check("the Add crane button is on the page", False)
        return 0.2
    move(*S["add"])
    return 0.4


@step
def s_add_click():
    click(*S["add"])
    return 0.6


@step
def s_pillar_over():
    move(*at(13.0, 6.0))
    return 0.5


@step
def s_pillar_shown():
    DR = mod("blender.maker_workshop_draw")
    check("Add crane starts the clicks: the crane is drawn under the mouse before anything is made",
          len(DR.DRAW["mezz"]) > 0 and not MC().roots(bpy.context.scene), f"{len(DR.DRAW['mezz'])} outlines")
    shot("0626b_pillar")
    click(*at(13.0, 6.0))
    return 1.5


@step
def s_pillar():
    x, y = spot("JIB_PILLAR") if "JIB_PILLAR" in stands() else (0.0, 0.0)
    pick = bpy.context.scene.fresing.maker.pick
    check("a click on the floor: a pillar jib stands there, picked, and its line says Fits.",
          math.hypot(x - S["x0"] - 13.0, y - S["y0"] - 6.0) < 0.1 and pick.startswith("crane ")
          and said("JIB_PILLAR") == "Fits.", f"{x - S['x0']:.2f}, {y - S['y0']:.2f}; {pick!r} {said('JIB_PILLAR')!r}")
    key("ESC")
    return 0.6


@step
def s_wall_tool():
    S["pic_step"] = crop_window(shot("0626b_step"))
    tool("JIB_WALL")
    move(*at(5.0, 0.3))
    return 0.6


@step
def s_wall_click():
    click(*at(5.0, 0.3))
    return 1.5


@step
def s_wall():
    p = stands().get("JIB_WALL")
    check("a click on the wall: a wall jib on it", p is not None and abs(p.matrix[0][3] - S["x0"] - 5.0) < 0.15
          and abs(p.matrix[1][3] - S["y0"] - 0.15) < 0.02, str(p.matrix[0][3] - S["x0"]) if p else "none")
    key("ESC")
    return 0.5


@step
def s_gantry_tool():
    tool("GANTRY")
    move(*at(18.0, 3.0))
    return 0.4


@step
def s_gantry_1():
    click(*at(18.0, 3.0))
    return 0.4


@step
def s_gantry_2():
    move(*at(34.0, 3.2))
    return 0.4


@step
def s_gantry_3():
    click(*at(34.0, 3.2))                                 # nearly straight: it becomes straight
    return 0.4


@step
def s_gantry_4():
    move(*at(26.0, 10.0))
    return 0.5


@step
def s_gantry_5():
    shot("0626b_gantry")
    click(*at(26.0, 10.0))
    return 1.5


@step
def s_gantry():
    p = stands().get("GANTRY")
    ok = p is not None and abs(p.crane.span - 7.0) < 0.15 and abs(p.crane.length - 16.0) < 0.2 and \
        abs(p.matrix[1][0]) < 1e-6
    check("three clicks: a gantry on two rails, straight along the hall", ok,
          f"span {p.crane.span:.2f}, track {p.crane.length:.2f}, turned {p.matrix[1][0]:.4f}" if p else "none")
    key("ESC")
    return 0.5


@step
def s_semi_tool():
    tool("SEMI_GANTRY")
    move(*at(12.0, 19.7))
    return 0.4


@step
def s_semi_1():
    click(*at(12.0, 19.7))
    return 0.4


@step
def s_semi_2():
    move(*at(12.0, 13.5))
    return 0.5


@step
def s_semi_3():
    click(*at(12.0, 13.5))
    return 1.5


@step
def s_semi():
    p = stands().get("SEMI_GANTRY")
    S["span"] = p.crane.span if p else 0.0
    check("the wall, then the floor rail: a semi-gantry", p is not None and 5.0 < p.crane.span < 7.0
          and len(MC().roots(bpy.context.scene)) == 4, f"span {S['span']:.2f}; {said('SEMI_GANTRY')!r}")
    key("ESC")
    return 0.6


# ---- Ctrl+Z

@step
def s_undo():
    DR = mod("blender.maker_workshop_draw")
    S["free"] = not DR._HOLD
    key("Z", ctrl=True)
    return 1.5


@step
def s_undone():
    check("Esc ended the tool; Ctrl+Z takes the last crane back, the others stay", S["free"]
          and set(stands()) == {"JIB_PILLAR", "JIB_WALL", "GANTRY"} and len(MC().roots(bpy.context.scene)) == 3,
          f"{S['free']} {sorted(stands())}")
    key("Z", ctrl=True, shift=True)
    return 1.5


@step
def s_redone():
    check("Ctrl+Shift+Z brings it back", len(stands()) == 4 and len(MC().roots(bpy.context.scene)) == 4,
          str(sorted(stands())))
    with ov():
        bpy.ops.fresing.ws_pick("INVOKE_DEFAULT")
    S["was"] = spot("JIB_PILLAR")
    move(*screen_xy(S["was"]))
    return 0.4


# ---- dragged with Pick

@step
def s_drag_press():
    press(screen_xy(S["was"]))
    return 0.4


@step
def s_drag_move():
    move(*screen_xy((S["was"][0] + 1.0, S["was"][1] + 1.0)))
    return 0.4


@step
def s_drag_move2():
    S["to"] = screen_xy((S["was"][0] + 2.0, S["was"][1] + 3.0))
    move(*S["to"])
    return 0.5


@step
def s_dragging():
    DR = mod("blender.maker_workshop_draw")
    check("while it is dragged only its outline moves", spot("JIB_PILLAR") == S["was"] and len(DR.DRAW["mezz"]) > 0)
    shot("0626b_drag")
    let_go(S["to"])
    return 1.5


@step
def s_dragged():
    x, y = spot("JIB_PILLAR")
    r = MC().roots(bpy.context.scene)[stands()["JIB_PILLAR"].id]
    check("let go: the pillar jib stands 2 m and 3 m on", abs(x - S["was"][0] - 2.0) < 0.15
          and abs(y - S["was"][1] - 3.0) < 0.15 and abs(r.matrix_world.translation.x - x) < 1e-4,
          f"{x - S['was'][0]:.2f}, {y - S['was'][1]:.2f}")
    key("Z", ctrl=True)
    return 1.5


@step
def s_drag_undone():
    x, y = spot("JIB_PILLAR")
    S["back"] = math.dist((x, y), S["was"]) < 1e-6
    S["wall"] = spot("JIB_WALL")
    p = (S["wall"][0], S["wall"][1] + 0.2)
    move(*screen_xy(p))
    press(screen_xy(p))
    return 0.4


@step
def s_wall_move():
    move(*screen_xy((S["wall"][0] - 1.0, S["wall"][1] + 0.2)))
    return 0.4


@step
def s_wall_move2():
    S["to"] = screen_xy((S["wall"][0] - 1.5, S["wall"][1] + 0.2))
    move(*S["to"])
    return 0.4


@step
def s_wall_drop():
    let_go(S["to"])
    return 1.5


@step
def s_wall_dragged():
    x, y = spot("JIB_WALL")
    check("Ctrl+Z puts it back; the wall jib dragged 1.5 m along its wall stays on the wall", S["back"]
          and abs(x - S["wall"][0] + 1.5) < 0.15 and abs(y - S["wall"][1]) < 1e-6, f"{S['back']} {x - S['wall'][0]:.2f}")
    p = stands()["SEMI_GANTRY"]
    a, b = p.rails[0]                                      # (rails[1] is the beam on the wall)
    S["rail"] = (S["x0"] + 6.0, a[1] + (b[1] - a[1]) * 0.2)
    move(*screen_xy(S["rail"]))
    press(screen_xy(S["rail"]))
    return 0.4


@step
def s_semi_move():
    move(*screen_xy((S["rail"][0], S["rail"][1] + 0.6)))
    return 0.4


@step
def s_semi_move2():
    S["to"] = screen_xy((S["rail"][0], S["rail"][1] + 1.0))
    move(*S["to"])
    return 0.4


@step
def s_semi_drop():
    let_go(S["to"])
    return 1.5


@step
def s_semi_dragged():
    span = stands()["SEMI_GANTRY"].crane.span
    check("the semi-gantry's floor rail dragged 1 m to the wall: its span 1 m less", abs(S["span"] - span - 1.0) < 0.15,
          f"{S['span']:.2f} -> {span:.2f}")
    S["text"] = WS().state(bpy.context.scene).workshop
    S["from"] = screen_xy(spot("JIB_PILLAR"))
    move(*S["from"])
    press(S["from"])
    return 0.4


@step
def s_esc_move():
    move(S["from"][0] + 60, S["from"][1])
    return 0.3


@step
def s_esc():
    key("ESC")
    return 0.4


@step
def s_esc_done():
    let_go((S["from"][0] + 60, S["from"][1]))
    check("Esc during a drag puts the crane back", WS().state(bpy.context.scene).workshop == S["text"])
    key("ESC")
    return 0.6


# ---- the page, Lift and move

@step
def s_page():
    sc = bpy.context.scene
    cid = stands()["JIB_PILLAR"].id
    mk = sc.fresing.maker
    mk.pick = f"crane {cid}"
    mk.crane_reach = 3.0
    bpy.ops.ed.undo_push(message="Reach")
    with ov():
        r = bpy.ops.fresing.ws_crane_lead("EXEC_DEFAULT", True, crane=cid)
    lms = sc.fresing.lead_motions
    check("Reach 3 m on the page; Lift and move makes a lead motion", abs(stands()["JIB_PILLAR"].crane.reach - 3.0) < 1e-6
          and r == {"FINISHED"} and len(lms) == 1 and len(lms[0].rows) == 4, f"{r} {len(lms)}")
    return 1.0


@step
def s_finish():
    S["pic_done"] = crop_window(shot("0626b_done"))
    R["pictures"] = {k: v for k, v in S.items() if k.startswith("pic_")}
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_stands.json"), "w"), indent=1,
              default=str)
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
