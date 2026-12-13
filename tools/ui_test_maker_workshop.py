"""Real-app test, task 0620b: the Workshop tab's tools in the Surroundings maker's view, by simulated mouse clicks.

On a 1920 x 1080 screen: the test mill is imported, Fresing > Surroundings maker… opens, the made-up DXF hall (40.3 x
22.3 m, walls 300 mm) is loaded. Then in the window's view:

* **Draw walls** – the hall's four outer corners clicked (caught on the plan's line ends, the line is the wall's
  outside face) and the first again: one room 40.0 x 22.0 m on the walls' centre lines; a **T-wall** clicked from the
  south wall to the north wall (both ends caught on the walls): two rooms;
* **Ctrl+Z twice** while the tool still runs (nothing half drawn: it passes to Blender) – back to no workshop –, and
  **Ctrl+Shift+Z twice** – both chains back; Esc stops the tool;
* **Add opening** – a roller door clicked on the south wall: its middle on whole 0.1 m;
* **Pick** – a click on a corner picks it; pressed and dragged, it moves and its walls follow; Ctrl+Z puts it back;
* **Walls from layer** (replace) and **Doors from layer**: 4 walls, the A-DOOR roller door;
* the plan **moved by the mouse** (0619's Move): the walls go with it (DESIGN R4);
* **Add column** – a click.

Pictures (the whole 1920 x 1080 screen) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ws xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_workshop.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_workshop",
    "checks": 18,
    "run": "app",
    "about": ("Real app: the Workshop tab's tools in the Surroundings maker's view (task 0620b) – Draw walls over the "
              "made-up DXF hall by clicks (one room 40.0 x 22.0 m), a T-wall (two rooms), Ctrl+Z twice and redo "
              "twice while the tool runs, Add opening (a roller door), Pick and drag a corner + Ctrl+Z, Walls / Doors "
              "from layer, the walls follow the plan moved by the mouse, Add column (ui_test_maker_workshop.py)"),
}

import importlib
import json
import math
import os
import subprocess
import tempfile
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_workshop"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_workshop.log"), "w")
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


def MP():
    return mod("blender.maker_plan")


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


def hall_box():
    """The DXF hall's outer face on the floor now: (x0, y0, x1, y1)."""
    pts = [(s[1], s[2]) for s in MP().floor_lines(bpy.context.scene) if s[0] == "A-WALL"] + \
          [(s[3], s[4]) for s in MP().floor_lines(bpy.context.scene) if s[0] == "A-WALL"]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def rooms():
    w = ws()
    return W().layout(w) if w is not None else []


def size_of(info):
    xs = [p[0] for p in info.outline]
    ys = [p[1] for p in info.outline]
    return max(xs) - min(xs), max(ys) - min(ys)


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
    S["tmp"] = tempfile.mkdtemp(prefix="maker_ws_")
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
def s_laid():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    S["dxf"] = MP().write_test_hall(S["tmp"], "DXF")
    with ov():
        r = bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=S["dxf"])
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    check("the made-up hall's DXF lies under the floor, to scale", r == {"FINISHED"}
          and MP().state(bpy.context.scene).scaled, str(r))
    return 0.8


# ---- Draw walls: the four outer corners + the first again

@step
def s_draw():
    mk = bpy.context.scene.fresing.maker
    mk.thickness = 0.30
    mk.side = "OUTSIDE"
    with ov():
        r = bpy.ops.fresing.ws_draw("INVOKE_DEFAULT")
    check("Draw walls waits for clicks, with its help line", r == {"RUNNING_MODAL"} and MW().HELP["text"],
          f"{r} {MW().HELP['text']!r}")
    x0, y0, x1, y1 = hall_box()
    S["box"] = (x0, y0, x1, y1)
    S["corners"] = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    S["i"] = 0
    x, y = screen_xy((x0, y0))
    move(x + 4, y + 3)
    return 0.3


