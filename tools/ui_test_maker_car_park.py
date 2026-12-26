"""Real-app test, task 0895c: the Surroundings maker's Outdoor tab – step 9 Car parks, on the invented deck pontoon (test_deck.step).

On a 1920 x 1080 screen, without a terrain, with simulated mouse and keys in the maker window's view:

* **Slots here…**: a click on the pontoon's deck, a click where one comes on: bays and lanes round the hatch and the house, one undo step;
* **Draw…**: four corners and Enter; Backspace, and Ctrl+Z while corners are half drawn does nothing; Ctrl+Z after it takes the car park back;
* **Move the way in** with a click on another edge; Add car park, Shuffle and Remove with their undo steps, redo.

Pictures (the maker window) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/cp xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_car_park.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender).
META = {
    "key": "maker_car_park",
    "checks": 13,
    "run": "app",
    "about": ("Real app: the Surroundings maker's car parks (task 0895c) on a 1920 x 1080 screen – Slots here… on a deck with two clicks, "
              "an outline drawn, the way in moved, a multi-storey added, Shuffle, Remove, Ctrl+Z / Ctrl+Shift+Z (ui_test_maker_car_park.py)"),
}

import importlib
import json
import math
import os
import subprocess
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_car_park"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_car_park.log"), "w")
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


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS", w=None):
    """A context in the maker window's area (its page: TOOLS, its view: WINDOW) – or the main 3D view."""
    w = w or mwin()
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


def move(x, y, w=None):
    ev("MOUSEMOVE", "NOTHING", x, y, w)


def click(x, y, w=None, **mods):
    move(x, y, w)
    ev("LEFTMOUSE", "PRESS", x, y, w, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, w, **mods)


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


def crop_window(path, name):
    """The maker window cut out of the whole screen, for the guide (docs/img/<name>.png, 256 colours)."""
    w = mwin()
    if w is None:
        return
    out = os.path.join(IMG, name + "_window.png")
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{max(0, 1080 - w.y - w.height)}",
                    "+repage", "-colors", "256", out], check=False)
    log("window picture", out)


def key(k, at, **mods):
    ev(k, "PRESS", *at, **mods)
    ev(k, "RELEASE", *at, **mods)


def M():
    return mod("blender.maker_car_park")


