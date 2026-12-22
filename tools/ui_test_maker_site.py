"""Real-app test, task 0630b: the Surroundings maker's Outdoor tab – the Buildings step, and a building moved by hand.

On a 1920 x 1080 screen: the test crane is imported, the test site made round it (``maker_site.set_up_test``: a hall, an
office and a store on hills, an asphalt yard); then, with simulated mouse and keys in the window's view:

* **no button first**: the store under the mouse is outlined, a click picks it, press and drag moves it – only a light
  form follows, the scene is not touched –, R turns it, let go: walls and ground made there once;
* **Ctrl+Z** puts the walls and the ground back together, **Ctrl+Shift+Z** moves both again; Esc during a drag;
* **Add building** with one click, a level typed, **Fit to the ground**; **Draw yard** with four clicks and Enter, Ctrl+Z;
* the Workshop tab's **Pick** moves the whole building the same way.

Pictures (the whole 1920 x 1080 screen) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ms xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_site.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_site",
    "checks": 17,
    "run": "app",
    "about": ("Real app: the Surroundings maker's buildings outdoors (task 0630b) on a 1920 x 1080 screen – a store "
              "outlined under the mouse, picked with a click, dragged and turned with only a light form following, "
              "walls and ground made at the release, Ctrl+Z / Ctrl+Shift+Z of both together, Esc, a shed added with "
              "a click, Fit to the ground, a yard drawn, the Workshop tab's Pick (ui_test_maker_site.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_site"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_site.log"), "w")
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




def MS():
    return mod("blender.maker_site")


def V():
    return mod("blender.maker_site_view")


def OS():
    return mod("blender.ops_maker_site")


def key(k, at, **mods):
    ev(k, "PRESS", *at, **mods)
    ev(k, "RELEASE", *at, **mods)


def clicks(points):
    for p in points:
        click(*view_xy(p))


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
def s_ground():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    sc = bpy.context.scene
    t0 = time.perf_counter()
    S["ids"] = MS().set_up_test(sc)
    R["times"]["set_up"] = time.perf_counter() - t0
    t = MT().current(sc)
    S["c"] = MT()._middle(t)
    cx, cy = S["c"]
    from mathutils import Euler, Vector
    a = MW().area_of(mwin())
    rv = a.spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(48), 0.0, math.radians(-25))).to_quaternion()
    rv.view_location = Vector((cx + 10.0, cy + 12.0, 0.0))
    rv.view_distance = 150.0
    MS().pick(sc, "")
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Ready")
    check("the test site stands: hall, office, store and a yard on the ground", len(MS().buildings(sc)) == 3
          and len(MS().yards(sc)) == 1, MS().check_test(sc))
    return 1.0


def store():
    return MS().building(bpy.context.scene, S["ids"]["Store"])


def on(b, dz=2.0):
    """A window point on the building's roof middle."""
    return view_xy(b.middle, b.level + MS().form(bpy.context.scene, b).height)


def state():
    """What Ctrl+Z must bring back together: the settings, a wall's drawn points, the drawn ground under it."""
    import numpy as np
    sc = bpy.context.scene
    b = store()
    wall = mod("blender.maker_workshop").objects(sc)[f"wall {b.walls[0]}"]
    co = np.empty(len(wall.data.vertices) * 3, np.float32)
    wall.data.vertices.foreach_get("co", co)
    P = co.reshape(-1, 3)
    n = 0.0
    for ob in MT().tiles(sc):
        q = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", q)
        n += float(np.abs(q.reshape(-1, 3)[:, 2]).sum(dtype=np.float64))
    return tuple(round(float(v), 3) for v in P.mean(axis=0)), round(n, 0), tuple(round(v, 2) for v in b.middle)


def same(a, b):
    return all(abs(x - y) < 0.01 for x, y in zip(a[0], b[0])) and abs(a[1] - b[1]) < 30.0 and a[2] == b[2]