@step
def s_draw_hover():
    check("the mouse 4 px beside the hall's corner catches on it",
          MW().HELP.get("snap") in ("End of a line", "Crossing", "Corner"), MW().HELP.get("snap"))
    return 0.1


@step
def s_draw_clicks():
    i = S["i"]
    if i >= len(S["corners"]):
        return 0.8
    x, y = screen_xy(S["corners"][i])
    click(x + 3, y - 2)
    S["i"] = i + 1
    return "again" if S["i"] < len(S["corners"]) else 0.8


@step
def s_drawn():
    rs = rooms()
    sz = size_of(rs[0]) if rs else (0, 0)
    check("four clicks and the first again: one room 40.0 x 22.0 m on the walls' centre lines",
          ws() is not None and len(ws().walls) == 4 and len(rs) == 1 and abs(sz[0] - 40.0) < 0.05
          and abs(sz[1] - 22.0) < 0.05, f"{len(ws().walls) if ws() else 0} walls, {sz}")
    check("the hall stands in the scene: walls, roof, floor", len(WS().objects(bpy.context.scene)) >= 6,
          str(len(WS().objects(bpy.context.scene))))
    shot("0620b_drawn")
    # the T-wall: from the south wall to the north wall, a third along
    x0, y0, x1, y1 = S["box"]
    mk = bpy.context.scene.fresing.maker
    mk.side = "CENTRE"
    mk.thickness = 0.20
    xt = x0 + (x1 - x0) / 3
    S["t"] = [(xt, y0 + 0.15), (xt, y1 - 0.15)]
    x, y = screen_xy(S["t"][0])
    click(x, y)
    return 0.4


@step
def s_twall():
    x, y = screen_xy(S["t"][1])
    click(x + 1, y)
    return 0.8


@step
def s_twall2():
    check("a wall clicked from the south wall to the north wall ends on it: two rooms",
          ws() is not None and len(rooms()) == 2 and len(ws().walls) == 7,
          f"{len(ws().walls)} walls, {len(rooms())} rooms")
    shot("0620b_twall")
    key("Z", ctrl=True)
    return 1.0


@step
def s_undo1():
    w = ws()
    check("Ctrl+Z while Draw walls runs: the T-wall goes (one step per chain)",
          w is not None and len(w.walls) == 4 and len(rooms()) == 1, f"{len(w.walls) if w else None} walls")
    key("Z", ctrl=True)
    return 1.0


@step
def s_undo2():
    check("Ctrl+Z again: the first chain goes too", ws() is None and not WS().objects(bpy.context.scene),
          bpy.context.scene.fresing.maker.workshop[:40])
    key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_redo1():
    key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_redo2():
    w = ws()
    check("Ctrl+Shift+Z twice: both chains back", w is not None and len(w.walls) == 7 and len(rooms()) == 2,
          f"{len(w.walls) if w else None} walls")
    key("ESC")
    return 0.6


@step
def s_opening():
    check("Esc stops Draw walls", not MW().HELP["text"], repr(MW().HELP["text"]))
    mk = bpy.context.scene.fresing.maker
    mk.opening_kind = "ROLLER"
    with ov():
        r = bpy.ops.fresing.ws_opening("INVOKE_DEFAULT")
    x0, y0, x1, y1 = S["box"]
    S["door_at"] = (x0 + 30.03, y0 + 0.15)
    x, y = screen_xy(S["door_at"])
    move(x, y)
    log("ws_opening", r)
    return 0.3


@step
def s_opening2():
    x, y = screen_xy(S["door_at"])
    click(x, y)
    return 0.8


@step
def s_opening3():
    w = ws()
    o = w.openings[-1] if w is not None and w.openings else None
    check("Add opening: a roller door where the south wall was clicked, its middle on whole 0.1 m",
          o is not None and o.kind == "roller" and abs(o.at * 10 - round(o.at * 10)) < 1e-6,
          f"{o.kind if o else None} at {o.at if o else None}")
    shot("0620b_opening")
    key("ESC")
    return 0.4