def view_xy(p):
    """A place in the world in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector(p))
    return r.x + q.x, r.y + q.y


def look(at, distance, down=42.0, round_=-28.0):
    from mathutils import Euler, Vector
    rv = MW().area_of(mwin()).spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(down), 0.0, math.radians(round_))).to_quaternion()
    rv.view_location, rv.view_distance = Vector(at), distance


def ids():
    return [q["id"] for q in M().parks(bpy.context.scene)]


def drawn():
    return sorted({k[0] for k in M().objects(bpy.context.scene)})


def tool(kind):
    with ov("WINDOW"):
        return bpy.ops.fresing.car_park_draw("INVOKE_DEFAULT", kind=kind)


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
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_deck.step"))
    with ov():
        log("import", data, bpy.ops.fresing.import_step(filepath=data, quality="draft"))
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0:
        return "again"
    return 0.8


@step
def s_open():
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR")
    check("Fresing > Surroundings maker… opens on the Outdoor tab", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_ready():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    look((0.0, 10.0, 0.0), 110.0)
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Ready")
    return 0.8


@step
def s_surface():
    r = tool("SURFACE")
    check("Slots here… waits for a click", "RUNNING_MODAL" in r and "flat surface" in MW().HELP["text"], MW().HELP["text"])
    return 0.4


@step
def s_surface2():
    click(*view_xy((-10.0, 2.0, 3.0)))
    return 0.6


@step
def s_surface3():
    check("the deck was found; it asks where one comes in", "where one comes" in MW().HELP["text"], MW().HELP["text"])
    crop_window(shot("surface"), "car_park_surface")
    click(*view_xy((-29.5, 0.0, 3.0)))
    return 1.5


@step
def s_surface4():
    sc = bpy.context.scene
    s = M().picked(sc)
    check("two clicks: bays and lanes lie on the deck", s is not None and s["kind"] == "own" and len(M().plan(s).bays) >= 20
          and abs(M().site(sc, s["id"]).slots[0].at[2] - 3.0) < 0.01, str(M().said(sc)))
    crop_window(shot("deck"), "car_park_deck")
    look((0.0, 36.0, 0.0), 150.0)
    return 0.6


CORNERS = [(-32.0, 16.0, 0.0), (30.0, 16.0, 0.0), (36.0, 50.0, 0.0), (-32.0, 54.0, 0.0)]


@step
def s_draw():
    tool("DRAW")
    return 0.4


@step
def s_draw2():
    for p in CORNERS[:3]:
        click(*view_xy(p))
    return 0.6


@step
def s_draw3():
    key("Z", view_xy(CORNERS[2]), ctrl=True)
    return 0.6


@step
def s_draw4():
    op = mod("blender.ops_maker_water")._TOOL["op"]
    check("half drawn, Ctrl+Z takes nothing away", len(op._pts) == 3 and len(ids()) == 1, f"{len(op._pts)} {ids()}")
    key("BACK_SPACE", view_xy(CORNERS[2]))
    return 0.4


@step
def s_draw5():
    for p in CORNERS[2:]:
        click(*view_xy(p))
    return 0.6


@step
def s_draw6():
    crop_window(shot("outline"), "car_park_outline")
    key("RET", view_xy(CORNERS[3]))
    return 2.0


@step
def s_draw7():
    s = M().picked(bpy.context.scene)
    check("four corners and Enter make a car park", len(ids()) == 2 and len(s["outline"] or ()) == 4 and len(M().plan(s).bays) > 40, str(M().said(bpy.context.scene)))
    key("ESC", view_xy(CORNERS[3]))
    return 0.5


@step
def s_undo():
    key("Z", view_xy((0.0, 36.0, 0.0)), ctrl=True)
    return 1.5


@step
def s_undo2():
    check("Ctrl+Z takes the drawn car park away, the deck keeps its bays", len(ids()) == 1 and drawn() == ids(), f"{ids()} {drawn()}")
    key("Z", view_xy((0.0, 36.0, 0.0)), ctrl=True, shift=True)
    return 1.5


@step
def s_redo():
    check("Ctrl+Shift+Z brings it back", len(ids()) == 2 and drawn() == sorted(ids()), f"{ids()} {drawn()}")
    S["gate"] = M().plan(M().picked(bpy.context.scene)).gate["at"]
    tool("GATE")
    return 0.5


@step
def s_gate():
    click(*view_xy((-32.0, 36.0, 0.0)))
    return 1.5


@step
def s_gate2():
    now = M().plan(M().picked(bpy.context.scene)).gate["at"]
    check("Move the way in: one comes in at the clicked edge", math.dist(now, S["gate"]) > 5.0, f"{S['gate']} {now} {M().said(bpy.context.scene)}")
    crop_window(shot("drawn"), "car_park_drawn")
    return 0.3


@step
def s_add():
    with ov():
        r = bpy.ops.fresing.car_park_add("EXEC_DEFAULT", True, kind="storeys")
    check("Add car park > Multi-storey", r == {"FINISHED"} and len(ids()) == 3 and M().picked(bpy.context.scene)["kind"] == "storeys", str(M().said(bpy.context.scene)))
    with ov():
        S["seed"] = M().picked(bpy.context.scene)["seed"]
        bpy.ops.fresing.car_park_shuffle("EXEC_DEFAULT", True)
        S["seed2"] = M().picked(bpy.context.scene)["seed"]
        r = bpy.ops.fresing.car_park_remove("EXEC_DEFAULT", True)
    check("Shuffle and Remove", S["seed2"] == S["seed"] + 1 and len(ids()) == 2 and drawn() == sorted(ids()), str(r))
    key("Z", view_xy((0.0, 36.0, 0.0)), ctrl=True)
    return 2.0


@step
def s_add2():
    check("Ctrl+Z brings the multi-storey back", len(ids()) == 3 and drawn() == sorted(ids()), f"{ids()} {drawn()}")
    s = M().picked(bpy.context.scene)
    look((s["x"], s["y"], 3.0), 120.0)
    with ov():
        for _ in range(60):
            bpy.ops.view2d.scroll_down(page=False)
    redraw()
    return 1.0


@step
def s_page():
    crop_window(shot("page"), "car_park_page")
    return 0.3


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_car_park.json"), "w"), indent=1, default=str)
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