@step
def s_hover():
    S["was"] = state()
    x, y = on(store())
    move(x - 5, y)
    move(x, y)
    return 0.6


@step
def s_hover2():
    words = MW().HELP["text"]
    check("no button first: the building under the mouse is outlined and named", V().STATE["hover"] == store().id
          and "move the Store" in words, words)
    shot("hover")
    x, y = on(store())
    click(x, y)
    return 0.6


@step
def s_click():
    sc = bpy.context.scene
    check("a click picks it, nothing moved", MS().picked(sc)[0] == "bld" and MS().picked(sc)[1].name == "Store"
          and same(state(), S["was"]) and V().STATE["hold"] is None, sc.fresing.maker.site_pick)
    b = store()
    S["from"] = on(b)
    S["to"] = view_xy((b.middle[0] - 12.0, b.middle[1] + 26.0), b.level + 5.0)
    move(*S["from"])
    ev("LEFTMOUSE", "PRESS", *S["from"])
    return 0.3


@step
def s_drag():
    x0, y0 = S["from"]
    x1, y1 = S["to"]
    n = 24
    k = S.get("k", 0) + 1
    S["k"] = k
    move(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n)
    if k == 1:
        S["t0"] = time.perf_counter()
    if k < n:
        _i[0] -= 1                               # one mouse move a step: each is drawn
        return 0.02
    R["times"]["drag_24_moves"] = time.perf_counter() - S["t0"]
    return 0.4


@step
def s_drag2():
    h = V().STATE["hold"]
    check("while it is dragged only the light form follows: the scene is not touched", h is not None and h.moved
          and math.hypot(h.placed.dx, h.placed.dy) > 20.0 and same(state(), S["was"]),
          f"{h.label() if h else None} | {MW().HELP['text']}")
    f = V().TIMES["follow"]
    R["times"]["follow_ms"] = 1000.0 * sum(f) / max(1, len(f))
    crop_window(shot("drag"), "maker_site_drag")
    key("R", S["to"])
    return 0.4


@step
def s_turned():
    h = V().STATE["hold"]
    check("R turns it 15 degrees while the mouse is held", h is not None and abs(h.placed.turn - 15.0) < 0.01,
          str(h.placed.turn if h else None))
    ev("LEFTMOUSE", "RELEASE", *S["to"])
    return 1.5


@step
def s_released():
    sc = bpy.context.scene
    b = store()
    S["moved"] = state()
    R["times"]["put_down_s"] = V().TIMES["put"]
    check("let go: the walls, the ground and its level are made there, once", V().STATE["hold"] is None
          and not same(S["moved"], S["was"]) and S["moved"][1] != S["was"][1]
          and math.dist(b.middle, S["was"][2]) > 20.0, f"{b.middle} floor {b.level:.2f} | {MS().check_test(sc)}")
    crop_window(shot("put_down"), "maker_site")
    key("Z", view_xy(S["c"]), ctrl=True)
    return 1.5


@step
def s_undo():
    check("Ctrl+Z puts the walls and the ground back together", same(state(), S["was"]), f"{state()} {S['was']}")
    key("Z", view_xy(S["c"]), ctrl=True, shift=True)
    return 1.5


@step
def s_redo():
    check("Ctrl+Shift+Z moves both again", same(state(), S["moved"]), f"{state()} {S['moved']}")
    S["from"] = on(store())
    x, y = S["from"]
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x + 60, y + 20)
    move(x + 90, y + 30)
    ev("ESC", "PRESS", x + 90, y + 30)
    ev("ESC", "RELEASE", x + 90, y + 30)
    ev("LEFTMOUSE", "RELEASE", x + 90, y + 30)
    return 0.8


@step
def s_esc():
    check("Esc puts a dragged building back, the window stays open", same(state(), S["moved"])
          and V().STATE["hold"] is None and mwin() is not None)
    with ov("WINDOW"):
        r = bpy.ops.fresing.site_add("INVOKE_DEFAULT", kind="shed")
    check("Add building starts in the window's view", "RUNNING_MODAL" in r, str(r))
    cx, cy = S["c"]
    S["shed"] = (cx - 45.0, cy - 5.0)
    move(*view_xy(S["shed"]))
    return 0.5


