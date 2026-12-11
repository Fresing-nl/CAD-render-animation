"""Real-app test, task 0627b: the Surroundings maker's Outdoor tab – the ground round the machine.

On a 1920 x 1080 screen: the test crane is imported; Fresing > Surroundings maker… opens on the Outdoor tab; Make terrain
(Small); then with simulated mouse drags in the window's view:

* a **Raise** stroke lifts the ground where it was dragged (and nowhere far from it), Esc ends the brush;
* **Ctrl+Z** takes the stroke back (the heights as before, bit for bit) – Blender's own undo of the tiles;
* a **Paint** stroke with Gravel paints it;
* **View: Map** looks straight down with the map over the ground; **3D** puts the view back;
* the project is saved (small: the tiles are emptied for the save) and opened again: the same heights and paint;
* Remove.

Pictures for the guide (the whole 1920 x 1080 screen) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mt xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_terrain.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_terrain",
    "checks": 16,
    "run": "app",
    "about": ("Real app: the Surroundings maker's Outdoor tab (task 0627b) on a 1920 x 1080 screen – Make terrain round "
              "the test crane, a Raise stroke and a Paint stroke dragged with the mouse in the window's view, Esc, "
              "Ctrl+Z takes the stroke back bit for bit, View: Map and back, save (small) and reopen: the same ground; "
              "Remove (ui_test_maker_terrain.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_terrain"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_terrain.log"), "w")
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
    S["tmp"] = tempfile.mkdtemp(prefix="maker terrain ")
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
    check("the Outdoor tab's page draws (no terrain yet)", bool(mod("blender.ui_maker").DRAW_TIMES)
          and MT().current(bpy.context.scene) is None)
    o = bpy.context.scene.fresing.maker.outdoor
    o.size = "SMALL"
    with ov():
        r = bpy.ops.fresing.terrain_make("EXEC_DEFAULT", True)
    t = MT().current(bpy.context.scene)
    check("Make terrain (Small): the ground round the crane, in tiles", r == {"FINISHED"} and t is not None
          and len(MT().tiles(bpy.context.scene)) == len(list(t.tile_ids())), MT().summary(bpy.context.scene))
    s = bpy.context.scene.fresing
    check("the background's floor is off, the studio became the sky", s.floor == "NONE" and s.background == "SKY",
          f"{s.floor} {s.background}")
    check("the crane stands on its pad", not MT().pad_off(bpy.context.scene))
    return 1.0


@step
def s_raise():
    sc = bpy.context.scene
    t = MT().current(sc)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    S["c"] = (cx, cy)
    S["base0"] = t.base.copy()
    o = sc.fresing.maker.outdoor
    o.radius, o.strength = 6.0, 0.8
    with ov("WINDOW"):
        r = bpy.ops.fresing.terrain_brush("INVOKE_DEFAULT", brush="RAISE")
    check("the brush tool starts in the window's view", "RUNNING_MODAL" in r, str(r))
    S["path"] = [(cx + 18.0 + 2.0 * i, cy - 6.0) for i in range(8)]
    move(*view_xy(S["path"][0]))
    return 0.4


@step
def s_raise2():
    drag(S["path"])
    return 0.8


@step
def s_raise3():
    sc = bpy.context.scene
    t = MT().current(sc)
    cx, cy = S["c"]
    h_on = float(t.height(cx + 25.0, cy - 6.0))
    h_far = float(t.height(cx - 40.0, cy + 40.0))
    S["base1"] = t.base.copy()
    check("a Raise stroke dragged with the mouse lifts the ground there, not far from it", h_on > 0.2
          and abs(h_far) < 1e-6, f"{h_on:.3f} m on the stroke, {h_far:.3f} m far away")
    shot("raise")
    esc(view_xy((cx, cy)))
    return 0.5


@step
def s_undo():
    check("Esc ends the brush tool", not mod("blender.ops_maker_terrain").running())
    main_undo()
    return 1.0


@step
def s_undo2():
    t = MT().current(bpy.context.scene)
    import numpy as np
    check("Ctrl+Z takes the stroke back, bit for bit", t is not None and np.array_equal(t.base, S["base0"]),
          f"{float(np.abs(t.base - S['base0']).max()) if t is not None else '-'}")
    sc = bpy.context.scene
    o = sc.fresing.maker.outdoor
    o.slot = 1
    S["paint1"] = float(t.paint[1].sum())
    with ov("WINDOW"):
        r = bpy.ops.fresing.terrain_brush("INVOKE_DEFAULT", brush="PAINT")
    cx, cy = S["c"]
    S["path"] = [(cx - 30.0 + 2.0 * i, cy + 20.0) for i in range(8)]
    move(*view_xy(S["path"][0]))
    return 0.4


@step
def s_paint():
    drag(S["path"])
    return 0.8


@step
def s_paint2():
    t = MT().current(bpy.context.scene)
    got = float(t.paint[1].sum())
    check("a Paint stroke with Gravel paints it", got > S["paint1"] + 50.0, f"{S['paint1']:.0f} -> {got:.0f}")
    cx, cy = S["c"]
    esc(view_xy((cx, cy)))
    return 0.5


@step
def s_map():
    sc = bpy.context.scene
    o = sc.fresing.maker.outdoor
    a = MW().area_of(mwin())
    S["persp"] = a.spaces.active.region_3d.view_perspective
    o.view = "MAP"
    return 0.8


@step
def s_map2():
    sc = bpy.context.scene
    a = MW().area_of(mwin())
    rv = a.spaces.active.region_3d
    pic = MM().picture(sc)
    check("View: Map – straight down, the map of the ground", MM().is_on(sc) and rv.view_perspective == "ORTHO"
          and pic is not None and tuple(pic.shape[:2]) == tuple(MT().current(sc).shape), rv.view_perspective)
    path = shot("map")
    crop_window(path, "maker_terrain_map")
    sc.fresing.maker.outdoor.view = "3D"
    return 0.8


@step
def s_back3d():
    sc = bpy.context.scene
    check("View: 3D – the map off again", not MM().is_on(sc) and sc.fresing.maker.outdoor.view == "3D")
    from mathutils import Euler, Vector             # the guide's picture: the ground seen at an angle, not from above
    rv = MW().area_of(mwin()).spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(62), 0.0, math.radians(35))).to_quaternion()
    rv.view_location = Vector((-8.0, 4.0, 0.5))
    rv.view_distance = 70.0
    return 0.8


@step
def s_terrain_picture():
    sc = bpy.context.scene
    path = shot("terrain")
    crop_window(path, "maker_terrain")
    t = MT().current(sc)
    S["kept"] = (t.base.copy(), t.paint.copy())
    S["blend"] = os.path.join(S["tmp"], "terrain project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=S["blend"])
    R["project_mb"] = round(os.path.getsize(S["blend"]) / 1e6, 2)
    check("the tiles are back after the save (nothing empty in the open project)",
          all(len(ob.data.vertices) for ob in MT().tiles(sc)))
    bpy.ops.wm.open_mainfile(filepath=S["blend"])
    return 2.0


@step
def s_reopened():
    import numpy as np
    sc = bpy.context.scene
    t = MT().current(sc)
    base, paint = S["kept"]
    check("after save and reopen: the same heights bit for bit, the paint within 1/255", t is not None
          and np.array_equal(t.base, base) and float(np.abs(t.paint - paint).max()) <= 1 / 255 + 1e-6
          and all(len(ob.data.vertices) for ob in MT().tiles(sc)), f"project {R['project_mb']} MB")
    with ov():
        bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR")
    return 0.5


@step
def s_remove():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    with ov():
        r = bpy.ops.fresing.terrain_remove("EXEC_DEFAULT", True)
    check("Remove takes the terrain away", r == {"FINISHED"} and MT().current(bpy.context.scene) is None
          and not MT().tiles(bpy.context.scene))
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_terrain.json"), "w"), indent=1,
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
