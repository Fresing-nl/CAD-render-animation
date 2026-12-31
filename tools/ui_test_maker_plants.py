"""Real-app test, task 0628c: the Outdoor tab's step 5 Plants and rocks and the Plants brush.

On a 1920 x 1080 screen: the test crane is imported; Fresing > Surroundings maker… opens on the Outdoor tab; Make terrain
(Small); Add ▾ Bushes (the button's own call); then with simulated mouse drags in the window's view:

* the **Plants brush** starts from the step's Paint button's call and a drag paints bushes where it went (only there);
* Esc ends it; **Ctrl+Z** takes the stroke back (no bushes, the layer still there);
* a drag again, then a drag **with Ctrl** erases part of it (fewer bushes, none left where Ctrl dragged);
* **Shuffle** moves them; **View: Map** shows them as dots; the page draws step 5 with the layer and its count.

Pictures for the guide (the window) go to $UITEST_OUT/img: maker_plants_window.png (3D), maker_plants_map_window.png.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mp xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_plants.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_plants",
    "checks": 13,
    "run": "app",
    "about": ("Real app: the Outdoor tab's step 5 Plants and rocks (task 0628c) on a 1920 x 1080 screen – Make terrain "
              "round the test crane, Add Bushes, the Plants brush dragged with the mouse in the window's view, Esc, "
              "Ctrl+Z takes the stroke back, a Ctrl drag erases, Shuffle, View: Map with the dots "
              "(ui_test_maker_plants.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_plants"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_plants.log"), "w")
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


def screen_xy(p):
    """A floor point (x, y) in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], 0.002)))
    return r.x + q.x, r.y + q.y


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


def MT():
    return mod("blender.maker_terrain")


def MM():
    return mod("blender.maker_map")


def crop_window(path, name):
    """The maker window cut out of the whole screen, for the guide (docs/img/<name>.png, 256 colours)."""
    w = mwin()
    if w is None:
        return
    out = os.path.join(IMG, name + "_window.png")
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{max(0, 1080 - w.y - w.height)}",
                    "+repage", "-colors", "256", out], check=False)
    log("window picture", out)