@step
def s_pick():
    with ov():
        bpy.ops.fresing.ws_pick("INVOKE_DEFAULT")
    w = ws()
    x0, y0, x1, y1 = S["box"]
    nid = min(w.nodes, key=lambda k: math.dist(w.nodes[k], (x1, y1)))
    S["nid"], S["was"] = nid, tuple(w.nodes[nid])
    x, y = screen_xy(S["was"])
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    return 0.3


@step
def s_pick2():
    check("a click on a corner picks it", bpy.context.scene.fresing.maker.pick == f"corner {S['nid']}",
          bpy.context.scene.fresing.maker.pick)
    x, y = screen_xy(S["was"])
    S["dragto"] = (x + 60, y + 40)
    move(x + 30, y + 20)
    return 0.2


@step
def s_pick3():
    move(*S["dragto"])
    return 0.3


@step
def s_pick4():
    ev("LEFTMOUSE", "RELEASE", *S["dragto"])
    return 0.6


@step
def s_dragged():
    now = ws().nodes[S["nid"]]
    d = math.dist(now, S["was"])
    check("dragged: the corner moved, its walls with it", d > 20 * px_m(), f"{d:.2f} m")
    shot("0620b_dragged")
    key("Z", ctrl=True)
    return 1.0


@step
def s_dragged_undo():
    now = ws().nodes[S["nid"]]
    check("Ctrl+Z puts the corner back", math.dist(now, S["was"]) < 1e-6, f"{now} vs {S['was']}")
    key("ESC")
    return 0.4


@step
def s_layers():
    with ov():
        r1 = bpy.ops.fresing.ws_from_layer("EXEC_DEFAULT", True, layer="A-WALL", how="REPLACE")
        r2 = bpy.ops.fresing.ws_doors_from_layer("EXEC_DEFAULT", True, layer="A-DOOR")
    w = ws()
    check("Walls from layer + Doors from layer: 4 walls, 1 room, the A-DOOR roller door", r1 == r2 == {"FINISHED"}
          and len(w.walls) == 4 and len(rooms()) == 1 and len(w.openings) == 1 and w.openings[0].kind == "roller",
          f"{r1} {r2} {len(w.walls)} walls {len(w.openings)} openings")
    S["before_move"] = dict(ws().nodes)
    S["plan_was"] = MP().placement(bpy.context.scene)
    with ov():
        bpy.ops.fresing.plan_move("INVOKE_DEFAULT", True)
    S["m0"] = view_middle()
    move(*S["m0"])
    return 0.2


@step
def s_plan_move():
    move(S["m0"][0] + 80, S["m0"][1])
    return 0.3


@step
def s_plan_move2():
    click(S["m0"][0] + 80, S["m0"][1])
    return 0.8


@step
def s_plan_moved():
    now = MP().placement(bpy.context.scene)
    dx, dy = now.x - S["plan_was"].x, now.y - S["plan_was"].y
    w = ws()
    off = max(math.dist(w.nodes[k], (x + dx, y + dy)) for k, (x, y) in S["before_move"].items())
    check("the plan moved by the mouse takes the walls with it", abs(dx) > 1.0 and off < 1e-4,
          f"plan {dx:.2f} m, walls off by {off:.6f} m")
    with ov():
        bpy.ops.fresing.ws_column("INVOKE_DEFAULT")
    x0, y0, x1, y1 = hall_box()
    S["col"] = ((x0 + x1) / 2, (y0 + y1) / 2)
    x, y = screen_xy(S["col"])
    move(x, y)
    return 0.3


@step
def s_column():
    x, y = screen_xy(S["col"])
    click(x, y)
    return 0.6


@step
def s_column2():
    w = ws()
    check("Add column: a single column where it was clicked", len(w.columns) == 1
          and math.dist((w.columns[0].x, w.columns[0].y), S["col"]) < 1.0, str(len(w.columns)))
    shot("0620b_column")
    key("ESC")
    return 0.4


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_workshop.json"), "w"), indent=1,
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