@step
def s_add():
    click(*view_xy(S["shed"]))
    return 1.5


@step
def s_added():
    sc = bpy.context.scene
    b = MS().picked(sc)[1]
    check("one click puts a shed down, fitted to the ground, picked", len(MS().buildings(sc)) == 4
          and b is not None and b.name == "Shed" and math.dist(b.middle, S["shed"]) < 3.0,
          f"{getattr(b, 'middle', None)} {getattr(b, 'level', None)}")
    b0 = b.level
    sc.fresing.maker.site_level = b0 + 1.0
    with ov():
        r = bpy.ops.fresing.site_fit("EXEC_DEFAULT", True)
    b = MS().picked(sc)[1]
    check("Fit to the ground puts a raised floor back on it", r == {"FINISHED"} and abs(b.level - b0) < 0.05,
          f"{b0:.3f} {b.level:.3f} {OS().SAID['text']}")
    with ov("WINDOW"):
        bpy.ops.fresing.yard_draw("INVOKE_DEFAULT")
    cx, cy = S["c"]
    S["yard"] = [(cx - 60.0, cy - 40.0), (cx - 30.0, cy - 40.0), (cx - 30.0, cy - 22.0), (cx - 60.0, cy - 22.0)]
    move(*view_xy(S["yard"][0]))
    return 0.5


@step
def s_yard():
    clicks(S["yard"])
    key("RET", view_xy(S["c"]))
    return 1.5


@step
def s_yard2():
    sc = bpy.context.scene
    ys = MS().yards(sc)
    check("four clicks and Enter draw an asphalt yard", len(ys) == 2 and ys[-1]["surface"] == "asphalt",
          f"{len(ys)} {OS().SAID['text']}")
    shot("yard")
    key("Z", view_xy(S["c"]), ctrl=True)
    return 1.5


@step
def s_yard_undo():
    sc = bpy.context.scene
    check("Ctrl+Z takes the yard away, the shed stays", len(MS().yards(sc)) == 1 and len(MS().buildings(sc)) == 4)
    esc(view_xy(S["c"]))
    return 0.5


@step
def s_workshop_tab():
    sc = bpy.context.scene
    sc.fresing.maker.tab = "WORKSHOP"
    S["was"] = state()
    redraw()
    with ov("WINDOW"):
        bpy.ops.fresing.ws_pick("INVOKE_DEFAULT")
    x, y = on(store())
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x - 40, y - 10)
    move(x - 80, y - 20)
    ev("LEFTMOUSE", "RELEASE", x - 80, y - 20)
    return 1.8


@step
def s_workshop_tab2():
    check("the Workshop tab's Pick moves the whole building the same way", not same(state(), S["was"])
          and V().STATE["hold"] is None, f"{S['was'][2]} -> {state()[2]} | {MW().HELP['text']}")
    esc(view_xy(S["c"]))
    log("times", json.dumps(R["times"]))
    return 0.5


@step
def s_page():
    mk = bpy.context.scene.fresing.maker
    mk.tab = "OUTDOOR"
    mk.mode = "MORE"
    MS().pick(bpy.context.scene, "bld " + S["ids"]["Store"])
    a = MW().area_of(mwin())
    r = region(a, "TOOLS")
    move(r.x + r.width // 2, r.y + r.height // 2)
    redraw()
    return 0.5


@step
def s_page2():
    a = MW().area_of(mwin())
    r = region(a, "TOOLS")
    with ov():
        for _ in range(60):
            bpy.ops.view2d.scroll_down(page=False)
    redraw()
    return 0.5


@step
def s_page3():
    crop_window(shot("page"), "maker_site_page")
    return 0.3


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_site.json"), "w"), indent=1,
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