def view_xy(p, z=None):
    """A ground point (x, y) – on the terrain – in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    t = MT().current(bpy.context.scene)
    zz = float(t.height(p[0], p[1])) if z is None else z
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], zz)))
    return r.x + q.x, r.y + q.y


def drag(points):
    """Press at the first point, move through the others, release at the last (each its own event)."""
    xy = [view_xy(p) for p in points]
    move(*xy[0])
    ev("LEFTMOUSE", "PRESS", *xy[0])
    for q in xy[1:]:
        move(*q)
    ev("LEFTMOUSE", "RELEASE", *xy[-1])


def esc(at):
    ev("ESC", "PRESS", *at)
    ev("ESC", "RELEASE", *at)


def main_undo():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a):
        bpy.ops.ed.undo()


# --------------------------------------------------------------------------------------------------------------------


def MS():
    return mod("blender.maker_scatter")


def PL():
    return mod("blender.ops_maker_scatter")


def drag_ctrl(points):
    xy = [view_xy(p) for p in points]
    move(*xy[0])
    ev("LEFTMOUSE", "PRESS", *xy[0], ctrl=True)
    for q in xy[1:]:
        ev("MOUSEMOVE", "NOTHING", *q, ctrl=True)
    ev("LEFTMOUSE", "RELEASE", *xy[-1], ctrl=True)


def bushes():
    sc = bpy.context.scene
    lid = PL().picked(sc)
    return MS().count(sc, lid) if lid else -1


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
    S["tmp"] = tempfile.mkdtemp(prefix="maker plants ")
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_crane_a.step"))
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
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR")
    check("Fresing > Surroundings maker… opens on the Outdoor tab", r == {"FINISHED"}
          and bpy.context.scene.fresing.maker.tab == "OUTDOOR", str(r))
    return 0.3


@step
def s_laid():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    o = bpy.context.scene.fresing.maker.outdoor
    o.size = "SMALL"
    with ov():
        bpy.ops.fresing.terrain_make("EXEC_DEFAULT", True)
    with ov():
        r = bpy.ops.fresing.plants_add("EXEC_DEFAULT", True, kind="bush")
    sc = bpy.context.scene
    check("Add ▾ Bushes: a layer, picked, with no plants yet", r == {"FINISHED"} and PL().picked(sc) is not None
          and bushes() == 0, str(r))
    t = MT().current(sc)
    x0, y0, x1, y1 = t.rect
    S["c"] = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    o.radius, o.strength = 5.0, 1.0
    with ov():
        r = bpy.ops.fresing.plants_brush("INVOKE_DEFAULT", erase=False)
    check("the Plants brush starts from the page's Paint", "RUNNING_MODAL" in r and PL().running(), str(r))
    cx, cy = S["c"]
    S["path"] = [(cx - 30.0 + 4.0 * i, cy + 30.0) for i in range(16)]
    move(*view_xy(S["path"][0]))
    return 0.4


@step
def s_paint():
    drag(S["path"])
    return 1.0


@step
def s_paint2():
    sc = bpy.context.scene
    n = bushes()
    p = MS().layer_points(sc, PL().picked(sc))
    cx, cy = S["c"]
    near = bool(n) and float(abs(p["y"] - (cy + 30.0)).max()) < 5.0 + 0.5
    check("a drag with the Plants brush paints bushes where it went, only there", n > 5 and near, f"{n} bushes")
    S["n1"] = n
    shot("paint")
    esc(view_xy((cx, cy)))
    return 0.6


@step
def s_undo():
    check("Esc ends the Plants brush", not PL().running())
    main_undo()
    return 1.0


@step
def s_undo2():
    sc = bpy.context.scene
    check("Ctrl+Z takes the stroke back: the layer stays, no bushes", len(MS().layers(sc)) == 1 and bushes() == 0,
          f"{bushes()} bushes, {len(MS().layers(sc))} layers")
    with ov():
        bpy.ops.fresing.plants_brush("INVOKE_DEFAULT", erase=False)
    move(*view_xy(S["path"][0]))
    return 0.4


@step
def s_again():
    drag(S["path"])
    return 1.0


@step
def s_again2():
    S["n2"] = bushes()
    cx, cy = S["c"]
    S["erase"] = [(cx - 32.0 + 4.0 * i, cy + 30.0) for i in range(8)]
    move(*view_xy(S["erase"][0]))
    return 0.4


@step
def s_erase():
    drag_ctrl(S["erase"])
    return 1.0


@step
def s_erase2():
    sc = bpy.context.scene
    n = bushes()
    p = MS().layer_points(sc, PL().picked(sc))
    cx, cy = S["c"]
    gone = not bool(((p["x"] < cx - 10.0) & (abs(p["y"] - (cy + 30.0)) < 2.0)).any())
    check("a drag with Ctrl erases there: fewer bushes, none where it went", 0 < n < S["n2"] and gone,
          f"{S['n2']} -> {n}")
    before = p["x"].copy()
    with ov():
        r = bpy.ops.fresing.plants_shuffle("EXEC_DEFAULT", True)
    after = MS().layer_points(sc, PL().picked(sc))["x"]
    import numpy as np
    check("Shuffle moves them", r == {"FINISHED"} and not np.array_equal(before, after), str(r))
    esc(view_xy((cx, cy)))                           # the guide's picture without the brush's ring
    from mathutils import Euler, Vector
    rv = MW().area_of(mwin()).spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(60), 0.0, math.radians(20))).to_quaternion()
    rv.view_location = Vector((cx - 10.0, cy + 25.0, 0.5))
    rv.view_distance = 55.0
    return 1.0


@step
def s_region_menu():
    with ov():
        r = bpy.ops.fresing.plants_region_list("INVOKE_DEFAULT")
    check("Region opens a list of the regions", "RUNNING_MODAL" in r or "INTERFACE" in r, str(r))
    return 1.5


@step
def s_region_menu_shot():
    path = shot("region_menu")
    crop_window(path, "maker_region_menu")
    cx, cy = S["c"]
    esc(view_xy((cx, cy)))
    return 0.6


@step
def s_region():
    sc = bpy.context.scene
    before = MS().layer_points(sc, PL().picked(sc))["x"].copy()
    with ov():
        r = bpy.ops.fresing.plants_region("EXEC_DEFAULT", True, region="mediterranean")
    import numpy as np
    check("Region > Mediterranean: the bushes are that region's, in the same places",
          r == {"FINISHED"} and MS().region(sc) == "mediterranean"
          and np.array_equal(before, MS().layer_points(sc, PL().picked(sc))["x"]), str(r))
    return 1.0


@step
def s_picture():
    path = shot("plants")
    crop_window(path, "maker_plants")
    ui = mod("blender.ui_maker")
    check("the page draws step 5 with the layer", bool(ui.DRAW_TIMES))
    bpy.context.scene.fresing.maker.outdoor.view = "MAP"
    return 1.0


@step
def s_map():
    sc = bpy.context.scene
    d = PL().dots(sc)
    check("View: Map – the bushes as dots in their colour", MM().is_on(sc) and len(d) == 1
          and 0 < len(d[0][2]) <= PL().DOTS and d[0][1] == PL().COLOURS["bush"], f"{[len(x[2]) for x in d]}")
    path = shot("map")
    crop_window(path, "maker_plants_map")
    sc.fresing.maker.outdoor.view = "3D"
    return 0.6


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_plants.json"), "w"), indent=1,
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
